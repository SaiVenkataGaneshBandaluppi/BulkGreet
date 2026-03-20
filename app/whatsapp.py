import asyncio
import time
from datetime import datetime
from pathlib import Path
from typing import AsyncGenerator

from playwright.async_api import async_playwright, BrowserContext, Page, TimeoutError as PlaywrightTimeout

from app.logger import setup_logger
from app.message_builder import build_message

logger = setup_logger(__name__)

SESSION_DIR = Path("whatsapp-session")
WHATSAPP_WEB_URL = "https://web.whatsapp.com"


async def get_or_create_context(playwright) -> tuple[BrowserContext, bool]:
    SESSION_DIR.mkdir(exist_ok=True)
    browser = await playwright.chromium.launch_persistent_context(
        user_data_dir=str(SESSION_DIR),
        headless=False,
        args=["--no-sandbox"],
    )
    return browser


async def wait_for_login(context: BrowserContext, timeout_seconds: int = 120) -> bool:
    page = context.pages[0] if context.pages else await context.new_page()
    await page.goto(WHATSAPP_WEB_URL)

    logger.info("Waiting for WhatsApp Web login...")
    try:
        await page.wait_for_selector('[data-testid="chat-list"]', timeout=timeout_seconds * 1000)
        logger.info("WhatsApp Web logged in successfully")
        return True
    except PlaywrightTimeout:
        logger.error("Login timed out after %d seconds", timeout_seconds)
        return False


async def send_message_to_contact(
    page: Page,
    phone: str,
    message: str,
) -> tuple[bool, str]:
    encoded_message = message.replace("\n", "%0A")
    url = f"{WHATSAPP_WEB_URL}/send?phone={phone.lstrip('+')}&text={encoded_message}"

    try:
        await page.goto(url, wait_until="domcontentloaded")

        send_button = page.locator('[data-testid="send"], [aria-label="Send"]')
        await send_button.wait_for(state="visible", timeout=20000)
        await send_button.click()

        await asyncio.sleep(2)
        logger.info("Message sent to %s", phone)
        return True, "sent"

    except PlaywrightTimeout:
        logger.warning("Timeout sending to %s — number may not be on WhatsApp", phone)
        return False, "failed: timeout — number may not be on WhatsApp"
    except Exception as exc:
        logger.error("Error sending to %s: %s", phone, exc)
        return False, f"failed: {exc}"


async def run_bulk_send(
    contacts: list[dict],
    template: str,
    delay_seconds: int,
) -> AsyncGenerator[dict, None]:
    Path("exports").mkdir(exist_ok=True)

    async with async_playwright() as playwright:
        context = await get_or_create_context(playwright)
        page = context.pages[0] if context.pages else await context.new_page()
        await page.goto(WHATSAPP_WEB_URL)

        logger.info("Checking WhatsApp Web session...")
        try:
            await page.wait_for_selector('[data-testid="chat-list"]', timeout=10000)
            logger.info("Session restored — no QR scan needed")
        except PlaywrightTimeout:
            logger.info("No active session — waiting for QR scan (up to 120 seconds)")
            yield {"event": "qr_required", "message": "Scan the QR code in the browser window"}
            try:
                await page.wait_for_selector('[data-testid="chat-list"]', timeout=120000)
                logger.info("QR scan completed — session active")
            except PlaywrightTimeout:
                logger.error("QR scan timed out")
                yield {"event": "error", "message": "QR scan timed out. Restart and try again."}
                await context.close()
                return

        yield {"event": "session_ready", "message": "WhatsApp Web ready"}

        results = []
        total = len(contacts)

        for index, contact in enumerate(contacts):
            name = contact["name"]
            phone = contact["phone"]
            message = build_message(template, name)

            yield {
                "event": "sending",
                "index": index + 1,
                "total": total,
                "name": name,
                "phone": phone,
                "status": "sending",
            }

            success, status = await send_message_to_contact(page, phone, message)

            timestamp = datetime.now().isoformat()
            result_entry = {
                "name": name,
                "phone": phone,
                "status": status,
                "timestamp": timestamp,
            }
            results.append(result_entry)

            yield {
                "event": "progress",
                "index": index + 1,
                "total": total,
                "name": name,
                "phone": phone,
                "status": status,
                "timestamp": timestamp,
            }

            if index < total - 1:
                logger.info("Waiting %d seconds before next message", delay_seconds)
                await asyncio.sleep(delay_seconds)

        await context.close()

        export_path = save_results_csv(results)
        summary = {
            "total": total,
            "sent": sum(1 for r in results if r["status"] == "sent"),
            "failed": sum(1 for r in results if r["status"].startswith("failed")),
            "export_file": str(export_path),
        }

        yield {"event": "complete", "summary": summary}
        logger.info(
            "Bulk send complete — sent: %d, failed: %d",
            summary["sent"],
            summary["failed"],
        )


def save_results_csv(results: list[dict]) -> Path:
    import csv

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_dir = Path("exports")
    export_dir.mkdir(exist_ok=True)
    file_path = export_dir / f"results_{timestamp}.csv"

    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["name", "phone", "status", "timestamp"])
        writer.writeheader()
        writer.writerows(results)

    logger.info("Results exported to %s", file_path)
    return file_path

import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.csv_handler import parse_csv
from app.logger import setup_logger
from app.message_builder import preview_message

load_dotenv()

logger = setup_logger(__name__)

app = FastAPI(title="BulkGreet", version="1.0.0")

for folder in ("uploads", "exports", "whatsapp-session", "logs"):
    Path(folder).mkdir(exist_ok=True)

app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")
app.mount("/assets", StaticFiles(directory="assets"), name="assets")


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    with open("frontend/index.html", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.post("/api/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")

    content = await file.read()
    try:
        contacts = parse_csv(content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    valid = [c for c in contacts if c.valid]
    invalid = [c for c in contacts if not c.valid]

    logger.info("CSV uploaded: %d valid, %d invalid contacts", len(valid), len(invalid))

    return {
        "valid": [{"name": c.name, "phone": c.phone} for c in valid],
        "invalid": [{"name": c.name, "phone": c.phone, "reason": c.reason} for c in invalid],
        "total_valid": len(valid),
        "total_invalid": len(invalid),
    }


class PreviewRequest(BaseModel):
    template: str
    sample_name: str = "John"


@app.post("/api/preview-message")
async def get_message_preview(body: PreviewRequest):
    if not body.template.strip():
        raise HTTPException(status_code=400, detail="Template cannot be empty")
    return {"preview": preview_message(body.template, body.sample_name)}


class SendRequest(BaseModel):
    contacts: list[dict]
    template: str
    delay_seconds: int = int(os.getenv("DEFAULT_DELAY", "10"))


@app.post("/api/send")
async def send_messages(request: Request, body: SendRequest):
    if not body.contacts:
        raise HTTPException(status_code=400, detail="No contacts provided")
    if not body.template.strip():
        raise HTTPException(status_code=400, detail="Message template cannot be empty")
    if body.delay_seconds < 5:
        raise HTTPException(status_code=400, detail="Delay must be at least 5 seconds")

    from app.whatsapp import run_bulk_send

    async def event_stream():
        try:
            async for event in run_bulk_send(body.contacts, body.template, body.delay_seconds):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:
            logger.error("Unexpected error during bulk send: %s", exc)
            yield f"data: {json.dumps({'event': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/exports")
async def list_exports():
    export_dir = Path("exports")
    files = sorted(export_dir.glob("results_*.csv"), reverse=True)
    return {"files": [f.name for f in files]}


@app.get("/api/exports/{filename}")
async def download_export(filename: str):
    file_path = Path("exports") / filename
    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(status_code=404, detail="Export file not found")
    return FileResponse(
        path=file_path,
        media_type="text/csv",
        filename=filename,
    )


if __name__ == "__main__":
    import uvicorn

    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("app.main:app", host=host, port=port, reload=True)

import csv
import io
import re
from dataclasses import dataclass
from typing import Optional

from app.logger import setup_logger

logger = setup_logger(__name__)

PHONE_PATTERN = re.compile(r"^\+\d{7,15}$")


@dataclass
class Contact:
    name: str
    phone: str
    valid: bool
    reason: Optional[str] = None


def normalise_phone(raw: str) -> str:
    stripped = raw.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if stripped and not stripped.startswith("+"):
        return "+" + stripped
    return stripped


def validate_contact(name: str, phone: str) -> Contact:
    name = name.strip()
    phone = normalise_phone(phone)

    if not name:
        return Contact(name=name, phone=phone, valid=False, reason="Name is empty")

    if not phone:
        return Contact(name=name, phone=phone, valid=False, reason="Phone is empty")

    if not PHONE_PATTERN.match(phone):
        return Contact(
            name=name,
            phone=phone,
            valid=False,
            reason="Phone must include country code and contain 7-15 digits (e.g. +14155552671)",
        )

    return Contact(name=name, phone=phone, valid=True)


def parse_csv(content: bytes) -> list[Contact]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")

    reader = csv.DictReader(io.StringIO(text))
    headers = [h.strip().lower() for h in (reader.fieldnames or [])]

    if "name" not in headers or "phone" not in headers:
        raise ValueError("CSV must contain 'name' and 'phone' columns")

    contacts: list[Contact] = []
    for row_index, row in enumerate(reader, start=2):
        raw_name = row.get("name") or row.get("Name") or ""
        raw_phone = row.get("phone") or row.get("Phone") or ""
        contact = validate_contact(raw_name, raw_phone)
        contacts.append(contact)

    logger.info(
        "Parsed CSV: %d total, %d valid, %d invalid",
        len(contacts),
        sum(1 for c in contacts if c.valid),
        sum(1 for c in contacts if not c.valid),
    )
    return contacts

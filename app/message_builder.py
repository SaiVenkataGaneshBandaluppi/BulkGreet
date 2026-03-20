from app.logger import setup_logger

logger = setup_logger(__name__)


def build_message(template: str, name: str) -> str:
    if not template:
        raise ValueError("Message template cannot be empty")
    return template.replace("{name}", name)


def preview_message(template: str, sample_name: str = "John") -> str:
    return build_message(template, sample_name)

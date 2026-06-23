import base64
from datetime import datetime
from uuid import UUID


class InvalidCursorError(Exception):
    pass


def encode_cursor(published_at: datetime, item_id: UUID) -> str:
    raw = f"{published_at.isoformat()}|{item_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        raw = base64.urlsafe_b64decode(cursor.encode()).decode()
        published_at_str, id_str = raw.split("|")
        return datetime.fromisoformat(published_at_str), UUID(id_str)
    except (ValueError, UnicodeDecodeError) as exc:
        raise InvalidCursorError(f"Invalid cursor: {cursor!r}") from exc

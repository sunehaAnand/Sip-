from datetime import datetime

from pydantic import BaseModel


class EmbedTokenRead(BaseModel):
    embed_url: str
    expires_at: datetime

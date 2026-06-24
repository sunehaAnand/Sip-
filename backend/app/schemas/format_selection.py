from pydantic import BaseModel

from app.schemas.show_format import ShowFormatRead


class FormatSuggestionRequest(BaseModel):
    topic: str
    category: str
    target_audience: str


class FormatSuggestionResponse(BaseModel):
    format: ShowFormatRead
    justification: str
    confidence: int

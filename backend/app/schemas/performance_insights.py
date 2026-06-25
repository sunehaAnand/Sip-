from pydantic import BaseModel


class PerformanceInsightsResponse(BaseModel):
    narrative: str
    recommendations: list[str]
    confidence: int

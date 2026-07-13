from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.f6_ai import ai_call
from app.models.content_classification import ContentClassification
from app.models.content_item import ContentItem
from app.models.intelligence_source import SourceType
from app.services.keyword_extraction import extract_keywords

PROMPT_ID = "sip.content_classify_v1"


async def get_classification(
    db: AsyncSession, content_item_id: UUID
) -> ContentClassification | None:
    return await db.scalar(
        select(ContentClassification).where(
            ContentClassification.content_item_id == content_item_id
        )
    )


async def classify_content_item(
    db: AsyncSession,
    content_item: ContentItem,
    source_type: SourceType,
    *,
    correlation_id: str | None = None,
) -> ContentClassification:
    keywords = extract_keywords(content_item.body)

    output = await ai_call(
        prompt_id=PROMPT_ID,
        inputs={
            "content_body": content_item.body,
            "source_type": source_type.value,
            "keywords": keywords,
        },
        correlation_id=correlation_id,
    )

    classification = await db.scalar(
        select(ContentClassification).where(
            ContentClassification.content_item_id == content_item.id
        )
    )
    now = datetime.now(UTC)
    if classification is None:
        classification = ContentClassification(content_item_id=content_item.id)
        db.add(classification)

    classification.category = output["category"]
    classification.sentiment = output["sentiment"]
    classification.relevance_score = output["relevance_score"]
    classification.classified_at = now

    await db.flush()
    await db.refresh(classification)
    return classification

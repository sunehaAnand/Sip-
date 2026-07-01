from fastapi import FastAPI

from app.api.v1.analytics_snapshots import router as analytics_snapshots_router
from app.api.v1.broadcast_approval import router as broadcast_approval_router
from app.api.v1.checklists import router as checklists_router
from app.api.v1.checklists import sop_router as sop_checklists_router
from app.api.v1.content_items import router as content_items_router
from app.api.v1.crew_assignments import router as crew_assignments_router
from app.api.v1.edit_versions import router as edit_versions_router
from app.api.v1.equipment import router as equipment_router
from app.api.v1.go_no_go import router as go_no_go_router
from app.api.v1.guest_confirmations import router as guest_confirmations_router
from app.api.v1.guest_questions import router as guest_questions_router
from app.api.v1.guests import router as guests_router
from app.api.v1.health import router as health_router
from app.api.v1.ingestion import router as ingestion_router
from app.api.v1.intelligence_sources import router as intelligence_sources_router
from app.api.v1.metabase_embed import router as metabase_embed_router
from app.api.v1.performance_insights import router as performance_insights_router
from app.api.v1.posting_decisions import router as posting_decisions_router
from app.api.v1.publish_jobs import router as publish_jobs_router
from app.api.v1.publish_targets import router as publish_targets_router
from app.api.v1.publish_webhook import router as publish_webhook_router
from app.api.v1.qc_checklist import router as qc_checklist_router
from app.api.v1.research_docs import router as research_docs_router
from app.api.v1.scripts import router as scripts_router
from app.api.v1.show_brief_equipment import router as show_brief_equipment_router
from app.api.v1.show_briefs import router as show_briefs_router
from app.api.v1.show_formats import router as show_formats_router
from app.api.v1.sop_documents import router as sop_documents_router
from app.api.v1.training_videos import router as training_videos_router
from app.api.v1.training_videos import sop_router as sop_training_videos_router
from app.api.v1.weekly_analytics_reports import router as weekly_analytics_reports_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.integrations.f9_observability import configure_observability

configure_logging()

app = FastAPI(title=settings.app_name)

configure_observability(app)

app.include_router(health_router, prefix="/api/v1")
app.include_router(intelligence_sources_router, prefix="/api/v1")
app.include_router(ingestion_router, prefix="/api/v1")
app.include_router(content_items_router, prefix="/api/v1")
app.include_router(show_formats_router, prefix="/api/v1")
app.include_router(show_briefs_router, prefix="/api/v1")
app.include_router(guests_router, prefix="/api/v1")
app.include_router(guest_questions_router, prefix="/api/v1")
app.include_router(research_docs_router, prefix="/api/v1")
app.include_router(scripts_router, prefix="/api/v1")
app.include_router(crew_assignments_router, prefix="/api/v1")
app.include_router(guest_confirmations_router, prefix="/api/v1")
app.include_router(equipment_router, prefix="/api/v1")
app.include_router(show_brief_equipment_router, prefix="/api/v1")
app.include_router(go_no_go_router, prefix="/api/v1")
app.include_router(edit_versions_router, prefix="/api/v1")
app.include_router(qc_checklist_router, prefix="/api/v1")
app.include_router(broadcast_approval_router, prefix="/api/v1")
app.include_router(publish_targets_router, prefix="/api/v1")
app.include_router(publish_jobs_router, prefix="/api/v1")
app.include_router(publish_webhook_router, prefix="/api/v1")
app.include_router(posting_decisions_router, prefix="/api/v1")
app.include_router(analytics_snapshots_router, prefix="/api/v1")
app.include_router(weekly_analytics_reports_router, prefix="/api/v1")
app.include_router(metabase_embed_router, prefix="/api/v1")
app.include_router(performance_insights_router, prefix="/api/v1")
app.include_router(sop_documents_router, prefix="/api/v1")
app.include_router(sop_checklists_router, prefix="/api/v1")
app.include_router(checklists_router, prefix="/api/v1")
app.include_router(sop_training_videos_router, prefix="/api/v1")
app.include_router(training_videos_router, prefix="/api/v1")

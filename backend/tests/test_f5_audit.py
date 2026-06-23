import uuid

import pytest
from sqlalchemy import select

from app.integrations.f5_audit import AuditLogEntry, write_audit_log


@pytest.mark.asyncio
async def test_write_audit_log_persists_expected_fields(db_session) -> None:
    entity_id = uuid.uuid4()

    entry = await write_audit_log(
        db_session,
        actor_sub="user-123",
        action="show_approval.stage1_signed_off",
        entity_type="ShowApproval",
        entity_id=entity_id,
        before={"status": "pending"},
        after={"status": "approved"},
    )
    await db_session.commit()

    fetched = await db_session.scalar(
        select(AuditLogEntry).where(AuditLogEntry.id == entry.id)
    )
    assert fetched is not None
    assert fetched.actor_sub == "user-123"
    assert fetched.action == "show_approval.stage1_signed_off"
    assert fetched.entity_type == "ShowApproval"
    assert fetched.entity_id == str(entity_id)
    assert fetched.before == {"status": "pending"}
    assert fetched.after == {"status": "approved"}
    assert fetched.occurred_at is not None


@pytest.mark.asyncio
async def test_write_audit_log_allows_no_before_after(db_session) -> None:
    entry = await write_audit_log(
        db_session,
        actor_sub="user-456",
        action="publish_job.published",
        entity_type="PublishJob",
        entity_id=uuid.uuid4(),
    )
    await db_session.commit()

    assert entry.before is None
    assert entry.after is None

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.enums import AuditAction
from app.models.audit_log import AuditLog
from app.models.user import User


def compute_diff(before: dict, after: dict) -> dict:
    return {
        k: {"old": before.get(k), "new": after[k]}
        for k in after
        if before.get(k) != after[k]
    }


async def record(
    db: AsyncSession,
    *,
    actor: User,
    entity_type: str,
    entity_id: int,
    action: AuditAction,
    changes: dict | None = None,
) -> None:
    try:
        log = AuditLog(
            actor_user_id=actor.id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            changes=changes or {},
        )
        db.add(log)
        await db.flush()
        _get_audit_counter().labels(action=action).inc()
    except Exception:
        logger.exception("audit.write_failed", entity_type=entity_type, entity_id=entity_id)


def _get_audit_counter():
    from app.metrics import audit_logs_written
    return audit_logs_written

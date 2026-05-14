from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.enums import AuditAction


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_user_id: int | None
    entity_type: str
    entity_id: int
    action: AuditAction
    changes: dict
    created_at: datetime

from sqlalchemy import ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import AuditAction
from app.models.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    actor_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    action: Mapped[AuditAction] = mapped_column(String(20), nullable=False)
    changes: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    actor: Mapped["User | None"] = relationship("User", foreign_keys=[actor_user_id])  # noqa: F821

    __table_args__ = (
        Index("ix_audit_entity", "entity_type", "entity_id"),
    )

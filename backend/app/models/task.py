from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import TaskPriority, TaskStatus
from app.models.base import Base


class Task(Base):
    __tablename__ = "tasks"

    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[TaskStatus] = mapped_column(String(20), nullable=False, default=TaskStatus.TODO)
    priority: Mapped[TaskPriority] = mapped_column(String(10), nullable=False, default=TaskPriority.MEDIUM)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), nullable=False, index=True)
    assignee_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)

    project: Mapped["Project"] = relationship("Project", back_populates="tasks", lazy="selectin")  # noqa: F821
    assignee: Mapped["User | None"] = relationship("User", back_populates="assigned_tasks", foreign_keys=[assignee_id], lazy="selectin")  # noqa: F821

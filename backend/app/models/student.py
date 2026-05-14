from datetime import date

from sqlalchemy import Boolean, Date, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.enums import AcademicYear, Department
from app.models.base import Base


class Student(Base):
    __tablename__ = "students"

    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True, index=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    student_number: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)
    department: Mapped[Department] = mapped_column(String(50), nullable=False)
    year_of_study: Mapped[AcademicYear] = mapped_column(String(5), nullable=False)
    gpa: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    enrollment_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    phone: Mapped[str | None] = mapped_column(String(30), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    user: Mapped["User | None"] = relationship("User", back_populates="student", lazy="selectin")  # noqa: F821

    __table_args__ = (
        Index("ix_students_dept_year", "department", "year_of_study"),
    )

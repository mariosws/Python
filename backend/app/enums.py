from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    STUDENT = "student"


class Department(StrEnum):
    COMPUTER_SCIENCE = "computer_science"
    DATA_SCIENCE = "data_science"
    MATHEMATICS = "mathematics"
    PHYSICS = "physics"
    ENGINEERING = "engineering"
    BUSINESS = "business"


class AcademicYear(StrEnum):
    YEAR_1 = "1"
    YEAR_2 = "2"
    YEAR_3 = "3"
    YEAR_4 = "4"


class AuditAction(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"

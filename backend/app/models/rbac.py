from sqlalchemy import Boolean, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class RolePermission(BaseModel):
    __tablename__ = "role_permissions"
    __table_args__ = (
        UniqueConstraint("role", "feature_key", "action", name="uq_role_feature_action"),
    )

    role: Mapped[str] = mapped_column(String(30), index=True, comment="Nama role (admin, finance, accounting, marketing, operations)")
    feature_key: Mapped[str] = mapped_column(String(100), index=True, comment="Kunci fitur unik, mis. finance.invoices")
    action: Mapped[str] = mapped_column(String(30), comment="Aksi granular: view, create, update, delete, approve, export")
    allowed: Mapped[bool] = mapped_column(Boolean, default=True, comment="True jika role diizinkan melakukan aksi ini")

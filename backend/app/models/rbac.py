from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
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


class UserAllowedRole(BaseModel):
    __tablename__ = "user_allowed_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role", name="uq_user_allowed_role"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        comment="ID user pemilik hak akses role",
    )
    role: Mapped[str] = mapped_column(
        String(30),
        index=True,
        comment="Role yang boleh diakses user (admin, finance, accounting, marketing, operations)",
    )


class UserPermission(BaseModel):
    __tablename__ = "user_permissions"
    __table_args__ = (
        UniqueConstraint("user_id", "feature_key", "action", name="uq_user_feature_action"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        comment="ID user pemilik hak akses fitur",
    )
    feature_key: Mapped[str] = mapped_column(String(100), index=True, comment="Kunci fitur unik, mis. finance.invoices")
    action: Mapped[str] = mapped_column(String(30), comment="Aksi granular: view, create, update, delete, approve, export")
    allowed: Mapped[bool] = mapped_column(Boolean, default=True, comment="True jika user diizinkan melakukan aksi ini")

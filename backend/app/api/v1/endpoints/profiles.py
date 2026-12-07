from fastapi import APIRouter, Depends, HTTPException, Request
from passlib.hash import bcrypt
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rbac import assert_permission, require_permission, resolve_actor
from app.utils.activity_logger import log_activity, actor_from_request
from app.models.user import User
from app.schemas.profile import (
    ProfileResponse,
    ProfileDemoResponse,
    ProfileCreate,
    ProfileUpdate,
)
from app.schemas.common import MessageResponse

router = APIRouter()


def _safe_user_dict(user: User) -> dict:
    """Data user untuk log aktivitas, tanpa password/demo_password."""
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
    }


@router.get(
    "/profiles",
    response_model=list[ProfileResponse],
    summary="List users",
    description="Daftar semua user/profile (terbaru di atas). User memiliki `signature` (URL tanda tangan) dan `signature_caption` (penanda siapa).",
    dependencies=[Depends(require_permission(("admin.users", "view"), ("admin.rbac", "view")))],
)
async def list_profiles(
    role: str | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(User).order_by(User.created_at.desc())
    if role and role.strip() and role.strip() != "all":
        query = query.where(User.role == role.strip())
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(or_(User.name.ilike(term), User.email.ilike(term)))
    result = await db.execute(query)
    return result.scalars().all()


@router.get(
    "/profiles/demo",
    response_model=list[ProfileDemoResponse],
    summary="List users (demo)",
    description=(
        "Sama seperti GET /profiles, tetapi menyertakan kolom password "
        "(password yang tersimpan) untuk keperluan DEMO/login bantuan. "
        "Jangan dipakai di production."
    ),
)
async def list_profiles_demo(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role,
            "password": u.demo_password or "",
        }
        for u in users
    ]


@router.get(
    "/profiles/{id}",
    response_model=ProfileResponse,
    summary="Detail user",
    description="Detail user/profile berdasarkan ID.",
)
async def get_profile(id: str, request: Request, db: AsyncSession = Depends(get_db)):
    actor_user, _role, has_headers = await resolve_actor(request, db)
    if has_headers and (not actor_user or actor_user.id != id):
        await assert_permission(request, db, ("admin.users", "view"))
    result = await db.execute(select(User).where(User.id == id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Tidak ditemukan")
    return user


@router.post(
    "/profiles",
    response_model=ProfileResponse,
    status_code=201,
    summary="Buat user",
    description="Mendaftarkan user baru (email harus unik).",
    dependencies=[Depends(require_permission(("admin.users", "create")))],
)
async def create_profile(request: Request, body: ProfileCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email sudah terdaftar")
    data = body.model_dump()
    data["password"] = bcrypt.hash(data["password"])
    data["demo_password"] = body.password
    user = User(**data)
    db.add(user)
    await db.flush()
    await db.refresh(user)
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="create",
        resource_type="user",
        resource_id=user.id,
        resource_name=user.name,
        old_data=None,
        new_data=_safe_user_dict(user),
        details=f"User {user.name} ({user.role}) berhasil dibuat"
    )
    return user


@router.put(
    "/profiles/{id}",
    response_model=ProfileResponse,
    summary="Update user",
    description="Update data user/profile, termasuk `signature` dan `signature_caption` (caption tanda tangan).",
)
async def update_profile(request: Request, id: str, body: ProfileUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Tidak ditemukan")
    actor_user, _role, has_headers = await resolve_actor(request, db)
    if has_headers:
        is_self = bool(actor_user and actor_user.id == id)
        changing_role = body.role is not None and body.role != user.role
        if not is_self or changing_role:
            await assert_permission(request, db, ("admin.users", "update"))
    old_data = _safe_user_dict(user)
    data = body.model_dump(exclude_unset=True)
    if "password" in data:
        data["password"] = bcrypt.hash(data["password"])
        data["demo_password"] = body.password
    for key, val in data.items():
        setattr(user, key, val)
    await db.flush()
    await db.refresh(user)
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="user",
        resource_id=user.id,
        resource_name=user.name,
        old_data=old_data,
        new_data=_safe_user_dict(user),
        details=f"Data user {user.name} berhasil diperbarui"
    )
    return user


@router.delete(
    "/profiles/{id}",
    response_model=MessageResponse,
    summary="Hapus user",
    description="Hapus user berdasarkan ID.",
    dependencies=[Depends(require_permission(("admin.users", "delete")))],
)
async def delete_profile(request: Request, id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Tidak ditemukan")
    old_data = _safe_user_dict(user)
    user_name = user.name
    await db.delete(user)
    await db.flush()
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="delete",
        resource_type="user",
        resource_id=id,
        resource_name=user_name,
        old_data=old_data,
        new_data=None,
        details=f"User {user_name} berhasil dihapus"
    )
    return MessageResponse(message="Dihapus", code=200)

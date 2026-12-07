from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rbac import (
    copy_role_permissions,
    ensure_role_permissions_seeded,
    get_role_permission_map,
    permission_map_to_allowed_actions,
    require_admin,
    reset_role_permissions,
    resolve_actor,
    update_role_permissions,
)
from app.core.rbac_catalog import (
    RBAC_ACTIONS,
    RBAC_FEATURES,
    RBAC_MODULES,
    RBAC_ROLES,
    VALID_ROLE_KEYS,
    validate_role,
)
from app.models.user import User
from app.schemas.profile import ProfileResponse
from app.schemas.rbac import (
    RbacCatalogResponse,
    RbacCopyRoleRequest,
    RbacMatrixResponse,
    RbacMeResponse,
    RbacRolePermissionsResponse,
    RbacRoleUpdateRequest,
    RbacUserRoleUpdateRequest,
)
from app.utils.activity_logger import actor_from_request, log_activity

router = APIRouter()


def _build_catalog() -> RbacCatalogResponse:
    return RbacCatalogResponse(
        roles=RBAC_ROLES,
        modules=RBAC_MODULES,
        actions=RBAC_ACTIONS,
        features=[
            {
                "key": f["key"],
                "module": f["module"],
                "label": f["label"],
                "description": f["description"],
                "routes": f["routes"],
                "actions": f["actions"],
                "admin_only": f["admin_only"],
                "nav_items": f["nav_items"],
            }
            for f in RBAC_FEATURES
        ],
    )


@router.get(
    "/rbac/me",
    response_model=RbacMeResponse,
    summary="Hak akses user aktif",
    description="Mengembalikan daftar hak akses RBAC dan katalog navigasi untuk user yang sedang login.",
)
async def get_my_rbac(request: Request, db: AsyncSession = Depends(get_db)):
    _user, role, has_headers = await resolve_actor(request, db)
    if not has_headers or not role:
        raise HTTPException(status_code=401, detail="Autentikasi diperlukan untuk memuat hak akses.")
    if not validate_role(role):
        raise HTTPException(status_code=403, detail=f"Role '{role}' tidak dikenal.")

    perm_map = await get_role_permission_map(db, role)
    return RbacMeResponse(
        role=role,
        permissions=permission_map_to_allowed_actions(perm_map),
        catalog=_build_catalog(),
    )


@router.get(
    "/rbac/catalog",
    response_model=RbacCatalogResponse,
    summary="Katalog fitur RBAC (Admin)",
    description="Daftar seluruh role, modul, fitur, dan aksi RBAC. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def get_rbac_catalog():
    return _build_catalog()


@router.get(
    "/rbac/matrix",
    response_model=RbacMatrixResponse,
    summary="Matriks lengkap RBAC seluruh role (Admin)",
    description="Mengembalikan katalog fitur serta matriks hak akses seluruh role. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def get_rbac_matrix(db: AsyncSession = Depends(get_db)):
    await ensure_role_permissions_seeded(db)
    matrix: dict[str, dict[str, dict[str, bool]]] = {}
    for role in VALID_ROLE_KEYS:
        matrix[role] = await get_role_permission_map(db, role)

    counts_rows = (
        await db.execute(select(User.role, func.count(User.id)).group_by(User.role))
    ).all()
    user_counts = {role: 0 for role in VALID_ROLE_KEYS}
    for r, cnt in counts_rows:
        user_counts[r] = int(cnt)

    return RbacMatrixResponse(
        catalog=_build_catalog(),
        matrix=matrix,
        user_counts=user_counts,
    )


@router.get(
    "/rbac/roles/{role}",
    response_model=RbacRolePermissionsResponse,
    summary="Hak akses per role (Admin)",
    description="Detail hak akses per fitur dan aksi untuk satu role. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def get_role_rbac(role: str, db: AsyncSession = Depends(get_db)):
    perm_map = await get_role_permission_map(db, role)
    return RbacRolePermissionsResponse(
        role=role,
        locked=(role == "admin"),
        permissions=perm_map,
    )


@router.put(
    "/rbac/roles/{role}",
    response_model=RbacRolePermissionsResponse,
    summary="Simpan hak akses role (Admin)",
    description="Memperbarui hak akses granular per fitur dan aksi untuk role tertentu. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def update_role_rbac(
    role: str,
    body: RbacRoleUpdateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    old_map = await get_role_permission_map(db, role)
    new_map = await update_role_permissions(
        db,
        role,
        [item.model_dump() for item in body.permissions],
    )

    actor = actor_from_request(request)
    changed_keys = [
        f"{item.feature_key}.{item.action}={item.allowed}"
        for item in body.permissions
        if old_map.get(item.feature_key, {}).get(item.action) != item.allowed
    ]
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="rbac",
        resource_id=None,
        resource_name=f"Role: {role}",
        old_data=permission_map_to_allowed_actions(old_map),
        new_data=permission_map_to_allowed_actions(new_map),
        details=f"Hak akses role '{role}' diperbarui ({len(changed_keys)} perubahan)",
    )
    return RbacRolePermissionsResponse(
        role=role,
        locked=(role == "admin"),
        permissions=new_map,
    )


@router.post(
    "/rbac/roles/{role}/reset",
    response_model=RbacRolePermissionsResponse,
    summary="Reset hak akses role ke default (Admin)",
    description="Mengembalikan hak akses role ke konfigurasi bawaan sistem. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def reset_role_rbac(
    role: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    old_map = await get_role_permission_map(db, role)
    new_map = await reset_role_permissions(db, role)
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="rbac",
        resource_id=None,
        resource_name=f"Role: {role}",
        old_data=permission_map_to_allowed_actions(old_map),
        new_data=permission_map_to_allowed_actions(new_map),
        details=f"Hak akses role '{role}' direset ke pengaturan default",
    )
    return RbacRolePermissionsResponse(
        role=role,
        locked=False,
        permissions=new_map,
    )


@router.post(
    "/rbac/roles/{role}/copy",
    response_model=RbacRolePermissionsResponse,
    summary="Salin hak akses dari role lain (Admin)",
    description="Menyalin hak akses dari source_role ke role tujuan. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def copy_role_rbac(
    role: str,
    body: RbacCopyRoleRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    old_map = await get_role_permission_map(db, role)
    new_map = await copy_role_permissions(db, role, body.source_role)
    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="rbac",
        resource_id=None,
        resource_name=f"Role: {role}",
        old_data=permission_map_to_allowed_actions(old_map),
        new_data=permission_map_to_allowed_actions(new_map),
        details=f"Hak akses role '{role}' disalin dari role '{body.source_role}'",
    )
    return RbacRolePermissionsResponse(
        role=role,
        locked=False,
        permissions=new_map,
    )


@router.put(
    "/rbac/users/{user_id}/role",
    response_model=ProfileResponse,
    summary="Ubah role pengguna (Admin)",
    description="Menetapkan atau memindahkan role seorang pengguna. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def assign_user_role(
    user_id: str,
    body: RbacUserRoleUpdateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if not validate_role(body.role):
        raise HTTPException(status_code=422, detail=f"Role '{body.role}' tidak valid.")

    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")

    actor = actor_from_request(request)
    if user.role == "admin" and body.role != "admin":
        if actor["user_id"] == user.id:
            raise HTTPException(
                status_code=400,
                detail="Anda tidak dapat menurunkan role Admin milik akun Anda sendiri.",
            )
        admin_count = (
            await db.execute(select(func.count(User.id)).where(User.role == "admin"))
        ).scalar_one()
        if admin_count <= 1:
            raise HTTPException(
                status_code=400,
                detail="Minimal harus tersisa 1 akun Administrator di sistem.",
            )

    old_role = user.role
    user.role = body.role
    await db.flush()
    await db.refresh(user)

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
        old_data={"role": old_role},
        new_data={"role": user.role},
        details=f"Role pengguna {user.name} diubah dari '{old_role}' menjadi '{user.role}'",
    )
    return user

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rbac import (
    copy_role_permissions,
    copy_user_permissions,
    ensure_role_permissions_seeded,
    ensure_user_primary_role_access,
    get_role_permission_map,
    get_user_allowed_roles,
    get_user_permission_map,
    permission_map_to_allowed_actions,
    require_admin,
    reset_role_permissions,
    reset_user_permissions,
    resolve_actor,
    sync_user_allowed_roles,
    update_role_permissions,
    update_user_permissions,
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
    RbacCopyUserRequest,
    RbacMatrixResponse,
    RbacMeResponse,
    RbacRolePermissionsResponse,
    RbacRoleUpdateRequest,
    RbacUserAllowedRolesUpdateRequest,
    RbacUserBrief,
    RbacUserPermissionsResponse,
    RbacUserPermissionsUpdateRequest,
    RbacUserRoleUpdateRequest,
    RbacUserSummary,
    RbacUsersListResponse,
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
    user, role, has_headers = await resolve_actor(request, db)
    if not has_headers or not role:
        raise HTTPException(status_code=401, detail="Autentikasi diperlukan untuk memuat hak akses.")
    if not validate_role(role):
        raise HTTPException(status_code=403, detail=f"Role '{role}' tidak dikenal.")

    if user is not None:
        user_id = user.id
        allowed_roles = await get_user_allowed_roles(db, user)
        perm_map = await get_user_permission_map(db, user)
    else:
        user_id = None
        allowed_roles = [role]
        perm_map = await get_role_permission_map(db, role)

    return RbacMeResponse(
        user_id=user_id,
        role=role,
        allowed_roles=allowed_roles,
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


def _build_user_brief(user: User) -> RbacUserBrief:
    return RbacUserBrief(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
    )


async def _get_user_or_404(db: AsyncSession, user_id: str) -> User:
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="Pengguna tidak ditemukan.")
    return user


async def _build_user_permissions_response(
    db: AsyncSession,
    user: User,
) -> RbacUserPermissionsResponse:
    allowed_roles = await get_user_allowed_roles(db, user)
    perm_map = await get_user_permission_map(db, user)
    return RbacUserPermissionsResponse(
        user=_build_user_brief(user),
        locked=(user.role == "admin"),
        allowed_roles=allowed_roles,
        permissions=perm_map,
    )


@router.get(
    "/rbac/users",
    response_model=RbacUsersListResponse,
    summary="Daftar user & ringkasan hak akses RBAC (Admin)",
    description="Daftar seluruh pengguna beserta role yang boleh diakses dan jumlah izin aktif. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def list_rbac_users(
    role: str | None = None,
    search: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    await ensure_role_permissions_seeded(db)

    counts_rows = (
        await db.execute(select(User.role, func.count(User.id)).group_by(User.role))
    ).all()
    role_counts: dict[str, int] = {"all": 0, **{r: 0 for r in VALID_ROLE_KEYS}}
    for r, cnt in counts_rows:
        c = int(cnt)
        role_counts["all"] += c
        if r in role_counts:
            role_counts[r] = c

    query = select(User).order_by(User.created_at.desc())
    if role and role.strip() and role.strip() != "all":
        query = query.where(User.role == role.strip())
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.where(or_(User.name.ilike(term), User.email.ilike(term)))

    users = (await db.execute(query)).scalars().all()
    total_count = sum(len(feat["actions"]) for feat in RBAC_FEATURES)

    items: list[RbacUserSummary] = []
    for u in users:
        allowed_roles = await get_user_allowed_roles(db, u)
        perm_map = await get_user_permission_map(db, u)
        allowed_count = sum(
            1
            for feat in RBAC_FEATURES
            for act in feat["actions"]
            if perm_map.get(feat["key"], {}).get(act, False)
        )
        items.append(
            RbacUserSummary(
                id=u.id,
                name=u.name,
                email=u.email,
                role=u.role,
                allowed_roles=allowed_roles,
                locked=(u.role == "admin"),
                allowed_count=allowed_count,
                total_count=total_count,
            )
        )

    return RbacUsersListResponse(
        catalog=_build_catalog(),
        items=items,
        role_counts=role_counts,
    )


@router.get(
    "/rbac/users/{user_id}",
    response_model=RbacUserPermissionsResponse,
    summary="Detail hak akses per user (Admin)",
    description="Mengembalikan allowed_roles dan matriks hak akses granular untuk satu user. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def get_user_rbac(user_id: str, db: AsyncSession = Depends(get_db)):
    user = await _get_user_or_404(db, user_id)
    return await _build_user_permissions_response(db, user)


@router.put(
    "/rbac/users/{user_id}/allowed-roles",
    response_model=RbacUserPermissionsResponse,
    summary="Perbarui daftar role yang boleh diakses user (Admin)",
    description="Memperbarui allowed_roles per user dan menyinkronkan izin modul terkait. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def update_user_allowed_roles_endpoint(
    user_id: str,
    body: RbacUserAllowedRolesUpdateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user_or_404(db, user_id)
    old_allowed = await get_user_allowed_roles(db, user)
    new_allowed = await sync_user_allowed_roles(db, user, body.allowed_roles)

    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="rbac",
        resource_id=user.id,
        resource_name=f"User: {user.name}",
        old_data={"allowed_roles": old_allowed},
        new_data={"allowed_roles": new_allowed},
        details=f"Daftar role yang boleh diakses untuk {user.name} diperbarui: {', '.join(new_allowed)}",
    )
    return await _build_user_permissions_response(db, user)


@router.put(
    "/rbac/users/{user_id}/permissions",
    response_model=RbacUserPermissionsResponse,
    summary="Simpan hak akses granular per user (Admin)",
    description="Memperbarui allowed_roles (opsional) dan izin fitur/aksi granular per user. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def update_user_permissions_endpoint(
    user_id: str,
    body: RbacUserPermissionsUpdateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user_or_404(db, user_id)
    old_allowed = await get_user_allowed_roles(db, user)
    old_map = await get_user_permission_map(db, user)

    new_map = await update_user_permissions(
        db,
        user,
        [item.model_dump() for item in body.permissions],
        allowed_roles=body.allowed_roles,
    )
    new_allowed = await get_user_allowed_roles(db, user)

    actor = actor_from_request(request)
    changed_count = sum(
        1
        for item in body.permissions
        if old_map.get(item.feature_key, {}).get(item.action) != item.allowed
    )
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="rbac",
        resource_id=user.id,
        resource_name=f"User: {user.name}",
        old_data={"allowed_roles": old_allowed, "permissions": permission_map_to_allowed_actions(old_map)},
        new_data={"allowed_roles": new_allowed, "permissions": permission_map_to_allowed_actions(new_map)},
        details=f"Hak akses user {user.name} diperbarui ({changed_count} perubahan aksi)",
    )
    return RbacUserPermissionsResponse(
        user=_build_user_brief(user),
        locked=(user.role == "admin"),
        allowed_roles=new_allowed,
        permissions=new_map,
    )


@router.post(
    "/rbac/users/{user_id}/reset",
    response_model=RbacUserPermissionsResponse,
    summary="Reset hak akses user ke default role utama (Admin)",
    description="Mengembalikan allowed_roles dan izin fitur user ke konfigurasi default role utamanya. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def reset_user_rbac(
    user_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    user = await _get_user_or_404(db, user_id)
    old_allowed = await get_user_allowed_roles(db, user)
    old_map = await get_user_permission_map(db, user)

    new_map = await reset_user_permissions(db, user)
    new_allowed = await get_user_allowed_roles(db, user)

    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="rbac",
        resource_id=user.id,
        resource_name=f"User: {user.name}",
        old_data={"allowed_roles": old_allowed, "permissions": permission_map_to_allowed_actions(old_map)},
        new_data={"allowed_roles": new_allowed, "permissions": permission_map_to_allowed_actions(new_map)},
        details=f"Hak akses user {user.name} direset ke default role '{user.role}'",
    )
    return RbacUserPermissionsResponse(
        user=_build_user_brief(user),
        locked=False,
        allowed_roles=new_allowed,
        permissions=new_map,
    )


@router.post(
    "/rbac/users/{user_id}/copy",
    response_model=RbacUserPermissionsResponse,
    summary="Salin hak akses dari user lain (Admin)",
    description="Menyalin allowed_roles dan izin fitur dari user sumber ke user tujuan. Khusus Administrator.",
    dependencies=[Depends(require_admin)],
)
async def copy_user_rbac(
    user_id: str,
    body: RbacCopyUserRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    target_user = await _get_user_or_404(db, user_id)
    source_user = await _get_user_or_404(db, body.source_user_id)

    old_allowed = await get_user_allowed_roles(db, target_user)
    old_map = await get_user_permission_map(db, target_user)

    new_map = await copy_user_permissions(db, target_user, source_user)
    new_allowed = await get_user_allowed_roles(db, target_user)

    actor = actor_from_request(request)
    await log_activity(
        db=db,
        request=request,
        user_id=actor["user_id"],
        actor_name=actor["actor_name"],
        actor_role=actor["actor_role"],
        action="update",
        resource_type="rbac",
        resource_id=target_user.id,
        resource_name=f"User: {target_user.name}",
        old_data={"allowed_roles": old_allowed, "permissions": permission_map_to_allowed_actions(old_map)},
        new_data={"allowed_roles": new_allowed, "permissions": permission_map_to_allowed_actions(new_map)},
        details=f"Hak akses user {target_user.name} disalin dari {source_user.name}",
    )
    return RbacUserPermissionsResponse(
        user=_build_user_brief(target_user),
        locked=False,
        allowed_roles=new_allowed,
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

    user = await _get_user_or_404(db, user_id)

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
    if old_role != user.role:
        await ensure_user_primary_role_access(db, user)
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

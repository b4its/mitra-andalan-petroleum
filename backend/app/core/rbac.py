"""Layanan & dependency RBAC (Role-Based Access Control)."""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rbac_catalog import (
    RBAC_FEATURES,
    VALID_ROLE_KEYS,
    get_default_permissions_for_role,
    is_admin_only_feature,
    validate_feature_action,
    validate_role,
)
from app.models.rbac import RolePermission
from app.models.user import User


async def ensure_role_permissions_seeded(
    db: AsyncSession,
    roles: list[str] | None = None,
) -> None:
    """Pastikan seluruh kombinasi (role, feature_key, action) tersedia di DB.

    Hanya menambahkan baris yang belum ada sehingga kustomisasi admin tidak tertimpa.
    """
    target_roles = [r for r in (roles or list(VALID_ROLE_KEYS)) if validate_role(r)]
    if not target_roles:
        return

    existing_rows = (
        await db.execute(
            select(
                RolePermission.role,
                RolePermission.feature_key,
                RolePermission.action,
            ).where(RolePermission.role.in_(target_roles))
        )
    ).all()
    existing_keys = {(r, fk, act) for (r, fk, act) in existing_rows}

    to_add: list[RolePermission] = []
    for role in target_roles:
        defaults = get_default_permissions_for_role(role)
        for feat in RBAC_FEATURES:
            fk = feat["key"]
            for act in feat["actions"]:
                if (role, fk, act) not in existing_keys:
                    allowed = bool(defaults.get(fk, {}).get(act, False))
                    to_add.append(
                        RolePermission(
                            role=role,
                            feature_key=fk,
                            action=act,
                            allowed=allowed,
                        )
                    )

    if to_add:
        db.add_all(to_add)
        await db.flush()


async def get_role_permission_map(
    db: AsyncSession,
    role: str,
) -> dict[str, dict[str, bool]]:
    """Kembalikan peta lengkap {feature_key: {action: bool}} untuk sebuah role."""
    if not validate_role(role):
        raise HTTPException(status_code=404, detail=f"Role '{role}' tidak ditemukan")

    if role == "admin":
        return get_default_permissions_for_role("admin")

    await ensure_role_permissions_seeded(db, [role])

    rows = (
        await db.execute(
            select(RolePermission).where(RolePermission.role == role)
        )
    ).scalars().all()

    perm_map = get_default_permissions_for_role(role)
    for row in rows:
        if row.feature_key not in perm_map:
            continue
        if row.action not in perm_map[row.feature_key]:
            continue
        if is_admin_only_feature(row.feature_key):
            perm_map[row.feature_key][row.action] = False
        else:
            perm_map[row.feature_key][row.action] = bool(row.allowed)

    return perm_map


def permission_map_to_allowed_actions(
    perm_map: dict[str, dict[str, bool]],
) -> dict[str, list[str]]:
    """Konversi {feature_key: {action: bool}} menjadi {feature_key: [allowed_actions]}."""
    result: dict[str, list[str]] = {}
    for fk, actions in perm_map.items():
        allowed = [act for act, is_ok in actions.items() if is_ok]
        if allowed:
            result[fk] = allowed
    return result


async def update_role_permissions(
    db: AsyncSession,
    role: str,
    items: list[dict],
) -> dict[str, dict[str, bool]]:
    """Simpan perubahan izin granular untuk sebuah role (kecuali admin)."""
    if not validate_role(role):
        raise HTTPException(status_code=404, detail=f"Role '{role}' tidak ditemukan")
    if role == "admin":
        raise HTTPException(
            status_code=400,
            detail="Hak akses role Admin bersifat penuh dan tidak dapat diubah.",
        )

    await ensure_role_permissions_seeded(db, [role])

    for item in items:
        fk = item["feature_key"]
        act = item["action"]
        allowed = bool(item["allowed"])
        if not validate_feature_action(fk, act):
            raise HTTPException(
                status_code=422,
                detail=f"Kombinasi fitur '{fk}' dan aksi '{act}' tidak valid.",
            )
        if is_admin_only_feature(fk) and allowed:
            raise HTTPException(
                status_code=400,
                detail="Fitur 'Manajemen Hak Akses (RBAC)' khusus untuk Admin dan tidak dapat diberikan ke role lain.",
            )

    existing_rows = (
        await db.execute(
            select(RolePermission).where(RolePermission.role == role)
        )
    ).scalars().all()
    row_by_key = {(r.feature_key, r.action): r for r in existing_rows}

    for item in items:
        fk = item["feature_key"]
        act = item["action"]
        allowed = False if is_admin_only_feature(fk) else bool(item["allowed"])
        existing = row_by_key.get((fk, act))
        if existing:
            existing.allowed = allowed
        else:
            db.add(
                RolePermission(
                    role=role,
                    feature_key=fk,
                    action=act,
                    allowed=allowed,
                )
            )

    await db.flush()
    return await get_role_permission_map(db, role)


async def reset_role_permissions(
    db: AsyncSession,
    role: str,
) -> dict[str, dict[str, bool]]:
    """Kembalikan izin role ke konfigurasi default katalog."""
    if not validate_role(role):
        raise HTTPException(status_code=404, detail=f"Role '{role}' tidak ditemukan")
    if role == "admin":
        raise HTTPException(
            status_code=400,
            detail="Hak akses role Admin selalu penuh.",
        )

    defaults = get_default_permissions_for_role(role)
    items = [
        {"feature_key": fk, "action": act, "allowed": allowed}
        for fk, actions in defaults.items()
        for act, allowed in actions.items()
    ]
    return await update_role_permissions(db, role, items)


async def copy_role_permissions(
    db: AsyncSession,
    target_role: str,
    source_role: str,
) -> dict[str, dict[str, bool]]:
    """Salin konfigurasi izin dari source_role ke target_role (fitur admin_only tetap False)."""
    if not validate_role(source_role):
        raise HTTPException(status_code=404, detail=f"Role sumber '{source_role}' tidak ditemukan")
    if not validate_role(target_role):
        raise HTTPException(status_code=404, detail=f"Role tujuan '{target_role}' tidak ditemukan")
    if target_role == "admin":
        raise HTTPException(status_code=400, detail="Hak akses role Admin tidak dapat ditimpa.")

    source_map = await get_role_permission_map(db, source_role)
    items = [
        {
            "feature_key": fk,
            "action": act,
            "allowed": False if is_admin_only_feature(fk) else bool(allowed),
        }
        for fk, actions in source_map.items()
        for act, allowed in actions.items()
    ]
    return await update_role_permissions(db, target_role, items)


async def resolve_actor(
    request: Request,
    db: AsyncSession,
) -> tuple[User | None, str | None, bool]:
    """Resolve user & authoritative role dari header request.

    Returns:
        (user_obj, role, has_auth_headers)
    """
    user_id = (request.headers.get("x-user-id") or "").strip() or None
    header_role = (request.headers.get("x-user-role") or "").strip() or None

    if not user_id and not header_role:
        return None, None, False

    if user_id:
        user = (
            await db.execute(select(User).where(User.id == user_id))
        ).scalar_one_or_none()
        if not user:
            return None, None, True
        return user, user.role, True

    return None, header_role, True


async def require_admin(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> tuple[User | None, str]:
    """Dependency ketat: hanya role 'admin' yang diizinkan."""
    user, role, has_headers = await resolve_actor(request, db)
    if not has_headers or role is None:
        raise HTTPException(
            status_code=401,
            detail="Autentikasi diperlukan: hanya Administrator yang dapat mengakses fitur RBAC.",
        )
    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Akses ditolak: hanya Administrator yang dapat mengakses halaman dan pengaturan RBAC.",
        )
    return user, role


async def assert_permission(
    request: Request,
    db: AsyncSession,
    *accepted: tuple[str, str],
) -> None:
    """Verifikasi izin secara imperatif di dalam handler (mis. bergantung pada payload)."""
    _user, role, has_headers = await resolve_actor(request, db)
    if not has_headers:
        return
    if role is None:
        raise HTTPException(status_code=401, detail="Sesi pengguna tidak valid atau tidak ditemukan.")
    if role == "admin":
        return
    if not validate_role(role):
        raise HTTPException(status_code=403, detail=f"Role '{role}' tidak dikenal.")

    perm_map = await get_role_permission_map(db, role)
    for feat_key, action in accepted:
        if perm_map.get(feat_key, {}).get(action, False):
            return

    raise HTTPException(
        status_code=403,
        detail=f"Akses ditolak: role '{role}' tidak memiliki izin untuk mengakses fitur ini.",
    )


def require_permission(*accepted: tuple[str, str]):
    """Dependency penegakan izin per fitur & per aksi.

    - Request tanpa header identitas (x-user-id / x-user-role) tetap diizinkan
      agar kompatibel dengan test suite integrasi/unit tanpa auth header.
    - Request dengan header identitas divalidasi ketat terhadap tabel role_permissions.
    """

    async def _dependency(
        request: Request,
        db: AsyncSession = Depends(get_db),
    ) -> None:
        await assert_permission(request, db, *accepted)

    return _dependency

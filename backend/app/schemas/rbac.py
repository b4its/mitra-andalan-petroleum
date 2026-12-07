from pydantic import BaseModel, Field


class RbacRoleMeta(BaseModel):
    key: str
    label: str
    description: str
    color: str
    locked: bool = False


class RbacActionMeta(BaseModel):
    key: str
    label: str
    description: str


class RbacModuleMeta(BaseModel):
    key: str
    label: str
    icon: str
    description: str


class RbacNavItemSchema(BaseModel):
    label: str
    to: str
    icon: str


class RbacFeatureMeta(BaseModel):
    key: str
    module: str
    label: str
    description: str
    routes: list[str]
    actions: list[str]
    admin_only: bool = False
    nav_items: list[RbacNavItemSchema] = Field(default_factory=list)


class RbacCatalogResponse(BaseModel):
    roles: list[RbacRoleMeta]
    modules: list[RbacModuleMeta]
    actions: list[RbacActionMeta]
    features: list[RbacFeatureMeta]


class RbacRolePermissionsResponse(BaseModel):
    role: str
    locked: bool = False
    permissions: dict[str, dict[str, bool]]


class RbacMatrixResponse(BaseModel):
    catalog: RbacCatalogResponse
    matrix: dict[str, dict[str, dict[str, bool]]]
    user_counts: dict[str, int]


class RbacPermissionItem(BaseModel):
    feature_key: str
    action: str
    allowed: bool


class RbacRoleUpdateRequest(BaseModel):
    permissions: list[RbacPermissionItem]


class RbacCopyRoleRequest(BaseModel):
    source_role: str


class RbacUserRoleUpdateRequest(BaseModel):
    role: str


class RbacUserBrief(BaseModel):
    id: str
    name: str
    email: str
    role: str


class RbacUserSummary(BaseModel):
    id: str
    name: str
    email: str
    role: str
    allowed_roles: list[str] = Field(default_factory=list)
    locked: bool = False
    allowed_count: int
    total_count: int


class RbacUsersListResponse(BaseModel):
    catalog: RbacCatalogResponse
    items: list[RbacUserSummary]
    role_counts: dict[str, int]


class RbacUserPermissionsResponse(BaseModel):
    user: RbacUserBrief
    locked: bool = False
    allowed_roles: list[str] = Field(default_factory=list)
    permissions: dict[str, dict[str, bool]]


class RbacUserAllowedRolesUpdateRequest(BaseModel):
    allowed_roles: list[str]


class RbacUserPermissionsUpdateRequest(BaseModel):
    allowed_roles: list[str] | None = None
    permissions: list[RbacPermissionItem] = Field(default_factory=list)


class RbacCopyUserRequest(BaseModel):
    source_user_id: str


class RbacMeResponse(BaseModel):
    user_id: str | None = None
    role: str
    allowed_roles: list[str] = Field(default_factory=list)
    permissions: dict[str, list[str]]
    catalog: RbacCatalogResponse

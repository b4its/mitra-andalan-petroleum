export type RbacActionKey =
  | 'view'
  | 'create'
  | 'update'
  | 'delete'
  | 'approve'
  | 'export'

export interface RbacRoleMeta {
  key: string
  label: string
  description: string
  color: 'neutral' | 'info' | 'warning' | 'success' | 'error' | 'primary'
  locked: boolean
}

export interface RbacActionMeta {
  key: RbacActionKey
  label: string
  description: string
}

export interface RbacModuleMeta {
  key: string
  label: string
  icon: string
  description: string
}

export interface RbacNavItem {
  label: string
  to: string
  icon: string
}

export interface RbacFeatureMeta {
  key: string
  module: string
  label: string
  description: string
  routes: string[]
  actions: RbacActionKey[]
  admin_only: boolean
  nav_items: RbacNavItem[]
}

export interface RbacCatalog {
  roles: RbacRoleMeta[]
  modules: RbacModuleMeta[]
  actions: RbacActionMeta[]
  features: RbacFeatureMeta[]
}

export type RbacRolePermissionMap = Record<string, Record<string, boolean>>

export interface RbacMatrixResponse {
  catalog: RbacCatalog
  matrix: Record<string, RbacRolePermissionMap>
  user_counts: Record<string, number>
}

export interface RbacRolePermissionsResponse {
  role: string
  locked: boolean
  permissions: RbacRolePermissionMap
}

export interface RbacMeResponse {
  role: string
  permissions: Record<string, RbacActionKey[]>
  catalog: RbacCatalog
}

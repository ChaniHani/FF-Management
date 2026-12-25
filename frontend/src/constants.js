export const ENVIRONMENTS = ['dev', 'staging', 'prod']
export const PROD = 'prod'
export const DEFAULT_USER = 'demo-user'

// Mirrors the backend validation rules.
const FLAG_KEY_RE = /^[A-Za-z0-9][A-Za-z0-9_-]*$/
const TENANT_ID_RE = /^[A-Za-z0-9_-]+$/
const MAX_TENANTS = 100
export const MAX_NAME_LENGTH = 64 // flag keys, tenant IDs and user names

// Human wording for audit `action` values. The flag key follows the label in the UI.
const AUDIT_LABELS = {
  created: 'created',
  environment_updated: 'changed',
  override_removed: 'removed tenant override from',
  deleted: 'deleted',
}
export const actionLabel = (action) => AUDIT_LABELS[action] ?? action.replaceAll('_', ' ')

// Each validator returns an error message, or '' when the value is valid.
export function flagKeyError(key) {
  if (!key) return 'Required'
  if (key.length > MAX_NAME_LENGTH) return `At most ${MAX_NAME_LENGTH} characters`
  if (!FLAG_KEY_RE.test(key)) {
    return 'Letters, digits, "-" or "_", starting with a letter or digit'
  }
  return ''
}

export function tenantIdError(id) {
  if (id.length < 1 || id.length > MAX_NAME_LENGTH) return `1 to ${MAX_NAME_LENGTH} characters`
  if (!TENANT_ID_RE.test(id)) return 'Letters, digits, "-" or "_" only'
  return ''
}

export function tenantListError(tenants) {
  if (tenants.length > MAX_TENANTS) return `At most ${MAX_TENANTS} tenant IDs at once`
  const bad = tenants.find((tenant) => tenantIdError(tenant))
  return bad ? `"${bad}": ${tenantIdError(bad)}` : ''
}

// Question shown before a prod change, e.g. "Turn ON new-checkout in prod for everyone?"
export function prodConfirmTitle(key, enabled, tenants) {
  const scope = tenants.length === 0 ? 'for everyone' : `for ${tenants.join(', ')} only`
  return `Turn ${enabled ? 'ON' : 'OFF'} ${key} in prod ${scope}?`
}

// "acme, globex, acme" -> ['acme', 'globex']
export const toList = (text) => [
  ...new Set(
    text
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean),
  ),
]

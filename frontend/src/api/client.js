import { DEFAULT_USER } from '../constants'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export const getUser = () => localStorage.getItem('user') || DEFAULT_USER

async function request(method, path, body) {
  const response = await fetch(API_URL + path, {
    method,
    headers: {
      'Content-Type': 'application/json',
      'X-User-Name': encodeURIComponent(getUser()), // recorded in the audit log
    },
    body: body && JSON.stringify(body),
  }).catch(() => {
    throw new Error('Cannot reach the backend. Is it running?')
  })

  if (!response.ok) {
    const { detail } = await response.json()
    // Validation errors come as a list, other errors as text.
    throw new Error(Array.isArray(detail) ? detail[0].msg : detail)
  }
  return response.status === 204 ? null : response.json()
}

export const api = {
  listFlags({ search, env, tenant }) {
    const params = new URLSearchParams()
    if (search) params.set('search', search)
    if (env) params.set('env', env)
    if (tenant) params.set('tenant_id', tenant)
    return request('GET', `/flags?${params}`)
  },

  listAudit: () => request('GET', '/audit'),

  createFlag: (flag) => request('POST', '/flags', flag),

  // status = { enabled, tenants }. Empty tenants = everyone.
  updateFlag: (key, env, status) => request('PUT', `/flags/${key}/environments/${env}`, status),

  deleteFlag: (key) => request('DELETE', `/flags/${key}`),

  removeTenant: (key, env, tenant) =>
    request('DELETE', `/flags/${key}/environments/${env}/tenants/${tenant}`),
}

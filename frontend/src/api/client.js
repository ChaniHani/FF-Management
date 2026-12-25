import { DEFAULT_USER } from '../constants'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'
const TIMEOUT_MS = 10_000
const seg = encodeURIComponent // every path segment comes from user input

export const getUser = () => localStorage.getItem('user') || DEFAULT_USER

// Contract: errors are {"detail": string}. Non-JSON bodies (proxies, crashes) get a generic message.
async function errorMessage(response) {
  try {
    const data = await response.json()
    if (typeof data?.detail === 'string') return data.detail
  } catch {
    // not JSON, fall through
  }
  return `Request failed with status ${response.status}`
}

async function request(method, path, { body, signal } = {}) {
  // Stops when the caller aborts or after the timeout, so a hung backend can't lock the buttons.
  const timeout = AbortSignal.timeout(TIMEOUT_MS)
  let response
  try {
    response = await fetch(API_URL + path, {
      method,
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
      headers: {
        ...(body !== undefined && { 'Content-Type': 'application/json' }),
        'X-User-Name': encodeURIComponent(getUser()), // recorded in the audit log
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch (err) {
    if (err.name === 'AbortError') throw err
    if (err.name === 'TimeoutError') {
      throw new Error('The backend took too long to answer. Reload the page before trying again.')
    }
    throw new Error('Cannot reach the backend. Is it running?')
  }

  if (!response.ok) throw new Error(await errorMessage(response))
  return response.status === 204 ? null : response.json()
}

// Adds ?a=1&b=2 and skips empty values.
function withQuery(path, params) {
  const query = new URLSearchParams(Object.entries(params).filter(([, value]) => value))
  const text = query.toString()
  return text ? `${path}?${text}` : path
}

export const api = {
  listFlags({ env, tenant }, signal) {
    return request('GET', withQuery('/flags', { env, tenant_id: tenant }), { signal })
  },

  listAudit: (signal) => request('GET', '/audit?limit=50', { signal }),

  getFlag: (key) => request('GET', `/flags/${seg(key)}`),

  createFlag: (body) => request('POST', '/flags', { body }),

  // body = { enabled, tenants }. Empty tenants = everyone.
  updateEnvironment: (key, env, body) =>
    request('PATCH', `/flags/${seg(key)}/environments/${seg(env)}`, { body }),

  removeTenant: (key, env, tenant) =>
    request('DELETE', `/flags/${seg(key)}/environments/${seg(env)}/tenants/${seg(tenant)}`),

  deleteFlag: (key) => request('DELETE', `/flags/${seg(key)}`),
}

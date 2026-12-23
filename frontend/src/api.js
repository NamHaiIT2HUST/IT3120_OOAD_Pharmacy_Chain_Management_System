const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000'

export function getToken() {
  return localStorage.getItem('pcms_token') || ''
}

export function setToken(t) {
  if (t) localStorage.setItem('pcms_token', t)
  else localStorage.removeItem('pcms_token')
}

export async function api(path, options = {}) {
  const token = getToken()
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    body: options.body && typeof options.body !== 'string' ? JSON.stringify(options.body) : options.body,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const err = data?.error || data?.detail || { code: 'ERR_HTTP', message: `HTTP ${res.status}` }
    const msg = typeof err === 'string' ? err : err.message || JSON.stringify(err)
    const e = new Error(msg)
    e.code = err.code || 'ERR_HTTP'
    e.status = res.status
    throw e
  }
  return data
}

export function fmtVND(n) {
  return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' }).format(Number(n || 0))
}

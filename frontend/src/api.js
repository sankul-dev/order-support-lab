// Small wrapper around fetch():
//  - adds the login token
//  - logs every call to the browser console (open DevTools > Console)
//  - turns errors into { status, error, message, requestId } so the UI can show the request ID

export class ApiError extends Error {
  constructor(status, body) {
    super(body.message || `HTTP ${status}`)
    this.status = status
    this.code = body.error
    this.requestId = body.requestId
  }
}

export async function api(path, { method = 'GET', body } = {}) {
  const token = localStorage.getItem('token')
  const started = performance.now()
  const res = await fetch(path, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  })
  const ms = Math.round(performance.now() - started)
  const requestId = res.headers.get('X-Request-Id')
  const data = await res.json().catch(() => ({}))

  if (!res.ok) {
    console.error(`[api] ${method} ${path} -> ${res.status} in ${ms}ms requestId=${requestId}`, data)
    if (res.status === 401 && token) {
      localStorage.removeItem('token')
      window.dispatchEvent(new Event('session-expired'))
    }
    throw new ApiError(res.status, { ...data, requestId: data.requestId || requestId })
  }
  console.info(`[api] ${method} ${path} -> ${res.status} in ${ms}ms requestId=${requestId}`)
  if (ms > 2000) console.warn(`[api] slow response: ${path} took ${ms}ms`)
  return data
}

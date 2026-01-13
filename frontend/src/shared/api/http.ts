// src/shared/api/http.ts
export type ApiErrorPayload = {
  detail?: string
  message?: string
  [k: string]: unknown
}

export class ApiError extends Error {
  status: number
  payload: unknown

  constructor(status: number, message: string, payload: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.payload = payload
  }
}

function safeJsonParse(text: string): unknown {
  try {
    return JSON.parse(text)
  } catch {
    return text
  }
}

// Если хочешь — задай VITE_API_BASE_URL (например http://127.0.0.1:8000).
// Если у тебя настроен proxy в Vite (на /api -> 8000), можно оставить пустым.
const API_BASE: string = (import.meta as any).env?.VITE_API_BASE_URL ?? ''

function buildUrl(path: string, query?: Record<string, string | number | boolean | undefined | null>) {
  // path ожидаем вида "/api/v1/..." (или полный http(s)://...)
  const url = path.startsWith('http://') || path.startsWith('https://')
    ? new URL(path)
    : new URL(`${API_BASE}${path}`, window.location.origin)

  if (query) {
    for (const [k, v] of Object.entries(query)) {
      if (v === undefined || v === null) continue
      url.searchParams.set(k, String(v))
    }
  }

  return url.toString()
}

function getToken(): string | null {
  try {
    return localStorage.getItem('acuity:token')
  } catch {
    return null
  }
}

/**
 * Базовый клиент: совместим с текущим кодом (lots.ts импортирует apiFetch).
 * Возвращает распарсенный JSON (или текст, если сервер отдал не JSON).
 */
export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
  opts?: { query?: Record<string, string | number | boolean | undefined | null> }
): Promise<T> {
  const url = buildUrl(path, opts?.query)

  const headers = new Headers(init.headers ?? {})
  if (!headers.has('Accept')) headers.set('Accept', 'application/json')

  const token = getToken()
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const res = await fetch(url, { ...init, headers })

  const raw = await res.text()
  const data = raw ? safeJsonParse(raw) : null

  if (!res.ok) {
    const msg =
      typeof data === 'object' && data !== null && 'detail' in (data as any)
        ? String((data as any).detail)
        : typeof data === 'object' && data !== null && 'message' in (data as any)
          ? String((data as any).message)
          : `HTTP ${res.status}`
    throw new ApiError(res.status, msg, data)
  }

  return data as T
}

/** Удобный GET с query (если надо) */
export async function apiGet<T>(
  path: string,
  query?: Record<string, string | number | boolean | undefined | null>
): Promise<T> {
  return apiFetch<T>(path, { method: 'GET' }, { query })
}

/** Удобный POST JSON (без TS-ошибок с body) */
export async function apiPostJson<T>(
  path: string,
  body: Record<string, unknown>,
  query?: Record<string, string | number | boolean | undefined | null>
): Promise<T> {
  return apiFetch<T>(
    path,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    },
    { query }
  )
}

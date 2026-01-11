import { ref } from 'vue'
import type { AuthUser } from './types'

/**
 * ВАЖНО: этот файл импортируется в router/index.ts.
 * Поэтому НЕЛЬЗЯ ломать экспортируемые имена:
 * - authUser
 * - authHydrated
 * - hydrateAuth
 * - persistAuth
 */

const LS_KEY = 'acuity_auth_user_v1'
const TOKEN_KEY = 'acuity:token'

export const authUser = ref<AuthUser | null>(null)
export const authHydrated = ref(false)

function computeDemoToken(email: string) {
  const e = String(email || '').trim().toLowerCase()
  const kind = e.includes('admin') ? 'admin' : 'user'
  // dev-bypass: если токен содержит "admin" -> backend может считать юзера админом
  return `${kind}:${e || 'demo'}`
}

function ensureTokenForUser(user: AuthUser) {
  try {
    const existing = localStorage.getItem(TOKEN_KEY)
    if (existing) return
    localStorage.setItem(TOKEN_KEY, computeDemoToken(user.email))
  } catch {
    // ignore localStorage errors (demo)
  }
}

function clearToken() {
  try {
    localStorage.removeItem(TOKEN_KEY)
  } catch {
    // ignore
  }
}

export function hydrateAuth() {
  if (authHydrated.value) return
  authHydrated.value = true

  try {
    const raw = localStorage.getItem(LS_KEY)
    authUser.value = raw ? (JSON.parse(raw) as AuthUser) : null
  } catch {
    authUser.value = null
  }

  // Если пользователь есть, но токена ещё нет — восстановим токен (для backend dev-bypass).
  if (authUser.value) ensureTokenForUser(authUser.value)
}

export function persistAuth(user: AuthUser | null) {
  authUser.value = user

  try {
    if (!user) localStorage.removeItem(LS_KEY)
    else localStorage.setItem(LS_KEY, JSON.stringify(user))
  } catch {
    // ignore localStorage errors (demo)
  }

  // Токен синхронизируем вместе с auth state.
  if (!user) {
    clearToken()
  } else {
    ensureTokenForUser(user)
  }
}

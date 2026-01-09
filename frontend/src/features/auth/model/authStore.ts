import { ref } from 'vue'
import type { AuthUser } from './types'

const LS_KEY = 'acuity_auth_user_v1'

export const authUser = ref<AuthUser | null>(null)
export const authHydrated = ref(false)

export function hydrateAuth() {
  if (authHydrated.value) return
  authHydrated.value = true

  try {
    const raw = localStorage.getItem(LS_KEY)
    authUser.value = raw ? (JSON.parse(raw) as AuthUser) : null
  } catch {
    authUser.value = null
  }
}

export function persistAuth(user: AuthUser | null) {
  authUser.value = user
  try {
    if (!user) localStorage.removeItem(LS_KEY)
    else localStorage.setItem(LS_KEY, JSON.stringify(user))
  } catch {
    // игнорируем демо-ошибки localStorage
  }
}

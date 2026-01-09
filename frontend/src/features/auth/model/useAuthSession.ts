import { ref } from 'vue'
import type { AuthUser, OAuthProvider } from './types'
import { hydrateAuth, persistAuth, authUser } from './authStore'

function uid() {
  return (globalThis.crypto?.randomUUID?.() ?? `id_${Math.random().toString(16).slice(2)}`)
}

function delay(ms: number) {
  return new Promise((r) => setTimeout(r, ms))
}

export function useAuthSession() {
  hydrateAuth()

  const loading = ref(false)
  const error = ref<string | null>(null)

  async function loginWithPassword(email: string, password: string) {
    loading.value = true
    error.value = null
    await delay(600)

    // Демо-правила (позже заменим на вызов FastAPI):
    if (!email.includes('@')) {
      loading.value = false
      error.value = 'Некорректный email.'
      return { ok: false as const }
    }
    if (password.length < 6) {
      loading.value = false
      error.value = 'Пароль должен быть не короче 6 символов.'
      return { ok: false as const }
    }

    const user: AuthUser = { id: uid(), name: 'User', email }
    persistAuth(user)

    loading.value = false
    return { ok: true as const }
  }

  async function registerWithPassword(name: string, email: string, password: string) {
    loading.value = true
    error.value = null
    await delay(700)

    if (name.trim().length < 2) {
      loading.value = false
      error.value = 'Имя слишком короткое.'
      return { ok: false as const }
    }
    if (!email.includes('@')) {
      loading.value = false
      error.value = 'Некорректный email.'
      return { ok: false as const }
    }
    if (password.length < 6) {
      loading.value = false
      error.value = 'Пароль должен быть не короче 6 символов.'
      return { ok: false as const }
    }

    const user: AuthUser = { id: uid(), name, email }
    persistAuth(user)

    loading.value = false
    return { ok: true as const }
  }

  async function oauthSignIn(provider: OAuthProvider) {
    loading.value = true
    error.value = null
    await delay(650)

    const user: AuthUser =
      provider === 'google'
        ? { id: uid(), name: 'Google User', email: 'google.user@example.com' }
        : { id: uid(), name: 'GitHub User', email: 'github.user@example.com' }

    persistAuth(user)
    loading.value = false
    return { ok: true as const }
  }

  function logout() {
    persistAuth(null)
  }

  return { user: authUser, loading, error, loginWithPassword, registerWithPassword, oauthSignIn, logout }
}

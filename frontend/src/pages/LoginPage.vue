<script setup lang="ts">
import { computed, reactive, ref, watchEffect } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'

import { useAuthSession } from '../features/auth/model/useAuthSession'

const router = useRouter()
const route = useRoute()

const { loginWithPassword, oauthSignIn } = useAuthSession()

const form = reactive({
  email: '',
  password: '',
})

const touched = reactive({
  email: false,
  password: false,
})

const submitting = ref(false)
const banner = ref<{ tone: 'ok' | 'danger'; text: string } | null>(null)

function isEmail(v: string) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim())
}

const emailError = computed(() => {
  if (!touched.email) return null
  if (!form.email.trim()) return 'Укажи email.'
  if (!isEmail(form.email)) return 'Неверный формат email.'
  return null
})

const passwordError = computed(() => {
  if (!touched.password) return null
  if (!form.password.trim()) return 'Укажи пароль.'
  if (form.password.trim().length < 6) return 'Минимум 6 символов.'
  return null
})

const canSubmit = computed(() => !emailError.value && !passwordError.value)

const nextPath = computed(() => {
  const raw = route.query.next
  const v = typeof raw === 'string' ? raw : ''
  return v.startsWith('/') ? v : '/lots'
})

function touchAll() {
  touched.email = true
  touched.password = true
}

/* Если пришли после регистрации — покажем баннер */
watchEffect(() => {
  if (route.query.registered === '1') {
    banner.value = { tone: 'ok', text: 'Аккаунт создан (demo). Теперь выполни вход.' }
  }
})

async function submit() {
  banner.value = null
  touchAll()

  if (!canSubmit.value) {
    banner.value = { tone: 'danger', text: 'Проверь поля формы.' }
    return
  }

  submitting.value = true
  try {
    const res = await loginWithPassword(form.email.trim(), form.password)
    if (!res.ok) {
      banner.value = { tone: 'danger', text: 'Не удалось войти. Проверь email/пароль.' }
      return
    }
    await router.push(nextPath.value)
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : 'Ошибка входа. Проверь данные и попробуй ещё раз.'
    banner.value = { tone: 'danger', text: msg }
  } finally {
    submitting.value = false
  }
}

async function oauth(provider: 'google' | 'github') {
  banner.value = null
  submitting.value = true
  try {
    const res = await oauthSignIn(provider)
    if (!res.ok) {
      banner.value = { tone: 'danger', text: 'OAuth вход не удался (demo).' }
      return
    }
    await router.push(nextPath.value)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <UICard padding="lg">
    <div class="flex items-start justify-between gap-3">
      <div>
        <div class="text-[16px] font-semibold text-white/90">Вход</div>
        <div class="mt-1 text-[13px] text-[color:var(--muted)]">
          Email/пароль или OAuth (демо).
        </div>
      </div>

      <span class="aa-badge">auth</span>
    </div>

    <div
      v-if="banner"
      class="mt-4 rounded-[14px] border px-3 py-2 text-sm"
      :class="banner.tone === 'ok'
        ? 'border-emerald-500/25 bg-emerald-500/10 text-emerald-200/90'
        : 'border-rose-500/25 bg-rose-500/10 text-rose-200/90'"
    >
      {{ banner.text }}
    </div>

    <div class="mt-5 space-y-3">
      <div class="space-y-1">
        <div class="text-xs text-[color:var(--subtle)]">Email</div>
        <UIInput v-model="form.email" placeholder="you@example.com" autocomplete="email" @blur="touched.email = true" />
        <div v-if="emailError" class="text-xs text-rose-200/90">{{ emailError }}</div>
      </div>

      <div class="space-y-1">
        <div class="text-xs text-[color:var(--subtle)]">Пароль</div>
        <UIInput
          v-model="form.password"
          placeholder="••••••••"
          type="password"
          autocomplete="current-password"
          @blur="touched.password = true"
        />
        <div v-if="passwordError" class="text-xs text-rose-200/90">{{ passwordError }}</div>
      </div>

      <div class="pt-1">
        <UIBtn variant="primary" block :loading="submitting" :disabled="submitting" @click="submit">
          Войти
        </UIBtn>
      </div>

      <div class="text-xs text-white/50">
        Нет аккаунта?
        <RouterLink
          :to="{ path: '/auth/register', query: route.query.next ? { next: String(route.query.next) } : undefined }"
          class="text-white/70 underline underline-offset-4 hover:text-white/90"
        >
          Регистрация
        </RouterLink>
      </div>
    </div>

    <div class="mt-5">
      <div class="text-xs text-[color:var(--subtle)]">Или через</div>

      <div class="mt-3 grid grid-cols-2 gap-2">
        <button
          type="button"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
          @click="oauth('google')"
        >
          Google (OAuth2 demo)
        </button>
        <button
          type="button"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
          @click="oauth('github')"
        >
          GitHub (OAuth2 demo)
        </button>
      </div>

      <div class="mt-4 text-xs text-[color:var(--subtle)]">
        В production: редиректы, обмен code→token, refresh, привязка аккаунта, MFA.
      </div>
    </div>
  </UICard>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'

import { useAuthSession } from '../features/auth/model/useAuthSession'

const router = useRouter()
const route = useRoute()
const { registerWithPassword, user } = useAuthSession()

const form = reactive({
  name: '',
  email: '',
  password: '',
  confirm: '',
  agree: false,
})

const touched = reactive({
  name: false,
  email: false,
  password: false,
  confirm: false,
  agree: false,
})

const submitting = ref(false)
const banner = ref<{ tone: 'ok' | 'danger'; text: string } | null>(null)

function isEmail(v: string) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim())
}

const nextPath = computed(() => {
  const raw = route.query.next
  const v = typeof raw === 'string' ? raw : ''
  return v.startsWith('/') ? v : '/lots'
})

const nameError = computed(() => {
  if (!touched.name) return null
  if (!form.name.trim()) return 'Укажи имя.'
  if (form.name.trim().length < 2) return 'Слишком коротко.'
  return null
})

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

const confirmError = computed(() => {
  if (!touched.confirm) return null
  if (!form.confirm.trim()) return 'Подтверди пароль.'
  if (form.confirm !== form.password) return 'Пароли не совпадают.'
  return null
})

const agreeError = computed(() => {
  if (!touched.agree) return null
  if (!form.agree) return 'Нужно принять условия.'
  return null
})

const canSubmit = computed(
  () => !nameError.value && !emailError.value && !passwordError.value && !confirmError.value && !agreeError.value
)

function touchAll() {
  touched.name = true
  touched.email = true
  touched.password = true
  touched.confirm = true
  touched.agree = true
}

async function submit() {
  banner.value = null
  touchAll()

  if (!canSubmit.value) {
    banner.value = { tone: 'danger', text: 'Проверь поля формы.' }
    return
  }

  submitting.value = true
  try {
    const res = await registerWithPassword(form.name.trim(), form.email.trim(), form.password)
    if (!res.ok) {
      banner.value = { tone: 'danger', text: 'Не удалось зарегистрироваться (demo).' }
      return
    }

    // регистрация в демо логинит пользователя
    if (user.value) {
      await router.push(nextPath.value)
      return
    }

    // fallback
    await router.push({ path: '/auth/login', query: { registered: '1', next: nextPath.value } })
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : 'Ошибка регистрации. Попробуй ещё раз.'
    banner.value = { tone: 'danger', text: msg }
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <UICard padding="lg">
    <div class="flex items-start justify-between gap-3">
      <div>
        <div class="text-[16px] font-semibold text-white/90">Регистрация</div>
        <div class="mt-1 text-[13px] text-[color:var(--muted)]">
          Создание аккаунта (UI-демо). Реальные запросы появятся после подключения API.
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
        <div class="text-xs text-[color:var(--subtle)]">Имя</div>
        <UIInput v-model="form.name" placeholder="Иван Иванов" autocomplete="name" @blur="touched.name = true" />
        <div v-if="nameError" class="text-xs text-rose-200/90">{{ nameError }}</div>
      </div>

      <div class="space-y-1">
        <div class="text-xs text-[color:var(--subtle)]">Email</div>
        <UIInput v-model="form.email" placeholder="you@example.com" autocomplete="email" @blur="touched.email = true" />
        <div v-if="emailError" class="text-xs text-rose-200/90">{{ emailError }}</div>
      </div>

      <div class="grid gap-3 md:grid-cols-2">
        <div class="space-y-1">
          <div class="text-xs text-[color:var(--subtle)]">Пароль</div>
          <UIInput
            v-model="form.password"
            placeholder="••••••••"
            type="password"
            autocomplete="new-password"
            @blur="touched.password = true"
          />
          <div v-if="passwordError" class="text-xs text-rose-200/90">{{ passwordError }}</div>
        </div>

        <div class="space-y-1">
          <div class="text-xs text-[color:var(--subtle)]">Повтор пароля</div>
          <UIInput
            v-model="form.confirm"
            placeholder="••••••••"
            type="password"
            autocomplete="new-password"
            @blur="touched.confirm = true"
          />
          <div v-if="confirmError" class="text-xs text-rose-200/90">{{ confirmError }}</div>
        </div>
      </div>

      <label class="flex items-start gap-2 rounded-[14px] border border-white/10 bg-white/5 px-3 py-3">
        <input type="checkbox" class="mt-[2px] accent-emerald-500" v-model="form.agree" @blur="touched.agree = true" />
        <div class="text-sm text-white/80">
          Я принимаю условия использования и политику приватности (demo).
          <div v-if="agreeError" class="mt-1 text-xs text-rose-200/90">{{ agreeError }}</div>
        </div>
      </label>

      <div class="pt-1">
        <UIBtn variant="primary" block :loading="submitting" :disabled="submitting" @click="submit">
          Создать аккаунт
        </UIBtn>
      </div>

      <div class="text-xs text-white/50">
        Уже есть аккаунт?
        <RouterLink
          :to="{ path: '/auth/login', query: route.query.next ? { next: String(route.query.next) } : undefined }"
          class="text-white/70 underline underline-offset-4 hover:text-white/90"
        >
          Войти
        </RouterLink>
      </div>
    </div>
  </UICard>
</template>

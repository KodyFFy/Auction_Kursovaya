<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'
import UISelect from '../shared/ui/forms/UISelect.vue'
import UIBadge from '../shared/ui/UIBadge.vue'

import type { Lot } from '../shared/types/auction'
import { mockLots } from '../shared/mocks/lots'
import { useMoney } from '../shared/composables/useMoney'
import { useAuthSession } from '../features/auth/model/useAuthSession'

type BidRow = {
  id: string
  lot: Lot
  atIso: string
  amount: number
  outcome: 'ACTIVE' | 'WON' | 'LOST'
}

const { format } = useMoney()

// ВАЖНО: в твоём useAuthSession() нет loginDemo, используем только user (+ безопасный logout при наличии)
const session = useAuthSession()
const user = session.user
const authLoading = session.loading
const authError = session.error

/* Demo profile fields (UI only) */
const fullName = ref(user.value?.name ?? 'Demo User')
const company = ref('Acuity Labs')
const timezone = ref('Europe/Berlin')

const email = computed(() => user.value?.email ?? 'guest@acuity.local')

const tzOptions = [
  { label: 'Europe/Berlin', value: 'Europe/Berlin' },
  { label: 'Europe/Moscow', value: 'Europe/Moscow' },
  { label: 'UTC', value: 'UTC' },
] as const

/* Demo bids */
const bidRows = computed<BidRow[]>(() => {
  const lots = mockLots.slice(0, 10)
  return lots.map((lot, i) => {
    const outcome: BidRow['outcome'] = i % 3 === 0 ? 'ACTIVE' : i % 3 === 1 ? 'WON' : 'LOST'
    const amount = lot.currentPrice + (i % 4) * 10
    return {
      id: `bid-${lot.id}-${i}`,
      lot,
      atIso: new Date(Date.now() - (i + 1) * 65_000).toISOString(),
      amount,
      outcome,
    }
  })
})

const activeBids = computed(() => bidRows.value.filter((b) => b.outcome === 'ACTIVE'))
const wonLots = computed(() => bidRows.value.filter((b) => b.outcome === 'WON'))
const lostLots = computed(() => bidRows.value.filter((b) => b.outcome === 'LOST'))

const totalBidVolume = computed(() => bidRows.value.reduce((acc, b) => acc + b.amount, 0))

function safeTime(iso: string) {
  const d = new Date(iso)
  return Number.isFinite(d.getTime()) ? d.toLocaleString() : '—'
}

/**
 * Безопасный logout:
 * - если в session есть logout() — вызовем
 * - если есть signOut() — вызовем
 * - иначе просто уходим на /auth/login (UX fallback)
 */
function logoutSafe() {
  const s: any = session as any
  if (typeof s.logout === 'function') return s.logout()
  if (typeof s.signOut === 'function') return s.signOut()
  // fallback: ничего не ломаем, просто даём пользователю перейти на login
  window.location.href = '/auth/login'
}

function saveProfileDemo() {
  alert('Профиль сохранён (demo).')
}
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div>
        <h1 class="m-0 text-[18px] font-semibold tracking-[-0.2px]">Личный кабинет</h1>
        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Профиль, ставки и результаты. UI подготовлен под интеграцию с backend.
        </p>
      </div>

      <div class="flex items-center gap-2">
        <template v-if="!user">
          <RouterLink
            to="/auth/login"
            class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
          >
            Войти
          </RouterLink>
          <RouterLink
            to="/auth/register"
            class="inline-flex items-center justify-center rounded-[14px] border border-white/20 bg-transparent px-4 py-3 text-sm text-white/80 hover:bg-white/5 hover:border-white/25 transition"
          >
            Регистрация
          </RouterLink>
        </template>

        <template v-else>
          <UIBtn variant="outline" @click="logoutSafe">Выйти</UIBtn>
        </template>

        <RouterLink
          to="/lots"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
        >
          Открыть лоты
        </RouterLink>
      </div>
    </div>

    <div
      v-if="authError"
      class="rounded-[14px] border border-rose-500/25 bg-rose-500/10 px-3 py-2 text-sm text-rose-200/90"
    >
      {{ authError }}
    </div>

    <!-- Summary row -->
    <div class="grid gap-3 md:grid-cols-4">
      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Email</div>
        <div class="mt-1 text-sm font-semibold text-white/90 truncate">
          {{ email }}
        </div>
        <div class="mt-2 text-xs text-[color:var(--subtle)]">
          Состояние: {{ user ? 'auth' : 'guest' }} <span v-if="authLoading">· loading…</span>
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Активные ставки</div>
        <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums">
          {{ activeBids.length }}
        </div>
        <div class="mt-2 text-xs text-[color:var(--subtle)]">Лоты, где ты сейчас участвуешь</div>
      </UICard>

      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Выиграно</div>
        <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums text-emerald-200/90">
          {{ wonLots.length }}
        </div>
        <div class="mt-2 text-xs text-[color:var(--subtle)]">Победы (демо-данные)</div>
      </UICard>

      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Объём ставок (demo)</div>
        <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums">
          {{ format(totalBidVolume, 'РУБ') }}
        </div>
        <div class="mt-2 text-xs text-[color:var(--subtle)]">Суммарно по истории</div>
      </UICard>
    </div>

    <div class="grid gap-4 lg:grid-cols-[0.95fr_1.05fr]">
      <!-- Profile settings -->
      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">Профиль</div>
          <span class="aa-badge">stub</span>
        </div>

        <div class="mt-4 space-y-3">
          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Имя</div>
            <UIInput v-model="fullName" placeholder="Имя и фамилия" />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Компания</div>
            <UIInput v-model="company" placeholder="Компания (опционально)" />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Часовой пояс</div>
            <UISelect v-model="timezone" :options="tzOptions as any" />
          </div>

          <div class="grid grid-cols-2 gap-2 pt-1">
            <UIBtn variant="primary" block @click="saveProfileDemo">Сохранить</UIBtn>
            <UIBtn variant="outline" block disabled>Сброс</UIBtn>
          </div>

          <div class="pt-2 text-xs text-[color:var(--subtle)]">
            В production: загрузка аватара, 2FA, управление OAuth-связями и уведомлениями.
          </div>
        </div>
      </UICard>

      <!-- Bids and outcomes -->
      <div class="space-y-4">
        <UICard padding="lg">
          <div class="flex items-center justify-between gap-2">
            <div class="text-[13px] font-semibold text-white/80">Активные ставки</div>
            <span class="aa-badge">real-time ready</span>
          </div>

          <div class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
            <div class="grid grid-cols-[1fr_160px_170px_110px] bg-white/5 text-xs text-white/60 px-3 py-2">
              <div>Лот</div>
              <div class="text-right">Ставка</div>
              <div class="text-right">Окончание</div>
              <div class="text-right">Действие</div>
            </div>

            <div v-if="activeBids.length" class="max-h-[280px] overflow-auto">
              <div
                v-for="b in activeBids"
                :key="b.id"
                class="grid grid-cols-[1fr_160px_170px_110px] px-3 py-3 text-sm border-t border-white/10 items-center"
              >
                <div class="min-w-0">
                  <div class="text-sm font-semibold text-white/90 truncate">{{ b.lot.title }}</div>
                  <div class="mt-1 text-xs text-[color:var(--muted)]">ID: {{ b.lot.id }}</div>
                </div>

                <div class="text-right text-sm font-semibold text-white/90 tabular-nums">
                  {{ format(b.amount, (b.lot as any).currency ?? 'USD') }}
                </div>

                <div class="text-right text-xs text-white/70 tabular-nums">
                  {{ safeTime(b.lot.endsAtIso) }}
                </div>

                <div class="text-right">
                  <RouterLink
                    :to="`/lots/${b.lot.id}`"
                    class="inline-flex items-center justify-center rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-xs text-white/85 hover:bg-white/15 hover:border-white/20 transition"
                  >
                    Открыть
                  </RouterLink>
                </div>
              </div>
            </div>

            <div v-else class="px-3 py-5 text-sm text-white/70">
              Активных ставок нет.
            </div>
          </div>

          <div class="mt-3 text-xs text-[color:var(--subtle)]">
            Здесь будут real-time уведомления о перебитии и быстрый переход к лоту.
          </div>
        </UICard>

        <UICard padding="lg">
          <div class="flex items-center justify-between gap-2">
            <div class="text-[13px] font-semibold text-white/80">История ставок</div>
            <span class="aa-badge">demo</span>
          </div>

          <div class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
            <div class="grid grid-cols-[140px_1fr_160px_120px] bg-white/5 text-xs text-white/60 px-3 py-2">
              <div>Время</div>
              <div>Лот</div>
              <div class="text-right">Сумма</div>
              <div class="text-right">Итог</div>
            </div>

            <div class="max-h-[320px] overflow-auto">
              <div
                v-for="b in bidRows"
                :key="b.id"
                class="grid grid-cols-[140px_1fr_160px_120px] px-3 py-3 text-sm border-t border-white/10 items-center"
              >
                <div class="text-xs text-white/60 tabular-nums">
                  {{ safeTime(b.atIso) }}
                </div>

                <div class="min-w-0">
                  <div class="text-sm text-white/85 font-semibold truncate">{{ b.lot.title }}</div>
                  <div class="mt-1 text-xs text-[color:var(--muted)]">ID: {{ b.lot.id }}</div>
                </div>

                <div class="text-right text-sm text-white/90 font-semibold tabular-nums">
                  {{ format(b.amount, (b.lot as any).currency ?? 'USD') }}
                </div>

                <div class="text-right">
                  <UIBadge :status="b.outcome" />
                </div>
              </div>
            </div>
          </div>

          <div class="mt-3 text-xs text-[color:var(--subtle)]">
            В production: фильтры по периоду, экспорт и сквозная аналитика.
          </div>
        </UICard>
      </div>
    </div>

    <!-- Won/Lost quick blocks -->
    <div class="grid gap-3 md:grid-cols-2">
      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">Выигранные</div>
          <UIBadge status="WON" />
        </div>

        <div class="mt-3 space-y-2">
          <div
            v-for="b in wonLots.slice(0, 4)"
            :key="b.id"
            class="flex items-center justify-between gap-3 rounded-[14px] border border-white/10 bg-white/5 px-3 py-2"
          >
            <div class="min-w-0">
              <div class="text-sm text-white/85 font-semibold truncate">{{ b.lot.title }}</div>
              <div class="mt-1 text-xs text-white/60">ID: {{ b.lot.id }}</div>
            </div>

            <div class="text-right">
              <div class="text-xs text-white/60">Оплата</div>
              <RouterLink
                :to="`/payment/${b.lot.id}`"
                class="text-xs text-white/70 underline underline-offset-4 hover:text-white/90"
              >
                открыть →
              </RouterLink>
            </div>
          </div>

          <div v-if="wonLots.length === 0" class="text-sm text-white/70">
            Выигранных лотов нет.
          </div>
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">Проигранные</div>
          <UIBadge status="LOST" />
        </div>

        <div class="mt-3 space-y-2">
          <div
            v-for="b in lostLots.slice(0, 4)"
            :key="b.id"
            class="flex items-center justify-between gap-3 rounded-[14px] border border-white/10 bg-white/5 px-3 py-2"
          >
            <div class="min-w-0">
              <div class="text-sm text-white/85 font-semibold truncate">{{ b.lot.title }}</div>
              <div class="mt-1 text-xs text-white/60">ID: {{ b.lot.id }}</div>
            </div>

            <RouterLink
              :to="`/lots/${b.lot.id}`"
              class="text-xs text-white/70 underline underline-offset-4 hover:text-white/90"
            >
              открыть →
            </RouterLink>
          </div>

          <div v-if="lostLots.length === 0" class="text-sm text-white/70">
            Проигранных лотов нет.
          </div>
        </div>
      </UICard>
    </div>
  </section>
</template>

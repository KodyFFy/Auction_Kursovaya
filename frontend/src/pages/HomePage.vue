<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import type { Lot } from '../shared/types/auction'
import { mockLots } from '../shared/mocks/lots'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBadge from '../shared/ui/UIBadge.vue'

import { useMoney } from '../shared/composables/useMoney'
import { useNow } from '../shared/composables/useNow'
import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'

const { format } = useMoney()
const { now } = useNow()
const { status: rtStatus, latencyMs } = useRealtimeConnection()

function safeMs(iso: string): number {
  const ms = Date.parse(iso)
  return Number.isFinite(ms) ? ms : 0
}

function pad2(n: number) {
  return String(n).padStart(2, '0')
}

function hhmmssFromMs(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000))
  const h = Math.floor(total / 3600)
  const m = Math.floor((total % 3600) / 60)
  const s = total % 60
  return `${pad2(h)}:${pad2(m)}:${pad2(s)}`
}

function isEndedLot(l: Lot): boolean {
  const st = String((l as any).status ?? '')
  if (st === 'ENDED') return true
  const ms = safeMs(l.endsAtIso)
  if (ms === 0) return true
  return ms - now.value <= 0
}

function timeLeftLabel(l: Lot): string {
  const ms = safeMs(l.endsAtIso)
  if (ms === 0) return '—'
  const diff = ms - now.value
  if (diff <= 0) return '00:00:00'
  return hhmmssFromMs(diff)
}

function timeTone(l: Lot): string {
  if (isEndedLot(l)) return 'text-rose-200/90'
  const diff = safeMs(l.endsAtIso) - now.value
  if (diff <= 15 * 60_000) return 'text-amber-200/90'
  return 'text-white/70'
}

const rtDotCls = computed(() => {
  if (rtStatus.value === 'online') return 'aa-dot'
  if (rtStatus.value === 'connecting') return 'aa-dot aa-dot-warn'
  return 'aa-dot aa-dot-off'
})

const hotLots = computed(() => {
  return mockLots
    .filter((l) => String((l as any).status ?? '') === 'HOT' && !isEndedLot(l))
    .slice()
    .sort((a, b) => (b.bidsCount ?? 0) - (a.bidsCount ?? 0))
    .slice(0, 6)
})

const endingSoonLots = computed(() => {
  return mockLots
    .filter((l) => !isEndedLot(l))
    .slice()
    .sort((a, b) => safeMs(a.endsAtIso) - safeMs(b.endsAtIso))
    .slice(0, 6)
})

const popularLots = computed(() => {
  return mockLots
    .filter((l) => !isEndedLot(l))
    .slice()
    .sort((a, b) => (b.bidsCount ?? 0) - (a.bidsCount ?? 0))
    .slice(0, 6)
})

const stats = computed(() => {
  const active = mockLots.filter((l) => !isEndedLot(l)).length
  const hot = mockLots.filter((l) => String((l as any).status ?? '') === 'HOT' && !isEndedLot(l)).length
  const bids = mockLots.reduce((acc, l) => acc + (l.bidsCount ?? 0), 0)
  return { active, hot, bids }
})
</script>

<template>
  <section class="space-y-4">
    <!-- Hero -->
    <UICard padding="lg">
      <div
        class="relative overflow-hidden rounded-[18px] border border-white/10 bg-gradient-to-br from-white/10 to-white/5 p-5"
      >
        <div class="absolute -top-16 -right-16 h-56 w-56 rounded-full bg-emerald-500/12 blur-3xl" aria-hidden="true"></div>

        <!-- FIX: grid instead of flex-wrap -->
        <div class="grid gap-5 lg:grid-cols-[1fr_320px] lg:items-start">
          <!-- Left: content -->
          <div class="min-w-0">
            <div class="aa-pill inline-flex items-center gap-2" role="status">
              <span :class="rtDotCls"></span>
              <span>Realtime:</span>
              <span class="text-white/85">{{ rtStatus }}</span>
              <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
            </div>

            <h1 class="mt-3 mb-0 text-[22px] font-semibold tracking-[-0.2px]">
              Auction
            </h1>

            <p class="mt-2 text-[13px] text-[color:var(--muted)] leading-relaxed max-w-[760px]">
              Современная онлайн-аукционная платформа в стиле fintech/marketplace: прозрачные статусы лотов, таймеры окончания,
              и интерфейс, рассчитанный на высокую частоту обновлений ставок в real-time.
            </p>

            <div class="mt-4 flex flex-wrap gap-2">
              <RouterLink
                to="/lots"
                class="inline-flex items-center justify-center rounded-[14px] border border-[rgba(16,185,129,0.65)] bg-[rgba(16,185,129,0.90)] px-4 py-3 text-sm font-semibold text-[#05110d] hover:bg-[rgba(16,185,129,1.0)] hover:border-[rgba(16,185,129,0.95)] transition"
              >
                Участвовать в аукционе →
              </RouterLink>

              <RouterLink
                to="/auth/register"
                class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
              >
                Создать аккаунт
              </RouterLink>

              <RouterLink
                to="/about"
                class="inline-flex items-center justify-center rounded-[14px] border border-white/20 bg-transparent px-4 py-3 text-sm text-white/80 hover:bg-white/5 hover:border-white/25 transition"
              >
                О платформе
              </RouterLink>
            </div>
          </div>

          <!-- Right: stats (fixed position on desktop) -->
          <div class="grid gap-2 lg:justify-self-end lg:w-[320px]">
            <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="text-xs text-[color:var(--subtle)]">Активных лотов</div>
              <div class="mt-1 text-[20px] font-semibold tabular-nums text-white/90">{{ stats.active }}</div>
            </div>

            <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="text-xs text-[color:var(--subtle)]">Горячих</div>
              <div class="mt-1 text-[20px] font-semibold tabular-nums text-amber-200/90">{{ stats.hot }}</div>
            </div>

            <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="text-xs text-[color:var(--subtle)]">Ставок (demo)</div>
              <div class="mt-1 text-[20px] font-semibold tabular-nums text-white/90">{{ stats.bids }}</div>
            </div>
          </div>
        </div>
      </div>
    </UICard>

    <!-- Hot -->
    <UICard v-if="hotLots.length" padding="lg">
      <div class="flex items-center justify-between gap-2">
        <div class="text-[13px] font-semibold text-white/80">Горячие лоты</div>
        <span class="aa-badge">hot</span>
      </div>

      <div class="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        <RouterLink
          v-for="l in hotLots"
          :key="String(l.id)"
          :to="`/lots/${l.id}`"
          class="aa-card p-4 shadow-none border-white/10 bg-white/5 hover:bg-white/8 hover:border-white/20 transition"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <div class="text-sm font-semibold text-white/90 truncate">{{ l.title }}</div>
              <div class="mt-1 text-xs text-white/60">
                {{ (l as any).category ?? 'OTHER' }} · ID: {{ l.id }}
              </div>
            </div>
            <UIBadge :status="String((l as any).status ?? 'HOT')" />
          </div>

          <div class="mt-3 grid grid-cols-2 gap-3">
            <div>
              <div class="text-xs text-[color:var(--subtle)]">Цена</div>
              <div class="mt-1 text-[16px] font-semibold tabular-nums">
                {{ format(l.currentPrice, (l as any).currency ?? 'USD') }}
              </div>
            </div>
            <div class="text-right">
              <div class="text-xs text-[color:var(--subtle)]">До конца</div>
              <div class="mt-1 text-sm font-semibold tabular-nums" :class="timeTone(l)">
                {{ timeLeftLabel(l) }}
              </div>
            </div>
          </div>

          <div class="mt-3 text-xs text-white/60">
            Ставок: <span class="text-white/80 tabular-nums">{{ l.bidsCount }}</span>
          </div>
        </RouterLink>
      </div>
    </UICard>

    <!-- Ending soon -->
    <UICard padding="lg">
      <div class="flex items-center justify-between gap-2">
        <div class="text-[13px] font-semibold text-white/80">Заканчиваются скоро</div>
        <span class="aa-badge">timers</span>
      </div>

      <div class="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        <RouterLink
          v-for="l in endingSoonLots"
          :key="String(l.id)"
          :to="`/lots/${l.id}`"
          class="aa-card p-4 shadow-none border-white/10 bg-white/5 hover:bg-white/8 hover:border-white/20 transition"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <div class="text-sm font-semibold text-white/90 truncate">{{ l.title }}</div>
              <div class="mt-1 text-xs text-white/60">
                {{ (l as any).category ?? 'OTHER' }} · ID: {{ l.id }}
              </div>
            </div>
            <UIBadge :status="isEndedLot(l) ? 'ENDED' : String((l as any).status ?? 'ACTIVE')" />
          </div>

          <div class="mt-3 grid grid-cols-2 gap-3">
            <div>
              <div class="text-xs text-[color:var(--subtle)]">Цена</div>
              <div class="mt-1 text-[16px] font-semibold tabular-nums">
                {{ format(l.currentPrice, (l as any).currency ?? 'USD') }}
              </div>
            </div>
            <div class="text-right">
              <div class="text-xs text-[color:var(--subtle)]">До конца</div>
              <div class="mt-1 text-sm font-semibold tabular-nums" :class="timeTone(l)">
                {{ timeLeftLabel(l) }}
              </div>
            </div>
          </div>

          <div class="mt-3 flex items-center justify-between text-xs text-white/60">
            <span>Ставок: <span class="text-white/80 tabular-nums">{{ l.bidsCount }}</span></span>
            <span class="text-white/50">Открыть →</span>
          </div>
        </RouterLink>
      </div>
    </UICard>

    <!-- Popular -->
    <UICard padding="lg">
      <div class="flex items-center justify-between gap-2">
        <div class="text-[13px] font-semibold text-white/80">Популярные</div>
        <span class="aa-badge">market</span>
      </div>

      <div class="mt-3 grid gap-3 md:grid-cols-2 lg:grid-cols-3">
        <RouterLink
          v-for="l in popularLots"
          :key="String(l.id)"
          :to="`/lots/${l.id}`"
          class="aa-card p-4 shadow-none border-white/10 bg-white/5 hover:bg-white/8 hover:border-white/20 transition"
        >
          <div class="flex items-start justify-between gap-2">
            <div class="min-w-0">
              <div class="text-sm font-semibold text-white/90 truncate">{{ l.title }}</div>
              <div class="mt-1 text-xs text-white/60">
                {{ (l as any).category ?? 'OTHER' }} · ID: {{ l.id }}
              </div>
            </div>
            <UIBadge :status="isEndedLot(l) ? 'ENDED' : String((l as any).status ?? 'ACTIVE')" />
          </div>

          <div class="mt-3 grid grid-cols-2 gap-3">
            <div>
              <div class="text-xs text-[color:var(--subtle)]">Цена</div>
              <div class="mt-1 text-[16px] font-semibold tabular-nums">
                {{ format(l.currentPrice, (l as any).currency ?? 'USD') }}
              </div>
            </div>
            <div class="text-right">
              <div class="text-xs text-[color:var(--subtle)]">Ставок</div>
              <div class="mt-1 text-sm font-semibold tabular-nums text-white/85">
                {{ l.bidsCount }}
              </div>
            </div>
          </div>

          <div class="mt-3 text-xs text-white/60">
            UX: стабильные числа и сетка для минимального “дёргания” при обновлениях.
          </div>
        </RouterLink>
      </div>
    </UICard>

    <!-- Advantages -->
    <UICard padding="lg">
      <div class="flex items-center justify-between gap-2">
        <div class="text-[13px] font-semibold text-white/80">Почему Auction</div>
        <span class="aa-badge">fintech ux</span>
      </div>

      <div class="mt-4 grid gap-3 md:grid-cols-3">
        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">Real-time</div>
          <div class="mt-1 text-sm font-semibold text-white/90">Ставки и статусы</div>
          <div class="mt-2 text-xs text-[color:var(--muted)]">
            WebSocket-обновления, уведомления о перебитии, предсказуемая динамика UI.
          </div>
        </div>

        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">Надёжность</div>
          <div class="mt-1 text-sm font-semibold text-white/90">Событийная модель</div>
          <div class="mt-2 text-xs text-[color:var(--muted)]">
            Подготовлено под Redis (состояния), Kafka (события), PostgreSQL (история).
          </div>
        </div>

        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">UX</div>
          <div class="mt-1 text-sm font-semibold text-white/90">Минимум шума</div>
          <div class="mt-2 text-xs text-[color:var(--muted)]">
            Нейтральная палитра и акценты для ставок/статусов. Адаптивно под mobile/tablet/desktop.
          </div>
        </div>
      </div>

      <div class="mt-4 flex flex-wrap gap-2">
        <RouterLink
          to="/lots"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
        >
          Смотреть все лоты →
        </RouterLink>

        <RouterLink
          to="/portfolio"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/20 bg-transparent px-4 py-3 text-sm text-white/80 hover:bg-white/5 hover:border-white/25 transition"
        >
          Мой портфель
        </RouterLink>

        <RouterLink
          to="/admin"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/20 bg-transparent px-4 py-3 text-sm text-white/80 hover:bg-white/5 hover:border-white/25 transition"
        >
          Админ-панель
        </RouterLink>
      </div>
    </UICard>
  </section>
</template>

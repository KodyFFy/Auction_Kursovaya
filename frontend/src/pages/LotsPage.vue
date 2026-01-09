<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import type { Lot } from '../shared/types/auction'
import { mockLots } from '../shared/mocks/lots'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBadge from '../shared/ui/UIBadge.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'
import UISelect from '../shared/ui/forms/UISelect.vue'

import { useMoney } from '../shared/composables/useMoney'
import { useNow } from '../shared/composables/useNow'
import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'

type StatusFilter = 'ALL' | 'ACTIVE' | 'HOT' | 'ENDED'
type SortKey = 'ENDING' | 'PRICE_ASC' | 'PRICE_DESC' | 'BIDS_DESC'

const { format } = useMoney()
const { now } = useNow()
const { status: rtStatus, latencyMs } = useRealtimeConnection()

/* Filters (UI-only) */
const q = ref('')
const status = ref<StatusFilter>('ALL')
const category = ref<'ALL' | string>('ALL')
const priceMin = ref('')
const priceMax = ref('')
const ending = ref<'ALL' | 'LT_15' | 'LT_60' | 'TODAY'>('ALL')
const sort = ref<SortKey>('ENDING')

const showFilters = ref(false)

/* Helpers */
function safeParseNum(v: string): number | null {
  const t = v.trim()
  if (!t) return null
  const n = Number.parseFloat(t.replace(',', '.'))
  return Number.isFinite(n) ? n : null
}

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

/* Category options from data */
const categoryOptions = computed(() => {
  const set = new Set<string>()
  for (const l of mockLots) set.add(String((l as any).category ?? 'OTHER'))
  const arr = Array.from(set).sort()
  return [{ label: 'Все категории', value: 'ALL' }, ...arr.map((c) => ({ label: c, value: c }))]
})

const statusOptions = [
  { label: 'Все статусы', value: 'ALL' },
  { label: 'ACTIVE', value: 'ACTIVE' },
  { label: 'HOT', value: 'HOT' },
  { label: 'ENDED', value: 'ENDED' },
]

const endingOptions = [
  { label: 'Любое время', value: 'ALL' },
  { label: '≤ 15 минут', value: 'LT_15' },
  { label: '≤ 60 минут', value: 'LT_60' },
  { label: 'Сегодня', value: 'TODAY' },
]

const sortOptions = [
  { label: 'По времени окончания', value: 'ENDING' },
  { label: 'По цене (возр.)', value: 'PRICE_ASC' },
  { label: 'По цене (убыв.)', value: 'PRICE_DESC' },
  { label: 'По популярности', value: 'BIDS_DESC' },
]

/* Filtering + sorting */
const filtered = computed(() => {
  const query = q.value.trim().toLowerCase()
  const min = safeParseNum(priceMin.value)
  const max = safeParseNum(priceMax.value)

  const out = mockLots
    .filter((l) => {
      const st = String((l as any).status ?? 'ACTIVE')
      const cat = String((l as any).category ?? 'OTHER')

      if (status.value !== 'ALL' && st !== status.value) return false
      if (category.value !== 'ALL' && cat !== category.value) return false

      if (query) {
        const hay = `${l.id} ${l.title} ${cat} ${st}`.toLowerCase()
        if (!hay.includes(query)) return false
      }

      if (min !== null && (l.currentPrice ?? 0) < min) return false
      if (max !== null && (l.currentPrice ?? 0) > max) return false

      if (ending.value !== 'ALL') {
        const endMs = safeMs(l.endsAtIso)
        const diff = endMs - now.value
        if (endMs === 0) return false

        if (ending.value === 'LT_15' && !(diff > 0 && diff <= 15 * 60_000)) return false
        if (ending.value === 'LT_60' && !(diff > 0 && diff <= 60 * 60_000)) return false

        if (ending.value === 'TODAY') {
          const d = new Date(now.value)
          const start = new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
          const end = start + 24 * 60 * 60_000
          if (!(endMs >= start && endMs < end)) return false
        }
      }

      return true
    })
    .slice()

  out.sort((a, b) => {
    if (sort.value === 'ENDING') return safeMs(a.endsAtIso) - safeMs(b.endsAtIso)
    if (sort.value === 'PRICE_ASC') return (a.currentPrice ?? 0) - (b.currentPrice ?? 0)
    if (sort.value === 'PRICE_DESC') return (b.currentPrice ?? 0) - (a.currentPrice ?? 0)
    if (sort.value === 'BIDS_DESC') return (b.bidsCount ?? 0) - (a.bidsCount ?? 0)
    return 0
  })

  return out
})

const hotLots = computed(() => {
  return mockLots
    .filter((l) => String((l as any).status ?? '') === 'HOT' && !isEndedLot(l))
    .slice()
    .sort((a, b) => (b.bidsCount ?? 0) - (a.bidsCount ?? 0))
    .slice(0, 6)
})

function resetFilters() {
  q.value = ''
  status.value = 'ALL'
  category.value = 'ALL'
  priceMin.value = ''
  priceMax.value = ''
  ending.value = 'ALL'
  sort.value = 'ENDING'
}

/* Optional: simulate micro updates to show “real-time ready” layout (safe, no backend) */
let simTimer: number | null = null
function stopSim() {
  if (simTimer) window.clearInterval(simTimer)
  simTimer = null
}
function startSim() {
  stopSim()
  // VERY light simulation: does not mutate mockLots (keeps stable demo)
  // Here we only keep the UI ready; actual realtime is in LotPage.
}
onMounted(startSim)
onBeforeUnmount(stopSim)
</script>

<template>
  <section class="space-y-4">
    <!-- Header -->
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div>
        <h1 class="m-0 text-[18px] font-semibold tracking-[-0.2px]">Действующие лоты</h1>
        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Фильтры, сортировка и карточки, рассчитанные на частые обновления данных.
        </p>
      </div>

      <div class="aa-pill" role="status">
        <span :class="rtDotCls"></span>
        <span>Realtime:</span>
        <span class="text-white/85">{{ rtStatus }}</span>
        <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
      </div>
    </div>

    <!-- Hot lots -->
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

          <div class="mt-3 flex items-end justify-between gap-2">
            <div>
              <div class="text-xs text-[color:var(--subtle)]">Текущая цена</div>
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

    <!-- Filters -->
    <UICard padding="lg">
      <div class="flex items-center justify-between gap-2">
        <div class="text-[13px] font-semibold text-white/80">Фильтры</div>

        <div class="flex items-center gap-2">
          <button
            class="aa-pill hover:bg-white/10 transition md:hidden"
            type="button"
            @click="showFilters = !showFilters"
          >
            {{ showFilters ? 'Скрыть' : 'Показать' }}
          </button>

          <button class="aa-pill hover:bg-white/10 transition" type="button" @click="resetFilters">
            Сброс
          </button>
        </div>
      </div>

      <div class="mt-3 grid gap-3" :class="showFilters ? '' : 'hidden md:grid'">
        <div class="grid gap-3 md:grid-cols-[1.2fr_260px_260px] md:items-center">
          <UIInput v-model="q" placeholder="Поиск по названию, ID, категории…" />
          <UISelect v-model="category" :options="categoryOptions as any" />
          <UISelect v-model="status" :options="statusOptions as any" />
        </div>

        <div class="grid gap-3 md:grid-cols-[180px_180px_240px_280px] md:items-center">
          <UIInput v-model="priceMin" placeholder="Цена от" />
          <UIInput v-model="priceMax" placeholder="Цена до" />
          <UISelect v-model="ending" :options="endingOptions as any" />
          <UISelect v-model="sort" :options="sortOptions as any" />
        </div>

        <div class="text-xs text-[color:var(--subtle)]">
          В production фильтры будут уходить на сервер (пагинация, индексы), а цены/статусы обновляться через WebSocket.
        </div>
      </div>
    </UICard>

    <!-- Results -->
    <div class="flex items-center justify-between gap-2">
      <div class="text-xs text-white/60">
        Найдено: <span class="text-white/85 tabular-nums">{{ filtered.length }}</span>
      </div>
      <div class="text-xs text-white/40">
        Обновления UI: <span class="text-white/60">табличные числа, стабильная сетка, минимальный reflow</span>
      </div>
    </div>

    <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
      <RouterLink
        v-for="l in filtered"
        :key="String(l.id)"
        :to="`/lots/${l.id}`"
        class="aa-card p-4 shadow-none border-white/10 bg-white/5 hover:bg-white/8 hover:border-white/20 transition"
      >
        <!-- Image placeholder -->
        <div
          class="h-[150px] rounded-[16px] border border-white/10 bg-gradient-to-br from-white/10 to-white/5 relative overflow-hidden"
        >
          <div class="absolute -top-10 -right-10 h-40 w-40 rounded-full bg-emerald-500/12 blur-3xl"></div>
          <div class="absolute left-3 bottom-3 aa-pill">
            {{ (l as any).category ?? 'OTHER' }}
          </div>
        </div>

        <div class="mt-3 flex items-start justify-between gap-2">
          <div class="min-w-0">
            <div class="text-sm font-semibold text-white/90 truncate">{{ l.title }}</div>
            <div class="mt-1 text-xs text-white/60">ID: {{ l.id }}</div>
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

    <UICard v-if="filtered.length === 0" padding="lg">
      <div class="text-sm text-white/80">Ничего не найдено по текущим фильтрам.</div>
      <div class="mt-3">
        <UIBtn variant="outline" @click="resetFilters">Сбросить фильтры</UIBtn>
      </div>
    </UICard>
  </section>
</template>

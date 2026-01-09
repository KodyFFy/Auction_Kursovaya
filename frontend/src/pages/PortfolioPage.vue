<!-- src/pages/PortfolioPage.vue -->
<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'

import { useMoney } from '../shared/composables/useMoney'
import { useNow } from '../shared/composables/useNow'
import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'
import { useAuthSession } from '../features/auth/model/useAuthSession'

import type { Lot } from '../shared/types/auction'
import { mockLots } from '../shared/mocks/lots'

const CUR = 'РУБ' as const

type PortfolioStatus = 'ACTIVE' | 'WON' | 'LOST'

type PortfolioEntry = {
  lotId: string
  title: string
  category: string

  status: PortfolioStatus
  lotStatus: 'ACTIVE' | 'HOT' | 'ENDED'

  myBid: number
  currentPrice: number
  bidsCount: number
  endsAtIso: string

  estResale: number
  paid: boolean
  updatedAtIso: string
}

const { format } = useMoney()
const { now } = useNow()
const { status: rtStatus, latencyMs } = useRealtimeConnection()
const session = useAuthSession()

const q = ref('')
const statusFilter = ref<'ALL' | PortfolioStatus>('ALL')
const sortBy = ref<'UPDATED' | 'ENDS' | 'MYBID' | 'PNL'>('UPDATED')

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
function timeLeft(endsIso: string) {
  const endMs = safeMs(endsIso)
  if (!endMs) return '—'
  const diff = endMs - now.value
  if (diff <= 0) return '00:00:00'
  return hhmmssFromMs(diff)
}
function isEndedByTime(endsIso: string) {
  const endMs = safeMs(endsIso)
  if (!endMs) return true
  return endMs - now.value <= 0
}
function formatDateTime(iso: string) {
  const d = new Date(iso)
  return Number.isFinite(d.getTime()) ? d.toLocaleString() : '—'
}

const portfolio = computed<PortfolioEntry[]>(() => {
  const pick = (id: string) => mockLots.find((l) => String((l as any).id) === id) as Lot | undefined

  const base: Array<{ id: string; status: PortfolioStatus; paid?: boolean }> = [
    { id: 'sku-002', status: 'WON', paid: false },
    { id: 'sku-012', status: 'ACTIVE' },
    { id: 'sku-021', status: 'LOST' },
    { id: 'sku-033', status: 'ACTIVE' },
    { id: 'sku-040', status: 'WON', paid: true },
  ]

  const fallbackLots = mockLots.slice(0, 5).map((l, idx) => {
    const st: PortfolioStatus = idx === 0 ? 'ACTIVE' : idx === 1 ? 'WON' : idx === 2 ? 'LOST' : 'ACTIVE'
    return { id: String((l as any).id), status: st, paid: st === 'WON' ? idx % 2 === 0 : undefined }
  })

  const src = base.some((x) => pick(x.id)) ? base : fallbackLots

  return src
    .map((x, i) => {
      const l = pick(x.id) ?? (mockLots[i] as any)
      if (!l) return null

      const lotStatus = String((l as any).status ?? 'ACTIVE') as 'ACTIVE' | 'HOT' | 'ENDED'
      const endsAtIso = String((l as any).endsAtIso ?? new Date(Date.now() + 36e5).toISOString())

      const currentPrice = Number((l as any).currentPrice ?? 0)
      const bidsCount = Number((l as any).bidsCount ?? 0)

      const myBid =
        x.status === 'ACTIVE'
          ? Math.max(0, currentPrice - (i % 2 === 0 ? 0 : 25))
          : x.status === 'WON'
            ? Math.max(0, currentPrice)
            : Math.max(0, currentPrice - 50)

      const estResale = Math.max(currentPrice + 120, Math.round(currentPrice * 1.12))
      const updatedAtIso = new Date(Date.now() - (i + 1) * 28 * 60_000).toISOString()

      const endedByClock = isEndedByTime(endsAtIso)
      const normalizedLotStatus = endedByClock ? 'ENDED' : lotStatus

      return {
        lotId: String((l as any).id),
        title: String((l as any).title ?? 'Лот'),
        category: String((l as any).category ?? 'OTHER'),

        status: x.status,
        lotStatus: normalizedLotStatus,

        myBid,
        currentPrice,
        bidsCount,
        endsAtIso,

        estResale,
        paid: Boolean(x.paid),
        updatedAtIso,
      } satisfies PortfolioEntry
    })
    .filter(Boolean) as PortfolioEntry[]
})

function statusPillCls(s: PortfolioStatus) {
  if (s === 'ACTIVE') return 'border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90'
  if (s === 'WON') return 'border-sky-500/20 bg-sky-500/10 text-sky-200/90'
  return 'border-rose-500/20 bg-rose-500/10 text-rose-200/90'
}
function hotPillCls() {
  return 'border-amber-500/25 bg-amber-500/10 text-amber-200/90'
}
const showHotNearPortfolio = (e: PortfolioEntry) => e.status === 'WON' && e.lotStatus === 'HOT'

function calcPnL(e: PortfolioEntry) {
  if (e.status === 'ACTIVE') return e.estResale - e.currentPrice
  return e.estResale - e.myBid
}

const filtered = computed(() => {
  const qq = q.value.trim().toLowerCase()

  return portfolio.value.filter((e) => {
    const okStatus = statusFilter.value === 'ALL' ? true : e.status === statusFilter.value
    const okQ = !qq
      ? true
      : e.title.toLowerCase().includes(qq) ||
        e.lotId.toLowerCase().includes(qq) ||
        e.category.toLowerCase().includes(qq)
    return okStatus && okQ
  })
})

const sorted = computed(() => {
  const arr = [...filtered.value]
  arr.sort((a, b) => {
    if (sortBy.value === 'ENDS') return safeMs(a.endsAtIso) - safeMs(b.endsAtIso)
    if (sortBy.value === 'MYBID') return b.myBid - a.myBid
    if (sortBy.value === 'PNL') return calcPnL(b) - calcPnL(a)
    return safeMs(b.updatedAtIso) - safeMs(a.updatedAtIso)
  })
  return arr
})

const summary = computed(() => {
  const items = portfolio.value

  const active = items.filter((x) => x.status === 'ACTIVE')
  const won = items.filter((x) => x.status === 'WON')
  const lost = items.filter((x) => x.status === 'LOST')

  const locked = active.reduce((s, x) => s + x.myBid, 0)
  const potential = items.reduce((s, x) => s + Math.max(0, calcPnL(x)), 0)

  const paidCount = won.filter((x) => x.paid).length
  const unpaidCount = won.filter((x) => !x.paid).length

  return {
    activeCount: active.length,
    wonCount: won.length,
    lostCount: lost.length,
    locked,
    potential,
    paidCount,
    unpaidCount,
  }
})

const rtDotCls = computed(() => {
  if (rtStatus.value === 'online') return 'aa-dot'
  if (rtStatus.value === 'connecting') return 'aa-dot aa-dot-warn'
  return 'aa-dot aa-dot-off'
})
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div class="min-w-0">
        <div class="text-xs text-white/50">
          <RouterLink to="/cabinet" class="text-white/60 hover:text-white/85 underline underline-offset-4">Кабинет</RouterLink>
          <span class="text-white/35"> / </span>
          <span class="text-white/70">Портфель</span>
        </div>

        <h1 class="m-0 mt-1 text-[18px] font-semibold tracking-[-0.2px]">
          Мой портфель
        </h1>

        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Лоты, в которых ты участвуешь или участвовал: статусы, финансовая сводка и быстрые действия.
        </p>
      </div>

      <div class="aa-pill" role="status">
        <span :class="rtDotCls"></span>
        <span>Realtime:</span>
        <span class="text-white/85">{{ rtStatus }}</span>
        <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
      </div>
    </div>

    <div class="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Активных участий</div>
        <div class="mt-1 text-[18px] font-semibold tabular-nums text-white/90">{{ summary.activeCount }}</div>
        <div class="mt-2 text-xs text-white/55">
          Заблокировано (demo): <span class="text-white/70">{{ format(summary.locked, CUR) }}</span>
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Выиграно</div>
        <div class="mt-1 text-[18px] font-semibold tabular-nums text-white/90">{{ summary.wonCount }}</div>
        <div class="mt-2 text-xs text-white/55">
          Не оплачено: <span class="text-white/70">{{ summary.unpaidCount }}</span> · Оплачено:
          <span class="text-white/70">{{ summary.paidCount }}</span>
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Проиграно</div>
        <div class="mt-1 text-[18px] font-semibold tabular-nums text-white/90">{{ summary.lostCount }}</div>
        <div class="mt-2 text-xs text-white/55">
          Аналитика: потери по комиссии/логистике (в production).
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Потенциальная прибыль (demo)</div>
        <div class="mt-1 text-[18px] font-semibold tabular-nums text-emerald-200/90">
          {{ format(summary.potential, CUR) }}
        </div>
        <div class="mt-2 text-xs text-white/55">
          Оценка основана на demo “estResale”.
        </div>
      </UICard>
    </div>

    <UICard padding="lg">
      <div class="flex items-center justify-between gap-3 flex-wrap">
        <div class="text-[13px] font-semibold text-white/80">
          Список участий
          <span class="text-white/45 font-normal">· {{ sorted.length }}</span>
        </div>

        <div class="text-xs text-white/60">
          Пользователь: <span class="text-white/80">{{ session.user.value?.email ?? 'demo' }}</span>
        </div>
      </div>

      <div class="mt-3 grid gap-3 md:grid-cols-[1fr_220px_220px]">
        <div>
          <div class="text-xs text-[color:var(--subtle)]">Поиск</div>
          <div class="mt-2">
            <UIInput v-model="q" placeholder="Название, ID или категория…" />
          </div>
        </div>

        <div>
          <div class="text-xs text-[color:var(--subtle)]">Статус</div>
          <div class="mt-2">
            <select
              v-model="statusFilter"
              class="w-full rounded-[14px] border border-white/10 bg-white/5 px-3 py-[11px] text-sm text-white/80 outline-none focus:border-white/20"
            >
              <option value="ALL">Все</option>
              <option value="ACTIVE">Активен</option>
              <option value="WON">Выигран</option>
              <option value="LOST">Проигран</option>
            </select>
          </div>
        </div>

        <div>
          <div class="text-xs text-[color:var(--subtle)]">Сортировка</div>
          <div class="mt-2">
            <select
              v-model="sortBy"
              class="w-full rounded-[14px] border border-white/10 bg-white/5 px-3 py-[11px] text-sm text-white/80 outline-none focus:border-white/20"
            >
              <option value="UPDATED">По обновлению</option>
              <option value="ENDS">По окончанию</option>
              <option value="MYBID">По моей ставке</option>
              <option value="PNL">По PnL (demo)</option>
            </select>
          </div>
        </div>
      </div>

      <div class="mt-3 text-xs text-[color:var(--subtle)]">
        Примечание: данные демо. В production список формируется из твоих ставок/событий и обновляется через WebSocket.
      </div>
    </UICard>

    <!-- Desktop table -->
    <UICard padding="lg" class="hidden md:block">
      <div class="overflow-hidden rounded-[16px] border border-white/10">
        <div class="grid grid-cols-[2.4fr_150px_130px_130px_120px_120px_170px] bg-white/5 text-xs text-white/60 px-3 py-2">
          <div>Лот</div>
          <div class="text-center">Портфель</div>
          <div class="text-center">Моя ставка</div>
          <div class="text-center">Текущая</div>
          <div class="text-center">PnL</div>
          <div class="text-center">До конца</div>
          <div class="text-right">Действия</div>
        </div>

        <div v-if="sorted.length === 0" class="px-3 py-6 text-sm text-white/70">
          Ничего не найдено. Попробуй изменить фильтры.
        </div>

        <div
          v-for="e in sorted"
          :key="e.lotId"
          class="grid grid-cols-[2.4fr_150px_130px_130px_120px_120px_170px] px-3 py-3 text-sm border-t border-white/10 items-center"
        >
          <div class="min-w-0">
            <RouterLink
              :to="`/lots/${e.lotId}`"
              class="block text-white/85 font-semibold hover:text-white transition whitespace-normal break-words leading-snug"
            >
              {{ e.title }}
            </RouterLink>

            <div class="mt-1 text-xs text-[color:var(--muted)] truncate">
              {{ e.category }} · ID: {{ e.lotId }} · обновлено: {{ formatDateTime(e.updatedAtIso) }}
            </div>
          </div>

          <!-- centered -->
          <div class="text-center">
            <div class="flex items-center justify-center gap-2 flex-wrap">
              <span class="aa-pill text-xs" :class="statusPillCls(e.status)">
                {{ e.status }}
              </span>
              <span v-if="showHotNearPortfolio(e)" class="aa-pill text-xs" :class="hotPillCls()">HOT</span>
            </div>
          </div>

          <div class="text-center font-semibold tabular-nums text-white/90">
            {{ format(e.myBid, CUR) }}
          </div>

          <div class="text-center font-semibold tabular-nums text-white/85">
            {{ format(e.currentPrice, CUR) }}
          </div>

          <div
            class="text-center font-semibold tabular-nums"
            :class="calcPnL(e) >= 0 ? 'text-emerald-200/90' : 'text-rose-200/90'"
          >
            {{ format(calcPnL(e), CUR) }}
          </div>

          <div class="text-center tabular-nums text-white/70">
            {{ e.status === 'ACTIVE' ? timeLeft(e.endsAtIso) : '—' }}
          </div>

          <div class="text-right flex justify-end gap-2">
            <RouterLink :to="`/lots/${e.lotId}`" class="aa-pill hover:bg-white/10 transition">
              Открыть
            </RouterLink>

            <RouterLink
              v-if="e.status === 'WON' && !e.paid"
              :to="`/payment/${e.lotId}`"
              class="aa-pill border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90 hover:bg-emerald-500/15 transition"
            >
              Оплатить
            </RouterLink>

            <span
              v-if="e.status === 'WON' && e.paid"
              class="aa-pill border-white/10 bg-white/5 text-white/60"
            >
              Оплачено
            </span>
          </div>
        </div>
      </div>
    </UICard>

    <!-- Mobile cards -->
    <div class="grid gap-3 md:hidden">
      <UICard v-if="sorted.length === 0" padding="lg">
        <div class="text-sm text-white/70">Ничего не найдено. Попробуй изменить фильтры.</div>
      </UICard>

      <UICard v-for="e in sorted" :key="`m-${e.lotId}`" padding="lg">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <RouterLink
              :to="`/lots/${e.lotId}`"
              class="block text-white/85 font-semibold hover:text-white transition whitespace-normal break-words leading-snug"
            >
              {{ e.title }}
            </RouterLink>

            <div class="mt-1 text-xs text-[color:var(--muted)] truncate">
              {{ e.category }} · ID: {{ e.lotId }}
            </div>
          </div>

          <div class="flex flex-col items-end gap-2">
            <span class="aa-pill text-xs" :class="statusPillCls(e.status)">{{ e.status }}</span>
            <span v-if="showHotNearPortfolio(e)" class="aa-pill text-xs" :class="hotPillCls()">HOT</span>
          </div>
        </div>

        <div class="mt-3 grid grid-cols-2 gap-3">
          <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
            <div class="text-xs text-[color:var(--subtle)]">Моя ставка</div>
            <div class="mt-1 text-sm font-semibold tabular-nums text-white/90">{{ format(e.myBid, CUR) }}</div>
          </div>

          <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
            <div class="text-xs text-[color:var(--subtle)]">Текущая</div>
            <div class="mt-1 text-sm font-semibold tabular-nums text-white/85">{{ format(e.currentPrice, CUR) }}</div>
          </div>

          <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
            <div class="text-xs text-[color:var(--subtle)]">PnL (demo)</div>
            <div
              class="mt-1 text-sm font-semibold tabular-nums"
              :class="calcPnL(e) >= 0 ? 'text-emerald-200/90' : 'text-rose-200/90'"
            >
              {{ format(calcPnL(e), CUR) }}
            </div>
          </div>

          <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
            <div class="text-xs text-[color:var(--subtle)]">До конца</div>
            <div class="mt-1 text-sm font-semibold tabular-nums text-white/80">
              {{ e.status === 'ACTIVE' ? timeLeft(e.endsAtIso) : '—' }}
            </div>
          </div>
        </div>

        <div class="mt-3 flex gap-2">
          <RouterLink class="aa-pill flex-1 text-center hover:bg-white/10 transition" :to="`/lots/${e.lotId}`">Открыть</RouterLink>
          <RouterLink
            v-if="e.status === 'WON' && !e.paid"
            class="aa-pill flex-1 text-center border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90 hover:bg-emerald-500/15 transition"
            :to="`/payment/${e.lotId}`"
          >
            Оплатить
          </RouterLink>
          <UIBtn v-else variant="ghost" block disabled>—</UIBtn>
        </div>
      </UICard>
    </div>
  </section>
</template>

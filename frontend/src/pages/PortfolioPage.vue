<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'

import { useMoney } from '../shared/composables/useMoney'
import { useNow } from '../shared/composables/useNow'
import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'
import { useAuthSession } from '../features/auth/model/useAuthSession'

import { apiGetPortfolio } from '../shared/api/portfolio'
import { ApiError } from '../shared/api/http'
import type { PortfolioEntry, PortfolioStatus } from '../shared/types/portfolio'

const FALLBACK_CUR = 'РУБ'

const { format } = useMoney()
const { now } = useNow()
const { status: rtStatus, latencyMs } = useRealtimeConnection()
const session = useAuthSession()

const loading = ref(false)
const errorText = ref<string | null>(null)

const rawItems = ref<PortfolioEntry[]>([])

const q = ref('')
const statusFilter = ref<'ALL' | PortfolioStatus>('ALL')
const sortBy = ref<'UPDATED' | 'ENDS' | 'MYBID' | 'PNL'>('UPDATED')

function safeMs(iso: string): number {
  const ms = Date.parse(String(iso || ''))
  return Number.isFinite(ms) ? ms : 0
}

function isEndedByClock(endsAtIso: string) {
  const endMs = safeMs(endsAtIso)
  if (!endMs) return false
  return endMs - now.value <= 0
}

function normalizeLotStatus(e: PortfolioEntry): PortfolioEntry {
  const st = String(e.lotStatus || 'ACTIVE') as PortfolioEntry['lotStatus']
  const ended = isEndedByClock(e.endsAtIso)
  const lotStatus = ended ? 'ENDED' : st === 'HOT' || st === 'ENDED' ? st : 'ACTIVE'
  return {
    ...e,
    lotStatus,
    currency: String(e.currency || FALLBACK_CUR),
    myBid: Number(e.myBid || 0),
    currentPrice: Number(e.currentPrice || 0),
    bidsCount: Number(e.bidsCount || 0),
    estResale: Number(e.estResale || 0),
    paid: Boolean(e.paid),
    endsAtIso: String(e.endsAtIso || ''),
    updatedAtIso: String(e.updatedAtIso || ''),
    title: String(e.title || ''),
    lotId: String(e.lotId || ''),
    category: String(e.category || 'OTHER'),
    status: (String(e.status || 'ACTIVE') as any) satisfies PortfolioStatus,
  }
}

function statusPillCls(s: PortfolioStatus) {
  if (s === 'ACTIVE') return 'border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90'
  if (s === 'WON') return 'border-sky-500/20 bg-sky-500/10 text-sky-200/90'
  return 'border-rose-500/20 bg-rose-500/10 text-rose-200/90'
}

function calcPnL(e: PortfolioEntry) {
  // Делаем PnL стабильным и предсказуемым:
  // - ACTIVE: оцениваем потенциал относительно текущей цены
  // - WON/LOST: относительно своей ставки
  if (e.status === 'ACTIVE') return e.estResale - e.currentPrice
  return e.estResale - e.myBid
}

async function loadPortfolio() {
  loading.value = true
  errorText.value = null
  try {
    const list = await apiGetPortfolio()
    rawItems.value = Array.isArray(list) ? list.map(normalizeLotStatus) : []
  } catch (e) {
    rawItems.value = []
    if (e instanceof ApiError) {
      // 401 тут самый частый кейс (не залогинен / нет токена)
      errorText.value = e.message
    } else {
      errorText.value = 'Не удалось загрузить портфель.'
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadPortfolio()
})

const portfolio = computed(() => rawItems.value)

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

      <div class="flex items-center gap-2 flex-wrap justify-end">
        <button
          type="button"
          class="aa-pill hover:bg-white/10 transition"
          :disabled="loading"
          @click="loadPortfolio"
        >
          <span v-if="!loading">Обновить</span>
          <span v-else>Загрузка…</span>
        </button>

        <div class="aa-pill" role="status">
          <span :class="rtDotCls"></span>
          <span>Realtime:</span>
          <span class="text-white/85">{{ rtStatus }}</span>
          <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
        </div>
      </div>
    </div>

    <div class="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
      <UICard padding="lg">
        <div class="text-xs text-[color:var(--subtle)]">Активных участий</div>
        <div class="mt-1 text-[18px] font-semibold tabular-nums text-white/90">{{ summary.activeCount }}</div>
        <div class="mt-2 text-xs text-white/55">
          Заблокировано (demo): <span class="text-white/70">{{ format(summary.locked, FALLBACK_CUR) }}</span>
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
          {{ format(summary.potential, FALLBACK_CUR) }}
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

      <div v-if="errorText" class="mt-3 rounded-[16px] border border-rose-500/20 bg-rose-500/10 px-4 py-3">
        <div class="text-sm text-rose-200/90 font-semibold">Ошибка</div>
        <div class="mt-1 text-sm text-rose-200/80">{{ errorText }}</div>

        <div class="mt-3 flex gap-2 flex-wrap">
          <RouterLink
            v-if="String(errorText).toLowerCase().includes('token') || String(errorText).toLowerCase().includes('bearer')"
            to="/auth/login"
            class="aa-pill hover:bg-white/10 transition"
          >
            Войти
          </RouterLink>

          <button type="button" class="aa-pill hover:bg-white/10 transition" @click="loadPortfolio">
            Повторить
          </button>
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
              <option value="MYBID">По ставке</option>
              <option value="PNL">По PnL</option>
            </select>
          </div>
        </div>
      </div>

      <div class="mt-4 overflow-hidden rounded-[16px] border border-white/10">
        <div class="grid grid-cols-[2fr_140px_140px_130px_140px_120px] bg-white/5 text-xs text-white/60 px-3 py-2">
          <div>Статус | Портфель</div>
          <div class="text-center">Моя ставка</div>
          <div class="text-center">Текущая</div>
          <div class="text-center">PnL</div>
          <div class="text-center">До конца</div>
          <div class="text-right">Действия</div>
        </div>

        <div class="max-h-[520px] overflow-auto">
          <div v-if="loading" class="px-3 py-5 text-sm text-white/70">
            Загрузка портфеля…
          </div>

          <div v-else-if="sorted.length === 0" class="px-3 py-5 text-sm text-white/70">
            Портфель пуст. Сделай ставку в любом лоте — и он появится здесь.
          </div>

          <div
            v-else
            v-for="e in sorted"
            :key="e.lotId"
            class="grid grid-cols-[2fr_140px_140px_130px_140px_120px] px-3 py-3 text-sm border-t border-white/10 items-center"
          >
            <!-- Portfolio column -->
            <div class="min-w-0">
              <div class="flex items-center gap-2">
                <span class="aa-pill text-xs" :class="statusPillCls(e.status)">
                  {{ e.status }}
                </span>

                <RouterLink
                  :to="`/lots/${e.lotId}`"
                  class="min-w-0 text-white/90 font-semibold hover:text-white/100 transition"
                >
                  <span class="block truncate max-w-[520px] lg:max-w-[680px] text-wrap">
                    {{ e.title }}
                  </span>
                </RouterLink>
              </div>

              <div class="mt-1 text-xs text-[color:var(--muted)] truncate">
                {{ e.category }} · ID: {{ e.lotId }} · updated: {{ new Date(e.updatedAtIso).toLocaleString() }}
              </div>
            </div>

            <!-- My bid -->
            <div class="text-center font-semibold tabular-nums text-white/90">
              {{ format(e.myBid, e.currency || FALLBACK_CUR) }}
            </div>

            <!-- Current -->
            <div class="text-center font-semibold tabular-nums text-white/80">
              {{ format(e.currentPrice, e.currency || FALLBACK_CUR) }}
            </div>

            <!-- PnL -->
            <div
              class="text-center font-semibold tabular-nums"
              :class="calcPnL(e) >= 0 ? 'text-emerald-200/90' : 'text-rose-200/90'"
            >
              {{ format(calcPnL(e), e.currency || FALLBACK_CUR) }}
            </div>

            <!-- Time left / ended -->
            <div class="text-center text-xs text-white/70 tabular-nums">
              <span v-if="e.lotStatus === 'ENDED'">ENDED</span>
              <span v-else>
                {{ e.endsAtIso ? new Date(e.endsAtIso).toLocaleString() : '—' }}
              </span>
            </div>

            <!-- Actions -->
            <div class="text-right">
              <!-- Если paid=true — показываем “Оплачено” -->
              <RouterLink
                v-if="e.paid"
                :to="`/lots/${e.lotId}`"
                class="aa-pill border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90 hover:bg-emerald-500/15 transition"
              >
                Оплачено
              </RouterLink>

              <!-- Если выигран и не оплачен — “Оплатить” -->
              <RouterLink
                v-else-if="e.status === 'WON'"
                :to="`/payment/${e.lotId}`"
                class="aa-pill hover:bg-white/10 transition"
              >
                Оплатить
              </RouterLink>

              <!-- Иначе — “Открыть” -->
              <RouterLink
                v-else
                :to="`/lots/${e.lotId}`"
                class="aa-pill hover:bg-white/10 transition"
              >
                Открыть
              </RouterLink>
            </div>
          </div>
        </div>
      </div>

      <div class="mt-3 text-xs text-white/50">
        Источник данных: backend `/api/v1/portfolio` (вместо моков). Если видишь “Missing bearer token” — залогинься, чтобы появился `acuity:token`.
      </div>
    </UICard>
  </section>
</template>

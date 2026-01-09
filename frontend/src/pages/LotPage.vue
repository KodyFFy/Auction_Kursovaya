<!-- src/pages/LotPage.vue -->
<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import type { Lot } from '../shared/types/auction'
import { mockLots } from '../shared/mocks/lots'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'
import UIBadge from '../shared/ui/UIBadge.vue'

import { useMoney } from '../shared/composables/useMoney'
import { useNow } from '../shared/composables/useNow'
import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'
import { useAuthSession } from '../features/auth/model/useAuthSession'

type BidRow = {
  id: string
  atIso: string
  bidder: string
  amount: number
  isMe: boolean
}

type Notice = {
  id: string
  tone: 'ok' | 'warn' | 'danger'
  text: string
}

const route = useRoute()
const { format } = useMoney()
const { now } = useNow()
const { status: rtStatus, latencyMs } = useRealtimeConnection()
const session = useAuthSession()

const lot = ref<Lot | null>(null)
const lotStatus = ref<'ACTIVE' | 'HOT' | 'ENDED'>('ACTIVE')

const gallery = ref<string[]>([])
const activeImg = ref(0)

const bids = ref<BidRow[]>([])
const notices = ref<Notice[]>([])

const bidAmount = ref('')

/** Extra UI-only controls (demo) */
const notifyOutbid = ref(true)
const autoBidMax = ref('') // demo input
const demoAvailable = ref(12_000) // demo "balance"
const demoLotLimit = ref(25_000) // demo "limit"

let simTimer: number | null = null

function pushNotice(tone: Notice['tone'], text: string) {
  const id = `${Date.now()}-${Math.random().toString(16).slice(2)}`
  notices.value.unshift({ id, tone, text })
  if (tone !== 'danger') {
    window.setTimeout(() => {
      notices.value = notices.value.filter((n) => n.id !== id)
    }, 4500)
  }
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

const isEnded = computed(() => {
  if (!lot.value) return true
  const st = String((lot.value as any).status ?? lotStatus.value)
  if (st === 'ENDED') return true
  const endMs = safeMs(lot.value.endsAtIso)
  if (!endMs) return true
  return endMs - now.value <= 0
})

const timeLeft = computed(() => {
  if (!lot.value) return '—'
  const endMs = safeMs(lot.value.endsAtIso)
  if (!endMs) return '—'
  const diff = endMs - now.value
  if (diff <= 0) return '00:00:00'
  return hhmmssFromMs(diff)
})

const timeTone = computed(() => {
  if (!lot.value) return 'text-white/70'
  if (isEnded.value) return 'text-rose-200/90'
  const diff = safeMs(lot.value.endsAtIso) - now.value
  if (diff <= 15 * 60_000) return 'text-amber-200/90'
  return 'text-white/70'
})

const currency = computed(() => (lot.value as any)?.currency ?? 'USD')

const currentPrice = computed(() => lot.value?.currentPrice ?? 0)
const bidsCount = computed(() => lot.value?.bidsCount ?? bids.value.length)

const minIncrement = computed(() => {
  const base = currentPrice.value || 0
  if (base < 100) return 5
  if (base < 1000) return 10
  if (base < 10_000) return 25
  return 50
})

const minNextBid = computed(() => (currentPrice.value || 0) + minIncrement.value)

const bidHint = computed(() => {
  if (!lot.value) return ''
  if (isEnded.value) return 'Аукцион завершён. Ставки недоступны.'
  return `Минимальная следующая ставка: ${format(minNextBid.value, currency.value)}`
})

const rtDotCls = computed(() => {
  if (rtStatus.value === 'online') return 'aa-dot'
  if (rtStatus.value === 'connecting') return 'aa-dot aa-dot-warn'
  return 'aa-dot aa-dot-off'
})

const lastBid = computed(() => {
  if (!bids.value.length) return null
  return bids.value[bids.value.length - 1]
})

const myLastBid = computed(() => {
  for (let i = bids.value.length - 1; i >= 0; i--) {
    if (bids.value[i]?.isMe) return bids.value[i]
  }
  return null
})

const isLeading = computed(() => {
  if (!lastBid.value) return false
  return !!lastBid.value.isMe
})

const myStateLabel = computed(() => {
  if (isEnded.value) return 'Аукцион завершён'
  if (!myLastBid.value) return 'Ты ещё не делал ставку'
  return isLeading.value ? 'Ты лидируешь' : 'Тебя перебили'
})

const myStateTone = computed(() => {
  if (isEnded.value) return 'text-rose-200/90'
  if (!myLastBid.value) return 'text-white/80'
  return isLeading.value ? 'text-emerald-200/90' : 'text-amber-200/90'
})

function resetState() {
  lot.value = null
  lotStatus.value = 'ACTIVE'
  gallery.value = []
  activeImg.value = 0
  bids.value = []
  bidAmount.value = ''
  notices.value = []
  autoBidMax.value = ''
  notifyOutbid.value = true
}

function buildDemoGallery(l: Lot) {
  const imgs = (l as any)?.images
  if (Array.isArray(imgs) && imgs.length) {
    gallery.value = imgs.map(String)
  } else {
    gallery.value = ['demo-1', 'demo-2', 'demo-3', 'demo-4']
  }
  activeImg.value = 0
}

function seedDemoBids(l: Lot) {
  const base = l.currentPrice ?? 0
  const n = Math.max(6, Math.min(14, l.bidsCount ?? 8))
  const out: BidRow[] = []

  for (let i = 0; i < n; i++) {
    const t = new Date(Date.now() - (n - i) * 70_000).toISOString()
    const amount = Math.max(1, base - (n - i) * minIncrement.value + (i % 3) * 2)
    out.push({
      id: `seed-${l.id}-${i}`,
      atIso: t,
      bidder: i % 4 === 0 ? 'Bidder#A1' : i % 4 === 1 ? 'Bidder#B7' : i % 4 === 2 ? 'Bidder#C3' : 'Bidder#D9',
      amount,
      isMe: false,
    })
  }

  bids.value = out
}

function safeParseNum(v: string): number | null {
  const t = v.trim()
  if (!t) return null
  const n = Number.parseFloat(t.replace(',', '.'))
  return Number.isFinite(n) ? n : null
}

function setQuickBid(mult: number) {
  if (!lot.value || isEnded.value) return
  const v = Math.ceil(minNextBid.value * mult)
  bidAmount.value = String(v)
}

function placeBid() {
  if (!lot.value) return
  if (isEnded.value) {
    pushNotice('danger', 'Аукцион завершён. Нельзя сделать ставку.')
    return
  }

  const v = safeParseNum(bidAmount.value)
  if (v === null) {
    pushNotice('danger', 'Укажи сумму ставки числом.')
    return
  }
  if (v < minNextBid.value) {
    pushNotice('danger', `Ставка слишком маленькая. Нужно минимум ${format(minNextBid.value, currency.value)}.`)
    return
  }

  // demo check: "available"
  if (v > demoLotLimit.value) {
    pushNotice('danger', 'Превышен лимит на лот (demo).')
    return
  }
  if (v > demoAvailable.value) {
    pushNotice('danger', 'Недостаточно средств (demo).')
    return
  }

  const me = session.user.value?.email ? `you (${session.user.value.email})` : 'you'
  const row: BidRow = {
    id: `me-${Date.now()}`,
    atIso: new Date().toISOString(),
    bidder: me,
    amount: v,
    isMe: true,
  }

  bids.value = [...bids.value, row]
  lot.value = {
    ...lot.value,
    currentPrice: v,
    bidsCount: (lot.value.bidsCount ?? bids.value.length) + 1,
  }

  bidAmount.value = ''
  pushNotice('ok', 'Ставка принята (demo).')
}

function maybeAutoBidOnOutbid(nextPrice: number) {
  const max = safeParseNum(autoBidMax.value)
  if (max === null) return
  if (isEnded.value) return
  if (nextPrice >= max) return

  // В демо не делаем реального авто-биддинга (чтобы не “ломать” UX),
  // но показываем подсказку, что автоставка настроена и может сработать.
  pushNotice('ok', 'Автоставка активна (demo): при перебитии платформа может повысить твою ставку до заданного максимума.')
}

function simulateRealtime() {
  if (!lot.value) return
  if (isEnded.value) return

  const last = bids.value[bids.value.length - 1]
  const lastWasMe = !!last?.isMe
  const rand = Math.random()

  if (rand < 0.55) {
    const inc = minIncrement.value + (Math.random() < 0.35 ? minIncrement.value : 0)
    const next = Math.max(minNextBid.value, currentPrice.value + inc)

    const row: BidRow = {
      id: `rt-${Date.now()}`,
      atIso: new Date().toISOString(),
      bidder: `Bidder#${Math.floor(10 + Math.random() * 89)}`,
      amount: next,
      isMe: false,
    }

    bids.value = [...bids.value, row]
    lot.value = {
      ...lot.value,
      currentPrice: next,
      bidsCount: (lot.value.bidsCount ?? bids.value.length) + 1,
    }

    if (lastWasMe && notifyOutbid.value) {
      pushNotice('warn', 'Твою ставку перебили. Сделай новую ставку, чтобы вернуть лидерство.')
      maybeAutoBidOnOutbid(next)
    }
  }
}

function stopSim() {
  if (simTimer) window.clearInterval(simTimer)
  simTimer = null
}

function startSim() {
  stopSim()
  simTimer = window.setInterval(() => {
    simulateRealtime()
  }, 3800)
}

function loadLotById(idRaw: unknown) {
  resetState()
  const id = String(idRaw ?? '').trim()
  const found = mockLots.find((l) => String(l.id) === id) ?? null
  if (!found) {
    lot.value = null
    return
  }

  lot.value = { ...found }

  const st = String((found as any).status ?? 'ACTIVE')
  lotStatus.value = st === 'HOT' || st === 'ENDED' ? (st as any) : 'ACTIVE'

  buildDemoGallery(found)
  seedDemoBids(found)

  if ((lot.value as any).bidsCount == null) {
    lot.value = { ...lot.value, bidsCount: bids.value.length }
  }

  startSim()
}

function formatDateTime(iso: string) {
  const d = new Date(iso)
  return Number.isFinite(d.getTime()) ? d.toLocaleString() : '—'
}

onMounted(() => {
  loadLotById(route.params.id)
})

watch(
  () => route.params.id,
  (id) => {
    loadLotById(id)
  }
)

onBeforeUnmount(() => {
  stopSim()
})
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div class="min-w-0">
        <div class="text-xs text-white/50">
          <RouterLink to="/lots" class="text-white/60 hover:text-white/85 underline underline-offset-4">Лоты</RouterLink>
          <span class="text-white/35"> / </span>
          <span class="text-white/70">Лот</span>
        </div>

        <h1 class="m-0 mt-1 text-[18px] font-semibold tracking-[-0.2px] truncate">
          {{ lot?.title ?? 'Лот не найден' }}
        </h1>

        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Детали лота, таймер, история ставок и интерфейс для real-time аукциона.
        </p>
      </div>

      <div class="aa-pill" role="status">
        <span :class="rtDotCls"></span>
        <span>Realtime:</span>
        <span class="text-white/85">{{ rtStatus }}</span>
        <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
      </div>
    </div>

    <UICard v-if="!lot" padding="lg">
      <div class="text-sm text-white/85 font-semibold">Лот не найден</div>
      <div class="mt-2 text-sm text-white/60">
        Возможно, ID неверный или данные ещё не загружены (demo).
      </div>
      <div class="mt-4">
        <RouterLink
          to="/lots"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
        >
          Вернуться к списку лотов →
        </RouterLink>
      </div>
    </UICard>

    <template v-else>
      <div v-if="notices.length" class="space-y-2">
        <div
          v-for="n in notices.slice(0, 3)"
          :key="n.id"
          class="rounded-[14px] border px-3 py-2 text-sm"
          :class="n.tone === 'ok'
            ? 'border-emerald-500/25 bg-emerald-500/10 text-emerald-200/90'
            : n.tone === 'warn'
              ? 'border-amber-500/25 bg-amber-500/10 text-amber-200/90'
              : 'border-rose-500/25 bg-rose-500/10 text-rose-200/90'"
        >
          {{ n.text }}
        </div>
      </div>

      <div class="grid gap-4 lg:grid-cols-[1.05fr_0.95fr] lg:items-stretch">
        <!-- Left -->
        <div class="h-full">
          <UICard padding="lg" class="h-full">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="text-xs text-white/60">
                  {{ (lot as any).category ?? 'OTHER' }} · ID: {{ lot.id }}
                </div>
                <div class="mt-1 text-sm font-semibold text-white/90 truncate">
                  {{ lot.title }}
                </div>
              </div>

              <UIBadge :status="isEnded ? 'ENDED' : String((lot as any).status ?? lotStatus)" />
            </div>

            <div class="mt-4 grid gap-3 lg:grid-cols-[1fr_180px]">
              <div class="relative overflow-hidden rounded-[18px] border border-white/10 bg-gradient-to-br from-white/10 to-white/5 h-[260px]">
                <div class="absolute -top-10 -right-10 h-40 w-40 rounded-full bg-emerald-500/12 blur-3xl"></div>
                <div class="absolute left-3 bottom-3 aa-pill">
                  {{ Array.isArray((lot as any).images) ? `Фото ${activeImg + 1}/${gallery.length}` : 'Демо-изображение' }}
                </div>
                <div class="absolute inset-0 grid place-items-center text-white/35 text-sm">
                  <span v-if="Array.isArray((lot as any).images)">Image placeholder</span>
                  <span v-else>Preview</span>
                </div>
              </div>

              <div class="grid grid-cols-4 lg:grid-cols-1 gap-2">
                <button
                  v-for="(_, idx) in gallery"
                  :key="`thumb-${idx}`"
                  type="button"
                  class="rounded-[14px] border bg-white/5 hover:bg-white/10 transition overflow-hidden h-[60px]"
                  :class="idx === activeImg ? 'border-white/25' : 'border-white/10'"
                  @click="activeImg = idx"
                >
                  <div class="h-full w-full bg-gradient-to-br from-white/10 to-white/5 grid place-items-center text-xs text-white/40">
                    {{ idx + 1 }}
                  </div>
                </button>
              </div>
            </div>

            <div class="mt-4 grid gap-3 md:grid-cols-3">
              <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
                <div class="text-xs text-[color:var(--subtle)]">Текущая цена</div>
                <div class="mt-1 text-[18px] font-semibold tabular-nums text-white/90">
                  {{ format(currentPrice, currency) }}
                </div>
              </div>

              <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
                <div class="text-xs text-[color:var(--subtle)]">До конца</div>
                <div class="mt-1 text-[18px] font-semibold tabular-nums" :class="timeTone">
                  {{ timeLeft }}
                </div>
              </div>

              <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
                <div class="text-xs text-[color:var(--subtle)]">Ставок</div>
                <div class="mt-1 text-[18px] font-semibold tabular-nums text-white/90">
                  {{ bidsCount }}
                </div>
              </div>
            </div>

            <div class="mt-4">
              <div class="text-[13px] font-semibold text-white/80">Описание</div>
              <div class="mt-2 text-[14px] leading-relaxed text-white/75">
                Это демонстрационная карточка лота. В production здесь будут характеристики, документы, условия доставки/оплаты и история событий.
              </div>
              <div class="mt-2 text-[14px] leading-relaxed text-white/65">
                UI подготовлен под частые обновления: фиксированные блоки, табличные числа, предсказуемые размеры карточек и минимальные “скачки” при обновлении цены/ставок.
              </div>
              <div class="mt-2 text-xs text-[color:var(--subtle)]">
                Окончание: <span class="text-white/70">{{ formatDateTime(lot.endsAtIso) }}</span>
              </div>
            </div>
          </UICard>
        </div>

        <!-- Right -->
        <div class="h-full">
          <UICard padding="lg" class="h-full flex flex-col">
            <div class="flex items-center justify-between gap-2">
              <div class="text-[13px] font-semibold text-white/80">Сделать ставку</div>
              <span class="aa-badge">live ui</span>
            </div>

            <!-- My state -->
            <div class="mt-3 aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <div class="text-xs text-[color:var(--subtle)]">Твоё состояние</div>
                  <div class="mt-1 text-sm font-semibold" :class="myStateTone">{{ myStateLabel }}</div>
                </div>

                <div class="text-right">
                  <div class="text-xs text-[color:var(--subtle)]">Последняя ставка</div>
                  <div class="mt-1 text-sm font-semibold tabular-nums text-white/85">
                    {{ lastBid ? format(lastBid.amount, currency) : '—' }}
                  </div>
                </div>
              </div>

              <div class="mt-3 grid grid-cols-2 gap-3">
                <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
                  <div class="text-xs text-[color:var(--subtle)]">Твоя ставка</div>
                  <div class="mt-1 text-sm font-semibold tabular-nums" :class="myLastBid ? 'text-white/90' : 'text-white/50'">
                    {{ myLastBid ? format(myLastBid.amount, currency) : '—' }}
                  </div>
                </div>

                <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
                  <div class="text-xs text-[color:var(--subtle)]">Статус</div>
                  <div class="mt-1 text-sm font-semibold" :class="isEnded ? 'text-rose-200/90' : 'text-white/85'">
                    {{ isEnded ? 'ENDED' : String((lot as any).status ?? lotStatus) }}
                  </div>
                </div>
              </div>

              <label class="mt-3 flex items-center gap-2 text-xs text-white/70 select-none">
                <input v-model="notifyOutbid" type="checkbox" class="accent-emerald-500" />
                Уведомлять о перебитии ставки
              </label>
            </div>

            <!-- Bid form -->
            <div class="mt-3 aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="flex items-start justify-between gap-2">
                <div>
                  <div class="text-xs text-[color:var(--subtle)]">Следующая ставка (min)</div>
                  <div class="mt-1 text-sm font-semibold tabular-nums text-white/90">
                    {{ format(minNextBid, currency) }}
                  </div>
                </div>

                <div class="text-right">
                  <div class="text-xs text-[color:var(--subtle)]">Шаг</div>
                  <div class="mt-1 text-sm font-semibold tabular-nums text-white/85">
                    {{ format(minIncrement, currency) }}
                  </div>
                </div>
              </div>

              <div class="mt-3 space-y-2">
                <div class="text-xs text-[color:var(--subtle)]">Сумма ставки</div>
                <UIInput v-model="bidAmount" :placeholder="String(minNextBid)" :disabled="isEnded" />

                <div class="text-xs text-[color:var(--subtle)]">
                  {{ bidHint }}
                </div>

                <div class="grid grid-cols-3 gap-2 pt-1">
                  <button type="button" class="aa-pill hover:bg-white/10 transition" :disabled="isEnded" @click="setQuickBid(1.0)">
                    min
                  </button>
                  <button type="button" class="aa-pill hover:bg-white/10 transition" :disabled="isEnded" @click="setQuickBid(1.05)">
                    +5%
                  </button>
                  <button type="button" class="aa-pill hover:bg-white/10 transition" :disabled="isEnded" @click="setQuickBid(1.10)">
                    +10%
                  </button>
                </div>

                <div class="pt-1">
                  <UIBtn variant="primary" block :disabled="isEnded" @click="placeBid">
                    Сделать ставку
                  </UIBtn>
                </div>
              </div>
            </div>

            <!-- Financial / limits -->
            <div class="mt-3 aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="text-[13px] font-semibold text-white/80">Финансы и лимиты (demo)</div>

              <div class="mt-3 grid grid-cols-2 gap-3">
                <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
                  <div class="text-xs text-[color:var(--subtle)]">Доступно</div>
                  <div class="mt-1 text-sm font-semibold tabular-nums text-white/90">
                    {{ format(demoAvailable, currency) }}
                  </div>
                </div>

                <div class="rounded-[14px] border border-white/10 bg-white/5 px-3 py-2">
                  <div class="text-xs text-[color:var(--subtle)]">Лимит на лот</div>
                  <div class="mt-1 text-sm font-semibold tabular-nums text-white/90">
                    {{ format(demoLotLimit, currency) }}
                  </div>
                </div>
              </div>

              <div class="mt-3 text-xs text-[color:var(--subtle)]">
                В production эти значения приходят из профиля/рисков и обновляются в real-time при изменении лимитов.
              </div>
            </div>

            <!-- Auto-bid (max) -->
            <div class="mt-3 aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="flex items-center justify-between gap-2">
                <div class="text-[13px] font-semibold text-white/80">Автоставка (max)</div>
                <span class="aa-badge">demo</span>
              </div>

              <div class="mt-3">
                <div class="text-xs text-[color:var(--subtle)]">Максимальная ставка</div>
                <div class="mt-2">
                  <UIInput v-model="autoBidMax" :placeholder="String(minNextBid + minIncrement * 6)" :disabled="isEnded" />
                </div>
                <div class="mt-2 text-xs text-[color:var(--subtle)]">
                  Если тебя перебьют — платформа может автоматически повышать твою ставку до этого значения.
                </div>
              </div>
            </div>

            <!-- Rules / footer inside card -->
            <div class="mt-3 rounded-[14px] border border-white/10 bg-white/5 px-4 py-3">
              <div class="text-xs text-white/60">
                Правила (UI): шаг {{ format(minIncrement, currency) }}, комиссия 0% (demo), окончание через
                <span class="font-semibold" :class="timeTone">{{ timeLeft }}</span>.
              </div>
              <div class="mt-1 text-xs text-white/45">
                В production: запрос на ставку + подтверждение через WebSocket-событие, обработка ошибок (insufficient funds / outbid / auction ended).
              </div>
            </div>
          </UICard>
        </div>
      </div>

      <!-- Bottom: bid history -->
      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">История ставок</div>
          <span class="aa-badge">real-time</span>
        </div>

        <div class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
          <div class="grid grid-cols-[170px_1fr_180px_90px] bg-white/5 text-xs text-white/60 px-3 py-2">
            <div>Время</div>
            <div>Участник</div>
            <div class="text-right">Сумма</div>
            <div class="text-right">Тип</div>
          </div>

          <div class="h-[320px] lg:h-[380px] overflow-auto">
            <div
              v-for="b in bids.slice().reverse()"
              :key="b.id"
              class="grid grid-cols-[170px_1fr_180px_90px] px-3 py-3 text-sm border-t border-white/10 items-center"
            >
              <div class="text-xs text-white/60 tabular-nums">
                {{ formatDateTime(b.atIso) }}
              </div>

              <div class="min-w-0">
                <div class="text-sm font-semibold truncate" :class="b.isMe ? 'text-emerald-200/90' : 'text-white/85'">
                  {{ b.bidder }}
                </div>
                <div class="mt-1 text-xs text-[color:var(--muted)] truncate">
                  {{ b.isMe ? 'Твоя ставка' : 'Внешний участник' }}
                </div>
              </div>

              <div class="text-right text-sm font-semibold tabular-nums text-white/90">
                {{ format(b.amount, currency) }}
              </div>

              <div class="text-right">
                <span class="aa-pill" :class="b.isMe ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90' : ''">
                  {{ b.isMe ? 'ME' : 'RT' }}
                </span>
              </div>
            </div>

            <div v-if="bids.length === 0" class="px-3 py-5 text-sm text-white/70">
              История ставок пуста.
            </div>
          </div>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">
          Широкая таблица уменьшает “давление” на контент, а скролл внутри блока помогает при частых обновлениях.
        </div>
      </UICard>
    </template>
  </section>
</template>

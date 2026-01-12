<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import type { Bid, Lot } from '../shared/types/auction'
import { apiGetLot, apiListBids, apiPlaceBid } from '../shared/api/lots'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'
import UIBadge from '../shared/ui/UIBadge.vue'

import { useMoney } from '../shared/composables/useMoney'
import { useNow } from '../shared/composables/useNow'
import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'
import { useAuthSession } from '../features/auth/model/useAuthSession'

type Notice = {
  id: string
  tone: 'ok' | 'warn' | 'danger'
  text: string
}

const route = useRoute()
const router = useRouter()
const { format } = useMoney()
const { now } = useNow()
const { status: rtStatus, latencyMs } = useRealtimeConnection()
const session = useAuthSession()

const lot = ref<Lot | null>(null)
const gallery = ref<string[]>([])
const activeImg = ref(0)

const bids = ref<Bid[]>([])
const notices = ref<Notice[]>([])

const loadingLot = ref(false)
const loadingBids = ref(false)

const bidAmount = ref('')
const notifyOutbid = ref(true)

let pollTimer: number | null = null
const wasLeading = ref(false)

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

function normalizeImgUrl(raw: unknown): string {
  const u = String(raw ?? '').trim()
  if (!u) return ''
  if (u.startsWith('http://') || u.startsWith('https://')) return u
  if (u.startsWith('/')) return u
  if (u.startsWith('data:') || u.startsWith('blob:')) return u
  return ''
}

const currency = computed(() => lot.value?.currency ?? 'РУБ')
const currentPrice = computed(() => lot.value?.currentPrice ?? 0)

const isEnded = computed(() => {
  if (!lot.value) return true
  if (String(lot.value.status) === 'ENDED') return true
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

const bidsAsc = computed(() => bids.value) // держим уже по времени (старые -> новые)

const lastBid = computed(() => {
  const arr = bidsAsc.value
  return arr.length ? arr[arr.length - 1] : null
})

const myLastBid = computed(() => {
  for (let i = bidsAsc.value.length - 1; i >= 0; i--) {
    if (bidsAsc.value[i]?.isYou) return bidsAsc.value[i]
  }
  return null
})

const isLeading = computed(() => {
  if (!lastBid.value) return false
  return !!lastBid.value.isYou
})

const myStateLabel = computed(() => {
  if (isEnded.value) return 'Аукцион завершён'
  if (!session.user.value) return 'Войди, чтобы делать ставки'
  if (!myLastBid.value) return 'Ты ещё не делал ставку'
  return isLeading.value ? 'Ты лидируешь' : 'Тебя перебили'
})

const myStateTone = computed(() => {
  if (isEnded.value) return 'text-rose-200/90'
  if (!session.user.value) return 'text-white/70'
  if (!myLastBid.value) return 'text-white/80'
  return isLeading.value ? 'text-emerald-200/90' : 'text-amber-200/90'
})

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
  if (!session.user.value) return 'Авторизуйся, чтобы сделать ставку.'
  if (isEnded.value) return 'Аукцион завершён. Ставки недоступны.'
  return `Минимальная следующая ставка: ${format(minNextBid.value, currency.value)}`
})

const rtDotCls = computed(() => {
  if (rtStatus.value === 'online') return 'aa-dot'
  if (rtStatus.value === 'connecting') return 'aa-dot aa-dot-warn'
  return 'aa-dot aa-dot-off'
})

const activeImageUrl = computed(() => {
  const u = gallery.value[activeImg.value] ?? ''
  return normalizeImgUrl(u)
})

function resetState() {
  lot.value = null
  gallery.value = []
  activeImg.value = 0
  bids.value = []
  notices.value = []
  bidAmount.value = ''
  notifyOutbid.value = true
  wasLeading.value = false
}

function buildGallery(l: Lot) {
  const list = Array.isArray(l.images) ? l.images.map((x) => normalizeImgUrl(x)).filter(Boolean) : []
  gallery.value = list
  activeImg.value = 0
}

function stopPoll() {
  if (pollTimer) window.clearInterval(pollTimer)
  pollTimer = null
}

function formatDateTime(iso: string) {
  const d = new Date(iso)
  return Number.isFinite(d.getTime()) ? d.toLocaleString() : '—'
}

async function refreshBids(lotId: string) {
  if (!session.user.value) {
    bids.value = []
    return
  }

  loadingBids.value = true
  try {
    const list = await apiListBids(lotId, 200, 0)
    // Бэкенд отдаёт DESC, нам удобнее ASC для lastBid()
    bids.value = list.slice().reverse()
  } finally {
    loadingBids.value = false
  }
}

async function refreshAll(lotId: string) {
  try {
    const prevLeading = wasLeading.value

    const [l, list] = await Promise.all([
      apiGetLot(lotId),
      session.user.value ? apiListBids(lotId, 200, 0) : Promise.resolve([] as Bid[]),
    ])

    lot.value = l
    buildGallery(l)

    bids.value = session.user.value ? list.slice().reverse() : []
    wasLeading.value = !!(bids.value.length && bids.value[bids.value.length - 1]?.isYou)

    if (session.user.value && notifyOutbid.value && prevLeading && !wasLeading.value) {
      pushNotice('warn', 'Твою ставку перебили. Сделай новую ставку, чтобы вернуть лидерство.')
    }
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : 'Ошибка обновления'
    pushNotice('danger', msg)
  }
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

async function placeBid() {
  if (!lot.value) return

  if (!session.user.value) {
    pushNotice('danger', 'Нужна авторизация для ставки.')
    router.push({ path: '/auth/login', query: { next: route.fullPath } })
    return
  }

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

  try {
    const b = await apiPlaceBid(lot.value.id, v)

    // Обновляем UI локально (быстро), затем подхватим поллом
    bids.value = [...bids.value, { ...b, isYou: true }]
    lot.value = {
      ...lot.value,
      currentPrice: v,
      bidsCount: (lot.value.bidsCount ?? bids.value.length) + 1,
    }

    bidAmount.value = ''
    wasLeading.value = true
    pushNotice('ok', 'Ставка принята.')

    // Мягкая синхронизация (на случай, если бэкенд добавит что-то ещё)
    refreshAll(lot.value.id)
  } catch (e: unknown) {
    const msg = e instanceof Error ? e.message : 'Не удалось сделать ставку'
    pushNotice('danger', msg)
  }
}

async function loadLotById(idRaw: unknown) {
  resetState()

  const id = String(idRaw ?? '').trim()
  if (!id) return

  loadingLot.value = true
  try {
    const l = await apiGetLot(id)
    lot.value = l
    buildGallery(l)

    // История ставок и поллинг — только для авторизованных (т.к. endpoint требует Bearer)
    if (session.user.value) {
      await refreshBids(id)
      wasLeading.value = !!(bids.value.length && bids.value[bids.value.length - 1]?.isYou)

      stopPoll()
      pollTimer = window.setInterval(() => {
        refreshAll(id)
      }, 4000)
    }
  } catch {
    lot.value = null
  } finally {
    loadingLot.value = false
  }
}

onMounted(() => {
  loadLotById(route.params.id)
})

watch(
  () => route.params.id,
  (id) => {
    stopPoll()
    loadLotById(id)
  }
)

watch(
  () => session.user.value,
  (u) => {
    // Если пользователь залогинился прямо на странице лота — включим bids и polling
    if (lot.value?.id && u) {
      refreshAll(lot.value.id)
      stopPoll()
      pollTimer = window.setInterval(() => {
        refreshAll(lot.value!.id)
      }, 4000)
    }
    // Если разлогинился — очищаем историю и выключаем polling
    if (!u) {
      stopPoll()
      bids.value = []
      wasLeading.value = false
    }
  }
)

onBeforeUnmount(() => {
  stopPoll()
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
          <span v-if="loadingLot">Загрузка…</span>
          <span v-else>{{ lot?.title ?? 'Лот не найден' }}</span>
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

    <UICard v-if="loadingLot" padding="lg">
      <div class="text-sm text-white/70">Загружаем данные лота…</div>
    </UICard>

    <UICard v-else-if="!lot" padding="lg">
      <div class="text-sm text-white/85 font-semibold">Лот не найден</div>
      <div class="mt-2 text-sm text-white/60">
        Возможно, ID неверный или бэкенд недоступен.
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
                  {{ lot.category }} · ID: {{ lot.id }}
                </div>
                <div class="mt-1 text-sm font-semibold text-white/90 truncate">
                  {{ lot.title }}
                </div>
              </div>

              <UIBadge :status="isEnded ? 'ENDED' : lot.status" />
            </div>

            <div class="mt-4 grid gap-3 lg:grid-cols-[1fr_180px]">
              <div class="relative overflow-hidden rounded-[18px] border border-white/10 bg-gradient-to-br from-white/10 to-white/5 h-[260px]">
                <div class="absolute -top-10 -right-10 h-40 w-40 rounded-full bg-emerald-500/12 blur-3xl"></div>

                <div class="absolute left-3 bottom-3 aa-pill">
                  <span v-if="gallery.length">{{ `Фото ${activeImg + 1}/${gallery.length}` }}</span>
                  <span v-else>Нет фото</span>
                </div>

                <img
                  v-if="activeImageUrl"
                  :src="activeImageUrl"
                  alt=""
                  class="absolute inset-0 h-full w-full object-cover"
                />

                <div v-else class="absolute inset-0 grid place-items-center text-white/35 text-sm">
                  Preview
                </div>

                <div class="absolute inset-0 bg-black/10"></div>
              </div>

              <div class="grid grid-cols-4 lg:grid-cols-1 gap-2">
                <button
                  v-for="(u, idx) in (gallery.length ? gallery : ['','','',''])"
                  :key="`thumb-${idx}`"
                  type="button"
                  class="rounded-[14px] border bg-white/5 hover:bg-white/10 transition overflow-hidden h-[60px]"
                  :class="idx === activeImg ? 'border-white/25' : 'border-white/10'"
                  :disabled="!gallery.length"
                  @click="activeImg = idx"
                >
                  <img
                    v-if="gallery.length && normalizeImgUrl(u)"
                    :src="normalizeImgUrl(u)"
                    alt=""
                    class="h-full w-full object-cover"
                    loading="lazy"
                  />
                  <div v-else class="h-full w-full bg-gradient-to-br from-white/10 to-white/5 grid place-items-center text-xs text-white/40">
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
              <div class="mt-2 text-[15px] leading-relaxed text-white/75">
                Демонстрационная карточка лота. Сейчас лот грузится с backend API, а ставки — через отдельный endpoint.
              </div>
              <div class="mt-2 text-[14px] leading-relaxed text-white/65">
                Следующий шаг после polling — WebSocket (обновление цены/ставок без интервалов).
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
              <span class="aa-badge">api</span>
            </div>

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

              <label class="mt-3 flex items-center gap-2 text-xs text-white/70 select-none">
                <input v-model="notifyOutbid" type="checkbox" class="accent-emerald-500" />
                Уведомлять о перебитии ставки
              </label>
            </div>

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
                <UIInput v-model="bidAmount" :placeholder="String(minNextBid)" :disabled="isEnded || !session.user" />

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

            <div class="mt-3 rounded-[14px] border border-white/10 bg-white/5 px-4 py-3">
              <div class="text-xs text-white/60">
                Ставки пишутся в БД через backend. Обновление истории: polling ~4s (временно).
              </div>
              <div class="mt-1 text-xs text-white/45">
                Следующий этап: WebSocket канал ставок и обновление без интервалов.
              </div>
            </div>
          </UICard>
        </div>
      </div>

      <!-- Bottom: bid history -->
      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">История ставок</div>
          <span class="aa-badge">
            <span v-if="!session.user">login required</span>
            <span v-else-if="loadingBids">loading…</span>
            <span v-else>api</span>
          </span>
        </div>

        <div v-if="!session.user" class="mt-3 text-sm text-white/60">
          В этой версии endpoint ставок защищён Bearer-токеном. Войди, чтобы видеть историю и делать ставки.
        </div>

        <div v-else class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
          <div class="grid grid-cols-[170px_1fr_180px_90px] bg-white/5 text-xs text-white/60 px-3 py-2">
            <div>Время</div>
            <div>Участник</div>
            <div class="text-right">Сумма</div>
            <div class="text-right">Тип</div>
          </div>

          <div class="h-[320px] lg:h-[420px] overflow-auto">
            <div
              v-for="b in bidsAsc.slice().reverse()"
              :key="b.id"
              class="grid grid-cols-[170px_1fr_180px_90px] px-3 py-3 text-sm border-t border-white/10 items-center"
            >
              <div class="text-xs text-white/60 tabular-nums">
                {{ formatDateTime(b.createdAtIso) }}
              </div>

              <div class="min-w-0">
                <div class="text-sm font-semibold truncate" :class="b.isYou ? 'text-emerald-200/90' : 'text-white/85'">
                  {{ b.userLabel }}
                </div>
                <div class="mt-1 text-xs text-[color:var(--muted)] truncate">
                  {{ b.isYou ? 'Твоя ставка' : 'Внешний участник' }}
                </div>
              </div>

              <div class="text-right text-sm font-semibold tabular-nums text-white/90">
                {{ format(b.amount, b.currency) }}
              </div>

              <div class="text-right">
                <span class="aa-pill" :class="b.isYou ? 'border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90' : ''">
                  {{ b.isYou ? 'ME' : 'RT' }}
                </span>
              </div>
            </div>

            <div v-if="bidsAsc.length === 0 && !loadingBids" class="px-3 py-5 text-sm text-white/70">
              История ставок пуста.
            </div>
          </div>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">
          Сейчас “real-time” реализован polling-обновлением. WebSocket подключим следующим шагом.
        </div>
      </UICard>
    </template>
  </section>
</template>

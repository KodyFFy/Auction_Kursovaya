import { onMounted, onUnmounted, ref } from 'vue'
import type { Bid, Lot } from '../../../shared/types/auction'
import { mockLots } from '../../../shared/mocks/lots'

type NoticeTone = 'info' | 'warn'
export interface Notice {
  id: string
  tone: NoticeTone
  message: string
  createdAtIso: string
}

function uid() {
  return (globalThis.crypto?.randomUUID?.() ?? `id_${Math.random().toString(16).slice(2)}`)
}

export function useLotRealtimeMock(lotId: string) {
  const lot = ref<Lot | null>(null)
  const bids = ref<Bid[]>([])
  const notices = ref<Notice[]>([])
  const error = ref<string | null>(null)

  let t: number | undefined

  function pushNotice(tone: NoticeTone, message: string) {
    notices.value.unshift({
      id: uid(),
      tone,
      message,
      createdAtIso: new Date().toISOString(),
    })
    if (notices.value.length > 5) notices.value.length = 5
  }

  function init() {
    const found = mockLots.find((x) => x.id === lotId)
    if (!found) {
      error.value = `Лот "${lotId}" не найден в mockLots`
      return
    }

    lot.value = { ...found }

    bids.value = [
      { id: uid(), lotId, userLabel: 'User#142', amount: found.currentPrice, currency: found.currency, createdAtIso: new Date(Date.now() - 4000).toISOString() },
      { id: uid(), lotId, userLabel: 'User#77', amount: Math.max(1, found.currentPrice - 30), currency: found.currency, createdAtIso: new Date(Date.now() - 18000).toISOString() },
      { id: uid(), lotId, userLabel: 'User#12', amount: Math.max(1, found.currentPrice - 70), currency: found.currency, createdAtIso: new Date(Date.now() - 65000).toISOString() },
    ]

    pushNotice('info', 'Realtime подключение (демо): online')
  }

  function tickSimulatedIncomingBid() {
    if (!lot.value) return

    const ended = Date.now() >= Date.parse(lot.value.endsAtIso)
    if (ended) {
      if (lot.value.status !== 'ENDED') {
        lot.value.status = 'ENDED'
        pushNotice('info', 'Аукцион завершён (демо).')
      }
      return
    }

    // имитируем новую ставку от другого пользователя
    const inc = 5 + Math.round(Math.random() * 25)
    const next = lot.value.currentPrice + inc

    lot.value.currentPrice = next
    lot.value.bidsCount += 1

    bids.value.unshift({
      id: uid(),
      lotId,
      userLabel: `User#${50 + Math.round(Math.random() * 200)}`,
      amount: next,
      currency: lot.value.currency,
      createdAtIso: new Date().toISOString(),
    })

    // демо-уведомление о перебитой ставке (как будто пользователь участвовал)
    if (Math.random() < 0.35) {
      pushNotice('warn', 'Твою ставку перебили (демо).')
    }
  }

  function placeBid(amount: number) {
    if (!lot.value) return { ok: false as const, message: 'Лот не загружен' }

    const ended = Date.now() >= Date.parse(lot.value.endsAtIso) || lot.value.status === 'ENDED'
    if (ended) return { ok: false as const, message: 'Аукцион уже завершён' }

    if (!Number.isFinite(amount) || amount <= 0) return { ok: false as const, message: 'Некорректная сумма' }

    if (amount <= lot.value.currentPrice) {
      return { ok: false as const, message: 'Ставка должна быть выше текущей цены' }
    }

    lot.value.currentPrice = amount
    lot.value.bidsCount += 1

    bids.value.unshift({
      id: uid(),
      lotId,
      userLabel: 'You',
      amount,
      currency: lot.value.currency,
      createdAtIso: new Date().toISOString(),
      isYou: true,
    })

    pushNotice('info', 'Ставка принята (демо).')
    return { ok: true as const }
  }

  onMounted(() => {
    init()
    t = window.setInterval(() => {
      tickSimulatedIncomingBid()
    }, 2500)
  })

  onUnmounted(() => {
    if (t) window.clearInterval(t)
  })

  return { lot, bids, notices, error, placeBid }
}

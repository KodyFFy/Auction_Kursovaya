// src/features/wallet/model/useWallet.ts
import { computed, ref } from 'vue'
import type { WalletSummary, WalletTx } from '../../../shared/api/wallet'
import { apiGetWallet, apiWalletPay, apiWalletTopupDemo } from '../../../shared/api/wallet'
import { ApiError } from '../../../shared/api/http'

type TopUpOpts = { note?: string }
type PayOpts = { lotId?: string; title?: string }

const hydrated = ref(false)
const loading = ref(false)
const error = ref<string | null>(null)

const balance = ref(0)
const currency = ref<string>('РУБ')
const updatedAtIso = ref<string>('')

const txs = ref<WalletTx[]>([])

// Гард от гонок: последняя операция должна побеждать
let opSeq = 0

let inFlight: Promise<void> | null = null

function applyWalletPayload(p: WalletSummary) {
  balance.value = Number(p.balance ?? 0)
  currency.value = String(p.currency ?? 'РУБ')
  updatedAtIso.value = String(p.updatedAtIso ?? '')
  txs.value = Array.isArray(p.txs) ? p.txs : []
}

function errMsg(e: unknown, fallback: string) {
  return e instanceof ApiError ? e.message : e instanceof Error ? e.message : fallback
}

async function refresh(limit = 20) {
  if (inFlight) return inFlight

  const mySeq = ++opSeq

  inFlight = (async () => {
    loading.value = true
    error.value = null
    try {
      const data = await apiGetWallet(limit, 0)
      // Если после старта refresh была более новая операция (pay/topup), не перетираем состояние
      if (mySeq === opSeq) {
        applyWalletPayload(data)
        hydrated.value = true
      }
    } catch (e) {
      if (mySeq === opSeq) {
        error.value = errMsg(e, 'Wallet: неизвестная ошибка')
      }
    } finally {
      if (mySeq === opSeq) loading.value = false
    }
  })().finally(() => {
    inFlight = null
  })

  return inFlight
}

async function topUpDemo(amount: number, opts?: TopUpOpts) {
  const mySeq = ++opSeq

  loading.value = true
  error.value = null
  try {
    const data = await apiWalletTopupDemo(amount, opts?.note ?? null)
    if (mySeq === opSeq) {
      applyWalletPayload(data)
      hydrated.value = true
    }
    return { ok: true as const }
  } catch (e) {
    if (mySeq === opSeq) {
      error.value = errMsg(e, 'Top-up: неизвестная ошибка')
    }
    return { ok: false as const, error: error.value ?? 'Top-up error' }
  } finally {
    if (mySeq === opSeq) loading.value = false
  }
}

/**
 * Сброс (demo): только локально, затем подтягиваем актуальное из backend.
 */
function resetWalletDemo() {
  const mySeq = ++opSeq
  balance.value = 0
  currency.value = 'РУБ'
  updatedAtIso.value = new Date().toISOString()
  txs.value = []
  hydrated.value = false
  error.value = null
  if (mySeq === opSeq) void refresh(20)
}

function mapPayError(msg: string) {
  if (msg === 'insufficient_funds') return 'Недостаточно средств в кошельке. Пополни баланс и попробуй снова.'
  if (msg === 'amount_must_be_positive') return 'Некорректная сумма.'
  return msg
}

async function payFromWallet(amount: number, opts?: PayOpts) {
  const mySeq = ++opSeq

  loading.value = true
  error.value = null
  try {
    const data = await apiWalletPay(amount, opts?.lotId ?? null, opts?.title ?? null)
    if (mySeq === opSeq) {
      applyWalletPayload(data)
      hydrated.value = true
    }
    return { ok: true as const }
  } catch (e) {
    const raw = errMsg(e, 'Payment: неизвестная ошибка')
    const msg = mapPayError(raw)
    if (mySeq === opSeq) error.value = msg
    return { ok: false as const, error: msg }
  } finally {
    if (mySeq === opSeq) loading.value = false
  }
}

export function useWallet() {
  // Автоподгрузка при первом использовании
  if (!hydrated.value && !inFlight) {
    void refresh(20)
  }

  return {
    hydrated: computed(() => hydrated.value),
    loading: computed(() => loading.value),
    error: computed(() => error.value),

    balance,
    currency,
    updatedAtIso,
    txs,

    refresh,
    topUpDemo,
    resetWalletDemo,
    payFromWallet,
  }
}

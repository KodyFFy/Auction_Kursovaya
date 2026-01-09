import { computed, ref } from 'vue'

export type WalletCurrency = 'РУБ'
export type WalletTxType = 'TOPUP' | 'PAYMENT' | 'REFUND'

export type WalletTx = {
  id: string
  type: WalletTxType
  amount: number // всегда положительное число, знак определяется type
  currency: WalletCurrency
  createdAtIso: string
  meta?: {
    lotId?: string
    title?: string
    note?: string
  }
}

type WalletPersisted = {
  balance: number
  currency: WalletCurrency
  txs: WalletTx[]
  updatedAtIso: string
}

const KEY = 'acuity:wallet:v1'

// singleton state
const _hydrated = ref(false)
const _currency = ref<WalletCurrency>('РУБ')
const _balance = ref<number>(12500) // демо-старт
const _txs = ref<WalletTx[]>([])

function nowIso() {
  return new Date().toISOString()
}

function uid(prefix = 'tx') {
  return `${prefix}_${Math.random().toString(16).slice(2)}_${Date.now().toString(16)}`
}

function hydrateOnce() {
  if (_hydrated.value) return
  _hydrated.value = true

  const raw = localStorage.getItem(KEY)
  if (!raw) return

  try {
    const parsed = JSON.parse(raw) as WalletPersisted
    if (typeof parsed.balance === 'number' && Number.isFinite(parsed.balance)) _balance.value = Math.max(0, parsed.balance)
    if (parsed.currency === 'РУБ') _currency.value = 'РУБ'
    if (Array.isArray(parsed.txs)) _txs.value = parsed.txs.slice(0, 200)
  } catch {
    // ignore corrupted storage
  }
}

function persist() {
  const payload: WalletPersisted = {
    balance: _balance.value,
    currency: _currency.value,
    txs: _txs.value.slice(0, 200),
    updatedAtIso: nowIso(),
  }
  localStorage.setItem(KEY, JSON.stringify(payload))
}

function pushTx(tx: WalletTx) {
  _txs.value = [tx, ..._txs.value].slice(0, 200)
  persist()
}

export function useWallet() {
  hydrateOnce()

  const currency = computed(() => _currency.value)
  const balance = computed(() => _balance.value)
  const txs = computed(() => _txs.value)

  function topUpDemo(amount: number, meta?: WalletTx['meta']) {
    const v = Math.floor(amount)
    if (!Number.isFinite(v) || v <= 0) return

    _balance.value = Math.max(0, _balance.value + v)
    pushTx({
      id: uid('topup'),
      type: 'TOPUP',
      amount: v,
      currency: _currency.value,
      createdAtIso: nowIso(),
      meta,
    })
  }

  function refundDemo(amount: number, meta?: WalletTx['meta']) {
    const v = Math.floor(amount)
    if (!Number.isFinite(v) || v <= 0) return

    _balance.value = Math.max(0, _balance.value + v)
    pushTx({
      id: uid('refund'),
      type: 'REFUND',
      amount: v,
      currency: _currency.value,
      createdAtIso: nowIso(),
      meta,
    })
  }

  function payFromWallet(amount: number, meta?: WalletTx['meta']): { ok: true } | { ok: false; reason: 'INSUFFICIENT_FUNDS' } {
    const v = Math.floor(amount)
    if (!Number.isFinite(v) || v <= 0) return { ok: true } // не блокируем UI на мелочах

    if (_balance.value < v) return { ok: false, reason: 'INSUFFICIENT_FUNDS' }

    _balance.value = Math.max(0, _balance.value - v)
    pushTx({
      id: uid('pay'),
      type: 'PAYMENT',
      amount: v,
      currency: _currency.value,
      createdAtIso: nowIso(),
      meta,
    })
    return { ok: true }
  }

  function resetWalletDemo() {
    _currency.value = 'РУБ'
    _balance.value = 12500
    _txs.value = []
    persist()
  }

  const lastActivityIso = computed(() => _txs.value[0]?.createdAtIso ?? null)

  return {
    currency,
    balance,
    txs,
    lastActivityIso,

    topUpDemo,
    refundDemo,
    payFromWallet,
    resetWalletDemo,
  }
}

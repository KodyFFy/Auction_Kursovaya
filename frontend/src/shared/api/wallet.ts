// src/shared/api/wallet.ts
import { apiFetch, apiPostJson } from './http'

export type WalletTxType = 'TOPUP' | 'PAYMENT'

export type WalletTxMeta = {
  note?: string | null
  lotId?: string | null
  title?: string | null
  [k: string]: unknown
}

export type WalletTx = {
  id: string
  type: WalletTxType
  amount: number
  currency: string
  createdAtIso: string
  meta?: WalletTxMeta | null
}

export type WalletBalance = {
  balance: number
  currency: string
  updatedAtIso: string
}

export type WalletSummary = WalletBalance & {
  txs: WalletTx[]
}

export async function apiGetWalletBalance(): Promise<WalletBalance> {
  return apiFetch<WalletBalance>('/api/v1/wallet/balance', { method: 'GET' })
}

export async function apiGetWallet(limit = 20, offset = 0): Promise<WalletSummary> {
  const l = Math.min(Math.max(0, limit), 200)
  const o = Math.max(0, offset)

  return apiFetch<WalletSummary>(
    '/api/v1/wallet',
    { method: 'GET' },
    { query: { limit: l, offset: o } }
  )
}

export async function apiGetWalletTxs(limit = 20, offset = 0): Promise<WalletTx[]> {
  const l = Math.min(Math.max(0, limit), 200)
  const o = Math.max(0, offset)

  return apiFetch<WalletTx[]>(
    '/api/v1/wallet/txs',
    { method: 'GET' },
    { query: { limit: l, offset: o } }
  )
}

export async function apiWalletTopupDemo(amount: number, note?: string | null): Promise<WalletSummary> {
  const a = Number(amount)
  return apiPostJson<WalletSummary>('/api/v1/wallet/topup', {
    amount: a,
    note: note ?? null,
  })
}

export async function apiWalletPay(amount: number, lotId?: string | null, title?: string | null): Promise<WalletSummary> {
  const a = Number(amount)
  return apiPostJson<WalletSummary>('/api/v1/wallet/pay', {
    amount: a,
    lotId: lotId ?? null,
    title: title ?? null,
  })
}

// src/shared/api/lots.ts
import type { Bid, Lot } from '../types/auction'
import { apiFetch, apiPostJson } from './http'

export type LotsListQuery = {
  q?: string
  category?: string
  status?: string
  sort?: string
  limit?: number
  offset?: number
}

/**
 * Список лотов (backend)
 * ВАЖНО: limit держим <= 200 (у тебя ранее была 422 на limit=300).
 */
export async function apiListLots(query: LotsListQuery = {}): Promise<Lot[]> {
  const p = new URLSearchParams()

  if (query.q) p.set('q', query.q)
  if (query.category) p.set('category', query.category)
  if (query.status) p.set('status', query.status)
  if (query.sort) p.set('sort', query.sort)

  const limit = Math.min(Math.max(1, query.limit ?? 120), 200)
  const offset = Math.max(0, query.offset ?? 0)

  p.set('limit', String(limit))
  p.set('offset', String(offset))

  const qs = p.toString()
  return apiFetch<Lot[]>(`/api/v1/lots${qs ? `?${qs}` : ''}`, { method: 'GET' })
}

/**
 * Лот по id
 * Это и есть экспорт, которого сейчас не хватает.
 */
export async function apiGetLot(id: string): Promise<Lot> {
  return apiFetch<Lot>(`/api/v1/lots/${encodeURIComponent(id)}`, { method: 'GET' })
}

/**
 * Алиас для совместимости, если где-то в коде ожидается apiGetLot, apiGetLotById и т.п.
 */
export async function apiGetLotById(id: string): Promise<Lot> {
  return apiGetLot(id)
}

/**
 * Ставки по лоту (защищено Bearer-токеном в текущем backend)
 */
export async function apiListBids(lotId: string, limit = 200, offset = 0): Promise<Bid[]> {
  const p = new URLSearchParams()
  p.set('limit', String(Math.min(Math.max(1, limit), 200)))
  p.set('offset', String(Math.max(0, offset)))

  return apiFetch<Bid[]>(
    `/api/v1/lots/${encodeURIComponent(lotId)}/bids?${p.toString()}`,
    { method: 'GET' }
  )
}

/**
 * Сделать ставку (POST JSON: { amount })
 */
export async function apiPlaceBid(lotId: string, amount: number): Promise<Bid> {
  return apiPostJson<Bid>(`/api/v1/lots/${encodeURIComponent(lotId)}/bids`, { amount })
}

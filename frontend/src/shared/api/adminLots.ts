import type { Lot } from '../types/auction'
import { apiFetch } from './http'

export type AdminLotsQuery = {
  q?: string
  status?: string
  category?: string
  sort?: 'ENDING' | 'PRICE_DESC' | 'BIDS_DESC' | 'UPDATED'
  limit?: number
  offset?: number
}

export type AdminLotCreate = {
  id?: string
  title: string
  category: string
  status: string
  currency: string
  currentPrice: number
  bidsCount: number
  endsAtIso: string
  images?: string[]
}

export type AdminLotUpdate = Partial<AdminLotCreate>

export async function apiAdminListLots(query: AdminLotsQuery = {}): Promise<Lot[]> {
  const limit = Math.min(Math.max(1, query.limit ?? 120), 200)
  const offset = Math.max(0, query.offset ?? 0)

  const p = new URLSearchParams()
  if (query.q) p.set('q', query.q)
  if (query.status) p.set('status', query.status)
  if (query.category) p.set('category', query.category)
  if (query.sort) p.set('sort', query.sort)

  p.set('limit', String(limit))
  p.set('offset', String(offset))

  const qs = p.toString()
  return apiFetch<Lot[]>(`/api/v1/admin/lots${qs ? `?${qs}` : ''}`, { method: 'GET' })
}

export async function apiAdminCreateLot(body: AdminLotCreate): Promise<Lot> {
  return apiFetch<Lot>('/api/v1/admin/lots', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export async function apiAdminUpdateLot(lotId: string, patch: AdminLotUpdate): Promise<Lot> {
  return apiFetch<Lot>(`/api/v1/admin/lots/${encodeURIComponent(lotId)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(patch),
  })
}

export async function apiAdminDeleteLot(lotId: string): Promise<{ ok: boolean }> {
  return apiFetch<{ ok: boolean }>(`/api/v1/admin/lots/${encodeURIComponent(lotId)}`, {
    method: 'DELETE',
  })
}

export async function apiAdminUploadLotImage(lotId: string, file: File): Promise<Lot> {
  const fd = new FormData()
  fd.append('file', file)

  return apiFetch<Lot>(`/api/v1/admin/lots/${encodeURIComponent(lotId)}/images`, {
    method: 'POST',
    body: fd,
  })
}

export async function apiAdminRemoveLotImage(lotId: string, url: string): Promise<Lot> {
  const p = new URLSearchParams()
  p.set('url', url)

  return apiFetch<Lot>(`/api/v1/admin/lots/${encodeURIComponent(lotId)}/images?${p.toString()}`, {
    method: 'DELETE',
  })
}

export async function apiAdminForceEndLot(lotId: string, seconds = 10): Promise<Lot> {
  const s = Math.min(Math.max(1, Math.floor(seconds)), 3600)
  return apiFetch<Lot>(`/api/v1/admin/lots/${encodeURIComponent(lotId)}/force-end?seconds=${s}`, {
    method: 'POST',
  })
}

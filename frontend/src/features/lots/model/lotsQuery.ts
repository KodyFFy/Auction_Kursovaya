import type { LocationQuery } from 'vue-router'
import type { LotCategory, LotStatus } from '../../../shared/types/auction'

export type StatusFilter = 'LIVE' | 'ALL' | LotStatus
export type SortKey = 'ENDING' | 'PRICE_ASC' | 'PRICE_DESC' | 'POPULAR'

export interface LotsQueryState {
  q: string
  category: 'ALL' | LotCategory
  status: StatusFilter
  sort: SortKey
  min: number | null
  max: number | null
  endsInMin: number | null
  page: number
}

export const defaultLotsQuery: LotsQueryState = {
  q: '',
  category: 'ALL',
  status: 'LIVE',
  sort: 'ENDING',
  min: null,
  max: null,
  endsInMin: null,
  page: 1,
}

export const categoryOptions: Array<{ label: string; value: LotsQueryState['category'] }> = [
  { label: 'Все категории', value: 'ALL' },
  { label: 'Электроника', value: 'Electronics' },
  { label: 'Коллекционное', value: 'Collectibles' },
  { label: 'Часы', value: 'Watches' },
  { label: 'Искусство', value: 'Art' },
  { label: 'Транспорт', value: 'Vehicles' },
  { label: 'Недвижимость', value: 'RealEstate' },
  { label: 'Другое', value: 'Other' },
]

export const statusOptions: Array<{ label: string; value: StatusFilter }> = [
  { label: 'Только активные (LIVE)', value: 'LIVE' },
  { label: 'ACTIVE', value: 'ACTIVE' },
  { label: 'HOT', value: 'HOT' },
  { label: 'ENDED', value: 'ENDED' },
  { label: 'Все статусы', value: 'ALL' },
]

export const sortOptions: Array<{ label: string; value: SortKey }> = [
  { label: 'Скоро заканчиваются', value: 'ENDING' },
  { label: 'Цена: по возрастанию', value: 'PRICE_ASC' },
  { label: 'Цена: по убыванию', value: 'PRICE_DESC' },
  { label: 'Популярные (ставки)', value: 'POPULAR' },
]

export const endsInOptions: Array<{ label: string; value: string }> = [
  { label: 'Любое время', value: '' },
  { label: 'Заканчивается ≤ 15 мин', value: '15' },
  { label: 'Заканчивается ≤ 60 мин', value: '60' },
  { label: 'Заканчивается ≤ 180 мин', value: '180' },
]

function pick1(v: unknown): string | null {
  if (typeof v === 'string') return v
  if (Array.isArray(v) && typeof v[0] === 'string') return v[0]
  return null
}

function toInt(v: string | null, fallback: number): number {
  if (!v) return fallback
  const n = Number.parseInt(v, 10)
  return Number.isFinite(n) ? n : fallback
}

function toFloat(v: string | null): number | null {
  if (!v) return null
  const n = Number.parseFloat(v.replace(',', '.'))
  return Number.isFinite(n) ? n : null
}

function clamp(n: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, n))
}

function isCategory(x: string): x is LotCategory {
  return (
    x === 'Electronics' ||
    x === 'Collectibles' ||
    x === 'Watches' ||
    x === 'Art' ||
    x === 'Vehicles' ||
    x === 'RealEstate' ||
    x === 'Other'
  )
}

function isStatus(x: string): x is LotStatus {
  return (
    x === 'ACTIVE' ||
    x === 'HOT' ||
    x === 'ENDED' ||
    x === 'WON' ||
    x === 'LOST' ||
    x === 'PAYMENT_PENDING' ||
    x === 'PAID'
  )
}

function isSort(x: string): x is SortKey {
  return x === 'ENDING' || x === 'PRICE_ASC' || x === 'PRICE_DESC' || x === 'POPULAR'
}

export function parseLotsQuery(query: LocationQuery): LotsQueryState {
  const q = pick1(query.q) ?? defaultLotsQuery.q

  const catRaw = pick1(query.cat)
  const category: LotsQueryState['category'] =
    catRaw === 'ALL' ? 'ALL' : catRaw && isCategory(catRaw) ? catRaw : defaultLotsQuery.category

  const stRaw = pick1(query.st)
  const status: StatusFilter =
    stRaw === 'LIVE' || stRaw === 'ALL' ? stRaw : stRaw && isStatus(stRaw) ? stRaw : defaultLotsQuery.status

  const sortRaw = pick1(query.sort)
  const sort: SortKey = sortRaw && isSort(sortRaw) ? sortRaw : defaultLotsQuery.sort

  let min = toFloat(pick1(query.min))
  let max = toFloat(pick1(query.max))
  if (min !== null && min < 0) min = null
  if (max !== null && max < 0) max = null
  if (min !== null && max !== null && min > max) {
    const t = min
    min = max
    max = t
  }

  const endsInRaw = pick1(query.end)
  const endsInMin = endsInRaw ? clamp(toInt(endsInRaw, 0), 1, 24 * 60) : null

  const page = clamp(toInt(pick1(query.page), 1), 1, 10_000)

  return {
    q,
    category,
    status,
    sort,
    min,
    max,
    endsInMin,
    page,
  }
}

export function toRouteQuery(state: LotsQueryState): Record<string, string> {
  const out: Record<string, string> = {}

  const q = state.q.trim()
  if (q && q !== defaultLotsQuery.q) out.q = q

  if (state.category !== defaultLotsQuery.category) out.cat = String(state.category)
  if (state.status !== defaultLotsQuery.status) out.st = String(state.status)
  if (state.sort !== defaultLotsQuery.sort) out.sort = state.sort

  if (state.min !== null) out.min = String(state.min)
  if (state.max !== null) out.max = String(state.max)
  if (state.endsInMin !== null) out.end = String(state.endsInMin)

  if (state.page !== defaultLotsQuery.page) out.page = String(state.page)

  return out
}
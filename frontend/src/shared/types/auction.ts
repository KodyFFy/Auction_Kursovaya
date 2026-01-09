export type Currency = 'РУБ' | 'RUB' | 'USD' | 'EUR'

export type LotStatus = 'ACTIVE' | 'HOT' | 'ENDED' | 'WON' | 'LOST' | 'PAYMENT_PENDING' | 'PAID'

export type LotCategory =
  | 'Electronics'
  | 'Collectibles'
  | 'Watches'
  | 'Art'
  | 'Vehicles'
  | 'RealEstate'
  | 'Other'

export interface Lot {
  id: string
  title: string
  category: LotCategory
  status: LotStatus
  currency: Currency
  currentPrice: number
  bidsCount: number
  endsAtIso: string
  images: string[]
}

export interface Bid {
  id: string
  lotId: string
  userLabel: string
  amount: number
  currency: Currency
  createdAtIso: string
  isYou?: boolean
}

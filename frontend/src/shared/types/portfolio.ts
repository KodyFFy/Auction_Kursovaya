export type PortfolioStatus = 'ACTIVE' | 'WON' | 'LOST'
export type LotStatus = 'ACTIVE' | 'HOT' | 'ENDED'

export type PortfolioEntry = {
  lotId: string
  title: string
  category: string
  status: PortfolioStatus
  lotStatus: LotStatus
  currency: string

  myBid: number
  currentPrice: number
  bidsCount: number
  endsAtIso: string

  paid: boolean
  estResale: number
  updatedAtIso: string
}

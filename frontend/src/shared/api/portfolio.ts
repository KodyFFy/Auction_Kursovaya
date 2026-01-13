import { apiFetch } from './http'
import type { PortfolioEntry } from '../types/portfolio'

export async function apiGetPortfolio(): Promise<PortfolioEntry[]> {
  return apiFetch<PortfolioEntry[]>('/api/v1/portfolio')
}

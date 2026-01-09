import type { Currency } from '../types/auction'

type AnyCurrency = Currency | string

function normalizeCurrency(cur: AnyCurrency): { code: 'RUB' | 'USD' | 'EUR'; locale: string } {
  const c = String(cur ?? '').toUpperCase().trim()

  if (c === 'РУБ' || c === 'RUB') return { code: 'RUB', locale: 'ru-RU' }
  if (c === 'EUR') return { code: 'EUR', locale: 'de-DE' }
  if (c === 'USD') return { code: 'USD', locale: 'en-US' }

  // fallback (платформа RU-first)
  return { code: 'RUB', locale: 'ru-RU' }
}

export function useMoney() {
  function format(amount: number, currency: AnyCurrency = 'RUB') {
    const { code, locale } = normalizeCurrency(currency)
    const value = Number.isFinite(amount) ? amount : 0

    try {
      return new Intl.NumberFormat(locale, {
        style: 'currency',
        currency: code,
        currencyDisplay: 'narrowSymbol',
        maximumFractionDigits: 0,
      }).format(value)
    } catch {
      // fallback на простой формат
      const symbol = code === 'RUB' ? '₽' : code === 'EUR' ? '€' : '$'
      return `${symbol} ${Math.round(value).toLocaleString(locale)}`
    }
  }

  return { format }
}

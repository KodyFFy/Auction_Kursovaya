import { computed } from 'vue'
import { useNow } from './useNow'

function pad2(n: number) {
  return String(n).padStart(2, '0')
}

export function useCountdown(endsAtIso: string) {
  const { now } = useNow()
  const endsAtMs = Date.parse(endsAtIso)

  const secondsLeft = computed(() => {
    const diff = Math.max(0, endsAtMs - now.value)
    return Math.floor(diff / 1000)
  })

  const hhmmss = computed(() => {
    const s = secondsLeft.value
    const hh = Math.floor(s / 3600)
    const mm = Math.floor((s % 3600) / 60)
    const ss = s % 60
    return `${pad2(hh)}:${pad2(mm)}:${pad2(ss)}`
  })

  const isEnded = computed(() => secondsLeft.value <= 0)

  return { secondsLeft, hhmmss, isEnded }
}

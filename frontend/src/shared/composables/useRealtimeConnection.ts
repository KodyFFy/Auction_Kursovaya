import { onMounted, onUnmounted, ref } from 'vue'

type RealtimeStatus = 'connecting' | 'online' | 'offline'

export function useRealtimeConnection() {
  const status = ref<RealtimeStatus>('connecting')
  const latencyMs = ref<number | null>(null)

  let t: number | undefined

  onMounted(() => {
    // UI-заглушка: имитируем подключение и пинг.
    status.value = 'connecting'
    setTimeout(() => {
      status.value = 'online'
      latencyMs.value = 18
    }, 400)

    t = window.setInterval(() => {
      if (status.value !== 'online') return
      latencyMs.value = 12 + Math.round(Math.random() * 35)
    }, 2000)
  })

  onUnmounted(() => {
    if (t) window.clearInterval(t)
  })

  return { status, latencyMs }
}

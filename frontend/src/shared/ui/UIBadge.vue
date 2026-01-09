<script setup lang="ts">
import { computed } from 'vue'
import type { LotStatus } from '../types/auction'

const props = defineProps<{
  status: LotStatus | string
}>()

const cls = computed(() => {
  const s = props.status

  if (s === 'ACTIVE' || s === 'WON' || s === 'PAID') {
    return 'aa-badge border-[rgba(16,185,129,0.25)] bg-[rgba(16,185,129,0.12)] text-emerald-200/90'
  }
  if (s === 'HOT' || s === 'PAYMENT_PENDING') {
    return 'aa-badge border-[rgba(245,158,11,0.25)] bg-[rgba(245,158,11,0.10)] text-amber-200/90'
  }
  if (s === 'LOST') {
    return 'aa-badge border-[rgba(251,113,133,0.25)] bg-[rgba(251,113,133,0.10)] text-rose-200/90'
  }
  // ENDED + fallback
  return 'aa-badge border-white/10 bg-white/5 text-white/60'
})
</script>

<template>
  <span :class="cls">
    {{ status }}
  </span>
</template>

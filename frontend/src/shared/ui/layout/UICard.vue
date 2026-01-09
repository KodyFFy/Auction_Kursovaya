<script setup lang="ts">
import { computed } from 'vue'
import { tw } from '../tw'

const props = withDefaults(
  defineProps<{
    hover?: boolean
    padding?: 'sm' | 'md' | 'lg'
  }>(),
  { hover: false, padding: 'md' }
)

const pad = computed(() => {
  if (props.padding === 'sm') return 'p-4'
  if (props.padding === 'lg') return 'p-5'
  return 'p-4'
})

const cls = computed(() => [tw.card, props.hover ? tw.cardHover : '', pad.value])
</script>

<template>
  <div :class="cls">
    <slot />
  </div>
</template>

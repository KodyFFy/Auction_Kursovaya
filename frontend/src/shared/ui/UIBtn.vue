<script setup lang="ts">
import { computed } from 'vue'
import { tw } from './tw'

defineOptions({ inheritAttrs: false })

type Variant = 'primary' | 'ghost' | 'danger' | 'outline'
type Size = 'sm' | 'md'

const props = withDefaults(
  defineProps<{
    variant?: Variant
    size?: Size
    block?: boolean
    as?: 'button' | 'a'
    href?: string
    disabled?: boolean
    loading?: boolean
  }>(),
  { variant: 'ghost', size: 'md', block: false, as: 'button', loading: false }
)

const sizeCls = computed(() => (props.size === 'sm' ? 'px-3 py-2 text-xs rounded-[12px]' : 'px-3 py-2 text-sm'))

const variantCls = computed(() => {
  if (props.variant === 'primary') return tw.btnPrimary
  if (props.variant === 'danger') return tw.btnDanger
  if (props.variant === 'outline') return tw.btnOutline
  return tw.btnGhost
})

const cls = computed(() => [
  tw.btnBase,
  tw.btnHoverLift,
  sizeCls.value,
  variantCls.value,
  props.block ? 'w-full' : '',
])
</script>

<template>
  <a
    v-if="as === 'a'"
    v-bind="$attrs"
    :href="href"
    :class="cls"
    :aria-disabled="disabled || loading"
  >
    <span v-if="loading" class="h-4 w-4 rounded-full border border-white/40 border-t-transparent animate-spin"></span>
    <slot />
  </a>

  <button
    v-else
    v-bind="$attrs"
    :class="cls"
    :disabled="disabled || loading"
  >
    <span v-if="loading" class="h-4 w-4 rounded-full border border-white/40 border-t-transparent animate-spin"></span>
    <slot />
  </button>
</template>

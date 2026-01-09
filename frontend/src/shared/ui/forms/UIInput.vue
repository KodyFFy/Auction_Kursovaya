<script setup lang="ts">
import { tw } from '../tw'

defineProps<{
  modelValue: string | number
  placeholder?: string
  type?: string
}>()

defineEmits<{
  (e: 'update:modelValue', v: string): void
}>()
</script>

<template>
  <input
    :type="type ?? 'text'"
    :value="modelValue"
    :placeholder="placeholder"
    :class="tw.input"
    @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
  />
</template>

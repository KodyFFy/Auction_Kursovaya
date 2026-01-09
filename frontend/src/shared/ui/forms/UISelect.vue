<script setup lang="ts">
import { tw } from '../tw'

export interface UISelectOption {
  label: string
  value: string
  disabled?: boolean
}

defineProps<{
  modelValue: string
  options: UISelectOption[]
}>()

defineEmits<{
  (e: 'update:modelValue', v: string): void
}>()
</script>

<template>
  <div class="relative">
    <select
      :value="modelValue"
      :class="[tw.input, 'appearance-none pr-9']"
      @change="$emit('update:modelValue', ($event.target as HTMLSelectElement).value)"
    >
      <option v-for="o in options" :key="o.value" :value="o.value" :disabled="o.disabled">
        {{ o.label }}
      </option>
    </select>

    <div class="pointer-events-none absolute inset-y-0 right-3 flex items-center text-white/40">
      ▾
    </div>
  </div>
</template>

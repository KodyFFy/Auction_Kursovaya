<script setup lang="ts">
import UIBtn from '../../../shared/ui/UIBtn.vue'
import type { OAuthProvider } from '../model/types'

const props = defineProps<{
  disabled?: boolean
}>()

const emit = defineEmits<{
  (e: 'oauth', provider: OAuthProvider): void
}>()
</script>

<template>
  <div class="grid gap-2">
    <UIBtn :disabled="props.disabled" @click="emit('oauth', 'google')">
      Google (OAuth2 демо)
    </UIBtn>
    <UIBtn :disabled="props.disabled" @click="emit('oauth', 'github')">
      GitHub (OAuth2 демо)
    </UIBtn>
  </div>
</template>

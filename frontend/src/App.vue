<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppShell from './layouts/AppShell.vue'
import AuthShell from './layouts/AuthShell.vue'

const route = useRoute()

const layoutComponent = computed(() => {
  return route.meta.layout === 'auth' ? AuthShell : AppShell
})
</script>

<template>
  <component :is="layoutComponent">
    <router-view />
  </component>
</template>

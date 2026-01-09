<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'

const route = useRoute()
const title = computed(() => (route.meta.title as string) || 'Auth')
</script>

<template>
  <div class="min-h-screen">
    <header class="sticky top-0 z-50 border-b border-white/10 bg-[rgba(10,10,11,0.70)] backdrop-blur">
      <div class="aa-container">
        <div class="flex items-center justify-between gap-3 py-3">
          <RouterLink to="/" class="flex items-center gap-3 min-w-0">
            <div class="h-[38px] w-[38px] rounded-[14px] border border-white/10 bg-white/10 grid place-items-center font-bold tracking-[0.6px]">
              A
            </div>
            <div class="leading-tight min-w-0">
              <div class="text-[13px] text-white/80 truncate">Auction</div>
              <div class="text-[12px] text-white/40 truncate">{{ title }}</div>
            </div>
          </RouterLink>

          <div class="flex items-center gap-2">
            <RouterLink
              to="/lots"
              class="inline-flex items-center justify-center rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-[12px] text-white/85 hover:bg-white/15 hover:border-white/20 transition"
            >
              Лоты
            </RouterLink>
            <RouterLink
              to="/"
              class="inline-flex items-center justify-center rounded-[12px] border border-white/20 bg-transparent px-3 py-2 text-[12px] text-white/80 hover:bg-white/5 hover:border-white/25 transition"
            >
              На главную
            </RouterLink>
          </div>
        </div>
      </div>
    </header>

    <main class="aa-container py-6">
      <div class="mx-auto w-full max-w-[520px]">
        <RouterView />
      </div>

      <div class="mx-auto mt-6 w-full max-w-[520px] text-xs text-white/40">
        Важно: это UI-демо. Реальная авторизация появится после подключения backend (FastAPI + JWT/OAuth2).
      </div>
    </main>
  </div>
</template>

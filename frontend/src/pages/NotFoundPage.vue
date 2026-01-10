<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'

const route = useRoute()
const router = useRouter()

const path = computed(() => String(route.fullPath || route.path || '—'))

function goBack() {
  // если история пустая — вернём на главную
  if (window.history.length > 1) router.back()
  else router.push('/')
}
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div class="min-w-0">
        <div class="text-xs text-white/50">
          <RouterLink to="/" class="text-white/60 hover:text-white/85 underline underline-offset-4">Главная</RouterLink>
          <span class="text-white/35"> / </span>
          <span class="text-white/70">404</span>
        </div>

        <h1 class="m-0 mt-1 text-[18px] font-semibold tracking-[-0.2px]">
          Страница не найдена
        </h1>

        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Такой страницы нет или она была перемещена. Проверь ссылку или вернись в навигацию.
        </p>
      </div>

      <div class="aa-pill">
        <span class="text-white/55">CODE:</span>
        <span class="text-white/90 font-semibold tabular-nums">404</span>
      </div>
    </div>

    <div class="grid gap-3 lg:grid-cols-[1.2fr_0.8fr]">
      <UICard padding="lg">
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <div class="text-xs text-white/50">Запрошенный путь</div>
            <div class="mt-2 rounded-[16px] border border-white/10 bg-white/5 px-3 py-3">
              <div class="text-sm text-white/85 break-words">
                {{ path }}
              </div>
            </div>

            <div class="mt-3 text-xs text-white/50">
              Если ты пришёл сюда из интерфейса, значит где-то есть неправильная ссылка/route.
            </div>
          </div>

          <div class="hidden sm:block rounded-[18px] border border-white/10 bg-gradient-to-br from-white/10 to-white/5 h-[96px] w-[96px] shrink-0">
            <div class="h-full w-full grid place-items-center text-white/40 text-sm select-none">
              404
            </div>
          </div>
        </div>

        <div class="mt-4 grid gap-2 sm:grid-cols-2">
          <UIBtn variant="primary" block @click="goBack">
            Назад
          </UIBtn>

          <RouterLink
            to="/lots"
            class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition text-center"
          >
            Перейти к лотам →
          </RouterLink>
        </div>
      </UICard>

      <UICard padding="lg" class="h-full">
        <div class="text-[13px] font-semibold text-white/85">Быстрые ссылки</div>
        <div class="mt-1 text-xs text-[color:var(--muted)]">
          Самые частые разделы платформы.
        </div>

        <div class="mt-4 grid gap-2">
          <RouterLink
            to="/"
            class="aa-pill hover:bg-white/10 transition justify-between"
          >
            <span class="text-white/75">Главная</span>
            <span class="text-white/40">/</span>
          </RouterLink>

          <RouterLink
            to="/lots"
            class="aa-pill hover:bg-white/10 transition justify-between"
          >
            <span class="text-white/75">Активные лоты</span>
            <span class="text-white/40">/lots</span>
          </RouterLink>

          <RouterLink
            to="/about"
            class="aa-pill hover:bg-white/10 transition justify-between"
          >
            <span class="text-white/75">О компании</span>
            <span class="text-white/40">/about</span>
          </RouterLink>
        </div>
      </UICard>
    </div>
  </section>
</template>

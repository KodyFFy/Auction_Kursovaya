<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import type { Lot } from '../types/auction'
import { useMoney } from '../composables/useMoney'
import { useCountdown } from '../composables/useCountdown'

import UICard from './layout/UICard.vue'
import UIBadge from './UIBadge.vue'

const props = defineProps<{ lot: Lot }>()

const { format } = useMoney()
const { hhmmss, isEnded } = useCountdown(props.lot.endsAtIso)

function normalizeImgUrl(raw: unknown): string {
  const u = String(raw ?? '').trim()
  if (!u) return ''
  if (u.startsWith('http://') || u.startsWith('https://')) return u
  if (u.startsWith('/')) return u
  if (u.startsWith('data:') || u.startsWith('blob:')) return u
  return ''
}

const coverUrl = computed(() => {
  const first = props.lot.images?.[0]
  return normalizeImgUrl(first)
})

const timerCls = computed(() => {
  if (isEnded.value) return 'text-rose-200/90'
  if (props.lot.status === 'HOT') return 'text-amber-200/90'
  return 'text-white/80'
})
</script>

<template>
  <RouterLink :to="`/lots/${lot.id}`" class="block">
    <UICard hover padding="md">
      <div
        class="h-[140px] rounded-[16px] border border-white/10 bg-gradient-to-br from-white/10 to-white/5
               relative overflow-hidden"
      >
        <div
          class="absolute -top-14 -right-14 h-40 w-40 rounded-full bg-emerald-500/15 blur-2xl"
          aria-hidden="true"
        ></div>

        <img
          v-if="coverUrl"
          :src="coverUrl"
          alt=""
          class="absolute inset-0 h-full w-full object-cover"
          loading="lazy"
        />

        <!-- легкая затемняющая маска для читабельности -->
        <div class="absolute inset-0 bg-black/15"></div>
      </div>

      <div class="mt-3 flex items-start justify-between gap-3">
        <h3
          class="m-0 text-[14px] font-semibold tracking-[-0.1px] text-white/90
                 overflow-hidden text-ellipsis"
          style="display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical;"
        >
          {{ lot.title }}
        </h3>
        <UIBadge :status="lot.status" />
      </div>

      <div class="mt-2 flex items-end justify-between gap-3 text-[12px] text-[color:var(--muted)]">
        <div>
          <div class="text-[11px] text-[color:var(--subtle)]">Текущая ставка</div>
          <div class="text-[15px] font-bold tracking-[-0.2px] text-white/90">
            {{ format(lot.currentPrice, lot.currency) }}
          </div>
        </div>

        <div class="text-right">
          <div class="text-[11px] text-[color:var(--subtle)]">До конца</div>
          <div class="tabular-nums" :class="timerCls">{{ hhmmss }}</div>
          <div class="mt-[2px] text-[11px] text-[color:var(--subtle)]">Ставок: {{ lot.bidsCount }}</div>
        </div>
      </div>
    </UICard>
  </RouterLink>
</template>

<script setup lang="ts">
import type { Bid } from '../../../shared/types/auction'
import UICard from '../../../shared/ui/layout/UICard.vue'
import { useMoney } from '../../../shared/composables/useMoney'

defineProps<{ bids: Bid[] }>()

const { format } = useMoney()
</script>

<template>
  <UICard>
    <div class="flex items-center justify-between">
      <div class="text-sm font-medium text-white/80">История ставок (real-time UI)</div>
      <div class="text-xs text-white/40">демо</div>
    </div>

    <div class="mt-3 space-y-2">
      <div
        v-for="b in bids.slice(0, 12)"
        :key="b.id"
        class="flex items-center justify-between rounded-xl border border-white/10 bg-white/5 px-3 py-2 text-sm"
        :class="b.isYou ? 'border-emerald-300/20 bg-emerald-500/10' : ''"
      >
        <div class="min-w-0">
          <div class="text-white/80 truncate">
            {{ b.userLabel }}
            <span v-if="b.isYou" class="text-xs text-emerald-300">· you</span>
          </div>
          <div class="text-xs text-white/40">
            {{ new Date(b.createdAtIso).toLocaleTimeString('ru-RU') }}
          </div>
        </div>

        <div class="font-medium text-white">
          {{ format(b.amount, b.currency) }}
        </div>
      </div>

      <div v-if="bids.length === 0" class="text-sm text-white/60">
        Пока нет ставок.
      </div>
    </div>
  </UICard>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'

import LotCard from '../shared/ui/LotCard.vue'
import { mockLots } from '../shared/mocks/lots'
import { apiListLots } from '../shared/api/lots'
import type { Lot } from '../shared/types/auction'

import { useNow } from '../shared/composables/useNow'
import { useMoney } from '../shared/composables/useMoney'

type SortKey = 'ENDING' | 'PRICE_ASC' | 'PRICE_DESC' | 'POPULAR'

const { now } = useNow()
const { format } = useMoney()

const allLots = ref<Lot[]>(mockLots)
const lotsLoading = ref(false)
const lotsError = ref<string | null>(null)

async function loadLotsFromApi() {
  lotsLoading.value = true
  try {
    const res = await apiListLots({ limit: 200 })
    allLots.value = Array.isArray(res) ? res : mockLots
    lotsError.value = null
  } catch {
    allLots.value = mockLots
    lotsError.value = 'Не удалось загрузить лоты с бэкенда. Использую демо-данные.'
  } finally {
    lotsLoading.value = false
  }
}

onMounted(() => {
  loadLotsFromApi()
})

const q = ref('')
const category = ref('ALL')
const status = ref('ALL')
const sort = ref<SortKey>('ENDING')

// UIInput отдаёт строку, поэтому фильтры держим строками
const minStr = ref('')
const maxStr = ref('')
const endStr = ref('')

const sortOptions = [
  { label: 'Скоро завершатся', value: 'ENDING' },
  { label: 'Цена: по возрастанию', value: 'PRICE_ASC' },
  { label: 'Цена: по убыванию', value: 'PRICE_DESC' },
  { label: 'Популярные', value: 'POPULAR' },
]

const categoryOptions = computed(() => {
  const set = new Set<string>()
  for (const l of allLots.value) set.add(String(l.category ?? 'OTHER'))
  const arr = Array.from(set).sort()
  return [{ label: 'Все категории', value: 'ALL' }, ...arr.map((c) => ({ label: c, value: c }))]
})

const statusOptions = [
  { label: 'Все статусы', value: 'ALL' },
  { label: 'ACTIVE', value: 'ACTIVE' },
  { label: 'HOT', value: 'HOT' },
  { label: 'ENDED', value: 'ENDED' },
]

function endsInMinutes(iso: string) {
  const d = new Date(iso)
  const ms = d.getTime() - now.value.getTime()
  return Math.floor(ms / 60000)
}

function parseNum(v: string): number | null {
  const t = v.trim()
  if (!t) return null
  const n = Number(t.replace(',', '.'))
  return Number.isFinite(n) ? n : null
}

const filtered = computed(() => {
  let out = allLots.value.slice()

  const qq = q.value.trim().toLowerCase()
  if (qq) {
    out = out.filter((l) => {
      const title = String(l.title ?? '').toLowerCase()
      const cat = String(l.category ?? '').toLowerCase()
      return title.includes(qq) || cat.includes(qq) || String(l.id).toLowerCase().includes(qq)
    })
  }

  if (category.value !== 'ALL') out = out.filter((l) => String(l.category) === category.value)
  if (status.value !== 'ALL') out = out.filter((l) => String(l.status) === status.value)

  const min = parseNum(minStr.value)
  const max = parseNum(maxStr.value)
  const end = parseNum(endStr.value)

  if (min !== null) out = out.filter((l) => Number(l.currentPrice) >= min)
  if (max !== null) out = out.filter((l) => Number(l.currentPrice) <= max)

  if (end !== null) {
    out = out.filter((l) => {
      const iso = String((l as any).endsAtIso ?? '')
      if (!iso) return false
      const mins = endsInMinutes(iso)
      return mins >= 0 && mins <= end
    })
  }

  if (sort.value === 'ENDING') {
    out.sort((a, b) => {
      const da = new Date(String((a as any).endsAtIso ?? '')).getTime()
      const db = new Date(String((b as any).endsAtIso ?? '')).getTime()
      return da - db
    })
  }

  if (sort.value === 'PRICE_ASC') out.sort((a, b) => Number(a.currentPrice) - Number(b.currentPrice))
  if (sort.value === 'PRICE_DESC') out.sort((a, b) => Number(b.currentPrice) - Number(a.currentPrice))
  if (sort.value === 'POPULAR') out.sort((a, b) => Number(b.bidsCount) - Number(a.bidsCount))

  return out
})

const hotLots = computed(() => filtered.value.filter((l) => String(l.status) === 'HOT').slice(0, 4))

const stats = computed(() => {
  const total = allLots.value.length
  const active = allLots.value.filter((l) => String(l.status) !== 'ENDED').length
  const ended = allLots.value.filter((l) => String(l.status) === 'ENDED').length
  const bids = allLots.value.reduce((acc, l) => acc + Number(l.bidsCount ?? 0), 0)
  return { total, active, ended, bids }
})

function resetFilters() {
  q.value = ''
  category.value = 'ALL'
  status.value = 'ALL'
  sort.value = 'ENDING'
  minStr.value = ''
  maxStr.value = ''
  endStr.value = ''
}
</script>

<template>
  <section class="space-y-4">
    <div v-if="lotsError" class="aa-card p-3 shadow-none border border-amber-500/20 bg-amber-500/10 text-amber-200/90 text-sm">
      {{ lotsError }}
    </div>

    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div class="min-w-0">
        <div class="text-xs text-white/50">Аукцион · Лоты</div>
        <h1 class="m-0 mt-1 text-[18px] font-semibold tracking-[-0.2px]">Список лотов</h1>
        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Поиск, фильтры и сортировка. Данные: backend (/api/v1/lots) с fallback на демо.
        </p>
      </div>

      <div class="flex items-center gap-2 flex-wrap">
        <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">TOTAL: {{ stats.total }}</span>
        <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">ACTIVE: {{ stats.active }}</span>
        <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">ENDED: {{ stats.ended }}</span>
        <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">BIDS: {{ stats.bids }}</span>
      </div>
    </div>

    <UICard padding="lg">
      <div class="grid gap-3 lg:grid-cols-[1fr_180px_180px_180px]">
        <div class="min-w-0">
          <div class="text-xs text-[color:var(--subtle)]">Поиск</div>
          <div class="mt-2">
            <UIInput v-model="q" placeholder="Название, категория или ID…" />
          </div>
        </div>

        <div>
          <div class="text-xs text-[color:var(--subtle)]">Категория</div>
          <select
            v-model="category"
            class="mt-2 w-full rounded-[14px] border border-white/10 bg-white/5 px-3 py-[11px] text-sm text-white/80 outline-none focus:border-white/20"
          >
            <option v-for="o in categoryOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>

        <div>
          <div class="text-xs text-[color:var(--subtle)]">Статус</div>
          <select
            v-model="status"
            class="mt-2 w-full rounded-[14px] border border-white/10 bg-white/5 px-3 py-[11px] text-sm text-white/80 outline-none focus:border-white/20"
          >
            <option v-for="o in statusOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>

        <div>
          <div class="text-xs text-[color:var(--subtle)]">Сортировка</div>
          <select
            v-model="sort"
            class="mt-2 w-full rounded-[14px] border border-white/10 bg-white/5 px-3 py-[11px] text-sm text-white/80 outline-none focus:border-white/20"
          >
            <option v-for="o in sortOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
          </select>
        </div>
      </div>

      <div class="mt-3 grid gap-3 md:grid-cols-3">
        <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
          <div class="text-xs text-[color:var(--subtle)]">Цена от</div>
          <div class="mt-2">
            <UIInput v-model="minStr" type="number" placeholder="0" />
          </div>
        </div>

        <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
          <div class="text-xs text-[color:var(--subtle)]">Цена до</div>
          <div class="mt-2">
            <UIInput v-model="maxStr" type="number" placeholder="∞" />
          </div>
        </div>

        <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
          <div class="text-xs text-[color:var(--subtle)]">Завершится в (мин)</div>
          <div class="mt-2">
            <UIInput v-model="endStr" type="number" placeholder="например 60" />
          </div>
        </div>
      </div>

      <div class="mt-3 flex items-center justify-between gap-2 flex-wrap">
        <div class="text-xs text-white/55">
          Найдено: <span class="text-white/80 font-semibold">{{ filtered.length }}</span>
        </div>
        <div class="flex items-center gap-2">
          <UIBtn variant="ghost" @click="resetFilters">Сбросить</UIBtn>
          <UIBtn variant="ghost" @click="loadLotsFromApi">Обновить</UIBtn>
        </div>
      </div>
    </UICard>

    <UICard v-if="lotsLoading" padding="lg">
      <div class="flex items-center justify-between">
        <div class="text-sm text-white/80 font-semibold">Загрузка лотов…</div>
        <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">api</span>
      </div>
      <div class="mt-2 text-sm text-white/55">Идёт запрос к backend (/api/v1/lots).</div>
    </UICard>

    <div v-else class="space-y-3">
      <div v-if="hotLots.length" class="grid gap-3 lg:grid-cols-4">
        <RouterLink v-for="l in hotLots" :key="l.id" :to="`/lots/${l.id}`" class="block">
          <UICard padding="md" class="hover:bg-white/10 transition">
            <div class="flex items-center justify-between gap-2">
              <div class="text-xs text-amber-200/90">HOT</div>
              <div class="text-xs text-white/50">{{ l.category }}</div>
            </div>
            <div class="mt-2 text-[13px] font-semibold text-white/90 truncate">{{ l.title }}</div>
            <div class="mt-2 text-xs text-white/70 tabular-nums">
              {{ format(l.currentPrice, l.currency) }} · bids {{ l.bidsCount }}
            </div>
          </UICard>
        </RouterLink>
      </div>

      <div class="grid gap-3 lg:grid-cols-3">
        <LotCard v-for="lot in filtered" :key="lot.id" :lot="lot" />
      </div>

      <UICard v-if="filtered.length === 0" padding="lg">
        <div class="text-sm text-white/80 font-semibold">Ничего не найдено</div>
        <div class="mt-2 text-sm text-white/60">Попробуй изменить фильтры или поиск.</div>
      </UICard>
    </div>
  </section>
</template>

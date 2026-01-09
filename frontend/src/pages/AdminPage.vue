<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'

import type { Lot } from '../shared/types/auction'
import { mockLots } from '../shared/mocks/lots'
import { useMoney } from '../shared/composables/useMoney'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'
import UISelect from '../shared/ui/forms/UISelect.vue'
import UIBadge from '../shared/ui/UIBadge.vue'

type AdminTab = 'LOTS' | 'ACTIVITY'

type ActivityEvent = {
  id: string
  atIso: string
  actor: string
  action: string
  meta: string
  tone: 'ok' | 'warn' | 'danger' | 'neutral'
}

type LotStatusAdmin = 'ACTIVE' | 'HOT' | 'ENDED' | 'WON' | 'LOST' | 'PAID'

const { format } = useMoney()

/* Local mutable lots (admin should be able to create/edit/delete in UI) */
const lots = ref<Lot[]>(mockLots.map((l) => ({ ...l })))

/* Activity feed (demo) */
const activity = ref<ActivityEvent[]>([
  {
    id: 'seed-1',
    atIso: new Date(Date.now() - 7 * 60_000).toISOString(),
    actor: 'system',
    action: 'ws.connected',
    meta: 'Realtime channel established',
    tone: 'neutral',
  },
  {
    id: 'seed-2',
    atIso: new Date(Date.now() - 4 * 60_000).toISOString(),
    actor: 'user#412',
    action: 'bid.placed',
    meta: 'Lot #1001, +$25',
    tone: 'ok',
  },
])

function pushActivity(e: Omit<ActivityEvent, 'id' | 'atIso'>) {
  activity.value.unshift({
    id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
    atIso: new Date().toISOString(),
    ...e,
  })
}

function safeDateTime(iso: string): string {
  const d = new Date(iso)
  if (!Number.isFinite(d.getTime())) return '—'
  try {
    return d.toLocaleString()
  } catch {
    return '—'
  }
}

/* Tabs */
const tab = ref<AdminTab>('LOTS')

/* Filters */
const q = ref('')
const status = ref<'ALL' | LotStatusAdmin>('ALL')
const category = ref<'ALL' | string>('ALL')
const sort = ref<'UPDATED' | 'ENDING' | 'PRICE_DESC' | 'BIDS_DESC'>('ENDING')

const categoryOptions = computed(() => {
  const set = new Set<string>()
  for (const l of lots.value) set.add(String((l as any).category ?? 'OTHER'))
  const arr = Array.from(set).sort()
  return [{ label: 'Все', value: 'ALL' }, ...arr.map((c) => ({ label: c, value: c }))] as const
})

const statusOptions = [
  { label: 'Все', value: 'ALL' },
  { label: 'ACTIVE', value: 'ACTIVE' },
  { label: 'HOT', value: 'HOT' },
  { label: 'ENDED', value: 'ENDED' },
  { label: 'WON', value: 'WON' },
  { label: 'LOST', value: 'LOST' },
  { label: 'PAID', value: 'PAID' },
] as const

const sortOptions = [
  { label: 'По окончанию', value: 'ENDING' },
  { label: 'По цене (desc)', value: 'PRICE_DESC' },
  { label: 'По ставкам', value: 'BIDS_DESC' },
  { label: 'По обновлению (demo)', value: 'UPDATED' },
] as const

const filtered = computed(() => {
  const query = q.value.trim().toLowerCase()

  let out = lots.value.filter((l) => {
    const s = String((l as any).status ?? '')
    const c = String((l as any).category ?? 'OTHER')

    if (status.value !== 'ALL' && s !== status.value) return false
    if (category.value !== 'ALL' && c !== category.value) return false

    if (query) {
      const hay = `${l.title} ${l.id} ${c} ${s}`.toLowerCase()
      if (!hay.includes(query)) return false
    }
    return true
  })

  out = out.slice().sort((a, b) => {
    if (sort.value === 'ENDING') return Date.parse(a.endsAtIso) - Date.parse(b.endsAtIso)
    if (sort.value === 'PRICE_DESC') return (b.currentPrice ?? 0) - (a.currentPrice ?? 0)
    if (sort.value === 'BIDS_DESC') return (b.bidsCount ?? 0) - (a.bidsCount ?? 0)
    // UPDATED (demo): stable order by id string desc
    return String(b.id).localeCompare(String(a.id))
  })

  return out
})

/* Modal: create/edit */
const modalOpen = ref(false)
const modalMode = ref<'create' | 'edit'>('create')
const editingId = ref<string | null>(null)

const draft = reactive({
  title: '',
  category: 'OTHER',
  status: 'ACTIVE' as LotStatusAdmin,
  currency: 'USD',
  priceStr: '100',
  endsAtIso: new Date(Date.now() + 3 * 60 * 60_000).toISOString(),
  bidsStr: '0',
})

function resetDraft() {
  draft.title = ''
  draft.category = 'OTHER'
  draft.status = 'ACTIVE'
  draft.currency = 'USD'
  draft.priceStr = '100'
  draft.endsAtIso = new Date(Date.now() + 3 * 60 * 60_000).toISOString()
  draft.bidsStr = '0'
}

function openCreate() {
  modalMode.value = 'create'
  editingId.value = null
  resetDraft()
  modalOpen.value = true
}

function openEdit(l: Lot) {
  modalMode.value = 'edit'
  editingId.value = String(l.id)

  draft.title = l.title
  draft.category = String((l as any).category ?? 'OTHER')
  draft.status = String((l as any).status ?? 'ACTIVE') as LotStatusAdmin
  draft.currency = String((l as any).currency ?? 'USD')
  draft.priceStr = String(l.currentPrice ?? 0)
  draft.endsAtIso = l.endsAtIso
  draft.bidsStr = String(l.bidsCount ?? 0)

  modalOpen.value = true
}

function closeModal() {
  modalOpen.value = false
}

function parseNum(v: string): number | null {
  const t = v.trim()
  if (!t) return null
  const n = Number.parseFloat(t.replace(',', '.'))
  return Number.isFinite(n) ? n : null
}

function parseIntOrNull(v: string): number | null {
  const t = v.trim()
  if (!t) return null
  const n = Number.parseInt(t, 10)
  return Number.isFinite(n) ? n : null
}

const modalError = ref<string | null>(null)

function saveLot() {
  modalError.value = null

  const price = parseNum(draft.priceStr)
  const bids = parseIntOrNull(draft.bidsStr)
  const endsMs = Date.parse(draft.endsAtIso)

  if (!draft.title.trim()) {
    modalError.value = 'Укажи название лота.'
    return
  }
  if (price === null || price < 0) {
    modalError.value = 'Некорректная цена.'
    return
  }
  if (bids === null || bids < 0) {
    modalError.value = 'Некорректное число ставок.'
    return
  }
  if (!Number.isFinite(endsMs) || endsMs <= 0) {
    modalError.value = 'Некорректная дата окончания (endsAtIso).'
    return
  }

  if (modalMode.value === 'create') {
    const id = `A-${Math.random().toString(16).slice(2, 7).toUpperCase()}`
    const newLot: Lot = {
      id,
      title: draft.title.trim(),
      currentPrice: price,
      currency: draft.currency as any,
      endsAtIso: new Date(endsMs).toISOString(),
      bidsCount: bids,
      category: draft.category as any,
      status: draft.status as any,
    } as any

    lots.value.unshift(newLot)

    pushActivity({
      actor: 'admin',
      action: 'lot.created',
      meta: `Lot ${id} (${draft.status})`,
      tone: 'ok',
    })
  } else {
    const id = editingId.value
    if (!id) return

    const idx = lots.value.findIndex((x) => String(x.id) === id)
    if (idx === -1) {
      modalError.value = 'Лот для редактирования не найден.'
      return
    }

    const updated: Lot = {
      ...(lots.value[idx] as any),
      title: draft.title.trim(),
      currentPrice: price,
      currency: draft.currency as any,
      endsAtIso: new Date(endsMs).toISOString(),
      bidsCount: bids,
      category: draft.category as any,
      status: draft.status as any,
    } as any

    lots.value.splice(idx, 1, updated)

    pushActivity({
      actor: 'admin',
      action: 'lot.updated',
      meta: `Lot ${id} (${draft.status})`,
      tone: 'neutral',
    })
  }

  closeModal()
}

/* Delete (demo confirm) */
const deleteConfirmId = ref<string | null>(null)

function askDelete(id: string) {
  deleteConfirmId.value = id
}

function cancelDelete() {
  deleteConfirmId.value = null
}

function confirmDelete() {
  const id = deleteConfirmId.value
  if (!id) return

  const before = lots.value.length
  lots.value = lots.value.filter((l) => String(l.id) !== id)

  if (lots.value.length !== before) {
    pushActivity({
      actor: 'admin',
      action: 'lot.deleted',
      meta: `Lot ${id}`,
      tone: 'danger',
    })
  }

  deleteConfirmId.value = null
}

/* Status quick actions */
function setStatus(l: Lot, next: LotStatusAdmin) {
  const idx = lots.value.findIndex((x) => String(x.id) === String(l.id))
  if (idx === -1) return

  const prev = String((lots.value[idx] as any).status ?? '')
  const updated = { ...(lots.value[idx] as any), status: next } as Lot

  lots.value.splice(idx, 1, updated)

  pushActivity({
    actor: 'admin',
    action: 'lot.status',
    meta: `Lot ${l.id}: ${prev} → ${next}`,
    tone: next === 'HOT' ? 'warn' : next === 'ENDED' ? 'neutral' : 'ok',
  })
}

const totals = computed(() => {
  const all = lots.value.length
  const active = lots.value.filter((l) => String((l as any).status) === 'ACTIVE').length
  const hot = lots.value.filter((l) => String((l as any).status) === 'HOT').length
  const ended = lots.value.filter((l) => String((l as any).status) === 'ENDED').length
  return { all, active, hot, ended }
})
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div>
        <h1 class="m-0 text-[18px] font-semibold tracking-[-0.2px]">Админ-панель</h1>
        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Табличная админка: управление лотами и просмотр активности. Только UI (без backend-логики).
        </p>
      </div>

      <div class="flex gap-2">
        <button
          class="aa-pill hover:bg-white/10 transition"
          type="button"
          :class="tab === 'LOTS' ? 'bg-white/10' : ''"
          @click="tab = 'LOTS'"
        >
          Лоты
        </button>
        <button
          class="aa-pill hover:bg-white/10 transition"
          type="button"
          :class="tab === 'ACTIVITY' ? 'bg-white/10' : ''"
          @click="tab = 'ACTIVITY'"
        >
          Активность
        </button>
      </div>
    </div>

    <!-- LOTS TAB -->
    <template v-if="tab === 'LOTS'">
      <div class="grid gap-3 md:grid-cols-4">
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">Всего лотов</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums">{{ totals.all }}</div>
        </UICard>
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">ACTIVE</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums">{{ totals.active }}</div>
        </UICard>
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">HOT</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums text-amber-200/90">{{ totals.hot }}</div>
        </UICard>
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">ENDED</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums text-white/80">{{ totals.ended }}</div>
        </UICard>
      </div>

      <UICard padding="lg">
        <div class="grid gap-2 md:grid-cols-[1fr_220px_220px_220px_auto] md:items-center">
          <UIInput v-model="q" placeholder="Поиск по ID/названию/категории/статусу…" />
          <UISelect v-model="status" :options="statusOptions as any" />
          <UISelect v-model="category" :options="categoryOptions as any" />
          <UISelect v-model="sort" :options="sortOptions as any" />
          <UIBtn variant="primary" @click="openCreate">Создать лот</UIBtn>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">
          Фильтры и сортировка соответствуют будущим параметрам API: <span class="text-white/70">GET /admin/lots</span>.
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">Управление лотами</div>
          <span class="aa-badge">demo CRUD</span>
        </div>

        <div class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
          <div class="grid grid-cols-[110px_1fr_160px_170px_150px_220px] bg-white/5 text-xs text-white/60 px-3 py-2">
            <div>Статус</div>
            <div>Лот</div>
            <div class="text-right">Цена</div>
            <div class="text-right">Окончание</div>
            <div class="text-right">Ставок</div>
            <div class="text-right">Действия</div>
          </div>

          <div class="max-h-[560px] overflow-auto">
            <div
              v-for="l in filtered"
              :key="String(l.id)"
              class="grid grid-cols-[110px_1fr_160px_170px_150px_220px] px-3 py-3 text-sm border-t border-white/10 items-center"
            >
              <div>
                <UIBadge :status="String((l as any).status ?? 'ACTIVE')" />
              </div>

              <div class="min-w-0">
                <div class="text-sm font-semibold text-white/90 truncate">{{ l.title }}</div>
                <div class="mt-1 text-xs text-[color:var(--muted)]">
                  ID: <span class="text-white/70">{{ l.id }}</span>
                  <span class="text-white/40">·</span>
                  {{ (l as any).category ?? 'OTHER' }}
                </div>
              </div>

              <div class="text-right text-sm font-semibold text-white/90 tabular-nums">
                {{ format(l.currentPrice, (l as any).currency ?? 'USD') }}
              </div>

              <div class="text-right text-xs text-white/70 tabular-nums">
                {{ safeDateTime(l.endsAtIso) }}
              </div>

              <div class="text-right text-sm text-white/85 tabular-nums">
                {{ l.bidsCount }}
              </div>

              <div class="flex justify-end gap-2 flex-wrap">
                <RouterLink
                  :to="`/lots/${l.id}`"
                  class="inline-flex items-center justify-center rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-xs text-white/85 hover:bg-white/15 hover:border-white/20 transition"
                >
                  Открыть
                </RouterLink>

                <button
                  class="inline-flex items-center justify-center rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-xs text-white/85 hover:bg-white/15 hover:border-white/20 transition"
                  type="button"
                  @click="openEdit(l)"
                >
                  Редакт.
                </button>

                <button
                  class="inline-flex items-center justify-center rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-xs text-white/85 hover:bg-white/15 hover:border-white/20 transition"
                  type="button"
                  @click="askDelete(String(l.id))"
                >
                  Удалить
                </button>
              </div>

              <!-- Quick status row -->
              <div class="col-span-6 mt-2 flex items-center justify-between gap-2 flex-wrap">
                <div class="text-xs text-[color:var(--subtle)]">
                  Быстрые статусы (UI):
                </div>
                <div class="flex gap-2 flex-wrap justify-end">
                  <button
                    class="aa-pill hover:bg-white/10 transition"
                    type="button"
                    @click="setStatus(l, 'ACTIVE')"
                  >
                    ACTIVE
                  </button>
                  <button
                    class="aa-pill hover:bg-white/10 transition"
                    type="button"
                    @click="setStatus(l, 'HOT')"
                  >
                    HOT
                  </button>
                  <button
                    class="aa-pill hover:bg-white/10 transition"
                    type="button"
                    @click="setStatus(l, 'ENDED')"
                  >
                    ENDED
                  </button>
                </div>
              </div>
            </div>

            <div v-if="filtered.length === 0" class="px-3 py-6 text-sm text-white/70">
              По текущим фильтрам ничего не найдено.
            </div>
          </div>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">
          В production: права доступа, аудит изменений, валидация DTO, серверная пагинация, real-time обновления таблицы.
        </div>
      </UICard>
    </template>

    <!-- ACTIVITY TAB -->
    <template v-else>
      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">Активность пользователей</div>
          <span class="aa-badge">feed</span>
        </div>

        <div class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
          <div class="grid grid-cols-[170px_140px_160px_1fr] bg-white/5 text-xs text-white/60 px-3 py-2">
            <div>Время</div>
            <div>Actor</div>
            <div>Action</div>
            <div>Meta</div>
          </div>

          <div class="max-h-[560px] overflow-auto">
            <div
              v-for="e in activity"
              :key="e.id"
              class="grid grid-cols-[170px_140px_160px_1fr] px-3 py-3 text-sm border-t border-white/10 items-center"
            >
              <div class="text-xs text-white/60 tabular-nums">
                {{ safeDateTime(e.atIso) }}
              </div>

              <div class="text-xs text-white/80 truncate">
                {{ e.actor }}
              </div>

              <div
                class="text-xs font-semibold"
                :class="
                  e.tone === 'ok'
                    ? 'text-emerald-200/90'
                    : e.tone === 'warn'
                      ? 'text-amber-200/90'
                      : e.tone === 'danger'
                        ? 'text-rose-200/90'
                        : 'text-white/70'
                "
              >
                {{ e.action }}
              </div>

              <div class="text-xs text-white/70 truncate">
                {{ e.meta }}
              </div>
            </div>
          </div>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">
          В production: события из Kafka/Redis + WebSocket, фильтры по типу события, экспорт, и корреляция с user/session.
        </div>
      </UICard>
    </template>

    <!-- Delete confirm -->
    <div v-if="deleteConfirmId" class="fixed inset-0 z-[70] grid place-items-center p-4">
      <div class="absolute inset-0 bg-black/60" @click="cancelDelete"></div>

      <div class="relative w-[520px] max-w-[calc(100vw-32px)] aa-card p-5 shadow-none border-white/10 bg-[rgba(10,10,11,0.92)] backdrop-blur">
        <div class="text-[13px] font-semibold text-rose-200/90">Удалить лот?</div>
        <div class="mt-2 text-sm text-white/80">
          ID: <span class="text-white/90 font-semibold">{{ deleteConfirmId }}</span>. Действие необратимо (demo).
        </div>

        <div class="mt-4 flex justify-end gap-2">
          <UIBtn variant="outline" @click="cancelDelete">Отмена</UIBtn>
          <UIBtn variant="primary" @click="confirmDelete">Удалить</UIBtn>
        </div>
      </div>
    </div>

    <!-- Create/Edit modal -->
    <div v-if="modalOpen" class="fixed inset-0 z-[70] grid place-items-center p-4">
      <div class="absolute inset-0 bg-black/60" @click="closeModal"></div>

      <div class="relative w-[720px] max-w-[calc(100vw-32px)] aa-card p-5 shadow-none border-white/10 bg-[rgba(10,10,11,0.92)] backdrop-blur">
        <div class="flex items-start justify-between gap-3">
          <div>
            <div class="text-[13px] font-semibold text-white/90">
              {{ modalMode === 'create' ? 'Создать лот' : 'Редактировать лот' }}
            </div>
            <div class="mt-1 text-xs text-[color:var(--subtle)]">
              UI-форма без backend. Позже заменим на POST/PATCH `/admin/lots`.
            </div>
          </div>

          <button
            class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-3 py-2 text-sm text-white/85 hover:bg-white/15 transition"
            type="button"
            @click="closeModal"
          >
            ✕
          </button>
        </div>

        <div class="mt-4 grid gap-3 md:grid-cols-2">
          <div class="space-y-1 md:col-span-2">
            <div class="text-xs text-[color:var(--subtle)]">Название</div>
            <UIInput v-model="draft.title" placeholder="Например: Vintage Watch, 1960" />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Категория</div>
            <UIInput v-model="draft.category" placeholder="Например: Watches" />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Статус</div>
            <UISelect
              v-model="draft.status"
              :options="statusOptions.filter(o => o.value !== 'ALL') as any"
            />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Цена (currentPrice)</div>
            <UIInput v-model="draft.priceStr" placeholder="100" />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Ставок (bidsCount)</div>
            <UIInput v-model="draft.bidsStr" placeholder="0" />
          </div>

          <div class="space-y-1 md:col-span-2">
            <div class="text-xs text-[color:var(--subtle)]">Окончание (ISO)</div>
            <UIInput v-model="draft.endsAtIso" placeholder="2026-01-09T12:00:00.000Z" />
            <div class="text-xs text-[color:var(--subtle)]">
              Рекомендация: хранить UTC ISO; форматирование делать на клиенте.
            </div>
          </div>
        </div>

        <div v-if="modalError" class="mt-3 text-xs text-rose-200/90">
          {{ modalError }}
        </div>

        <div class="mt-5 flex justify-end gap-2">
          <UIBtn variant="outline" @click="closeModal">Отмена</UIBtn>
          <UIBtn variant="primary" @click="saveLot">
            {{ modalMode === 'create' ? 'Создать' : 'Сохранить' }}
          </UIBtn>
        </div>
      </div>
    </div>
  </section>
</template>

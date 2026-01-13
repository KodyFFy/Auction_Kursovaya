<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'

import type { Lot, LotCategory, LotStatus } from '../shared/types/auction'
import { useMoney } from '../shared/composables/useMoney'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'
import UISelect from '../shared/ui/forms/UISelect.vue'
import UIBadge from '../shared/ui/UIBadge.vue'

import { ApiError } from '../shared/api/http'
import {
  apiAdminListLots,
  apiAdminCreateLot,
  apiAdminUpdateLot,
  apiAdminDeleteLot,
  apiAdminUploadLotImage,
  apiAdminRemoveLotImage,
  apiAdminForceEndLot,
} from '../shared/api/adminLots'

type AdminTab = 'LOTS' | 'ACTIVITY'

type ActivityEvent = {
  id: string
  atIso: string
  actor: string
  action: string
  meta: string
  tone: 'ok' | 'warn' | 'danger' | 'neutral'
}

const { format } = useMoney()

/* Валюта фиксируется на уровне UI */
const FIXED_CURRENCY = 'РУБ' as const

/* Backend lots (admin CRUD) */
const lots = ref<Lot[]>([])
const loading = ref(false)
const loadError = ref<string | null>(null)

/* Пагинация */
const pageSize = ref<'25' | '50' | '100' | '200'>('50')
const pageOffset = ref(0)
const lastPageCount = ref(0)

const pageSizeOptions = [
  { label: '25', value: '25' },
  { label: '50', value: '50' },
  { label: '100', value: '100' },
  { label: '200', value: '200' },
] as const

const pageLimit = computed(() => {
  const n = Number(pageSize.value)
  return Number.isFinite(n) && n > 0 ? n : 50
})

const pageIndex = computed(() => Math.floor(pageOffset.value / pageLimit.value) + 1)
const canPrev = computed(() => pageOffset.value > 0 && !loading.value)
const canNext = computed(() => lastPageCount.value === pageLimit.value && !loading.value)

/* Activity feed (demo/local) */
const activity = ref<ActivityEvent[]>([
  {
    id: 'seed-1',
    atIso: new Date(Date.now() - 7 * 60_000).toISOString(),
    actor: 'system',
    action: 'admin.ui.ready',
    meta: 'Admin panel initialized',
    tone: 'neutral',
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

/* Filters (mapped to backend query) */
const q = ref('')
const status = ref<'ALL' | LotStatus>('ALL')
const category = ref<'ALL' | LotCategory | string>('ALL')
const sort = ref<'UPDATED' | 'ENDING' | 'PRICE_DESC' | 'BIDS_DESC'>('ENDING')

const statusOptions = [
  { label: 'Все', value: 'ALL' },
  { label: 'ACTIVE', value: 'ACTIVE' },
  { label: 'HOT', value: 'HOT' },
  { label: 'ENDED', value: 'ENDED' },
] as const

const sortOptions = [
  { label: 'По окончанию', value: 'ENDING' },
  { label: 'По цене (desc)', value: 'PRICE_DESC' },
  { label: 'По ставкам', value: 'BIDS_DESC' },
  { label: 'По обновлению (stable)', value: 'UPDATED' },
] as const

/* Накопленные категории (чтобы селект не зависел от текущей страницы) */
const knownCategories = ref<string[]>([])

const categoryOptions = computed(() => {
  const set = new Set<string>(knownCategories.value)
  const current = category.value
  if (current !== 'ALL') set.add(String(current))
  const arr = Array.from(set).sort()
  return [{ label: 'Все', value: 'ALL' }, ...arr.map((c) => ({ label: c, value: c }))] as const
})

async function loadLots() {
  loading.value = true
  loadError.value = null

  try {
    const data = await apiAdminListLots({
      q: q.value.trim() || undefined,
      status: status.value === 'ALL' ? undefined : status.value,
      category: category.value === 'ALL' ? undefined : String(category.value),
      sort: sort.value,
      limit: pageLimit.value,
      offset: pageOffset.value,
    })

    lots.value = Array.isArray(data) ? data : []
    lastPageCount.value = lots.value.length

    const set = new Set<string>(knownCategories.value)
    for (const l of lots.value) set.add(String(l.category ?? 'Other'))
    knownCategories.value = Array.from(set).sort()

    pushActivity({
      actor: 'admin',
      action: 'lots.loaded',
      meta: `items=${lots.value.length} limit=${pageLimit.value} offset=${pageOffset.value} sort=${sort.value}`,
      tone: 'neutral',
    })
  } catch (e) {
    lots.value = []
    lastPageCount.value = 0

    const msg =
      e instanceof ApiError
        ? e.message
        : e instanceof Error
          ? e.message
          : 'Не удалось загрузить список лотов.'

    loadError.value = msg

    pushActivity({
      actor: 'system',
      action: 'lots.load_failed',
      meta: msg,
      tone: 'danger',
    })
  } finally {
    loading.value = false
  }
}

function prevPage() {
  if (!canPrev.value) return
  pageOffset.value = Math.max(0, pageOffset.value - pageLimit.value)
  void loadLots()
}

function nextPage() {
  if (!canNext.value) return
  pageOffset.value = pageOffset.value + pageLimit.value
  void loadLots()
}

/* Auto-reload on filter/page size changes (debounce), с ресетом offset */
let reloadTimer: number | null = null
watch([q, status, category, sort, pageSize], () => {
  if (reloadTimer) window.clearTimeout(reloadTimer)
  reloadTimer = window.setTimeout(() => {
    pageOffset.value = 0
    void loadLots()
  }, 250)
})

/* Totals (на странице) */
const totals = computed(() => {
  const all = lots.value.length
  const active = lots.value.filter((l) => String(l.status) === 'ACTIVE').length
  const hot = lots.value.filter((l) => String(l.status) === 'HOT').length
  const ended = lots.value.filter((l) => String(l.status) === 'ENDED').length
  return { all, active, hot, ended }
})

/* Modal: create/edit */
const modalOpen = ref(false)
const modalMode = ref<'create' | 'edit'>('create')
const editingId = ref<string | null>(null)

const modalError = ref<string | null>(null)
const modalSaving = ref(false)

const draft = reactive({
  id: '',
  title: '',
  category: 'Other',
  status: 'ACTIVE' as LotStatus,
  currency: FIXED_CURRENCY,
  priceStr: '100',
  bidsStr: '0',
  endsLocal: '',
})

function pad2(n: number) {
  return String(n).padStart(2, '0')
}

function isoToLocalInput(iso: string): string {
  const d = new Date(iso)
  if (!Number.isFinite(d.getTime())) return ''
  const y = d.getFullYear()
  const m = pad2(d.getMonth() + 1)
  const day = pad2(d.getDate())
  const hh = pad2(d.getHours())
  const mm = pad2(d.getMinutes())
  return `${y}-${m}-${day}T${hh}:${mm}`
}

function localInputToIso(localStr: string): string | null {
  const d = new Date(localStr)
  if (!Number.isFinite(d.getTime())) return null
  return d.toISOString()
}

function resetDraft() {
  draft.id = ''
  draft.title = ''
  draft.category = 'Other'
  draft.status = 'ACTIVE'
  draft.currency = FIXED_CURRENCY
  draft.priceStr = '100'
  draft.bidsStr = '0'
  draft.endsLocal = isoToLocalInput(new Date(Date.now() + 3 * 60 * 60_000).toISOString())
}

function openCreate() {
  modalMode.value = 'create'
  editingId.value = null
  modalError.value = null
  resetDraft()
  modalOpen.value = true
}

function openEdit(l: Lot) {
  modalMode.value = 'edit'
  editingId.value = String(l.id)
  modalError.value = null

  draft.id = String(l.id)
  draft.title = l.title
  draft.category = String(l.category ?? 'Other')
  draft.status = String(l.status ?? 'ACTIVE') as LotStatus

  /* валюта фиксированная, не редактируется */
  draft.currency = FIXED_CURRENCY

  draft.priceStr = String(l.currentPrice ?? 0)
  draft.bidsStr = String(l.bidsCount ?? 0)
  draft.endsLocal = isoToLocalInput(l.endsAtIso)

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

const currentEditingLot = computed(() => {
  const id = editingId.value
  if (!id) return null
  return lots.value.find((x) => String(x.id) === id) ?? null
})

async function saveLot() {
  modalError.value = null

  const title = draft.title.trim()
  const price = parseNum(draft.priceStr)
  const bids = parseIntOrNull(draft.bidsStr)
  const endsIso = localInputToIso(draft.endsLocal)

  if (!title) {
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
  if (!endsIso) {
    modalError.value = 'Некорректная дата окончания.'
    return
  }

  modalSaving.value = true
  try {
    if (modalMode.value === 'create') {
      const payload = {
        id: draft.id.trim() || undefined,
        title,
        category: draft.category,
        status: draft.status,
        currency: FIXED_CURRENCY,
        currentPrice: price,
        bidsCount: bids,
        endsAtIso: endsIso,
        images: [],
      }

      await apiAdminCreateLot(payload)

      pushActivity({
        actor: 'admin',
        action: 'lot.created',
        meta: `Created (${payload.id ?? 'auto-id'})`,
        tone: 'ok',
      })

      closeModal()

      /* после создания — обновляем первую страницу */
      pageOffset.value = 0
      void loadLots()
    } else {
      const id = editingId.value
      if (!id) return

      /* валюту не отправляем в PATCH (поле статичное) */
      const patch = {
        title,
        category: draft.category,
        status: draft.status,
        currentPrice: price,
        bidsCount: bids,
        endsAtIso: endsIso,
      }

      await apiAdminUpdateLot(id, patch as any)

      pushActivity({
        actor: 'admin',
        action: 'lot.updated',
        meta: `Lot ${id}`,
        tone: 'neutral',
      })

      closeModal()
      void loadLots()
    }
  } catch (e) {
    const msg =
      e instanceof ApiError
        ? e.message
        : e instanceof Error
          ? e.message
          : 'Не удалось сохранить лот.'
    modalError.value = msg

    pushActivity({
      actor: 'system',
      action: 'lot.save_failed',
      meta: msg,
      tone: 'danger',
    })
  } finally {
    modalSaving.value = false
  }
}

/* Delete confirm */
const deleteConfirmId = ref<string | null>(null)
const deleteBusy = ref(false)

function askDelete(id: string) {
  deleteConfirmId.value = id
}

function cancelDelete() {
  deleteConfirmId.value = null
}

async function confirmDelete() {
  const id = deleteConfirmId.value
  if (!id) return

  deleteBusy.value = true
  try {
    await apiAdminDeleteLot(id)

    pushActivity({
      actor: 'admin',
      action: 'lot.deleted',
      meta: `Lot ${id}`,
      tone: 'danger',
    })

    deleteConfirmId.value = null
    void loadLots()
  } catch (e) {
    const msg =
      e instanceof ApiError
        ? e.message
        : e instanceof Error
          ? e.message
          : 'Не удалось удалить лот.'

    pushActivity({
      actor: 'system',
      action: 'lot.delete_failed',
      meta: msg,
      tone: 'danger',
    })
  } finally {
    deleteBusy.value = false
  }
}

/* Quick status action (backend PATCH) */
async function setStatus(l: Lot, next: LotStatus) {
  const id = String(l.id)
  try {
    await apiAdminUpdateLot(id, { status: next })

    pushActivity({
      actor: 'admin',
      action: 'lot.status',
      meta: `Lot ${id}: → ${next}`,
      tone: next === 'HOT' ? 'warn' : next === 'ENDED' ? 'neutral' : 'ok',
    })

    void loadLots()
  } catch (e) {
    const msg =
      e instanceof ApiError
        ? e.message
        : e instanceof Error
          ? e.message
          : 'Не удалось сменить статус.'

    pushActivity({
      actor: 'system',
      action: 'lot.status_failed',
      meta: `${id}: ${msg}`,
      tone: 'danger',
    })
  }
}

/* Force-end (now + N sec) */
const forceEndBusyId = ref<string | null>(null)

async function forceEndIn(l: Lot, seconds = 10) {
  const id = String(l.id)
  forceEndBusyId.value = id
  loadError.value = null

  try {
    await apiAdminForceEndLot(id, seconds)

    pushActivity({
      actor: 'admin',
      action: 'lot.force_end',
      meta: `Lot ${id}: endsAtIso → now+${seconds}s`,
      tone: 'warn',
    })

    void loadLots()

    window.setTimeout(() => {
      void loadLots()
    }, (seconds + 1) * 1000)
  } catch (e) {
    const msg =
      e instanceof ApiError
        ? e.message
        : e instanceof Error
          ? e.message
          : 'Не удалось завершить аукцион.'

    pushActivity({
      actor: 'system',
      action: 'lot.force_end_failed',
      meta: `${id}: ${msg}`,
      tone: 'danger',
    })
  } finally {
    forceEndBusyId.value = null
  }
}

/* Images (upload/remove) */
const uploadBusy = ref(false)
const selectedFile = ref<File | null>(null)

function onPickFile(ev: Event) {
  const input = ev.target as HTMLInputElement
  const f = input.files?.[0] ?? null
  selectedFile.value = f
}

async function uploadImage() {
  const lot = currentEditingLot.value
  if (!lot) {
    modalError.value = 'Загрузка доступна после создания лота.'
    return
  }
  if (!selectedFile.value) {
    modalError.value = 'Выбери файл изображения.'
    return
  }

  uploadBusy.value = true
  modalError.value = null

  try {
    await apiAdminUploadLotImage(String(lot.id), selectedFile.value)
    selectedFile.value = null

    pushActivity({
      actor: 'admin',
      action: 'lot.image.uploaded',
      meta: `Lot ${lot.id}`,
      tone: 'ok',
    })

    void loadLots()
  } catch (e) {
    const msg =
      e instanceof ApiError
        ? e.message
        : e instanceof Error
          ? e.message
          : 'Не удалось загрузить изображение.'
    modalError.value = msg

    pushActivity({
      actor: 'system',
      action: 'lot.image_upload_failed',
      meta: msg,
      tone: 'danger',
    })
  } finally {
    uploadBusy.value = false
  }
}

async function removeImage(url: string) {
  const lot = currentEditingLot.value
  if (!lot) return

  uploadBusy.value = true
  modalError.value = null

  try {
    await apiAdminRemoveLotImage(String(lot.id), url)

    pushActivity({
      actor: 'admin',
      action: 'lot.image.removed',
      meta: `Lot ${lot.id}`,
      tone: 'neutral',
    })

    void loadLots()
  } catch (e) {
    const msg =
      e instanceof ApiError
        ? e.message
        : e instanceof Error
          ? e.message
          : 'Не удалось удалить изображение.'
    modalError.value = msg

    pushActivity({
      actor: 'system',
      action: 'lot.image_remove_failed',
      meta: msg,
      tone: 'danger',
    })
  } finally {
    uploadBusy.value = false
  }
}

/* Initial load */
void loadLots()
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div>
        <h1 class="m-0 text-[18px] font-semibold tracking-[-0.2px]">Админ-панель</h1>
        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Управление лотами через backend: создание, редактирование, удаление, загрузка изображений.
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

    <template v-if="tab === 'LOTS'">
      <div class="grid gap-3 md:grid-cols-4">
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">Всего (на странице)</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums">{{ totals.all }}</div>
        </UICard>
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">ACTIVE (на странице)</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums">{{ totals.active }}</div>
        </UICard>
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">HOT (на странице)</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums text-amber-200/90">{{ totals.hot }}</div>
        </UICard>
        <UICard padding="lg">
          <div class="text-xs text-[color:var(--subtle)]">ENDED (на странице)</div>
          <div class="mt-1 text-[20px] font-semibold tracking-[-0.4px] tabular-nums text-white/80">{{ totals.ended }}</div>
        </UICard>
      </div>

      <UICard padding="lg">
        <div class="grid gap-2 md:grid-cols-[1fr_220px_220px_220px_auto_auto] md:items-center">
          <UIInput v-model="q" placeholder="Поиск по ID/названию…" />
          <UISelect v-model="status" :options="statusOptions as any" />
          <UISelect v-model="category" :options="categoryOptions as any" />
          <UISelect v-model="sort" :options="sortOptions as any" />

          <UIBtn variant="outline" :disabled="loading" @click="loadLots">
            <span v-if="!loading">Обновить</span>
            <span v-else>Загрузка…</span>
          </UIBtn>

          <UIBtn variant="primary" @click="openCreate">Создать лот</UIBtn>
        </div>

        <div class="mt-3 grid gap-2 md:grid-cols-[220px_1fr_auto_auto] md:items-center">
          <div>
            <div class="text-xs text-[color:var(--subtle)]">Размер страницы</div>
            <div class="mt-1">
              <UISelect v-model="pageSize" :options="pageSizeOptions as any" />
            </div>
          </div>

          <div class="text-xs text-[color:var(--subtle)] md:text-right">
            Страница <span class="text-white/70 tabular-nums">{{ pageIndex }}</span>
            <span class="text-white/35">·</span>
            offset <span class="text-white/70 tabular-nums">{{ pageOffset }}</span>
            <span class="text-white/35">·</span>
            items <span class="text-white/70 tabular-nums">{{ lastPageCount }}</span>
          </div>

          <UIBtn variant="outline" :disabled="!canPrev" @click="prevPage">← Пред</UIBtn>
          <UIBtn variant="outline" :disabled="!canNext" @click="nextPage">След →</UIBtn>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">
          Backend: <span class="text-white/70">GET /api/v1/admin/lots</span> (limit/offset), <span class="text-white/70">POST/PATCH/DELETE</span>,
          <span class="text-white/70">POST /images</span>, <span class="text-white/70">POST /force-end</span>.
        </div>

        <div v-if="loadError" class="mt-3 rounded-[16px] border border-rose-500/20 bg-rose-500/10 px-4 py-3">
          <div class="text-sm text-rose-200/90 font-semibold">Ошибка</div>
          <div class="mt-1 text-sm text-rose-200/80">{{ loadError }}</div>
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">Управление лотами</div>
          <span class="aa-badge">admin CRUD</span>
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
            <div v-if="loading" class="px-3 py-6 text-sm text-white/70">Загрузка…</div>

            <div v-else-if="lots.length === 0" class="px-3 py-6 text-sm text-white/70">
              Лотов нет (или фильтр ничего не нашёл).
            </div>

            <div
              v-else
              v-for="l in lots"
              :key="String(l.id)"
              class="grid grid-cols-[110px_1fr_160px_170px_150px_220px] px-3 py-3 text-sm border-t border-white/10 items-center"
            >
              <div>
                <UIBadge :status="String(l.status ?? 'ACTIVE')" />
              </div>

              <div class="min-w-0 flex items-start gap-3">
                <div
                  v-if="(l.images?.[0] ?? '')"
                  class="h-10 w-10 rounded-[12px] overflow-hidden border border-white/10 bg-white/5 flex-shrink-0"
                >
                  <img :src="l.images[0]" class="h-full w-full object-cover" />
                </div>

                <div class="min-w-0">
                  <div class="text-sm font-semibold text-white/90 truncate">{{ l.title }}</div>
                  <div class="mt-1 text-xs text-[color:var(--muted)]">
                    ID: <span class="text-white/70">{{ l.id }}</span>
                    <span class="text-white/40">·</span>
                    {{ l.category ?? 'Other' }}
                    <span class="text-white/40">·</span>
                    images: <span class="text-white/70">{{ l.images?.length ?? 0 }}</span>
                  </div>
                </div>
              </div>

              <div class="text-right text-sm font-semibold text-white/90 tabular-nums">
                {{ format(l.currentPrice, l.currency) }}
              </div>

              <div class="text-right text-xs text-white/70 tabular-nums">
                {{ safeDateTime(l.endsAtIso) }}
              </div>

              <div class="text-right text-sm text-white/85 tabular-nums">{{ l.bidsCount }}</div>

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

              <div class="col-span-6 mt-2 flex items-center justify-between gap-2 flex-wrap">
                <div class="text-xs text-[color:var(--subtle)]">Быстрые действия:</div>

                <div class="flex gap-2 flex-wrap justify-end">
                  <button class="aa-pill hover:bg-white/10 transition" type="button" @click="setStatus(l, 'ACTIVE')">
                    ACTIVE
                  </button>
                  <button class="aa-pill hover:bg-white/10 transition" type="button" @click="setStatus(l, 'HOT')">
                    HOT
                  </button>
                  <button class="aa-pill hover:bg-white/10 transition" type="button" @click="setStatus(l, 'ENDED')">
                    ENDED
                  </button>

                  <button
                    class="aa-pill hover:bg-white/10 transition"
                    type="button"
                    :disabled="forceEndBusyId === String(l.id) || String(l.status) === 'ENDED'"
                    @click="forceEndIn(l, 10)"
                    title="Сдвинуть endsAtIso на now+10s"
                  >
                    <span v-if="forceEndBusyId === String(l.id)">Ending…</span>
                    <span v-else>Завершить через 10с</span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">
          Превью картинок берётся из <span class="text-white/70">lot.images[]</span> (URL вида <span class="text-white/70">/static/uploads/...</span>).
        </div>
      </UICard>
    </template>

    <template v-else>
      <UICard padding="lg">
        <div class="flex items-center justify-between gap-2">
          <div class="text-[13px] font-semibold text-white/80">Активность (локальный лог)</div>
          <span class="aa-badge">feed</span>
        </div>

        <div class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
          <div class="grid grid-cols-[170px_140px_180px_1fr] bg-white/5 text-xs text-white/60 px-3 py-2">
            <div>Время</div>
            <div>Actor</div>
            <div>Action</div>
            <div>Meta</div>
          </div>

          <div class="max-h-[560px] overflow-auto">
            <div
              v-for="e in activity"
              :key="e.id"
              class="grid grid-cols-[170px_140px_180px_1fr] px-3 py-3 text-sm border-t border-white/10 items-center"
            >
              <div class="text-xs text-white/60 tabular-nums">{{ safeDateTime(e.atIso) }}</div>
              <div class="text-xs text-white/80 truncate">{{ e.actor }}</div>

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

              <div class="text-xs text-white/70 truncate">{{ e.meta }}</div>
            </div>
          </div>
        </div>

        <div class="mt-3 text-xs text-[color:var(--subtle)]">Позже заменим на аудит из backend (Kafka/Redis/WebSocket).</div>
      </UICard>
    </template>

    <!-- Delete confirm -->
    <div v-if="deleteConfirmId" class="fixed inset-0 z-[70] grid place-items-center p-4">
      <div class="absolute inset-0 bg-black/60" @click="cancelDelete"></div>

      <div class="relative w-[520px] max-w-[calc(100vw-32px)] aa-card p-5 shadow-none border-white/10 bg-[rgba(10,10,11,0.92)] backdrop-blur">
        <div class="text-[13px] font-semibold text-rose-200/90">Удалить лот?</div>
        <div class="mt-2 text-sm text-white/80">
          ID: <span class="text-white/90 font-semibold">{{ deleteConfirmId }}</span>. Действие необратимо.
        </div>

        <div class="mt-4 flex justify-end gap-2">
          <UIBtn variant="outline" :disabled="deleteBusy" @click="cancelDelete">Отмена</UIBtn>
          <UIBtn variant="primary" :disabled="deleteBusy" @click="confirmDelete">
            <span v-if="!deleteBusy">Удалить</span>
            <span v-else>Удаление…</span>
          </UIBtn>
        </div>
      </div>
    </div>

    <!-- Create/Edit modal -->
    <div v-if="modalOpen" class="fixed inset-0 z-[70] grid place-items-center p-4">
      <div class="absolute inset-0 bg-black/60" @click="closeModal"></div>

      <div class="relative w-[820px] max-w-[calc(100vw-32px)] aa-card p-5 shadow-none border-white/10 bg-[rgba(10,10,11,0.92)] backdrop-blur">
        <div class="flex items-start justify-between gap-3">
          <div>
            <div class="text-[13px] font-semibold text-white/90">
              {{ modalMode === 'create' ? 'Создать лот' : 'Редактировать лот' }}
            </div>
            <div class="mt-1 text-xs text-[color:var(--subtle)]">
              Backend: {{ modalMode === 'create' ? 'POST /api/v1/admin/lots' : 'PATCH /api/v1/admin/lots/:id' }}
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
          <div v-if="modalMode === 'create'" class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">ID (опционально)</div>
            <UIInput v-model="draft.id" placeholder="Например: sku-999 (если пусто — сгенерируем)" />
          </div>
          <div v-else class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">ID</div>
            <div class="aa-pill bg-white/5 border-white/10 text-white/80">{{ editingId }}</div>
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Валюта</div>
            <div class="aa-pill bg-white/5 border-white/10 text-white/80">РУБ (фиксировано)</div>
          </div>

          <div class="space-y-1 md:col-span-2">
            <div class="text-xs text-[color:var(--subtle)]">Название</div>
            <UIInput v-model="draft.title" placeholder="Например: Vintage Watch, 1960" />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Категория</div>
            <UIInput v-model="draft.category" placeholder="Electronics / Watches / Other" />
          </div>

          <div class="space-y-1">
            <div class="text-xs text-[color:var(--subtle)]">Статус</div>
            <UISelect v-model="draft.status" :options="statusOptions.filter((o) => o.value !== 'ALL') as any" />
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
            <div class="text-xs text-[color:var(--subtle)]">Окончание</div>
            <UIInput v-model="draft.endsLocal" type="datetime-local" />
            <div class="text-xs text-[color:var(--subtle)]">Значение отправляется на backend как UTC ISO.</div>
          </div>
        </div>

        <div class="mt-5">
          <div class="text-[13px] font-semibold text-white/85">Изображения</div>
          <div class="mt-2 text-xs text-[color:var(--subtle)]">
            Upload: <span class="text-white/70">POST /api/v1/admin/lots/:id/images</span>, remove:
            <span class="text-white/70">DELETE /api/v1/admin/lots/:id/images?url=...</span>
          </div>

          <div v-if="modalMode === 'create'" class="mt-3 text-sm text-white/70">Загрузка доступна после создания лота.</div>

          <template v-else>
            <div class="mt-3 flex gap-2 flex-wrap">
              <div
                v-for="u in currentEditingLot?.images ?? []"
                :key="u"
                class="relative h-20 w-20 rounded-[14px] overflow-hidden border border-white/10 bg-white/5"
              >
                <a :href="u" target="_blank" class="block h-full w-full">
                  <img :src="u" class="h-full w-full object-cover" />
                </a>

                <button
                  type="button"
                  class="absolute right-1 top-1 rounded-[10px] border border-white/10 bg-black/60 px-2 py-1 text-[11px] text-white/85 hover:bg-black/70 transition"
                  :disabled="uploadBusy"
                  @click="removeImage(u)"
                >
                  ✕
                </button>
              </div>

              <div v-if="(currentEditingLot?.images?.length ?? 0) === 0" class="text-sm text-white/70">Нет изображений.</div>
            </div>

            <div class="mt-3 grid gap-2 md:grid-cols-[1fr_auto] md:items-center">
              <input
                type="file"
                accept="image/*"
                class="aa-pill w-full border-white/10 bg-white/5 text-white/80"
                @change="onPickFile"
              />
              <UIBtn variant="outline" :disabled="uploadBusy || !selectedFile" @click="uploadImage">
                <span v-if="!uploadBusy">Загрузить</span>
                <span v-else>Загрузка…</span>
              </UIBtn>
            </div>
          </template>
        </div>

        <div v-if="modalError" class="mt-3 text-xs text-rose-200/90">{{ modalError }}</div>

        <div class="mt-5 flex justify-end gap-2">
          <UIBtn variant="outline" :disabled="modalSaving || uploadBusy" @click="closeModal">Отмена</UIBtn>
          <UIBtn variant="primary" :disabled="modalSaving || uploadBusy" @click="saveLot">
            <span v-if="!modalSaving">{{ modalMode === 'create' ? 'Создать' : 'Сохранить' }}</span>
            <span v-else>Сохранение…</span>
          </UIBtn>
        </div>
      </div>
    </div>
  </section>
</template>

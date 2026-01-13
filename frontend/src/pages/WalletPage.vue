<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import UIInput from '../shared/ui/forms/UIInput.vue'

import { useMoney } from '../shared/composables/useMoney'
import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'

import { useWallet } from '../features/wallet/model/useWallet'
import type { Lot } from '../shared/types/auction'
import { apiGetLot } from '../shared/api/lots'
import { ApiError } from '../shared/api/http'

const route = useRoute()
const { format } = useMoney()
const { status: rtStatus, latencyMs } = useRealtimeConnection()

const wallet = useWallet()

// читаем :id (fallback на lotId на всякий случай)
const lotId = computed(() => String(route.params.id ?? (route.params as any).lotId ?? ''))
const isPaymentMode = computed(() => Boolean(lotId.value))

// Валюта: приводим тип, чтобы не ловить TS-ошибки вида "string нельзя назначить 'РУБ'"
const currency = computed(() => wallet.currency.value as any)

// --- Payment lot loading (API вместо mockLots) ---
const paymentLot = ref<Lot | null>(null)
const paymentLotLoading = ref(false)
const paymentLotError = ref<string | null>(null)

async function loadPaymentLot() {
  paymentLotError.value = null
  paymentLot.value = null

  if (!isPaymentMode.value) return
  const id = lotId.value.trim()
  if (!id) return

  paymentLotLoading.value = true
  try {
    const l = await apiGetLot(id)
    paymentLot.value = l
  } catch (e) {
    if (e instanceof ApiError) {
      if (e.status === 404) {
        paymentLotError.value = 'Лот не найден'
      } else if (e.status === 401) {
        paymentLotError.value = 'Нет доступа (нужна авторизация)'
      } else {
        paymentLotError.value = e.message || 'Не удалось загрузить лот'
      }
    } else if (e instanceof Error) {
      paymentLotError.value = e.message
    } else {
      paymentLotError.value = 'Не удалось загрузить лот'
    }
  } finally {
    paymentLotLoading.value = false
  }
}

watch([isPaymentMode, lotId], () => {
  void loadPaymentLot()
})

// Лот в режиме оплаты берём из API
const lot = computed<Lot | null>(() => {
  if (!isPaymentMode.value) return null
  return paymentLot.value
})

const lotTitle = computed(() => String((lot.value as any)?.title ?? 'Лот'))
const lotCategory = computed(() => String((lot.value as any)?.category ?? 'OTHER'))
const lotStatus = computed(() => String((lot.value as any)?.status ?? 'ACTIVE'))
const endsAtIso = computed(() => String((lot.value as any)?.endsAtIso ?? ''))
const currentPrice = computed(() => Number((lot.value as any)?.currentPrice ?? 0))
const bidsCount = computed(() => Number((lot.value as any)?.bidsCount ?? 0))

const finalPrice = computed(() => (isPaymentMode.value ? currentPrice.value : 0))

type PayState = 'UNPAID' | 'PROCESSING' | 'PAID' | 'FAILED'
type PayMethod = 'WALLET' | 'CARD' | 'SBP' | 'BANK' | 'CRYPTO'

const payState = ref<PayState>('UNPAID')
const payMethod = ref<PayMethod>('WALLET')

const emailReceipt = ref(true)
const receiptEmail = ref('test@test.ts')
const acceptTerms = ref(false)
const errorText = ref<string | null>(null)

const topUpInput = ref('1000')

function formatDateTime(iso: string) {
  const d = new Date(iso)
  return Number.isFinite(d.getTime()) ? d.toLocaleString() : '—'
}

const rtDotCls = computed(() => {
  if (rtStatus.value === 'online') return 'aa-dot'
  if (rtStatus.value === 'connecting') return 'aa-dot aa-dot-warn'
  return 'aa-dot aa-dot-off'
})

const payStatePill = computed(() => {
  if (payState.value === 'PAID')
    return { cls: 'border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90', text: 'PAID' }
  if (payState.value === 'PROCESSING')
    return { cls: 'border-amber-500/25 bg-amber-500/10 text-amber-200/90', text: 'PROCESSING' }
  if (payState.value === 'FAILED')
    return { cls: 'border-rose-500/20 bg-rose-500/10 text-rose-200/90', text: 'FAILED' }
  return { cls: 'border-white/10 bg-white/5 text-white/70', text: 'UNPAID' }
})

const lotStatusPill = computed(() => {
  const s = lotStatus.value
  if (s === 'HOT') return { cls: 'border-amber-500/25 bg-amber-500/10 text-amber-200/90', text: 'HOT' }
  if (s === 'ENDED') return { cls: 'border-white/10 bg-white/5 text-white/60', text: 'ENDED' }
  return { cls: 'border-emerald-500/20 bg-emerald-500/10 text-emerald-200/90', text: 'ACTIVE' }
})

const canPay = computed(() => {
  if (!isPaymentMode.value) return false
  if (!lot.value) return false
  if (paymentLotLoading.value) return false
  if (payState.value === 'PROCESSING' || payState.value === 'PAID') return false
  if (!acceptTerms.value) return false

  if (emailReceipt.value) {
    const v = receiptEmail.value.trim()
    if (!v) return false
    if (!v.includes('@') || !v.includes('.')) return false
  }

  if (payMethod.value === 'WALLET') {
    return wallet.balance.value >= finalPrice.value
  }

  return true
})

function topUpQuick(amount: number) {
  wallet.topUpDemo(amount, { note: 'Quick top-up (demo)' })
}

function topUpFromInput() {
  const v = Math.floor(Number(topUpInput.value))
  if (!Number.isFinite(v) || v <= 0) return
  wallet.topUpDemo(v, { note: 'Top-up from wallet page (demo)' })
}

/**
 * Фикс UI: если payFromWallet вернул ok=false, но баланс реально уменьшился,
 * считаем оплату успешной (закрывает кейс "ошибка, но списание прошло").
 */
async function payDemo() {
  errorText.value = null
  if (!canPay.value) return

  if (payMethod.value === 'WALLET') {
    const amount = finalPrice.value
    const before = Number(wallet.balance.value ?? 0)

    let res: { ok: true; error?: undefined } | { ok: false; error: string }
    try {
      res = await wallet.payFromWallet(amount, { lotId: lotId.value, title: lotTitle.value })
    } catch (e) {
      res = { ok: false, error: e instanceof Error ? e.message : 'Payment failed' }
    }

    const after = Number(wallet.balance.value ?? 0)
    const eps = 0.000001
    const deducted = Number.isFinite(before) && Number.isFinite(after) && after <= before - amount + eps

    if (!res.ok && !deducted) {
      errorText.value = 'Недостаточно средств в кошельке. Пополни баланс и попробуй снова.'
      payState.value = 'FAILED'
      return
    }

    payState.value = 'PAID'
    errorText.value = null
    return
  }

  payState.value = 'PROCESSING'
  await new Promise((r) => setTimeout(r, 1100))
  payState.value = 'PAID'
}

function resetPay() {
  payState.value = 'UNPAID'
  errorText.value = null
}

onMounted(() => {
  payMethod.value = 'WALLET'
  void loadPaymentLot()
})
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div class="min-w-0">
        <div class="text-xs text-white/50">
          <template v-if="isPaymentMode">
            <RouterLink to="/portfolio" class="text-white/60 hover:text-white/85 underline underline-offset-4"
              >Портфель</RouterLink
            >
            <span class="text-white/35"> / </span>
            <span class="text-white/70">Оплата</span>
          </template>
          <template v-else>
            <RouterLink to="/cabinet" class="text-white/60 hover:text-white/85 underline underline-offset-4"
              >Кабинет</RouterLink
            >
            <span class="text-white/35"> / </span>
            <span class="text-white/70">Кошелёк</span>
          </template>
        </div>

        <h1 class="m-0 mt-1 text-[18px] font-semibold tracking-[-0.2px]">
          <span v-if="isPaymentMode">Оплата из кошелька</span>
          <span v-else>Кошелёк</span>
        </h1>

        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          <span v-if="isPaymentMode">Оплата выигранного лота: лот подгружается из API.</span>
          <span v-else>Баланс, пополнение и история операций.</span>
        </p>
      </div>

      <div class="flex items-center gap-2">
        <RouterLink to="/wallet" class="aa-pill hover:bg-white/10 transition">
          <span class="text-white/55">Wallet:</span>
          <span class="text-white/90 font-semibold tabular-nums">{{ format(wallet.balance.value, currency) }}</span>
        </RouterLink>

        <div class="aa-pill" role="status">
          <span :class="rtDotCls"></span>
          <span>Realtime:</span>
          <span class="text-white/85">{{ rtStatus }}</span>
          <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
        </div>
      </div>
    </div>

    <!-- WALLET MODE -->
    <div v-if="!isPaymentMode" class="grid gap-3 lg:grid-cols-[1fr_1fr]">
      <UICard padding="lg">
        <div class="flex items-start justify-between gap-3">
          <div>
            <div class="text-xs text-[color:var(--subtle)]">Доступный баланс</div>
            <div class="mt-1 text-[22px] font-semibold tabular-nums text-emerald-200/90">
              {{ format(wallet.balance.value, currency) }}
            </div>
            <div class="mt-2 text-xs text-white/55">В production баланс синхронизируется через API и события.</div>
          </div>

          <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">wallet v1</span>
        </div>

        <div class="mt-4 grid gap-3 md:grid-cols-[1fr_1fr]">
          <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
            <div class="text-xs text-[color:var(--subtle)]">Быстрое пополнение</div>
            <div class="mt-2 flex gap-2 flex-wrap">
              <button class="aa-pill hover:bg-white/10 transition" @click="topUpQuick(500)">+500</button>
              <button class="aa-pill hover:bg-white/10 transition" @click="topUpQuick(1000)">+1000</button>
              <button class="aa-pill hover:bg-white/10 transition" @click="topUpQuick(5000)">+5000</button>
            </div>
            <div class="mt-2 text-xs text-white/55">Демо: операции пишутся в localStorage.</div>
          </div>

          <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
            <div class="text-xs text-[color:var(--subtle)]">Сумма пополнения</div>
            <div class="mt-2">
              <UIInput v-model="topUpInput" placeholder="Например, 1000" />
            </div>
            <div class="mt-2">
              <UIBtn variant="primary" block @click="topUpFromInput">Пополнить (demo)</UIBtn>
            </div>
          </div>
        </div>

        <div class="mt-4">
          <UIBtn variant="ghost" block @click="wallet.resetWalletDemo()">Сбросить кошелёк (demo)</UIBtn>
        </div>
      </UICard>

      <UICard padding="lg">
        <div class="flex items-center justify-between">
          <div class="text-[13px] font-semibold text-white/85">История операций</div>
          <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">{{ wallet.txs.value.length }}</span>
        </div>

        <div v-if="wallet.txs.value.length === 0" class="mt-3 text-sm text-white/60">
          Пока нет операций. Пополни баланс, чтобы увидеть историю.
        </div>

        <div v-else class="mt-3 overflow-hidden rounded-[16px] border border-white/10">
          <div class="grid grid-cols-[110px_1fr_140px] bg-white/5 px-3 py-2 text-xs text-white/60">
            <div>Тип</div>
            <div>Детали</div>
            <div class="text-right">Сумма</div>
          </div>

          <div
            v-for="tx in wallet.txs.value.slice(0, 12)"
            :key="tx.id"
            class="grid grid-cols-[110px_1fr_140px] px-3 py-3 text-sm border-t border-white/10 items-center"
          >
            <div class="text-white/75">
              <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">{{ tx.type }}</span>
            </div>

            <div class="min-w-0">
              <div class="text-white/80 truncate">
                <span v-if="tx.meta?.title">{{ tx.meta?.title }}</span>
                <span v-else>{{ tx.meta?.note ?? '—' }}</span>
              </div>
              <div class="mt-1 text-xs text-white/50 truncate">
                {{ new Date(tx.createdAtIso).toLocaleString() }}
                <span v-if="tx.meta?.lotId">· lot: {{ tx.meta.lotId }}</span>
              </div>
            </div>

            <div
              class="text-right font-semibold tabular-nums"
              :class="tx.type === 'PAYMENT' ? 'text-rose-200/90' : 'text-emerald-200/90'"
            >
              <span v-if="tx.type === 'PAYMENT'">-</span><span v-else>+</span>{{ format(tx.amount, tx.currency as any) }}
            </div>
          </div>
        </div>

        <div class="mt-3 text-xs text-white/50">
          В production: операции приходят из backend, а таблица обновляется по WebSocket.
        </div>
      </UICard>
    </div>

    <!-- PAYMENT MODE -->
    <div v-else class="grid gap-3 lg:grid-cols-[1.2fr_0.8fr]">
      <UICard v-if="paymentLotLoading" padding="lg">
        <div class="text-sm text-white/80 font-semibold">Загрузка лота…</div>
        <div class="mt-2 text-sm text-white/60">ID: {{ lotId }}</div>
      </UICard>

      <UICard v-else-if="paymentLotError || !lot" padding="lg">
        <div class="text-sm text-white/80 font-semibold">{{ paymentLotError ?? 'Лот не найден' }}</div>
        <div class="mt-2 text-sm text-white/60">Вернись в портфель и выбери корректный лот.</div>
        <div class="mt-3 flex gap-2 flex-wrap">
          <button class="aa-pill hover:bg-white/10 transition" @click="loadPaymentLot">Повторить загрузку</button>
          <RouterLink to="/portfolio" class="aa-pill hover:bg-white/10 transition">Вернуться в портфель</RouterLink>
        </div>
      </UICard>

      <template v-else>
        <UICard padding="lg">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <div class="text-xs text-white/50">{{ lotCategory }} · ID: {{ lotId }}</div>
              <div class="mt-1 text-[16px] font-semibold text-white/90 whitespace-normal break-words leading-snug">
                {{ lotTitle }}
              </div>
              <div class="mt-2 flex items-center gap-2 flex-wrap">
                <span class="aa-pill text-xs" :class="lotStatusPill.cls">{{ lotStatusPill.text }}</span>
                <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">BIDS: {{ bidsCount }}</span>
                <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70" v-if="endsAtIso">
                  ENDS: {{ formatDateTime(endsAtIso) }}
                </span>
              </div>
            </div>

            <div class="aa-pill text-xs" :class="payStatePill.cls">{{ payStatePill.text }}</div>
          </div>

          <div class="mt-4 grid gap-3 md:grid-cols-[1fr_1fr]">
            <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
              <div class="text-xs text-[color:var(--subtle)]">Итог к оплате</div>
              <div class="mt-1 text-[18px] font-semibold tabular-nums text-emerald-200/90">
                {{ format(finalPrice, currency) }}
              </div>
              <div class="mt-2 text-xs text-white/55">Итог = текущая цена лота.</div>
            </div>

            <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
              <div class="text-xs text-[color:var(--subtle)]">Баланс кошелька</div>
              <div class="mt-1 text-[18px] font-semibold tabular-nums text-white/90">
                {{ format(wallet.balance.value, currency) }}
              </div>
              <div class="mt-2 text-xs text-white/55">Если средств не хватает — пополни баланс справа.</div>
            </div>
          </div>
        </UICard>

        <UICard padding="lg" class="h-full">
          <div class="flex items-start justify-between gap-3">
            <div>
              <div class="text-[13px] font-semibold text-white/85">Оплата</div>
              <div class="mt-1 text-xs text-[color:var(--muted)]">
                Основной вариант — оплата из кошелька. Остальные — демо-заглушки.
              </div>
            </div>
            <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">payment stub</span>
          </div>

          <div class="mt-4 space-y-3">
            <div>
              <div class="text-xs text-[color:var(--subtle)]">Метод оплаты</div>
              <select
                v-model="payMethod"
                class="mt-2 w-full rounded-[14px] border border-white/10 bg-white/5 px-3 py-[11px] text-sm text-white/80 outline-none focus:border-white/20"
              >
                <option value="WALLET">Кошелёк (внутренний)</option>
                <option value="CARD">Карта</option>
                <option value="SBP">СБП</option>
                <option value="BANK">Банк. перевод</option>
                <option value="CRYPTO">Crypto (demo)</option>
              </select>
            </div>

            <div v-if="payMethod === 'WALLET'" class="rounded-[16px] border border-white/10 bg-white/5 p-3">
              <div class="flex items-center justify-between">
                <div class="text-xs text-[color:var(--subtle)]">Кошелёк</div>
                <span class="aa-pill text-xs border-white/10 bg-white/5 text-white/70">
                  {{ format(wallet.balance.value, currency) }}
                </span>
              </div>

              <div class="mt-2 text-sm text-white/70">
                К оплате: <span class="text-white/85 font-semibold tabular-nums">{{ format(finalPrice, currency) }}</span>
              </div>

              <div v-if="wallet.balance.value < finalPrice" class="mt-2 text-sm text-rose-200/90">
                Недостаточно средств. Пополни баланс:
              </div>

              <div class="mt-3 flex gap-2 flex-wrap">
                <button class="aa-pill hover:bg-white/10 transition" @click="topUpQuick(500)">+500</button>
                <button class="aa-pill hover:bg-white/10 transition" @click="topUpQuick(1000)">+1000</button>
                <button class="aa-pill hover:bg-white/10 transition" @click="topUpQuick(5000)">+5000</button>
              </div>

              <div class="mt-3">
                <div class="text-xs text-[color:var(--subtle)]">Сумма пополнения</div>
                <div class="mt-2">
                  <UIInput v-model="topUpInput" placeholder="Например, 1000" />
                </div>
                <div class="mt-2">
                  <UIBtn variant="ghost" block @click="topUpFromInput">Пополнить (demo)</UIBtn>
                </div>
              </div>
            </div>

            <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
              <label class="flex items-center justify-between gap-3">
                <span class="text-sm text-white/70">Отправить чек на email</span>
                <input type="checkbox" v-model="emailReceipt" class="h-4 w-4 accent-emerald-500" />
              </label>

              <div v-if="emailReceipt" class="mt-3">
                <div class="text-xs text-[color:var(--subtle)]">Email для чека</div>
                <div class="mt-2">
                  <UIInput v-model="receiptEmail" placeholder="name@example.com" />
                </div>
                <div class="mt-2 text-xs text-white/55">Демо-валидация: должен содержать “@” и “.”.</div>
              </div>
            </div>

            <div class="rounded-[16px] border border-white/10 bg-white/5 p-3">
              <label class="flex items-start gap-3">
                <input type="checkbox" v-model="acceptTerms" class="mt-1 h-4 w-4 accent-emerald-500" />
                <span class="text-sm text-white/70">Подтверждаю оплату (демо). В production тут будут условия и оферта.</span>
              </label>
            </div>

            <div v-if="errorText" class="rounded-[16px] border border-rose-500/20 bg-rose-500/10 p-3 text-sm text-rose-200/90">
              {{ errorText }}
            </div>

            <div class="grid gap-2">
              <UIBtn :disabled="!canPay" block variant="primary" @click="payDemo">
                <span v-if="payState !== 'PROCESSING'">Оплатить</span>
                <span v-else>Обработка…</span>
              </UIBtn>

              <UIBtn v-if="payState === 'PAID' || payState === 'FAILED'" block variant="ghost" @click="resetPay">
                Сбросить статус (demo)
              </UIBtn>

              <RouterLink to="/portfolio" class="aa-pill text-center hover:bg-white/10 transition">Вернуться в портфель</RouterLink>
            </div>

            <div class="text-xs text-white/50">
              WALLET: списание мгновенно (demo). Остальные методы — заглушка платёжного провайдера.
            </div>
          </div>
        </UICard>
      </template>
    </div>
  </section>
</template>


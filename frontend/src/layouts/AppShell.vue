<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink, RouterView, useRoute } from 'vue-router'
import { Wallet as WalletIcon, LogOut as LogOutIcon, UserRound as UserIcon } from 'lucide-vue-next'

import { useRealtimeConnection } from '../shared/composables/useRealtimeConnection'
import { useAuthSession } from '../features/auth/model/useAuthSession'
import { useMoney } from '../shared/composables/useMoney'
import { useWallet } from '../features/wallet/model/useWallet'

const route = useRoute()
const mobileOpen = ref(false)

const { status, latencyMs } = useRealtimeConnection()
const { user, logout } = useAuthSession()

const { format } = useMoney()
const wallet = useWallet()

const pageHint = computed(() => (route.meta.title as string) || 'Acuity-Auction')

// Демо-правило "админ": позже заменим на backend roles/claims
const isAdmin = computed(() => {
  const email = user.value?.email ?? ''
  return email.toLowerCase().includes('admin')
})

// Публичное меню
const navPublic = [
  { label: 'Главная', to: '/' },
  { label: 'Лоты', to: '/lots' },
  { label: 'О компании', to: '/about' },
]

// Приватное меню: Wallet убрали из nav (он остаётся только как pill с балансом справа)
const navPrivate = [{ label: 'Портфель', to: '/portfolio' }]

const nav = computed(() => {
  const base = [...navPublic]
  if (!user.value) return base

  base.push(...navPrivate)
  if (isAdmin.value) base.push({ label: 'Админ', to: '/admin' })
  return base
})

function isActive(to: string) {
  const p = route.path
  return p === to || (to !== '/' && (p === to || p.startsWith(to + '/')))
}

const dotCls = computed(() => {
  if (status.value === 'online') return 'aa-dot'
  if (status.value === 'connecting') return 'aa-dot aa-dot-warn'
  return 'aa-dot aa-dot-off'
})

const statusTextCls = computed(() => {
  if (status.value === 'online') return 'text-emerald-200/90'
  if (status.value === 'connecting') return 'text-amber-200/90'
  return 'text-rose-200/90'
})

const walletText = computed(() => {
  // currency может быть union-типом (например, 'РУБ'), поэтому приводим к any
  return format(wallet.balance.value, wallet.currency.value as any)
})

function closeMobile() {
  mobileOpen.value = false
}
</script>

<template>
  <div class="min-h-screen">
    <!-- Topbar (approved baseline) -->
    <header class="sticky top-0 z-50 border-b border-white/10 bg-[rgba(10,10,11,0.70)] backdrop-blur">
      <div class="aa-container">
        <!-- выше хедер + элементы визуально ниже -->
        <div class="flex items-end justify-between gap-3 py-4">
          <!-- Left -->
          <div class="flex items-center gap-3 min-w-0">
            <!-- Mobile menu -->
            <button
              class="md:hidden inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-3 py-2 text-sm text-white/85 hover:bg-white/15 transition"
              @click="mobileOpen = true"
              aria-label="Open menu"
              type="button"
            >
              ☰
            </button>

            <!-- Brand -->
            <RouterLink to="/" class="flex items-center gap-3 min-w-0">
              <div class="h-[38px] w-[38px] rounded-[14px] border border-white/10 bg-white/10 grid place-items-center font-bold tracking-[0.6px]">
                A
              </div>
              <div class="leading-tight min-w-0">
                <div class="text-[13px] text-white/80 truncate">Acuity-Auction</div>
                <div class="text-[12px] text-white/40 truncate">{{ pageHint }}</div>
              </div>
            </RouterLink>

            <!-- Desktop nav -->
            <nav class="hidden lg:flex items-center gap-1 ml-2 min-w-0">
              <RouterLink
                v-for="item in nav"
                :key="item.to"
                :to="item.to"
                class="px-3 py-2 rounded-[14px] text-[13px] transition whitespace-nowrap"
                :class="isActive(item.to)
                  ? 'bg-white/10 text-white/90 border border-white/10'
                  : 'text-white/70 hover:text-white/90 hover:bg-white/10 border border-transparent'"
              >
                {{ item.label }}
              </RouterLink>
            </nav>
          </div>

          <!-- Right -->
          <div class="flex items-end justify-end gap-2 min-w-0">
            <!-- GUEST -->
            <template v-if="!user">
              <div class="aa-pill shrink-0" role="status" aria-label="Realtime status">
                <span :class="dotCls" aria-hidden="true"></span>
                <span>Realtime:</span>
                <span :class="statusTextCls">{{ status }}</span>
                <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
              </div>

              <RouterLink
                to="/auth/login"
                class="inline-flex items-center justify-center rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-[12px] text-white/85 hover:bg-white/15 hover:border-white/20 transition shrink-0"
              >
                Войти
              </RouterLink>

              <RouterLink
                to="/lots"
                class="inline-flex items-center justify-center rounded-[12px] border border-[rgba(16,185,129,0.65)] bg-[rgba(16,185,129,0.90)] px-3 py-2 text-[12px] font-semibold text-[#05110d] hover:bg-[rgba(16,185,129,1.0)] hover:border-[rgba(16,185,129,0.95)] transition shrink-0"
              >
                Участвовать
              </RouterLink>
            </template>

            <!-- AUTH -->
            <template v-else>
              <!-- делаем 2 строки: сверху Кабинет/Выйти, снизу user+wallet -->
              <div class="hidden sm:flex flex-col items-end gap-2 min-w-0">
                <!-- TOP ROW -->
                <div class="flex items-center gap-2 flex-nowrap">
                  <RouterLink
                    to="/cabinet"
                    class="inline-flex items-center justify-center gap-2 rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-[12px] text-white/85 hover:bg-white/15 hover:border-white/20 transition shrink-0"
                    aria-label="Cabinet"
                  >
                    <UserIcon class="h-4 w-4 text-white/70" />
                    Кабинет
                  </RouterLink>

                  <button
                    class="inline-flex items-center justify-center gap-2 rounded-[12px] border border-white/10 bg-white/10 px-3 py-2 text-[12px] text-white/85 hover:bg-white/15 hover:border-white/20 transition shrink-0"
                    type="button"
                    @click="logout()"
                    aria-label="Logout"
                  >
                    <LogOutIcon class="h-4 w-4 text-white/70" />
                    Выйти
                  </button>

                  <div class="aa-pill shrink-0" role="status" aria-label="Realtime status">
                    <span :class="dotCls" aria-hidden="true"></span>
                    <span>Realtime:</span>
                    <span :class="statusTextCls">{{ status }}</span>
                    <span class="text-white/40" v-if="latencyMs !== null">· {{ latencyMs }}ms</span>
                  </div>
                </div>

                <!-- BOTTOM ROW -->
                <div class="flex items-center gap-2 flex-nowrap min-w-0">
                  <RouterLink
                    to="/wallet"
                    class="aa-pill hover:bg-white/10 transition shrink-0"
                    aria-label="Wallet balance"
                  >
                    <span class="inline-flex items-center gap-2">
                      <WalletIcon class="h-4 w-4 text-white/70" />
                      <span class="text-white/55">Wallet</span>
                      <span class="text-white/85 font-semibold tabular-nums">{{ walletText }}</span>
                    </span>
                  </RouterLink>

                  <span class="text-xs text-white/60 max-w-[260px] truncate min-w-0">
                    {{ user.email }}
                  </span>

                  <span
                    v-if="isAdmin"
                    class="aa-pill border-amber-500/25 bg-amber-500/10 text-amber-200/90 shrink-0"
                    title="Admin (demo)"
                  >
                    admin
                  </span>
                </div>
              </div>

              <!-- fallback for very small (sm-) -->
              <div class="sm:hidden flex items-center gap-2">
                <RouterLink to="/cabinet" class="aa-pill hover:bg-white/10 transition">
                  <span class="inline-flex items-center gap-2">
                    <UserIcon class="h-4 w-4 text-white/70" />
                    Кабинет
                  </span>
                </RouterLink>
                <button class="aa-pill hover:bg-white/10 transition" type="button" @click="logout()">
                  <span class="inline-flex items-center gap-2">
                    <LogOutIcon class="h-4 w-4 text-white/70" />
                    Выйти
                  </span>
                </button>
              </div>
            </template>
          </div>
        </div>
      </div>
    </header>

    <!-- Page content -->
    <main class="aa-container py-5">
      <slot>
        <RouterView />
      </slot>
    </main>

    <!-- Mobile drawer -->
    <div v-if="mobileOpen" class="fixed inset-0 z-[60] lg:hidden">
      <div class="absolute inset-0 bg-black/60" @click="closeMobile"></div>

      <div class="absolute left-0 top-0 h-full w-[290px] border-r border-white/10 bg-[rgba(10,10,11,0.95)] p-3">
        <div class="flex items-center justify-between px-2 py-2">
          <div class="text-sm text-white/80">Меню</div>
          <button
            class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-3 py-2 text-sm text-white/85 hover:bg-white/15 transition"
            @click="closeMobile"
            type="button"
          >
            ✕
          </button>
        </div>

        <nav class="mt-2 aa-card p-2 shadow-none">
          <RouterLink
            v-for="item in nav"
            :key="item.to"
            :to="item.to"
            class="block px-3 py-2 rounded-[14px] text-[13px] transition border"
            :class="isActive(item.to) ? 'bg-white/10 text-white/90 border-white/10' : 'text-white/70 hover:text-white/90 hover:bg-white/10 border-transparent'"
            @click="closeMobile"
          >
            {{ item.label }}
          </RouterLink>
        </nav>

        <div class="mt-3 aa-card p-4 shadow-none">
          <div class="text-xs text-white/50">Realtime</div>
          <div class="mt-2 aa-pill w-full justify-between">
            <span class="flex items-center gap-2">
              <span :class="dotCls"></span>
              <span :class="statusTextCls">{{ status }}</span>
            </span>
            <span class="text-white/40" v-if="latencyMs !== null">{{ latencyMs }}ms</span>
          </div>

          <template v-if="user">
            <div class="mt-3">
              <div class="text-xs text-white/50">Wallet</div>
              <RouterLink
                to="/wallet"
                class="mt-2 aa-pill w-full justify-between hover:bg-white/10 transition"
                @click="closeMobile"
              >
                <span class="inline-flex items-center gap-2 text-white/70">
                  <WalletIcon class="h-4 w-4 text-white/70" />
                  Баланс
                </span>
                <span class="text-white/85 font-semibold tabular-nums">{{ walletText }}</span>
              </RouterLink>
            </div>
          </template>

          <div class="mt-3 grid gap-2">
            <template v-if="!user">
              <RouterLink
                to="/auth/login"
                class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-3 py-2 text-sm text-white/85 hover:bg-white/15 transition"
                @click="closeMobile"
              >
                Войти
              </RouterLink>

              <RouterLink
                to="/lots"
                class="inline-flex items-center justify-center rounded-[14px] border border-[rgba(16,185,129,0.65)] bg-[rgba(16,185,129,0.90)] px-3 py-2 text-sm font-semibold text-[#05110d] hover:bg-[rgba(16,185,129,1.0)] transition"
                @click="closeMobile"
              >
                Участвовать
              </RouterLink>
            </template>

            <template v-else>
              <div class="text-xs text-white/60 truncate">{{ user.email }}</div>
              <div v-if="isAdmin" class="text-xs text-amber-200/90">admin</div>

              <RouterLink
                to="/cabinet"
                class="inline-flex items-center justify-center gap-2 rounded-[14px] border border-white/10 bg-white/10 px-3 py-2 text-sm text-white/85 hover:bg-white/15 transition"
                @click="closeMobile"
              >
                <UserIcon class="h-4 w-4 text-white/70" />
                Кабинет
              </RouterLink>

              <button
                class="inline-flex items-center justify-center gap-2 rounded-[14px] border border-white/10 bg-white/10 px-3 py-2 text-sm text-white/85 hover:bg-white/15 transition"
                type="button"
                @click="() => { logout(); closeMobile() }"
              >
                <LogOutIcon class="h-4 w-4 text-white/70" />
                Выйти
              </button>
            </template>
          </div>
        </div>

        <div class="mt-4 px-2 text-xs text-white/40">
          Acuity-Auction · UI baseline
        </div>
      </div>
    </div>
  </div>
</template>

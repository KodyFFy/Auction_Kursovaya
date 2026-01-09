import { createRouter, createWebHistory } from 'vue-router'
import { hydrateAuth, authUser } from '../features/auth/model/authStore'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    layout?: 'app' | 'auth'
    requiresAuth?: boolean
    requiresAdmin?: boolean
    guestOnly?: boolean
  }
}

const HomePage = () => import('../pages/HomePage.vue')
const LotsPage = () => import('../pages/LotsPage.vue')
const LotPage = () => import('../pages/LotPage.vue')

const CabinetPage = () => import('../pages/CabinetPage.vue')
const PortfolioPage = () => import('../pages/PortfolioPage.vue')
const WalletPage = () => import('../pages/WalletPage.vue')

const AboutPage = () => import('../pages/AboutPage.vue')
const AdminPage = () => import('../pages/AdminPage.vue')

const LoginPage = () => import('../pages/LoginPage.vue')
const RegisterPage = () => import('../pages/RegisterPage.vue')
const NotFoundPage = () => import('../pages/NotFoundPage.vue')

function isAdminEmail(email: string | undefined | null) {
  const e = String(email ?? '').toLowerCase()
  // demo-правило (позже заменим на роли из backend)
  return e.includes('admin')
}

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomePage, meta: { title: 'Главная' } },

    { path: '/lots', name: 'lots', component: LotsPage, meta: { title: 'Лоты' } },
    { path: '/lots/:id', name: 'lot', component: LotPage, meta: { title: 'Лот' } },

    {
      path: '/cabinet',
      name: 'cabinet',
      component: CabinetPage,
      meta: { title: 'Кабинет', requiresAuth: true },
    },
    {
      path: '/portfolio',
      name: 'portfolio',
      component: PortfolioPage,
      meta: { title: 'Портфель', requiresAuth: true },
    },

    {
      path: '/wallet',
      name: 'wallet',
      component: WalletPage,
      meta: { title: 'Кошелёк', requiresAuth: true },
    },

    // Канонично: оплата/списание из кошелька (тот же WalletPage, payment-mode)
    {
      path: '/wallet/pay/:id',
      name: 'walletPay',
      component: WalletPage,
      meta: { title: 'Оплата', requiresAuth: true },
    },

    // Legacy URL (если где-то остались ссылки) -> ведём на каноничный
    {
      path: '/payment/:id',
      redirect: (to) => `/wallet/pay/${to.params.id}`,
    },

    { path: '/about', name: 'about', component: AboutPage, meta: { title: 'О компании' } },

    {
      path: '/admin',
      name: 'admin',
      component: AdminPage,
      meta: { title: 'Админ', requiresAuth: true, requiresAdmin: true },
    },

    {
      path: '/auth/login',
      name: 'login',
      component: LoginPage,
      meta: { title: 'Вход', layout: 'auth', guestOnly: true },
    },
    {
      path: '/auth/register',
      name: 'register',
      component: RegisterPage,
      meta: { title: 'Регистрация', layout: 'auth', guestOnly: true },
    },

    { path: '/:pathMatch(.*)*', name: 'notfound', component: NotFoundPage, meta: { title: '404' } },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  hydrateAuth()

  const user = authUser.value
  const authed = !!user

  // guestOnly: логин/регистрация не нужны, если уже вошёл
  if (to.meta.guestOnly && authed) {
    return { name: 'cabinet' }
  }

  // requiresAuth
  if (to.meta.requiresAuth && !authed) {
    return { name: 'login', query: { next: to.fullPath } }
  }

  // requiresAdmin
  if (to.meta.requiresAdmin) {
    if (!authed) return { name: 'login', query: { next: to.fullPath } }
    if (!isAdminEmail(user?.email)) return { name: 'home' }
  }

  return true
})

router.afterEach((to) => {
  const title = String(to.meta.title ?? 'Auction')
  document.title = `${title} · Auction`
})

export default router

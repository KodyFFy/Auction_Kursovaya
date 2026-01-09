<script setup lang="ts">
import UICard from '../shared/ui/layout/UICard.vue'
import UIBtn from '../shared/ui/UIBtn.vue'
import { RouterLink } from 'vue-router'
</script>

<template>
  <section class="space-y-4">
    <!-- Header -->
    <div class="flex items-end justify-between gap-3 flex-wrap">
      <div>
        <h1 class="m-0 text-[18px] font-semibold tracking-[-0.2px]">О компании</h1>
        <p class="mt-1 text-[13px] text-[color:var(--muted)]">
          Acuity-Auction — финтех-ориентированная аукционная платформа с real-time интерфейсом и прозрачными правилами торгов.
        </p>
      </div>

      <div class="flex gap-2">
        <RouterLink
          to="/lots"
          class="inline-flex items-center justify-center rounded-[14px] border border-[rgba(16,185,129,0.65)] bg-[rgba(16,185,129,0.90)] px-4 py-3 text-sm font-semibold text-[#05110d] hover:bg-[rgba(16,185,129,1.0)] hover:border-[rgba(16,185,129,0.95)] transition"
        >
          Участвовать →
        </RouterLink>
        <RouterLink
          to="/auth/register"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
        >
          Создать аккаунт
        </RouterLink>
      </div>
    </div>

    <!-- Hero / values -->
    <UICard padding="lg">
      <div class="grid gap-4 lg:grid-cols-[1.05fr_0.95fr]">
        <div>
          <div class="text-[13px] font-semibold text-white/80">Кто мы</div>
          <p class="mt-2 text-[13px] text-[color:var(--muted)] leading-relaxed">
            Мы строим торговую инфраструктуру, где ставка и статус лота обновляются в реальном времени. Платформа рассчитана на
            высокую частоту событий и понятные UX-паттерны: прозрачный таймер, подтверждение ставки, уведомления о перебитии,
            и строгие статусы жизненного цикла лота.
          </p>

          <div class="mt-4 grid gap-2 md:grid-cols-3">
            <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="text-xs text-[color:var(--subtle)]">Прозрачность</div>
              <div class="mt-1 text-sm font-semibold text-white/90">История и статусы</div>
              <div class="mt-2 text-xs text-[color:var(--muted)]">
                Понятный процесс торгов и фиксируемые изменения.
              </div>
            </div>

            <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="text-xs text-[color:var(--subtle)]">Скорость</div>
              <div class="mt-1 text-sm font-semibold text-white/90">Real-time UX</div>
              <div class="mt-2 text-xs text-[color:var(--muted)]">
                WebSocket события и низкая задержка интерфейса.
              </div>
            </div>

            <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
              <div class="text-xs text-[color:var(--subtle)]">Надёжность</div>
              <div class="mt-1 text-sm font-semibold text-white/90">Production-готовность</div>
              <div class="mt-2 text-xs text-[color:var(--muted)]">
                Модульная архитектура, готовая к интеграции с backend.
              </div>
            </div>
          </div>
        </div>

        <div class="rounded-[18px] border border-white/10 bg-gradient-to-br from-white/10 to-white/5 relative overflow-hidden p-5">
          <div class="absolute -top-16 -right-16 h-52 w-52 rounded-full bg-emerald-500/15 blur-3xl" aria-hidden="true"></div>

          <div class="text-[13px] font-semibold text-white/80">Миссия</div>
          <p class="mt-2 text-[13px] text-[color:var(--muted)] leading-relaxed">
            Дать пользователям безопасный и понятный способ участвовать в аукционах с прозрачной динамикой цен и предсказуемыми
            статусами лотов.
          </p>

          <div class="mt-4 text-[13px] font-semibold text-white/80">Цели</div>
          <ul class="mt-2 text-[13px] text-[color:var(--muted)] leading-relaxed list-disc pl-5 space-y-1">
            <li>Единые UX-паттерны для ставок, таймеров и результатов.</li>
            <li>Событийная архитектура для реального времени.</li>
            <li>Готовность к масштабированию и модульному развитию продукта.</li>
          </ul>
        </div>
      </div>
    </UICard>

    <!-- Contacts -->
    <UICard padding="lg">
      <div class="flex items-center justify-between gap-2">
        <div class="text-[13px] font-semibold text-white/80">Контакты</div>
        <span class="aa-badge">demo</span>
      </div>

      <div class="mt-4 grid gap-3 md:grid-cols-3">
        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">Email</div>
          <div class="mt-1 text-sm text-white/90 font-semibold">support@acuity-auction.local</div>
          <div class="mt-2 text-xs text-[color:var(--muted)]">Техническая поддержка и вопросы по торгам.</div>
        </div>

        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">Юридический отдел</div>
          <div class="mt-1 text-sm text-white/90 font-semibold">legal@acuity-auction.local</div>
          <div class="mt-2 text-xs text-[color:var(--muted)]">Договоры, политика и обработка запросов.</div>
        </div>

        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">Адрес (demo)</div>
          <div class="mt-1 text-sm text-white/90 font-semibold">Россия, Москва</div>
          <div class="mt-2 text-xs text-[color:var(--muted)]">Формат заглушки для будущих реквизитов.</div>
        </div>
      </div>

      <div class="mt-4 text-xs text-[color:var(--subtle)]">
        В production: отдельная страница политики приватности и условия использования с версионированием.
      </div>
    </UICard>

    <!-- Legal -->
    <UICard padding="lg">
      <div class="flex items-center justify-between gap-2">
        <div class="text-[13px] font-semibold text-white/80">Юридическая информация</div>
        <span class="aa-badge">placeholder</span>
      </div>

      <div class="mt-4 grid gap-3 lg:grid-cols-3">
        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">Terms of Service</div>
          <div class="mt-2 text-[13px] text-[color:var(--muted)]">
            Правила использования сервиса, ответственность сторон, ограничения и порядок разрешения споров.
          </div>
          <div class="mt-3">
            <UIBtn variant="outline" disabled>Открыть (demo)</UIBtn>
          </div>
        </div>

        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">Privacy Policy</div>
          <div class="mt-2 text-[13px] text-[color:var(--muted)]">
            Обработка персональных данных, cookies, срок хранения и права пользователя.
          </div>
          <div class="mt-3">
            <UIBtn variant="outline" disabled>Открыть (demo)</UIBtn>
          </div>
        </div>

        <div class="aa-card p-4 shadow-none border-white/10 bg-white/5">
          <div class="text-xs text-[color:var(--subtle)]">KYC/AML (если применимо)</div>
          <div class="mt-2 text-[13px] text-[color:var(--muted)]">
            Политики идентификации, противодействия мошенничеству и мониторинга транзакций.
          </div>
          <div class="mt-3">
            <UIBtn variant="outline" disabled>Открыть (demo)</UIBtn>
          </div>
        </div>
      </div>

      <div class="mt-4 text-xs text-[color:var(--subtle)]">
        Примечание: тексты и документы будут заменены на реальные юридические страницы после согласования.
      </div>
    </UICard>

    <!-- Architecture hint -->
    <UICard padding="lg">
      <div class="text-[13px] font-semibold text-white/80">Техническая модель (для интеграции)</div>
      <p class="mt-2 text-[13px] text-[color:var(--muted)] leading-relaxed">
        Frontend спроектирован под:
        <span class="text-white/80">FastAPI</span> (REST),
        <span class="text-white/80">PostgreSQL</span> (данные),
        <span class="text-white/80">Redis</span> (кэш и состояния),
        <span class="text-white/80">Kafka</span> (события ставок),
        <span class="text-white/80">WebSocket</span> (real-time обновления).
      </p>
      <div class="mt-3">
        <RouterLink
          to="/admin"
          class="inline-flex items-center justify-center rounded-[14px] border border-white/10 bg-white/10 px-4 py-3 text-sm text-white/85 hover:bg-white/15 hover:border-white/20 transition"
        >
          Открыть админ-панель →
        </RouterLink>
      </div>
    </UICard>
  </section>
</template>

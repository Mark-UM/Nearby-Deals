<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import Icon from './Icon.vue'
import LocationPicker from './LocationPicker.vue'
import ToastHost from './ToastHost.vue'
import { useLocation } from '../composables/useLocation'
import { useWalletBadge } from '../composables/useWalletBadge'
import '../styles/consumer.css'

const route = useRoute()
const { position, source, showPicker, initialize } = useLocation()
const { validCount, badgePulse, refreshWalletBadge } = useWalletBadge()

const pastHero = ref(false)

const sourceBadge = computed(() => {
  if (source.value === 'real') return '真实'
  if (source.value === 'custom') return '自定义'
  return '演示'
})

const hideDesktopHeaderLocation = computed(() => route.path === '/' && !pastHero.value)

function onScroll() {
  pastHero.value = window.scrollY > 160
}

watch(
  () => route.path,
  () => {
    onScroll()
  },
)

onMounted(() => {
  initialize()
  refreshWalletBadge()
  onScroll()
  window.addEventListener('scroll', onScroll, { passive: true })
})

onUnmounted(() => {
  window.removeEventListener('scroll', onScroll)
})
</script>

<template>
  <div class="consumer-app">
    <header class="consumer-header">
      <div class="consumer-header-inner">
        <RouterLink to="/" class="brand" aria-label="邻惠首页">
          <span class="brand-symbol"><Icon name="map-pin" :size="23" /></span>
          <span class="brand-name">邻惠<span class="brand-en">NEARBY DEALS</span></span>
        </RouterLink>
        <nav class="desktop-nav" aria-label="消费者导航">
          <RouterLink to="/" :class="{ active: route.path === '/' }">附近好券</RouterLink>
          <RouterLink to="/wallet" :class="{ active: route.path === '/wallet' }">
            我的券包
            <span
              v-if="validCount !== null && validCount > 0"
              class="nav-wallet-badge"
              :class="{ 'is-pulsing': badgePulse }"
              :aria-label="`${validCount} 张有效券`"
            >
              {{ validCount }}
            </span>
          </RouterLink>
        </nav>
        <div class="header-actions">
          <button
            type="button"
            class="header-location"
            :class="{ 'is-hero-hidden': hideDesktopHeaderLocation }"
            :tabindex="hideDesktopHeaderLocation ? -1 : undefined"
            @click="showPicker = true"
          >
            <Icon name="map-pin" :size="16" />
            <span>{{ position?.name || '选择位置' }}</span>
            <span class="mode-label" :class="source">{{ sourceBadge }}</span>
            <Icon name="chevron-down" :size="13" />
          </button>
          <RouterLink class="merchant-link" to="/admin">
            商家工作台 <Icon name="arrow-up-right" :size="15" />
          </RouterLink>
        </div>
      </div>
    </header>

    <main class="consumer-main"><slot /></main>

    <footer class="consumer-footer">
      <span>邻惠 · 把好生活，留在附近</span>
      <span>虚构示例数据 · 地表直线距离 · 不含交易与核销</span>
    </footer>

    <nav class="mobile-bottom-nav" aria-label="移动端导航">
      <RouterLink to="/" :class="{ active: route.path === '/' || route.path.startsWith('/coupons/') }">
        <Icon name="compass" :size="21" />
        <span>附近好券</span>
      </RouterLink>
      <RouterLink to="/wallet" :class="{ active: route.path === '/wallet' }">
        <span class="mobile-nav-icon-wrap">
          <Icon name="wallet" :size="21" />
          <span
            v-if="validCount !== null && validCount > 0"
            class="mobile-wallet-badge"
            :class="{ 'is-pulsing': badgePulse }"
          >
            {{ validCount }}
          </span>
        </span>
        <span>我的券包</span>
      </RouterLink>
      <RouterLink to="/admin">
        <Icon name="store" :size="21" />
        <span>商家工作台</span>
      </RouterLink>
    </nav>

    <LocationPicker />
    <ToastHost />
  </div>
</template>

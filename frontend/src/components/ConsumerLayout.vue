<script setup>
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'
import Icon from './Icon.vue'
import LocationPicker from './LocationPicker.vue'
import { useLocation } from '../composables/useLocation'
import '../styles/consumer.css'

const route = useRoute()
const { position, source, showPicker, initialize } = useLocation()
onMounted(initialize)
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
          <RouterLink to="/wallet" :class="{ active: route.path === '/wallet' }">我的券包</RouterLink>
        </nav>
        <div class="header-actions">
          <button class="header-location" @click="showPicker = true">
            <Icon name="map-pin" :size="16" />
            <span>{{ position?.name || '选择位置' }}</span>
            <span class="mode-label" :class="{ real: source === 'real' }">{{ source === 'real' ? '真实' : '演示' }}</span>
            <Icon name="chevron-down" :size="13" />
          </button>
          <RouterLink class="merchant-link" to="/admin">商家工作台 <Icon name="arrow-up-right" :size="15" /></RouterLink>
        </div>
      </div>
    </header>

    <main class="consumer-main"><slot /></main>

    <footer class="consumer-footer">
      <span>邻惠 · 把好生活，留在附近</span>
      <span>虚构测试数据 · 地表直线距离 · 不含交易与核销</span>
    </footer>

    <nav class="mobile-bottom-nav" aria-label="移动端导航">
      <RouterLink to="/" :class="{ active: route.path === '/' || route.path.startsWith('/coupons/') }"><Icon name="compass" :size="21" /><span>附近好券</span></RouterLink>
      <RouterLink to="/wallet" :class="{ active: route.path === '/wallet' }"><Icon name="wallet" :size="21" /><span>我的券包</span></RouterLink>
      <RouterLink to="/admin"><Icon name="store" :size="21" /><span>商家后台</span></RouterLink>
    </nav>
    <LocationPicker />
  </div>
</template>

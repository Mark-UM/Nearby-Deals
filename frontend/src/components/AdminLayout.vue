<script setup>
import { computed, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import Icon from './Icon.vue'
import '../styles/admin.css'

const route = useRoute()
const open = ref(false)

const nav = [
  { path: '/admin', name: '管理概览', icon: 'chart', exact: true },
  { path: '/admin/coupons', name: '优惠券管理', icon: 'ticket' },
  { path: '/admin/stores', name: '门店管理', icon: 'store' },
  { path: '/admin/products', name: '商品管理', icon: 'package' },
  { path: '/admin/claims', name: '领取记录', icon: 'clock' },
]

const pageName = computed(() => nav.find(x => x.path === route.path)?.name || '管理概览')

function onKeydown(event) {
  if (event.key === 'Escape' && open.value) {
    event.preventDefault()
    open.value = false
  }
}

watch(open, (isOpen) => {
  if (isOpen) {
    window.addEventListener('keydown', onKeydown)
  } else {
    window.removeEventListener('keydown', onKeydown)
  }
})

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div class="admin-shell">
    <button v-if="open" type="button" class="admin-overlay" aria-label="关闭导航" @click="open = false"></button>
    <aside class="admin-sidebar" :class="{ 'is-open': open }">
      <div class="admin-brand-row">
        <RouterLink class="admin-brand" to="/" aria-label="邻惠消费者首页">
          <span class="admin-logo"><Icon name="map-pin" :size="23" /></span>
          <span>邻惠<span class="admin-brand-en">NEARBY DEALS</span></span>
        </RouterLink>
        <button type="button" class="admin-drawer-close" aria-label="关闭导航" @click="open = false">
          <Icon name="close" :size="18" />
        </button>
      </div>
      <div class="admin-workspace">
        <span class="admin-workspace-avatar">邻</span>
        <div><strong>邻惠商家工作台</strong><small>本地演示空间</small></div>
        <span class="admin-dot"></span>
      </div>
      <p class="admin-nav-label">运营管理</p>
      <nav class="admin-nav" aria-label="商家管理导航">
        <RouterLink
          v-for="item in nav"
          :key="item.path"
          :to="item.path"
          :class="{ selected: route.path === item.path }"
          @click="open = false"
        >
          <Icon :name="item.icon" :size="19" />
          <span>{{ item.name }}</span>
          <span v-if="route.path === item.path" class="nav-active-dot"></span>
        </RouterLink>
      </nav>
      <div class="admin-sidebar-bottom">
        <div class="admin-local-note">
          <Icon name="shield" :size="18" />
          <div>
            <strong>专注 5 km 内的好生意</strong>
            <p>所有门店、商品及活动<br>均为虚构演示数据。</p>
          </div>
        </div>
        <RouterLink class="admin-exit" to="/">
          <Icon name="arrow-up-right" :size="18" />打开消费者端
        </RouterLink>
        <div class="admin-profile">
          <span>邻</span>
          <div><strong>演示运营员</strong><small>本地管理 · 无需登录</small></div>
        </div>
      </div>
    </aside>

    <div class="admin-workarea">
      <header class="admin-topbar">
        <div class="admin-breadcrumb">
          <button type="button" class="admin-menu-button" aria-label="打开导航" @click="open = true">
            <Icon name="menu" :size="22" />
          </button>
          <span>工作台</span>
          <Icon name="chevron-right" :size="14" />
          <strong>{{ pageName }}</strong>
        </div>
        <div class="admin-topbar-right">
          <span class="admin-local-tag"><i></i>本地演示</span>
          <RouterLink to="/">查看消费者端<Icon name="arrow-up-right" :size="15" /></RouterLink>
        </div>
      </header>
      <main class="admin-main" id="main-content"><RouterView /></main>
      <footer class="admin-footer">
        <span>邻惠 Nearby Deals</span>
        <span>门店连接优惠，距离连接生活。</span>
      </footer>
    </div>
  </div>
</template>

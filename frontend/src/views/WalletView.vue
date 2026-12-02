<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import ConsumerLayout from '../components/ConsumerLayout.vue'
import CouponCard from '../components/CouponCard.vue'
import Icon from '../components/Icon.vue'
import { api, consumerId, DEMO_CONSUMER_PRESETS, setConsumerId } from '../api'
import { useLocation } from '../composables/useLocation'
import { useToast } from '../composables/useToast'
import { useWalletBadge } from '../composables/useWalletBadge'

const { position, source, initialize } = useLocation()
const { toast } = useToast()
const { syncWalletCount } = useWalletBadge()

const coupons = ref([])
const loading = ref(true)
const refreshing = ref(false)
const error = ref('')
const tab = ref('all')
const ready = ref(false)
const switcherOpen = ref(false)
const customIdentity = ref(consumerId.value)
const identityError = ref('')
let requestVersion = 0
let activeController = null

const tabs = computed(() => [
  { id: 'all', label: '全部', count: coupons.value.length },
  { id: 'valid', label: '有效', count: coupons.value.filter(coupon => coupon.wallet_status === 'valid').length },
  { id: 'expired', label: '已过期', count: coupons.value.filter(coupon => coupon.wallet_status === 'expired').length },
  {
    id: 'other',
    label: '其他状态',
    count: coupons.value.filter(coupon => !['valid', 'expired'].includes(coupon.wallet_status)).length,
  },
])

const visible = computed(() =>
  coupons.value.filter(
    coupon =>
      tab.value === 'all' ||
      (tab.value === 'other'
        ? !['valid', 'expired'].includes(coupon.wallet_status)
        : coupon.wallet_status === tab.value),
  ),
)

async function load({ silent = false } = {}) {
  if (activeController) activeController.abort()
  const controller = new AbortController()
  activeController = controller
  const version = ++requestVersion

  if (silent && coupons.value.length && !error.value) {
    refreshing.value = true
  } else {
    loading.value = true
    error.value = ''
  }

  const query = position.value ? `?lat=${position.value.lat}&lng=${position.value.lng}` : ''
  try {
    const data = await api(`/me/coupons${query}`, { signal: controller.signal })
    if (version === requestVersion) {
      coupons.value = data.items
      syncWalletCount(data.items)
      error.value = ''
    }
  } catch (cause) {
    if (cause.name === 'AbortError' || version !== requestVersion) return
    if (silent && coupons.value.length) {
      toast.error(cause.message)
    } else {
      error.value = cause.message
    }
  } finally {
    if (activeController === controller) activeController = null
    if (version === requestVersion) {
      loading.value = false
      refreshing.value = false
    }
  }
}

function selectPreset(id) {
  identityError.value = ''
  if (id === consumerId.value) return
  try {
    setConsumerId(id)
    customIdentity.value = id
    toast.success(`已切换演示用户为 ${id}`)
  } catch (cause) {
    identityError.value = cause.message
    toast.error(cause.message)
  }
}

function applyCustomIdentity() {
  identityError.value = ''
  try {
    const applied = setConsumerId(customIdentity.value)
    customIdentity.value = applied
    switcherOpen.value = false
    toast.success(`已切换演示用户为 ${applied}`)
  } catch (cause) {
    identityError.value = cause.message
    toast.error(cause.message)
  }
}

watch(customIdentity, () => {
  identityError.value = ''
})

watch(switcherOpen, (open) => {
  if (!open) identityError.value = ''
})

watch(
  () => `${consumerId.value}|${position.value?.lat}|${position.value?.lng}|${source.value}`,
  (next, prev) => {
    if (!ready.value) return
    const prevIdentity = prev ? prev.split('|')[0] : ''
    const nextIdentity = next.split('|')[0]
    load({ silent: prevIdentity === nextIdentity })
  },
)

onMounted(async () => {
  await initialize()
  ready.value = true
  await load()
})

onUnmounted(() => {
  requestVersion++
  if (activeController) activeController.abort()
})
</script>

<template>
  <ConsumerLayout>
    <section class="wallet-heading">
      <div>
        <h1>我的<span>券包。</span></h1>
        <p>收好每一份优惠，给日常留一点期待。</p>
      </div>
      <div class="wallet-heading-icon">
        <Icon name="wallet" :size="52" />
        <span>{{ coupons.length }}</span>
      </div>
    </section>

    <div class="wallet-identity">
      <div class="wallet-identity-main">
        <div class="wallet-identity-info">
          <Icon name="shield" :size="17" />
          <span>
            演示用户 <strong>{{ consumerId }}</strong>
            <small>本地演示身份 · 刷新后保留领取记录</small>
          </span>
        </div>
        <div class="wallet-identity-actions">
          <button
            type="button"
            class="wallet-switch-toggle"
            :aria-expanded="switcherOpen"
            @click="switcherOpen = !switcherOpen"
          >
            {{ switcherOpen ? '收起切换' : '切换演示身份' }}
          </button>
          <button
            type="button"
            class="refresh-button"
            :disabled="loading || refreshing"
            @click="load({ silent: coupons.length > 0 && !error })"
          >
            <Icon name="refresh" :size="16" :class="{ spinning: loading || refreshing }" />刷新券包
          </button>
        </div>
      </div>

      <div v-if="switcherOpen" class="wallet-switcher">
        <div class="wallet-preset-list">
          <span>快捷身份：</span>
          <button
            v-for="preset in DEMO_CONSUMER_PRESETS"
            :key="preset"
            type="button"
            class="coord-chip"
            :class="{ active: consumerId === preset }"
            @click="selectPreset(preset)"
          >
            {{ preset }}
          </button>
        </div>
        <div class="wallet-custom-wrap">
          <form class="wallet-custom-form" @submit.prevent="applyCustomIdentity">
            <input
              v-model="customIdentity"
              aria-label="自定义演示用户标识"
              placeholder="输入 3–64 位字母/数字/_/-"
            />
            <button type="submit" class="consumer-button secondary">应用</button>
          </form>
          <p v-if="identityError" class="wallet-identity-error" role="alert">{{ identityError }}</p>
        </div>
      </div>
    </div>

    <section class="wallet-content" aria-labelledby="wallet-list-heading">
      <h2 id="wallet-list-heading" class="sr-only">已领取优惠券列表</h2>

      <div class="wallet-tabs" role="group" aria-label="券包状态">
        <button
          v-for="item in tabs"
          :key="item.id"
          type="button"
          :class="{ active: tab === item.id }"
          :aria-pressed="tab === item.id"
          @click="tab = item.id"
        >
          {{ item.label }}<span>{{ item.count }}</span>
        </button>
      </div>

      <div v-if="loading" class="coupon-grid wallet-grid" aria-busy="true" aria-label="正在加载券包">
        <div v-for="n in 3" :key="n" class="coupon-skeleton"><div></div><div></div><div></div><div></div></div>
      </div>

      <div v-else-if="error" class="consumer-empty" role="alert">
        <span class="empty-symbol"><Icon name="alert-circle" :size="35" /></span>
        <h3>券包暂时无法打开</h3>
        <p>{{ error }}</p>
        <button type="button" class="consumer-button primary" @click="load()">重新加载</button>
      </div>

      <div v-else-if="!visible.length" class="consumer-empty">
        <span class="empty-symbol"><Icon name="ticket" :size="35" /></span>
        <h3>{{ tab === 'all' ? '你的第一份优惠，还在附近等你' : '这个分类里暂时没有优惠券' }}</h3>
        <p>去附近逛逛，把心动的好券收进来。</p>
        <RouterLink to="/" class="consumer-button primary">
          发现附近好券<Icon name="arrow-up-right" :size="16" />
        </RouterLink>
      </div>

      <div v-else class="coupon-grid wallet-grid">
        <CouponCard v-for="coupon in visible" :key="coupon.claim_id || coupon.id" :coupon="coupon" wallet />
      </div>
    </section>

    <div class="wallet-note">
      <Icon name="info" :size="17" />
      <p>演示券包用于查看领取结果和使用信息，不支持支付或到店核销。券的使用状态以当前商家配置为准。</p>
    </div>
  </ConsumerLayout>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import ConsumerLayout from '../components/ConsumerLayout.vue'
import CouponCard from '../components/CouponCard.vue'
import Icon from '../components/Icon.vue'
import { api, consumerId } from '../api'

const coupons = ref([])
const loading = ref(true)
const error = ref('')
const tab = ref('all')
let requestVersion = 0
const tabs = computed(() => [
  { id: 'all', label: '全部', count: coupons.value.length },
  { id: 'valid', label: '有效', count: coupons.value.filter(coupon => coupon.wallet_status === 'valid').length },
  { id: 'expired', label: '已过期', count: coupons.value.filter(coupon => coupon.wallet_status === 'expired').length },
  { id: 'other', label: '其他状态', count: coupons.value.filter(coupon => !['valid', 'expired'].includes(coupon.wallet_status)).length },
])
const visible = computed(() => coupons.value.filter(coupon => tab.value === 'all' || (tab.value === 'other' ? !['valid', 'expired'].includes(coupon.wallet_status) : coupon.wallet_status === tab.value)))
async function load() {
  const version = ++requestVersion
  loading.value = true
  error.value = ''
  try {
    const data = await api('/me/coupons')
    if (version === requestVersion) coupons.value = data.items
  } catch (cause) {
    if (version === requestVersion) error.value = cause.message
  } finally {
    if (version === requestVersion) loading.value = false
  }
}
onMounted(load)
onUnmounted(() => requestVersion++)
</script>

<template>
  <ConsumerLayout>
    <section class="wallet-heading"><div><div class="hero-eyebrow"><span></span> SAVED FOR A GOOD DAY</div><h1>我的<span>券包。</span></h1><p>收好每一份优惠，给日常留一点期待。</p></div><div class="wallet-heading-icon"><Icon name="wallet" :size="52" /><span>{{ coupons.length }}</span></div></section>
    <div class="wallet-identity"><div><Icon name="shield" :size="17" /><span>演示用户 <strong>{{ consumerId }}</strong><small>刷新页面后保留领取记录</small></span></div><button class="refresh-button" :disabled="loading" @click="load"><Icon name="refresh" :size="16" :class="{ spinning: loading }" />刷新券包</button></div>
    <section class="wallet-content"><div class="wallet-tabs" role="group" aria-label="券包状态"><button v-for="item in tabs" :key="item.id" :class="{ active: tab === item.id }" :aria-pressed="tab === item.id" @click="tab = item.id">{{ item.label }}<span>{{ item.count }}</span></button></div>
      <div v-if="loading" class="coupon-grid wallet-grid" aria-busy="true" aria-label="正在加载券包"><div v-for="n in 3" :key="n" class="coupon-skeleton"><div></div><div></div><div></div><div></div></div></div>
      <div v-else-if="error" class="consumer-empty" role="alert"><span class="empty-symbol"><Icon name="alert-circle" :size="35" /></span><h3>券包暂时无法打开</h3><p>{{ error }}</p><button class="consumer-button primary" @click="load">重新加载</button></div>
      <div v-else-if="!visible.length" class="consumer-empty"><span class="empty-symbol"><Icon name="ticket" :size="35" /></span><h3>{{ tab === 'all' ? '你的第一份优惠，还在附近等你' : '这个分类里暂时没有优惠券' }}</h3><p>去附近逛逛，把心动的好券收进来。</p><RouterLink to="/" class="consumer-button primary">发现附近好券<Icon name="arrow-up-right" :size="16" /></RouterLink></div>
      <div v-else class="coupon-grid wallet-grid"><CouponCard v-for="coupon in visible" :key="coupon.claim_id || coupon.id" :coupon="coupon" wallet /></div>
    </section>
    <div class="wallet-note"><Icon name="info" :size="17" /><p>演示券包用于查看领取结果和使用信息，不支持支付或到店核销。券的使用状态以当前商家配置为准。</p></div>
  </ConsumerLayout>
</template>

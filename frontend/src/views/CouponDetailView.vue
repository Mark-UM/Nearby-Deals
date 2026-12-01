<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import ConsumerLayout from '../components/ConsumerLayout.vue'
import Icon from '../components/Icon.vue'
import { api } from '../api'
import { couponValue, couponThreshold, dateTime, distance, money } from '../format'
import { useLocation } from '../composables/useLocation'

const route = useRoute()
const { position, source, showPicker, initialize } = useLocation()
const coupon = ref(null)
const loading = ref(true)
const claiming = ref(false)
const error = ref('')
const tab = ref('stores')
let loadVersion = 0
const nearbyStores = computed(() => (coupon.value?.stores || []).filter(store => store.is_nearby && store.status === 'active'))
const otherStores = computed(() => (coupon.value?.stores || []).filter(store => !store.is_nearby || store.status !== 'active'))
const claimedPercentage = computed(() => coupon.value?.stock_total ? Math.min(100, Math.round(coupon.value.claimed_count / coupon.value.stock_total * 100)) : 0)
const stateLabel = computed(() => ({ available: '领取进行中', upcoming: '尚未开始', expired: '已过期', disabled: '已停用', sold_out: '已领完' })[coupon.value?.state] || '')

async function load() {
  const version = ++loadVersion
  loading.value = true
  error.value = ''
  const query = position.value ? `?lat=${position.value.lat}&lng=${position.value.lng}` : ''
  try {
    const result = await api(`/coupons/${route.params.id}${query}`)
    if (version === loadVersion) coupon.value = result
  } catch (cause) {
    if (version === loadVersion) { error.value = cause.message; coupon.value = null }
  } finally {
    if (version === loadVersion) loading.value = false
  }
}

async function claim() {
  if (!coupon.value || !position.value || claiming.value) return
  const id = coupon.value.id
  const version = loadVersion
  claiming.value = true
  try {
    const result = await api(`/coupons/${id}/claim`, { method: 'POST', body: { lat: position.value.lat, lng: position.value.lng } })
    if (version === loadVersion) coupon.value = result.coupon
    ElMessage.success('领取成功，已放入我的券包')
  } catch (cause) {
    ElMessage.error(cause.message)
    if (version === loadVersion) await load()
  } finally {
    claiming.value = false
  }
}
watch(() => `${route.params.id}|${position.value?.lat}|${position.value?.lng}`, load, { immediate: true })
onMounted(initialize)
onUnmounted(() => loadVersion++)
</script>

<template>
  <ConsumerLayout>
    <div class="detail-breadcrumb"><RouterLink to="/"><Icon name="arrow-left" :size="17" />返回附近好券</RouterLink><span>优惠详情</span><button class="refresh-button" :disabled="loading" @click="load"><Icon name="refresh" :size="15" />刷新</button></div>
    <div v-if="loading" class="detail-loading" aria-busy="true"><div class="coupon-skeleton"><div></div><div></div><div></div><div></div></div><div class="detail-skeleton-content"><div></div><div></div><div></div></div></div>
    <div v-else-if="error" class="consumer-empty" role="alert"><span class="empty-symbol"><Icon name="alert-circle" :size="35" /></span><h3>暂时无法打开这张券</h3><p>{{ error }}</p><button class="consumer-button primary" @click="load">重新加载</button></div>
    <div v-else-if="coupon" class="coupon-detail-layout">
      <aside class="detail-ticket-column">
        <div class="detail-ticket">
          <div class="detail-ticket-top"><span><Icon name="ticket" :size="18" />邻惠 · NEARBY</span><span>{{ coupon.type === 'amount' ? '满减券' : '折扣券' }}</span></div>
          <div class="detail-ticket-value"><span v-if="coupon.type === 'amount'">¥</span><strong>{{ couponValue(coupon) }}</strong><span v-if="coupon.type === 'discount'">折</span></div>
          <p class="detail-ticket-threshold">{{ couponThreshold(coupon) }}</p>
          <div class="detail-ticket-category">{{ coupon.category }}</div>
          <div class="detail-ticket-perforation"><span></span><span></span></div>
          <div class="detail-stock"><div><span>{{ stateLabel }}</span><strong>剩余 {{ coupon.remaining_stock }} 张</strong></div><div class="stock-progress" role="progressbar" aria-label="已领取比例" :aria-valuenow="claimedPercentage" aria-valuemin="0" aria-valuemax="100"><span :style="{ width: `${claimedPercentage}%` }"></span></div><small>共 {{ coupon.stock_total }} 张 · 已领 {{ coupon.claimed_count }} 张</small></div>
          <div v-if="coupon.claimed" class="detail-claimed"><span><Icon name="check" :size="18" />已领取，优惠已为你收好</span><RouterLink to="/wallet" class="consumer-button primary full-width">查看我的券包<Icon name="arrow-up-right" :size="17" /></RouterLink><small v-if="coupon.claimed_at">领取于 {{ dateTime(coupon.claimed_at) }}</small></div>
          <div v-else class="detail-claim"><button class="consumer-button primary full-width" :disabled="claiming || !coupon.eligible" @click="claim">{{ claiming ? '正在领取…' : coupon.eligible ? '立即领取优惠券' : '暂时无法领取' }}<Icon v-if="coupon.eligible && !claiming" name="plus" :size="18" /></button><p v-if="!coupon.eligible" class="claim-reason">{{ coupon.reason || '当前不满足领取条件' }}</p><small>每位消费者限领 1 张</small></div>
        </div>
        <div class="detail-location"><Icon name="map-pin" :size="19" /><div><small>{{ source === 'real' ? '真实定位' : '演示位置' }}</small><strong>{{ position?.name || '尚未设置位置' }}</strong><button @click="showPicker = true">切换位置<Icon name="chevron-right" :size="13" /></button></div></div>
      </aside>

      <section class="detail-content">
        <div class="detail-title"><div class="hero-eyebrow"><span></span> 一点优惠，一份日常的期待</div><h1>{{ coupon.name }}</h1><div class="detail-title-tags"><span><Icon name="store" :size="14" />{{ coupon.stores?.length || 0 }} 家适用门店</span><span><Icon name="package" :size="14" />{{ coupon.products?.length || 0 }} 款适用商品</span><span v-if="coupon.nearest_store"><Icon name="map-pin" :size="14" />最近 {{ distance(coupon.nearest_store.distance_km) }}</span></div></div>
        <section class="detail-rules"><h2>使用须知</h2><dl><div><dt>优惠规则</dt><dd>{{ coupon.type === 'amount' ? `减 ${money(coupon.amount_cents)} 元` : `${couponValue(coupon)} 折优惠` }}，{{ couponThreshold(coupon) }}。每人限领一张。</dd></div><div><dt>有效时间</dt><dd>{{ dateTime(coupon.start_at) }}<span class="date-range-separator">至</span>{{ dateTime(coupon.end_at) }}</dd></div><div><dt>使用说明</dt><dd class="preserve-lines">{{ coupon.description || '限所列适用门店及商品使用，详见商家活动说明。' }}</dd></div><div><dt>领取条件</dt><dd>当前位置距至少一家营业中的适用门店不超过 5 公里，且优惠券在有效期内并有库存。距离按地表直线计算。</dd></div></dl></section>
        <section class="detail-applicability">
          <div class="detail-tabs" role="tablist" aria-label="适用范围"><button role="tab" :aria-selected="tab === 'stores'" :class="{ active: tab === 'stores' }" @click="tab = 'stores'">适用门店<span>{{ coupon.stores?.length || 0 }}</span></button><button role="tab" :aria-selected="tab === 'products'" :class="{ active: tab === 'products' }" @click="tab = 'products'">适用商品<span>{{ coupon.products?.length || 0 }}</span></button></div>
          <div v-if="tab === 'stores'" class="store-groups" role="tabpanel">
            <div class="store-group-heading"><span class="nearby-dot"></span><h3>附近适用门店</h3><span>5 km 内 · {{ nearbyStores.length }} 家</span></div>
            <p v-if="!nearbyStores.length" class="small-empty">{{ position ? '当前位置 5 公里内没有可用门店。可切换演示位置查看。' : '选择一个位置，即可查看附近门店与距离。' }}<button @click="showPicker = true">选择位置</button></p>
            <article v-for="store in nearbyStores" :key="store.id" class="detail-store"><span class="store-avatar"><Icon name="store" :size="21" /></span><div><h4>{{ store.name }}<span class="store-open">营业中</span></h4><p>{{ store.address }}</p></div><span class="store-distance">{{ distance(store.distance_km) }}<small>距当前位置</small></span></article>
            <template v-if="otherStores.length"><div class="store-group-heading outside-heading"><span class="nearby-dot muted-dot"></span><h3>其他适用门店</h3><span>{{ otherStores.length }} 家</span></div><p class="other-stores-note">同样属于本券适用范围；超出 5 公里或已停用的门店不参与当前领取资格匹配。</p><article v-for="store in otherStores" :key="store.id" class="detail-store" :class="{ 'disabled-store': store.status !== 'active' }"><span class="store-avatar"><Icon name="store" :size="21" /></span><div><h4>{{ store.name }}<span v-if="store.status !== 'active'" class="store-disabled">已停用</span></h4><p>{{ store.address }}</p></div><span class="store-distance">{{ store.distance_km == null ? '未定位' : distance(store.distance_km) }}<small>{{ store.status !== 'active' ? '不参与匹配' : store.distance_km == null ? '选择位置后显示' : '当前范围外' }}</small></span></article></template>
          </div>
          <div v-else class="detail-products" role="tabpanel"><p class="products-intro">本券适用于以下商品；已停用商品会明确标记。</p><article v-for="product in coupon.products" :key="product.id" class="detail-product"><span class="product-avatar"><Icon name="package" :size="23" /></span><div><span>{{ product.category }}</span><h4>{{ product.name }}<small v-if="product.status !== 'active'">已停用</small></h4></div><strong>¥ {{ money(product.price_cents) }}</strong></article><p v-if="!coupon.products?.length" class="small-empty">暂无适用商品，请联系运营人员检查配置。</p></div>
        </section>
        <p class="detail-demo-note"><Icon name="info" :size="16" />本项目使用虚构演示数据，优惠券不用于真实消费。</p>
      </section>
    </div>
  </ConsumerLayout>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import ConsumerLayout from '../components/ConsumerLayout.vue'
import CouponCard from '../components/CouponCard.vue'
import Icon from '../components/Icon.vue'
import { api } from '../api'
import { useLocation } from '../composables/useLocation'

const { position, source, accuracy, loading: locationLoading, locating, error: locationError, configError, showPicker, initialize, locate } = useLocation()
const coupons = ref([])
const nearbyStores = ref(0)
const loading = ref(false)
const error = ref('')
const selectedCategory = ref('全部')
const search = ref('')
const sort = ref('distance')
const onlyAvailable = ref(false)
const claimingIds = ref(new Set())
let loadVersion = 0

const categories = computed(() => ['全部', ...new Set(coupons.value.map(coupon => coupon.category).filter(Boolean))])
const visibleCoupons = computed(() => {
  let items = coupons.value.filter(coupon =>
    (selectedCategory.value === '全部' || coupon.category === selectedCategory.value)
    && (!onlyAvailable.value || !coupon.claimed)
    && (!search.value.trim() || `${coupon.name} ${coupon.category} ${(coupon.stores || []).map(store => store.name).join(' ')}`.includes(search.value.trim())),
  )
  return [...items].sort((a, b) => sort.value === 'expiry'
    ? new Date(a.end_at) - new Date(b.end_at)
    : (a.nearest_store?.distance_km ?? Infinity) - (b.nearest_store?.distance_km ?? Infinity))
})
const hasFilters = computed(() => selectedCategory.value !== '全部' || search.value.trim() || onlyAvailable.value)

async function loadCoupons() {
  if (!position.value) return
  const version = ++loadVersion
  const { lat, lng } = position.value
  loading.value = true
  error.value = ''
  try {
    const data = await api(`/coupons?lat=${lat}&lng=${lng}`)
    if (version !== loadVersion) return
    coupons.value = data.items
    nearbyStores.value = data.nearby_store_count
    if (!categories.value.includes(selectedCategory.value)) selectedCategory.value = '全部'
  } catch (cause) {
    if (version !== loadVersion) return
    coupons.value = []
    nearbyStores.value = 0
    error.value = cause.message
  } finally {
    if (version === loadVersion) loading.value = false
  }
}

async function claim(coupon) {
  if (!position.value || claimingIds.value.has(coupon.id)) return
  const version = loadVersion
  claimingIds.value = new Set([...claimingIds.value, coupon.id])
  try {
    const result = await api(`/coupons/${coupon.id}/claim`, { method: 'POST', body: { lat: position.value.lat, lng: position.value.lng } })
    if (version === loadVersion) coupons.value = coupons.value.map(item => item.id === coupon.id ? result.coupon : item)
    ElMessage.success('领取成功，已放入我的券包')
  } catch (cause) {
    ElMessage.error(cause.message)
    if (version === loadVersion) await loadCoupons()
  } finally {
    const next = new Set(claimingIds.value)
    next.delete(coupon.id)
    claimingIds.value = next
  }
}

function clearFilters() {
  selectedCategory.value = '全部'
  search.value = ''
  onlyAvailable.value = false
}
function refreshOnFocus() {
  if (position.value && !loading.value && !claimingIds.value.size) loadCoupons()
}
watch(() => position.value ? `${position.value.lat},${position.value.lng},${source.value}` : '', () => {
  coupons.value = []
  nearbyStores.value = 0
  loadCoupons()
}, { immediate: true })
onMounted(() => { initialize(); window.addEventListener('focus', refreshOnFocus) })
onUnmounted(() => { loadVersion++; window.removeEventListener('focus', refreshOnFocus) })
</script>

<template>
  <ConsumerLayout>
    <section class="discovery-hero">
      <div class="hero-copy">
        <div class="hero-eyebrow"><span></span> 城市日常，近一点更美好</div>
        <h1>好生活，<br>就在<span>你附近。</span></h1>
        <p>一杯咖啡，一顿好饭，一点小确幸。<br class="mobile-only">发现身边 5 公里内，值得出门的优惠。</p>
        <button class="hero-location" @click="showPicker = true">
          <span class="location-icon"><Icon name="map-pin" :size="23" /></span>
          <span class="hero-location-text"><small>{{ source === 'real' ? '当前真实位置' : '当前演示位置' }}</small><strong>{{ locationLoading ? '正在加载位置…' : position?.name || '请选择位置' }}</strong></span>
          <span class="hero-location-change">切换<Icon name="chevron-down" :size="15" /></span>
        </button>
        <div class="location-helper">
          <span class="source-dot" :class="{ real: source === 'real' }"></span>
          <span>{{ source === 'real' ? `浏览器真实定位${accuracy ? ` · 精度约 ${Math.round(accuracy)} 米` : ''}` : '演示模式 · 门店、商品均为虚构测试数据' }}</span>
          <button :disabled="locating" @click="locate">{{ locating ? '定位中…' : source === 'real' ? '刷新定位' : '使用真实定位' }}<Icon name="location" :size="13" /></button>
        </div>
        <div v-if="locationError" class="inline-alert hero-alert" role="alert"><Icon name="alert-circle" :size="17" /><span>{{ locationError }}当前位置来源未改变。</span></div>
        <div v-if="configError" class="inline-alert hero-alert" role="alert"><span>{{ configError }}</span><button @click="initialize">重试</button></div>
      </div>
      <div class="hero-visual" aria-hidden="true">
        <div class="visual-caption">GOOD THINGS<br>ARE CLOSER.</div>
        <div class="visual-orbit orbit-one"></div><div class="visual-orbit orbit-two"></div>
        <div class="visual-ticket"><div class="visual-ticket-top"><Icon name="ticket" :size="20" /><span>NEARBY / 邻惠</span></div><span class="visual-ticket-tag">你的日常，值得一点优惠</span><strong>5<span>km</span></strong><div class="visual-ticket-line"></div><div class="visual-ticket-foot"><span>就在附近</span><Icon name="arrow-up-right" :size="23" /></div></div>
        <span class="visual-pin pin-coffee"><Icon name="coffee" :size="26" /></span><span class="visual-pin pin-store"><Icon name="store" :size="25" /></span><span class="visual-pin pin-food"><Icon name="utensils" :size="23" /></span>
        <span class="visual-bottom-caption">每个生活半径，都有小惊喜。</span>
      </div>
    </section>

    <div class="discovery-body">
      <section class="discovery-results" aria-labelledby="nearby-heading">
        <div class="section-topline"><div><span class="section-eyebrow">AROUND YOU</span><h2 id="nearby-heading">附近好券<span class="count-badge">{{ coupons.length }}</span></h2></div><button class="refresh-button" :disabled="loading || !position" @click="loadCoupons"><Icon name="refresh" :size="16" :class="{ spinning: loading }" />刷新</button></div>
        <div class="category-tabs" role="group" aria-label="优惠券分类">
          <button v-for="category in categories" :key="category" :class="{ active: selectedCategory === category }" :aria-pressed="selectedCategory === category" @click="selectedCategory = category">{{ category }}</button>
        </div>
        <div class="results-toolbar">
          <label class="consumer-search"><Icon name="search" :size="16" /><input v-model="search" aria-label="搜索优惠券或门店" placeholder="搜索优惠券或门店"><button v-if="search" @click="search = ''" aria-label="清空搜索"><Icon name="close" :size="14" /></button></label>
          <div class="results-controls"><label class="available-toggle"><input v-model="onlyAvailable" type="checkbox">只看可领取</label><label class="sort-control"><Icon name="filter" :size="14" /><select v-model="sort" aria-label="优惠券排序"><option value="distance">距离最近</option><option value="expiry">即将到期</option></select></label></div>
        </div>

        <div v-if="loading || locationLoading" class="coupon-grid" aria-label="正在加载优惠券" aria-busy="true"><div v-for="n in 4" :key="n" class="coupon-skeleton"><div></div><div></div><div></div><div></div></div></div>
        <div v-else-if="error" class="consumer-empty error-empty" role="alert"><span class="empty-symbol"><Icon name="alert-circle" :size="34" /></span><h3>暂时没能加载好券</h3><p>{{ error }}</p><button class="consumer-button primary" @click="loadCoupons">重新加载</button></div>
        <div v-else-if="!position" class="consumer-empty"><span class="empty-symbol"><Icon name="map-pin" :size="35" /></span><h3>先选一个位置吧</h3><p>选择演示位置或授权真实定位，看看附近的好券。</p><button class="consumer-button primary" @click="showPicker = true">选择位置</button></div>
        <div v-else-if="!visibleCoupons.length" class="consumer-empty"><span class="empty-symbol"><Icon name="compass" :size="37" /></span><h3>{{ hasFilters ? '没有符合筛选条件的优惠券' : '这里暂时没有附近好券' }}</h3><p>{{ hasFilters ? '换个分类或关键词，可能就有新发现。' : '当前位置 5 公里内暂无可展示的优惠券。换一个演示位置，继续探索。' }}</p><button v-if="hasFilters" class="consumer-button primary" @click="clearFilters">清除筛选</button><button v-else class="consumer-button primary" @click="showPicker = true">切换位置<Icon name="arrow-up-right" :size="16" /></button></div>
        <div v-else class="coupon-grid"><CouponCard v-for="coupon in visibleCoupons" :key="coupon.id" :coupon="coupon" :claiming="claimingIds.has(coupon.id)" @claim="claim" /></div>
        <div v-if="!loading && visibleCoupons.length" class="list-end"><span></span>附近的好券，都在这里了<span></span></div>
      </section>

      <aside class="discovery-aside">
        <div class="neighborhood-card"><span class="section-eyebrow">YOUR NEIGHBORHOOD</span><h3>步入你的<br>优惠生活圈。</h3><p>以适用门店为起点，<br>发现身边 5 公里的好生活。</p><div class="neighborhood-stats"><div><strong>{{ loading ? '—' : nearbyStores }}</strong><span>附近营业门店</span></div><div><strong>{{ loading ? '—' : coupons.length }}</strong><span>附近优惠券</span></div></div><div class="neighborhood-rule"><Icon name="info" :size="15" /><span>范围为地表距离，不代表步行或驾车路程。</span></div></div>
        <RouterLink to="/wallet" class="wallet-promo"><span class="wallet-promo-icon"><Icon name="wallet" :size="24" /></span><div><h3>领取的优惠，替你收好</h3><p>打开我的券包，查看使用规则</p></div><Icon name="arrow-up-right" :size="19" /></RouterLink>
        <div class="how-it-works"><h3>让好生活，更近一步</h3><div><span>01</span><p>选择位置<small>真实定位，或试试演示位置</small></p></div><div><span>02</span><p>发现好券<small>查看适用门店、商品与使用规则</small></p></div><div><span>03</span><p>一键领取<small>领取后保存在你的个人券包</small></p></div></div>
      </aside>
    </div>
  </ConsumerLayout>
</template>

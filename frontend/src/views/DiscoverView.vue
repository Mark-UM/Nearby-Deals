<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import ConsumerLayout from '../components/ConsumerLayout.vue'
import CouponCard from '../components/CouponCard.vue'
import Icon from '../components/Icon.vue'
import NearbyRadar from '../components/NearbyRadar.vue'
import { api } from '../api'
import { distance } from '../format'
import { useLocation } from '../composables/useLocation'
import { useToast } from '../composables/useToast'
import { useWalletBadge } from '../composables/useWalletBadge'

const {
  position,
  source,
  accuracy,
  loading: locationLoading,
  locating,
  error: locationError,
  configError,
  showPicker,
  initialize,
  locate,
} = useLocation()
const { toast } = useToast()
const { notifyClaimed } = useWalletBadge()

const coupons = ref([])
const nearbyStores = ref(0)
const loading = ref(false)
const refreshing = ref(false)
const error = ref('')
const selectedCategory = ref('全部')
const selectedStoreId = ref(null)
const mobileRadarOpen = ref(false)
const search = ref('')
const sort = ref('distance')
const onlyAvailable = ref(false)
const claimingIds = ref(new Set())
const searchInputRef = ref(null)
let loadVersion = 0
let activeController = null

const sourceCaption = computed(() => {
  if (source.value === 'real') return '当前真实位置'
  if (source.value === 'custom') return '自定义位置'
  return '当前演示位置'
})

const sourceHelperText = computed(() => {
  if (source.value === 'real') {
    return `浏览器真实定位${accuracy.value ? ` · 精度约 ${Math.round(accuracy.value)} 米` : ''}`
  }
  if (source.value === 'custom') {
    return '自定义坐标 · 仅保留在当前会话'
  }
  return '演示模式 · 门店、商品均为虚构示例数据'
})

const categories = computed(() => [
  '全部',
  ...new Set(coupons.value.map(coupon => coupon.category).filter(Boolean)),
])

const nearbyStoreList = computed(() => {
  const map = new Map()
  for (const coupon of coupons.value) {
    for (const store of coupon.stores || []) {
      if (store.is_nearby && store.status === 'active' && !map.has(store.id)) {
        map.set(store.id, store)
      }
    }
  }
  return [...map.values()].sort((a, b) => (a.distance_km ?? Infinity) - (b.distance_km ?? Infinity))
})

const selectedStore = computed(
  () => nearbyStoreList.value.find(store => store.id === selectedStoreId.value) || null,
)

const visibleCoupons = computed(() => {
  const query = search.value.trim().toLowerCase()
  const items = coupons.value.filter(coupon => {
    if (selectedCategory.value !== '全部' && coupon.category !== selectedCategory.value) return false
    if (onlyAvailable.value && coupon.claimed) return false
    if (
      selectedStoreId.value !== null &&
      !(coupon.stores || []).some(store => store.id === selectedStoreId.value)
    ) {
      return false
    }
    if (!query) return true
    const searchable = [
      coupon.name,
      coupon.category,
      ...(coupon.stores || []).map(store => store.name),
      ...(coupon.products || []).map(product => product.name),
    ]
      .filter(Boolean)
      .join(' ')
      .toLowerCase()
    return searchable.includes(query)
  })
  return [...items].sort((a, b) =>
    sort.value === 'expiry'
      ? new Date(a.end_at) - new Date(b.end_at)
      : (a.nearest_store?.distance_km ?? Infinity) - (b.nearest_store?.distance_km ?? Infinity),
  )
})

const hasFilters = computed(
  () =>
    selectedCategory.value !== '全部' ||
    Boolean(search.value.trim()) ||
    onlyAvailable.value ||
    selectedStoreId.value !== null,
)

const showExploreCompanion = computed(
  () =>
    !loading.value &&
    visibleCoupons.value.length > 0 &&
    visibleCoupons.value.length % 2 === 1 &&
    !hasFilters.value &&
    source.value === 'demo',
)

function toggleStoreFilter(store) {
  selectedStoreId.value = selectedStoreId.value === store.id ? null : store.id
}

async function loadCoupons({ silent = false } = {}) {
  if (!position.value) return
  if (activeController) activeController.abort()
  const controller = new AbortController()
  activeController = controller
  const version = ++loadVersion
  const { lat, lng } = position.value

  if (silent && !error.value) {
    refreshing.value = true
  } else {
    loading.value = true
    error.value = ''
  }

  try {
    const data = await api(`/coupons?lat=${lat}&lng=${lng}`, { signal: controller.signal })
    if (version !== loadVersion) return
    coupons.value = data.items
    nearbyStores.value = data.nearby_store_count
    error.value = ''
    if (!categories.value.includes(selectedCategory.value)) selectedCategory.value = '全部'
    if (
      selectedStoreId.value !== null &&
      !nearbyStoreList.value.some(store => store.id === selectedStoreId.value)
    ) {
      selectedStoreId.value = null
    }
  } catch (cause) {
    if (cause.name === 'AbortError' || version !== loadVersion) return
    if (silent && coupons.value.length) {
      toast.error(cause.message)
    } else {
      coupons.value = []
      nearbyStores.value = 0
      error.value = cause.message
    }
  } finally {
    if (activeController === controller) activeController = null
    if (version === loadVersion) {
      loading.value = false
      refreshing.value = false
    }
  }
}

async function claim(coupon) {
  if (!position.value || claimingIds.value.has(coupon.id)) return
  const version = loadVersion
  claimingIds.value = new Set([...claimingIds.value, coupon.id])
  try {
    const result = await api(`/coupons/${coupon.id}/claim`, {
      method: 'POST',
      body: { lat: position.value.lat, lng: position.value.lng },
    })
    if (version === loadVersion) {
      coupons.value = coupons.value.map(item => (item.id === coupon.id ? result.coupon : item))
    }
    notifyClaimed()
    toast.success('领取成功，已放入我的券包')
  } catch (cause) {
    toast.error(cause.message)
    if (version === loadVersion) await loadCoupons({ silent: true })
  } finally {
    const next = new Set(claimingIds.value)
    next.delete(coupon.id)
    claimingIds.value = next
  }
}

function clearFilters() {
  selectedCategory.value = '全部'
  selectedStoreId.value = null
  search.value = ''
  onlyAvailable.value = false
}

function refreshOnFocus() {
  if (position.value && !loading.value && !refreshing.value && !claimingIds.value.size) {
    loadCoupons({ silent: true })
  }
}

function onGlobalKeydown(event) {
  if (event.key !== '/' || event.ctrlKey || event.metaKey || event.altKey || showPicker.value) return
  const tag = event.target?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || event.target?.isContentEditable) return
  event.preventDefault()
  searchInputRef.value?.focus()
}

watch(
  () => (position.value ? `${position.value.lat},${position.value.lng},${source.value}` : ''),
  () => {
    coupons.value = []
    nearbyStores.value = 0
    selectedStoreId.value = null
    mobileRadarOpen.value = false
    loadCoupons()
  },
  { immediate: true },
)

onMounted(() => {
  initialize()
  window.addEventListener('focus', refreshOnFocus)
  window.addEventListener('keydown', onGlobalKeydown)
})

onUnmounted(() => {
  loadVersion++
  if (activeController) activeController.abort()
  window.removeEventListener('focus', refreshOnFocus)
  window.removeEventListener('keydown', onGlobalKeydown)
})
</script>

<template>
  <ConsumerLayout>
    <section class="discovery-hero">
      <div class="hero-copy">
        <h1>好生活，就在<span>你附近。</span></h1>
        <p>一杯咖啡，一顿好饭，发现身边 5 公里内值得出门的优惠。</p>
        <div class="hero-location-row">
          <button type="button" class="hero-location" @click="showPicker = true">
            <span class="location-icon"><Icon name="map-pin" :size="21" /></span>
            <span class="hero-location-text">
              <small>{{ sourceCaption }}</small>
              <strong>{{ locationLoading ? '正在加载位置…' : position?.name || '请选择位置' }}</strong>
            </span>
            <span class="hero-location-change">切换<Icon name="chevron-down" :size="15" /></span>
          </button>
        </div>
        <div class="location-helper">
          <span class="source-dot" :class="source"></span>
          <span>{{ sourceHelperText }}</span>
          <button type="button" :disabled="locating" @click="locate">
            {{ locating ? '定位中…' : source === 'real' ? '刷新定位' : '使用真实定位' }}
            <Icon name="location" :size="13" />
          </button>
        </div>
        <div v-if="locationError" class="inline-alert hero-alert" role="alert">
          <Icon name="alert-circle" :size="17" />
          <span>{{ locationError }}当前位置来源未改变。</span>
        </div>
        <div v-if="configError" class="inline-alert hero-alert" role="alert">
          <span>{{ configError }}</span>
          <button type="button" @click="initialize">重试</button>
        </div>
      </div>

      <div class="hero-visual" aria-hidden="true">
        <div class="visual-caption">5 KM RADIUS</div>
        <div class="visual-orbit orbit-one"></div>
        <div class="visual-orbit orbit-two"></div>
        <div class="visual-ticket">
          <div class="visual-ticket-top"><Icon name="ticket" :size="18" /><span>邻惠好券</span></div>
          <strong>5<span>km</span></strong>
          <div class="visual-ticket-line"></div>
          <div class="visual-ticket-foot"><span>就在附近</span><Icon name="arrow-up-right" :size="19" /></div>
        </div>
        <span class="visual-pin pin-coffee"><Icon name="coffee" :size="22" /></span>
        <span class="visual-pin pin-store"><Icon name="store" :size="21" /></span>
        <span class="visual-pin pin-food"><Icon name="utensils" :size="20" /></span>
      </div>
    </section>

    <div class="discovery-body">
      <section class="discovery-results" aria-labelledby="nearby-heading">
        <div class="section-topline">
          <div>
            <h2 id="nearby-heading">
              附近好券
              <span class="count-badge">{{ hasFilters ? `${visibleCoupons.length} / ${coupons.length}` : coupons.length }}</span>
            </h2>
          </div>
          <div class="topline-actions">
            <button
              v-if="position && !loading"
              type="button"
              class="mobile-nearby-pill"
              :class="{ 'is-open': mobileRadarOpen }"
              :aria-expanded="mobileRadarOpen"
              @click="mobileRadarOpen = !mobileRadarOpen"
            >
              <Icon name="store" :size="13" />
              附近 {{ nearbyStores }} 家门店
              <Icon :name="mobileRadarOpen ? 'chevron-down' : 'chevron-right'" :size="13" />
            </button>
            <button
              type="button"
              class="refresh-button"
              :disabled="loading || refreshing || !position"
              @click="loadCoupons({ silent: coupons.length > 0 && !error })"
            >
              <Icon name="refresh" :size="16" :class="{ spinning: loading || refreshing }" />刷新
            </button>
          </div>
        </div>

        <div v-if="mobileRadarOpen && position && !loading" class="mobile-radar-drawer">
          <NearbyRadar
            compact
            :position="position"
            :stores="nearbyStoreList"
            :selected-store-id="selectedStoreId"
            @select="toggleStoreFilter"
          />
          <div v-if="nearbyStoreList.length" class="mobile-store-chips">
            <button
              v-for="store in nearbyStoreList"
              :key="store.id"
              type="button"
              class="coord-chip"
              :class="{ active: selectedStoreId === store.id }"
              @click="toggleStoreFilter(store)"
            >
              {{ store.name }} · {{ distance(store.distance_km) }}
            </button>
          </div>
        </div>

        <div class="category-tabs" role="group" aria-label="优惠券分类">
          <button
            v-for="category in categories"
            :key="category"
            type="button"
            :class="{ active: selectedCategory === category }"
            :aria-pressed="selectedCategory === category"
            @click="selectedCategory = category"
          >
            {{ category }}
          </button>
        </div>

        <div class="results-toolbar">
          <label class="consumer-search">
            <Icon name="search" :size="16" />
            <input
              ref="searchInputRef"
              v-model="search"
              aria-label="搜索优惠券、门店或商品"
              placeholder="搜索优惠券、门店或商品"
            />
            <button v-if="search" type="button" aria-label="清空搜索" @click="search = ''">
              <Icon name="close" :size="14" />
            </button>
          </label>
          <div class="results-controls">
            <label class="available-toggle">
              <input v-model="onlyAvailable" type="checkbox" />只看可领取
            </label>
            <label class="sort-control">
              <Icon name="filter" :size="14" />
              <select v-model="sort" aria-label="优惠券排序">
                <option value="distance">距离最近</option>
                <option value="expiry">即将到期</option>
              </select>
            </label>
          </div>
        </div>

        <div v-if="selectedStore" class="store-filter-bar">
          <span class="store-filter-chip">
            <Icon name="map-pin" :size="13" />
            已按门店筛选：<strong>{{ selectedStore.name }}</strong>
            <button type="button" aria-label="清除门店筛选" @click="selectedStoreId = null">
              <Icon name="close" :size="13" />
            </button>
          </span>
        </div>

        <div v-if="loading || locationLoading" class="coupon-grid" aria-label="正在加载优惠券" aria-busy="true">
          <div v-for="n in 4" :key="n" class="coupon-skeleton"><div></div><div></div><div></div><div></div></div>
        </div>

        <div v-else-if="error" class="consumer-empty error-empty" role="alert">
          <span class="empty-symbol"><Icon name="alert-circle" :size="34" /></span>
          <h3>暂时没能加载好券</h3>
          <p>{{ error }}</p>
          <button type="button" class="consumer-button primary" @click="loadCoupons()">重新加载</button>
        </div>

        <div v-else-if="!position" class="consumer-empty">
          <span class="empty-symbol"><Icon name="map-pin" :size="35" /></span>
          <h3>先选一个位置吧</h3>
          <p>选择演示位置或授权真实定位，看看附近的好券。</p>
          <button type="button" class="consumer-button primary" @click="showPicker = true">选择位置</button>
        </div>

        <div v-else-if="!visibleCoupons.length" class="consumer-empty">
          <span class="empty-symbol"><Icon name="compass" :size="37" /></span>
          <h3>{{ hasFilters ? '没有符合筛选条件的优惠券' : '这里暂时没有附近好券' }}</h3>
          <p>
            {{
              hasFilters
                ? '换个分类、门店或关键词，可能就有新发现。'
                : '当前位置 5 公里内暂无可展示的优惠券。换一个演示位置，继续探索。'
            }}
          </p>
          <button v-if="hasFilters" type="button" class="consumer-button primary" @click="clearFilters">清除筛选</button>
          <button v-else type="button" class="consumer-button primary" @click="showPicker = true">
            切换位置<Icon name="arrow-up-right" :size="16" />
          </button>
        </div>

        <div v-else class="coupon-grid">
          <CouponCard
            v-for="coupon in visibleCoupons"
            :key="coupon.id"
            :coupon="coupon"
            :claiming="claimingIds.has(coupon.id)"
            @claim="claim"
          />

          <button
            v-if="showExploreCompanion"
            type="button"
            class="discover-explore-card"
            @click="showPicker = true"
          >
            <span class="explore-card-icon"><Icon name="compass" :size="24" /></span>
            <strong>看看其他片区的好券？</strong>
            <span>切换「南岸江畔街区」或输入自定义坐标，对比不同 5 km 生活圈的门店与优惠。</span>
            <em>切换位置 <Icon name="arrow-up-right" :size="14" /></em>
          </button>
        </div>

        <div v-if="!loading && visibleCoupons.length" class="list-end">
          <span></span>附近的好券，都在这里了<span></span>
        </div>
      </section>

      <aside class="discovery-aside">
        <div class="neighborhood-card">
          <h3>你的 5 km 生活圈</h3>
          <p>以适用门店为起点，发现身边 5 公里的好生活。</p>
          <div class="neighborhood-stats">
            <div><strong>{{ loading ? '—' : nearbyStores }}</strong><span>附近营业门店</span></div>
            <div><strong>{{ loading ? '—' : coupons.length }}</strong><span>附近优惠券</span></div>
          </div>

          <NearbyRadar
            v-if="position && !loading"
            compact
            :position="position"
            :stores="nearbyStoreList"
            :selected-store-id="selectedStoreId"
            @select="toggleStoreFilter"
          />

          <div class="neighborhood-rule">
            <Icon name="info" :size="15" />
            <span>范围为地表直线距离，不代表步行或驾车路程。</span>
          </div>
        </div>

        <RouterLink to="/wallet" class="wallet-promo">
          <span class="wallet-promo-icon"><Icon name="wallet" :size="24" /></span>
          <div><h3>领取的优惠，替你收好</h3><p>打开我的券包，查看使用规则</p></div>
          <Icon name="arrow-up-right" :size="19" />
        </RouterLink>

        <div class="how-it-works">
          <h3>让好生活，更近一步</h3>
          <div><span>01</span><p>选择位置<small>真实定位，或试试演示位置</small></p></div>
          <div><span>02</span><p>发现好券<small>查看适用门店、商品与使用规则</small></p></div>
          <div><span>03</span><p>一键领取<small>领取后保存在你的个人券包</small></p></div>
        </div>
      </aside>
    </div>
  </ConsumerLayout>
</template>

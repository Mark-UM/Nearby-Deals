<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import ConsumerLayout from '../components/ConsumerLayout.vue'
import Icon from '../components/Icon.vue'
import NearbyRadar from '../components/NearbyRadar.vue'
import { api } from '../api'
import { couponValue, couponThreshold, dateTime, distance, money } from '../format'
import { useLocation } from '../composables/useLocation'
import { useToast } from '../composables/useToast'
import { useWalletBadge } from '../composables/useWalletBadge'

const route = useRoute()
const { position, source, showPicker, initialize } = useLocation()
const { toast } = useToast()
const { notifyClaimed } = useWalletBadge()

const coupon = ref(null)
const loading = ref(true)
const refreshing = ref(false)
const claimingId = ref(null)
const justClaimed = ref(false)
const error = ref('')
const tab = ref('stores')
const highlightedStoreId = ref(null)
const ready = ref(false)
const showStickyClaim = ref(false)
const ticketCardRef = ref(null)
const tabStoresRef = ref(null)
const tabProductsRef = ref(null)
const storeRowRefs = new Map()
let loadVersion = 0
let activeController = null
let ticketObserver = null
let stampTimer = null

function setStoreRowRef(id, el) {
  if (el) storeRowRefs.set(id, el)
  else storeRowRefs.delete(id)
}

const backTarget = computed(() =>
  route.query.from === 'wallet' || window.history.state?.back === '/wallet'
    ? { to: '/wallet', label: '返回我的券包' }
    : { to: '/', label: '返回附近好券' },
)

const sourceCaption = computed(() => {
  if (source.value === 'real') return '真实定位'
  if (source.value === 'custom') return '自定义位置'
  return '演示位置'
})

const nearbyStores = computed(() =>
  (coupon.value?.stores || [])
    .filter(store => store.is_nearby && store.status === 'active')
    .sort((a, b) => (a.distance_km ?? Infinity) - (b.distance_km ?? Infinity)),
)

const otherStores = computed(() =>
  (coupon.value?.stores || [])
    .filter(store => !store.is_nearby || store.status !== 'active')
    .sort((a, b) => {
      const aDisabled = a.status !== 'active' ? 1 : 0
      const bDisabled = b.status !== 'active' ? 1 : 0
      if (aDisabled !== bDisabled) return aDisabled - bDisabled
      return (a.distance_km ?? Infinity) - (b.distance_km ?? Infinity)
    }),
)

const claimedPercentage = computed(() =>
  coupon.value?.stock_total
    ? Math.min(100, Math.round((coupon.value.claimed_count / coupon.value.stock_total) * 100))
    : 0,
)

const stateLabel = computed(
  () =>
    ({ available: '领取进行中', upcoming: '尚未开始', expired: '已过期', disabled: '已停用', sold_out: '已领完' })[
      coupon.value?.state
    ] || '',
)

const isClaiming = computed(() => claimingId.value === coupon.value?.id)

async function load({ silent = false } = {}) {
  if (activeController) activeController.abort()
  const controller = new AbortController()
  activeController = controller
  const version = ++loadVersion

  if (silent && coupon.value && !error.value) {
    refreshing.value = true
  } else {
    loading.value = true
    error.value = ''
  }

  const query = position.value ? `?lat=${position.value.lat}&lng=${position.value.lng}` : ''
  try {
    const result = await api(`/coupons/${route.params.id}${query}`, { signal: controller.signal })
    if (version === loadVersion) {
      coupon.value = result
      error.value = ''
    }
  } catch (cause) {
    if (cause.name === 'AbortError' || version !== loadVersion) return
    if (silent && coupon.value) {
      toast.error(cause.message)
    } else {
      error.value = cause.message
      coupon.value = null
    }
  } finally {
    if (activeController === controller) activeController = null
    if (version === loadVersion) {
      loading.value = false
      refreshing.value = false
    }
  }
}

async function claim() {
  if (!coupon.value || !position.value || claimingId.value === coupon.value.id) return
  const id = coupon.value.id
  const version = loadVersion
  claimingId.value = id
  try {
    const result = await api(`/coupons/${id}/claim`, {
      method: 'POST',
      body: { lat: position.value.lat, lng: position.value.lng },
    })
    if (version === loadVersion && coupon.value?.id === id) {
      coupon.value = result.coupon
      justClaimed.value = true
      if (stampTimer) clearTimeout(stampTimer)
      stampTimer = setTimeout(() => {
        justClaimed.value = false
        stampTimer = null
      }, 750)
    }
    notifyClaimed()
    toast.success('领取成功，已放入我的券包')
  } catch (cause) {
    toast.error(cause.message)
    if (version === loadVersion) await load({ silent: true })
  } finally {
    if (claimingId.value === id) claimingId.value = null
  }
}

async function focusStore(store) {
  highlightedStoreId.value = highlightedStoreId.value === store.id ? null : store.id
  if (highlightedStoreId.value == null) return
  tab.value = 'stores'
  await nextTick()
  const rowEl = storeRowRefs.get(store.id)
  rowEl?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}

function switchTab(nextTab) {
  tab.value = nextTab
  nextTick(() => {
    if (nextTab === 'stores') tabStoresRef.value?.focus()
    else tabProductsRef.value?.focus()
  })
}

watch(ticketCardRef, (el) => {
  if (ticketObserver) {
    ticketObserver.disconnect()
    ticketObserver = null
  }
  showStickyClaim.value = false
  if (!el || typeof IntersectionObserver === 'undefined') return
  ticketObserver = new IntersectionObserver(
    entries => {
      const entry = entries[0]
      if (!entry) return
      showStickyClaim.value = !entry.isIntersecting && entry.boundingClientRect.top < 0
    },
    { threshold: 0.05 },
  )
  ticketObserver.observe(el)
})

watch(
  () => `${route.params.id}|${position.value?.lat}|${position.value?.lng}|${source.value}`,
  () => {
    if (ready.value) {
      highlightedStoreId.value = null
      load()
    }
  },
)

onMounted(async () => {
  await initialize()
  ready.value = true
  await load()
})

onUnmounted(() => {
  loadVersion++
  if (activeController) activeController.abort()
  if (ticketObserver) ticketObserver.disconnect()
  if (stampTimer) clearTimeout(stampTimer)
})
</script>

<template>
  <ConsumerLayout>
    <div class="detail-breadcrumb">
      <RouterLink :to="backTarget.to"><Icon name="arrow-left" :size="17" />{{ backTarget.label }}</RouterLink>
      <span>优惠详情</span>
      <button
        type="button"
        class="refresh-button"
        :disabled="loading || refreshing"
        @click="load({ silent: Boolean(coupon && !error) })"
      >
        <Icon name="refresh" :size="15" :class="{ spinning: loading || refreshing }" />刷新
      </button>
    </div>

    <div v-if="loading" class="detail-loading" aria-busy="true">
      <div class="coupon-skeleton"><div></div><div></div><div></div><div></div></div>
      <div class="detail-skeleton-content"><div></div><div></div><div></div></div>
    </div>

    <div v-else-if="error" class="consumer-empty" role="alert">
      <span class="empty-symbol"><Icon name="alert-circle" :size="35" /></span>
      <h3>暂时无法打开这张券</h3>
      <p>{{ error }}</p>
      <button type="button" class="consumer-button primary" @click="load()">重新加载</button>
    </div>

    <div v-else-if="coupon" class="coupon-detail-layout">
      <aside class="detail-ticket-column">
        <div ref="ticketCardRef" class="detail-ticket">
          <div class="detail-ticket-top">
            <span><Icon name="ticket" :size="18" />邻惠 · NEARBY</span>
            <span>{{ coupon.type === 'amount' ? '满减券' : '折扣券' }}</span>
          </div>
          <div class="detail-ticket-value">
            <span v-if="coupon.type === 'amount'">¥</span>
            <strong>{{ couponValue(coupon) }}</strong>
            <span v-if="coupon.type === 'discount'">折</span>
          </div>
          <p class="detail-ticket-threshold">{{ couponThreshold(coupon) }}</p>
          <div class="detail-ticket-category">{{ coupon.category }}</div>
          <div class="detail-ticket-perforation"><span></span><span></span></div>
          <div class="detail-stock">
            <div><span>{{ stateLabel }}</span><strong>剩余 {{ coupon.remaining_stock }} 张</strong></div>
            <div
              class="stock-progress"
              role="progressbar"
              aria-label="已领取比例"
              :aria-valuenow="claimedPercentage"
              aria-valuemin="0"
              aria-valuemax="100"
            >
              <span :style="{ width: `${claimedPercentage}%` }"></span>
            </div>
            <small>共 {{ coupon.stock_total }} 张 · 已领 {{ coupon.claimed_count }} 张</small>
          </div>
          <div v-if="coupon.claimed" class="detail-claimed" :class="{ 'just-claimed': justClaimed }">
            <span><Icon name="check" :size="18" />已领取，优惠已为你收好</span>
            <RouterLink to="/wallet" class="consumer-button primary full-width">
              查看我的券包<Icon name="arrow-up-right" :size="17" />
            </RouterLink>
            <small v-if="coupon.claimed_at">领取于 {{ dateTime(coupon.claimed_at) }}</small>
          </div>
          <div v-else class="detail-claim">
            <button
              type="button"
              class="consumer-button primary full-width"
              :disabled="isClaiming || !coupon.eligible"
              @click="claim"
            >
              {{ isClaiming ? '正在领取…' : coupon.eligible ? '立即领取优惠券' : '暂时无法领取' }}
              <Icon v-if="coupon.eligible && !isClaiming" name="plus" :size="18" />
            </button>
            <p v-if="!coupon.eligible" class="claim-reason">{{ coupon.reason || '当前不满足领取条件' }}</p>
            <small>每位消费者限领 1 张</small>
          </div>
        </div>

        <div class="detail-location">
          <Icon name="map-pin" :size="19" />
          <div>
            <small>{{ sourceCaption }}</small>
            <strong>{{ position?.name || '尚未设置位置' }}</strong>
            <button type="button" @click="showPicker = true">切换位置<Icon name="chevron-right" :size="13" /></button>
          </div>
        </div>
      </aside>

      <section class="detail-content">
        <div class="detail-title">
          <h1>{{ coupon.name }}</h1>
          <div class="detail-title-tags">
            <span><Icon name="store" :size="14" />{{ coupon.stores?.length || 0 }} 家适用门店</span>
            <span><Icon name="package" :size="14" />{{ coupon.products?.length || 0 }} 款适用商品</span>
            <span v-if="coupon.nearest_store">
              <Icon name="map-pin" :size="14" />最近 {{ distance(coupon.nearest_store.distance_km) }}
            </span>
          </div>
        </div>

        <section class="detail-rules">
          <h2>使用须知</h2>
          <dl>
            <div>
              <dt>优惠规则</dt>
              <dd>
                {{ coupon.type === 'amount' ? `减 ${money(coupon.amount_cents)} 元` : `${couponValue(coupon)} 折优惠` }}，{{
                  couponThreshold(coupon)
                }}。每人限领一张。
              </dd>
            </div>
            <div>
              <dt>有效时间</dt>
              <dd class="date-range-inline">
                <span class="date-chunk">{{ dateTime(coupon.start_at) }}</span>
                <span class="date-range-separator">至</span>
                <span class="date-chunk">{{ dateTime(coupon.end_at) }}</span>
              </dd>
            </div>
            <div>
              <dt>使用说明</dt>
              <dd class="preserve-lines">
                {{ coupon.description || '限所列适用门店及商品使用，详见商家活动说明。' }}
              </dd>
            </div>
            <div>
              <dt>领取条件</dt>
              <dd>
                当前位置距至少一家营业中的适用门店不超过 5 公里，且优惠券在有效期内并有库存。距离按地表直线计算。
              </dd>
            </div>
          </dl>
        </section>

        <section class="detail-applicability">
          <div class="detail-tabs" role="tablist" aria-label="适用范围">
            <button
              id="tab-stores"
              ref="tabStoresRef"
              type="button"
              role="tab"
              aria-controls="panel-stores"
              :aria-selected="tab === 'stores'"
              :tabindex="tab === 'stores' ? 0 : -1"
              :class="{ active: tab === 'stores' }"
              @click="tab = 'stores'"
              @keydown.right.prevent="switchTab('products')"
              @keydown.left.prevent="switchTab('products')"
            >
              适用门店<span>{{ coupon.stores?.length || 0 }}</span>
            </button>
            <button
              id="tab-products"
              ref="tabProductsRef"
              type="button"
              role="tab"
              aria-controls="panel-products"
              :aria-selected="tab === 'products'"
              :tabindex="tab === 'products' ? 0 : -1"
              :class="{ active: tab === 'products' }"
              @click="tab = 'products'"
              @keydown.right.prevent="switchTab('stores')"
              @keydown.left.prevent="switchTab('stores')"
            >
              适用商品<span>{{ coupon.products?.length || 0 }}</span>
            </button>
          </div>

          <div
            v-if="tab === 'stores'"
            id="panel-stores"
            class="store-groups"
            role="tabpanel"
            aria-labelledby="tab-stores"
          >
            <div v-if="position && coupon.stores?.length" class="detail-radar-panel">
              <div class="detail-radar-head">
                <strong>5 km 门店分布示意</strong>
                <span>以 {{ position.name || '当前位置' }} 为圆心，点击圆点定位列表中的门店</span>
              </div>
              <NearbyRadar
                :position="position"
                :stores="coupon.stores"
                :selected-store-id="highlightedStoreId"
                @select="focusStore"
              />
            </div>

            <div class="store-group-heading">
              <span class="nearby-dot"></span>
              <h3>附近适用门店</h3>
              <span>5 km 内 · {{ nearbyStores.length }} 家</span>
            </div>
            <p v-if="!nearbyStores.length" class="small-empty">
              {{ position ? '当前位置 5 公里内没有可用门店。可切换演示位置查看。' : '选择一个位置，即可查看附近门店与距离。' }}
              <button type="button" @click="showPicker = true">选择位置</button>
            </p>
            <article
              v-for="store in nearbyStores"
              :key="store.id"
              :ref="el => setStoreRowRef(store.id, el)"
              class="detail-store"
              :class="{ 'is-highlighted': highlightedStoreId === store.id }"
              @click="highlightedStoreId = store.id"
            >
              <span class="store-avatar"><Icon name="store" :size="21" /></span>
              <div>
                <h4>{{ store.name }}<span class="store-open">营业中</span></h4>
                <p>{{ store.address }}</p>
              </div>
              <span class="store-distance">
                {{ distance(store.distance_km) }}<small>距当前位置</small>
              </span>
            </article>

            <template v-if="otherStores.length">
              <div class="store-group-heading outside-heading">
                <span class="nearby-dot muted-dot"></span>
                <h3>其他适用门店</h3>
                <span>{{ otherStores.length }} 家</span>
              </div>
              <p class="other-stores-note">同样属于本券适用范围；超出 5 公里或已停用的门店不参与当前领取资格匹配。</p>
              <article
                v-for="store in otherStores"
                :key="store.id"
                :ref="el => setStoreRowRef(store.id, el)"
                class="detail-store"
                :class="{ 'disabled-store': store.status !== 'active', 'is-highlighted': highlightedStoreId === store.id }"
                @click="highlightedStoreId = store.id"
              >
                <span class="store-avatar"><Icon name="store" :size="21" /></span>
                <div>
                  <h4>{{ store.name }}<span v-if="store.status !== 'active'" class="store-disabled">已停用</span></h4>
                  <p>{{ store.address }}</p>
                </div>
                <span class="store-distance">
                  {{ store.distance_km == null ? '未定位' : distance(store.distance_km) }}
                  <small>{{ store.status !== 'active' ? '不参与匹配' : store.distance_km == null ? '选择位置后显示' : '当前范围外' }}</small>
                </span>
              </article>
            </template>
          </div>

          <div
            v-else
            id="panel-products"
            class="detail-products"
            role="tabpanel"
            aria-labelledby="tab-products"
          >
            <p class="products-intro">本券适用于以下商品；已停用商品会明确标记。</p>
            <article v-for="product in coupon.products" :key="product.id" class="detail-product">
              <span class="product-avatar"><Icon name="package" :size="23" /></span>
              <div>
                <span>{{ product.category }}</span>
                <h4>{{ product.name }}<small v-if="product.status !== 'active'">已停用</small></h4>
              </div>
              <strong>¥ {{ money(product.price_cents) }}</strong>
            </article>
            <p v-if="!coupon.products?.length" class="small-empty">暂无适用商品，请联系运营人员检查配置。</p>
          </div>
        </section>

        <p class="detail-demo-note">
          <Icon name="info" :size="16" />本项目使用虚构示例数据，优惠券不用于真实消费。
        </p>
      </section>
    </div>

    <div v-if="coupon && showStickyClaim" class="mobile-sticky-claim">
      <div class="sticky-claim-summary">
        <strong>
          {{ coupon.type === 'amount' ? `¥${couponValue(coupon)}` : `${couponValue(coupon)}折` }}
        </strong>
        <span>{{ couponThreshold(coupon) }}</span>
      </div>
      <RouterLink v-if="coupon.claimed" to="/wallet" class="consumer-button primary">
        查看券包<Icon name="arrow-up-right" :size="15" />
      </RouterLink>
      <button
        v-else
        type="button"
        class="consumer-button primary"
        :disabled="isClaiming || !coupon.eligible"
        @click="claim"
      >
        {{ isClaiming ? '正在领取…' : coupon.eligible ? '立即领取' : '暂不可领' }}
      </button>
    </div>
  </ConsumerLayout>
</template>

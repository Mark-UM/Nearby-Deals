<script setup>
import { computed, onUnmounted, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { couponValue, couponThreshold, dateOnly, distance } from '../format'

const props = defineProps({
  coupon: { type: Object, required: true },
  claiming: Boolean,
  wallet: Boolean,
})
defineEmits(['claim'])

const justClaimed = ref(false)
let stampTimer = null

watch(
  () => props.coupon.claimed,
  (next, prev) => {
    if (next && !prev) {
      justClaimed.value = true
      if (stampTimer) clearTimeout(stampTimer)
      stampTimer = setTimeout(() => {
        justClaimed.value = false
        stampTimer = null
      }, 700)
    }
  },
)

onUnmounted(() => {
  if (stampTimer) clearTimeout(stampTimer)
})

const detailTo = computed(() =>
  props.wallet
    ? { path: `/coupons/${props.coupon.id}`, query: { from: 'wallet' } }
    : `/coupons/${props.coupon.id}`,
)

const icon = computed(() => {
  const category = props.coupon.category || ''
  if (/咖啡|茶饮|饮品/.test(category)) return 'coffee'
  if (/餐|美食|食|烘焙/.test(category)) return 'utensils'
  if (/生活|休闲|运动/.test(category)) return 'leaf'
  return 'shopping-bag'
})

const tone = computed(() => {
  const category = props.coupon.category || ''
  if (/咖啡|茶饮|饮品/.test(category)) return 'coffee'
  if (/生活|休闲|运动/.test(category)) return 'green'
  if (/零售|购物|鲜|超/.test(category)) return 'blue'
  return 'orange'
})

const walletLabel = computed(
  () => ({ valid: '有效', expired: '已过期', unavailable: '已停用', upcoming: '未生效' })[props.coupon.wallet_status] || '已领取',
)
</script>

<template>
  <article
    class="coupon-card"
    :class="[`tone-${tone}`, { 'is-claimed': coupon.claimed, 'is-expired': wallet && coupon.wallet_status !== 'valid' }]"
  >
    <div class="coupon-card-top">
      <span class="category-stamp"><Icon :name="icon" :size="16" />{{ coupon.category }}</span>
      <span v-if="wallet" class="coupon-status" :class="coupon.wallet_status">{{ walletLabel }}</span>
      <span v-else-if="coupon.claimed" class="coupon-status claimed" :class="{ 'just-claimed': justClaimed }">
        <Icon name="check" :size="12" />已领取
      </span>
      <span v-else class="coupon-type">{{ coupon.type === 'amount' ? '满减券' : '折扣券' }}</span>
    </div>

    <RouterLink :to="detailTo" class="coupon-card-link" :aria-label="`查看${coupon.name}详情`">
      <div class="coupon-value-row">
        <div class="coupon-value">
          <span v-if="coupon.type === 'amount'" class="value-prefix">¥</span>
          <strong>{{ couponValue(coupon) }}</strong>
          <span v-if="coupon.type === 'discount'" class="value-suffix">折</span>
        </div>
        <span class="coupon-threshold">{{ couponThreshold(coupon) }}</span>
      </div>
      <h3>{{ coupon.name }}</h3>
      <div class="coupon-store">
        <Icon name="map-pin" :size="14" />
        <span>{{ coupon.nearest_store?.name || coupon.stores?.find(store => store.status === 'active')?.name || '查看适用门店' }}</span>
        <strong v-if="coupon.nearest_store?.distance_km != null">{{ distance(coupon.nearest_store.distance_km) }}</strong>
      </div>
      <p v-if="!wallet" class="coupon-store-count">
        附近 {{ coupon.nearby_store_count || 0 }} 家适用门店<span> · </span>{{ coupon.products?.length || 0 }} 款适用商品
      </p>
      <p v-else class="coupon-store-count">
        领取于 {{ dateOnly(coupon.claimed_at) }} · {{ coupon.stores?.length || 0 }} 家适用门店
      </p>
    </RouterLink>

    <div class="ticket-divider"><span></span><span></span></div>

    <div class="coupon-card-bottom">
      <div class="coupon-validity">
        <span>{{ dateOnly(coupon.end_at) }} 到期</span>
        <small v-if="!wallet && !coupon.claimed && !coupon.eligible">{{ coupon.reason || '暂不可领取' }}</small>
        <small v-else-if="!wallet && !coupon.claimed">剩余 {{ coupon.remaining_stock }} 张</small>
        <small v-else-if="coupon.claimed">每人限领 1 张</small>
      </div>
      <RouterLink v-if="wallet || coupon.claimed" :to="detailTo" class="coupon-action outlined">
        查看详情<Icon name="chevron-right" :size="14" />
      </RouterLink>
      <button
        v-else
        type="button"
        class="coupon-action"
        :disabled="claiming || !coupon.eligible"
        @click="$emit('claim', coupon)"
      >
        {{ claiming ? '领取中…' : coupon.eligible ? '立即领取' : '暂不可领' }}
        <Icon v-if="!claiming" name="plus" :size="15" />
      </button>
    </div>
  </article>
</template>

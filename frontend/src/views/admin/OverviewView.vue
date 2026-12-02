<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../../api'
import { dateTime } from '../../format'
import Icon from '../../components/Icon.vue'

const loading = ref(true)
const error = ref('')
const data = ref(null)

const cards = computed(() =>
  data.value
    ? [
        { label: '优惠券总数', value: data.value.coupon_count, note: '包含全部发放状态', icon: 'ticket', tone: 'coral' },
        { label: '当前发放中优惠券', value: data.value.active_coupon_count, note: '有效期内 · 已启用 · 有库存', icon: 'sparkles', tone: 'green' },
        { label: '累计领取', value: data.value.claim_count, note: '每条记录均已持久化保存', icon: 'wallet', tone: 'blue' },
        {
          label: '门店 / 商品',
          value: `${data.value.store_count} / ${data.value.product_count}`,
          note: `${data.value.active_store_count} 家营业门店 · ${data.value.active_product_count} 个在售商品`,
          icon: 'store',
          tone: 'amber',
        },
      ]
    : [],
)

const stateName = name =>
  ({ available: '发放中', 有效: '发放中', upcoming: '未开始', expired: '已过期', disabled: '已停用', sold_out: '已领完' })[name] || name

async function load() {
  loading.value = true
  error.value = ''
  try {
    data.value = await api('/admin/overview')
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <section class="admin-page">
    <div class="admin-page-heading">
      <div>
        <h1>让附近的好生意，发生。</h1>
        <p>欢迎回到邻惠。在这里管理门店、优惠与每一次真实领取。</p>
      </div>
      <el-button :loading="loading" @click="load">
        <Icon name="refresh" :size="16" />刷新数据
      </el-button>
    </div>

    <div v-if="error" class="admin-error">
      <Icon name="alert-circle" :size="24" />
      <h3>暂时无法加载概览</h3>
      <p>{{ error }}</p>
      <el-button @click="load">重新加载</el-button>
    </div>

    <template v-else>
      <div v-if="loading && !data" class="admin-stat-grid">
        <div v-for="n in 4" :key="n" class="admin-stat-card"><el-skeleton :rows="2" animated /></div>
      </div>
      <div v-else v-loading="loading" class="admin-stat-grid">
        <article v-for="card in cards" :key="card.label" class="admin-stat-card">
          <div class="admin-stat-top">
            <span>{{ card.label }}</span>
            <span class="admin-stat-icon" :class="card.tone"><Icon :name="card.icon" :size="21" /></span>
          </div>
          <strong class="admin-stat-value">{{ card.value }}</strong>
          <p>{{ card.note }}</p>
        </article>
      </div>

      <div v-if="data" class="admin-overview-grid">
        <section class="admin-panel admin-recent">
          <div class="admin-panel-heading">
            <div>
              <h2>最近领取</h2>
              <p>消费者的每一次选择，都有迹可循</p>
            </div>
            <RouterLink to="/admin/claims" class="admin-text-link">
              全部记录<Icon name="arrow-up-right" :size="16" />
            </RouterLink>
          </div>

          <el-table
            :data="data.recent_claims || []"
            empty-text="还没有领取记录，去消费者端领一张券吧"
            class="admin-table admin-desktop-table"
          >
            <el-table-column prop="coupon_name" label="优惠券" min-width="170">
              <template #default="{ row }">
                <span class="admin-table-name">{{ row.coupon_name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="consumer_id" label="领取用户" min-width="125" show-overflow-tooltip />
            <el-table-column label="领取时间" min-width="165">
              <template #default="{ row }">{{ dateTime(row.claimed_at) }}</template>
            </el-table-column>
          </el-table>

          <div class="admin-mobile-claim-list">
            <div v-if="!(data.recent_claims || []).length" class="admin-mobile-empty">
              还没有领取记录，去消费者端领一张券吧
            </div>
            <article v-for="row in data.recent_claims || []" :key="row.id" class="admin-mobile-claim-item">
              <div class="admin-mobile-claim-top">
                <strong>{{ row.coupon_name }}</strong>
                <span class="admin-user-chip">{{ row.consumer_id }}</span>
              </div>
              <small>{{ dateTime(row.claimed_at) }}</small>
            </article>
          </div>

          <div class="admin-table-foot">
            <span class="admin-status-dot"></span>本地示例数据 · 实时同步
          </div>
        </section>

        <section class="admin-panel admin-state-panel">
          <div class="admin-panel-heading">
            <div>
              <h2>优惠券状态</h2>
              <p>全部活动的当前发放情况</p>
            </div>
            <Icon name="ticket" :size="20" />
          </div>
          <div class="admin-state-list">
            <div v-for="state in data.coupon_states" :key="state.state || state.name" class="admin-state-row">
              <span><i :class="`state-${state.state || state.name}`"></i>{{ stateName(state.state || state.name) }}</span>
              <strong>{{ state.value }}<small>张</small></strong>
            </div>
            <el-empty v-if="!data.coupon_states?.length" description="暂无优惠券" :image-size="65" />
          </div>
          <RouterLink to="/admin/coupons" class="admin-manage-link">
            管理优惠券<Icon name="chevron-right" :size="17" />
          </RouterLink>
        </section>
      </div>

      <section class="admin-quickstart">
        <div class="admin-quickstart-intro">
          <span class="admin-quickstart-icon"><Icon name="compass" :size="30" /></span>
          <div>
            <h2>一份优惠，连接附近的人</h2>
            <p>配置门店与商品，优惠便会出现在 5 km 内的消费者面前。</p>
          </div>
        </div>
        <div class="admin-quick-links">
          <RouterLink to="/admin/stores">
            <span>01</span>
            <div><strong>完善门店</strong><small>填写经纬度与营业状态</small></div>
            <Icon name="chevron-right" :size="18" />
          </RouterLink>
          <RouterLink to="/admin/products">
            <span>02</span>
            <div><strong>整理商品</strong><small>让每份优惠有明确适用范围</small></div>
            <Icon name="chevron-right" :size="18" />
          </RouterLink>
          <RouterLink to="/admin/coupons">
            <span>03</span>
            <div><strong>创建优惠券</strong><small>配置门店、商品与领取规则</small></div>
            <Icon name="chevron-right" :size="18" />
          </RouterLink>
        </div>
      </section>
    </template>
  </section>
</template>

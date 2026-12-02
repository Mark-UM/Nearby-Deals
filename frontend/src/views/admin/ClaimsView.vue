<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../../api'
import { dateTime } from '../../format'
import Icon from '../../components/Icon.vue'

const items = ref([])
const loading = ref(false)
const error = ref('')
const search = ref('')

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return items.value.filter(x => !q || `${x.coupon_name} ${x.consumer_id} ${x.id}`.toLowerCase().includes(q))
})

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = (await api('/admin/claims')).items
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
        <h1>领取记录</h1>
        <p>真实记录每一次领取，让优惠发放清楚可查。</p>
      </div>
      <el-button :loading="loading" @click="load">
        <Icon name="refresh" :size="16" />刷新记录
      </el-button>
    </div>

    <div class="admin-notice">
      <Icon name="info" :size="18" />
      <span>记录仅包含用户标识与领取时间，不保存消费者的真实位置。演示用户无需注册。</span>
    </div>

    <section class="admin-panel">
      <div class="admin-toolbar">
        <div class="admin-search">
          <el-input v-model="search" clearable placeholder="搜索优惠券、用户或记录编号" aria-label="搜索领取记录">
            <template #prefix><Icon name="search" :size="17" /></template>
          </el-input>
        </div>
        <span class="admin-result-count">共 <strong>{{ filtered.length }}</strong> 条记录</span>
      </div>

      <div v-if="error" class="admin-error">
        <p>{{ error }}</p>
        <el-button @click="load">重新加载</el-button>
      </div>

      <el-table
        v-else
        v-loading="loading"
        :data="filtered"
        empty-text="暂无领取记录。消费者领取成功后，记录会显示在这里。"
        class="admin-table"
      >
        <el-table-column label="记录编号" width="112">
          <template #default="{ row }">
            <span class="admin-mono">#{{ String(row.id).padStart(4, '0') }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="coupon_name" label="优惠券" min-width="220">
          <template #default="{ row }">
            <div class="admin-coupon-name">
              <span class="admin-cell-icon"><Icon name="ticket" :size="18" /></span>
              <div>
                <strong>{{ row.coupon_name }}</strong>
                <small>优惠券 #{{ row.coupon_id }}</small>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="consumer_id" label="领取用户" min-width="170" show-overflow-tooltip>
          <template #default="{ row }">
            <span class="admin-user-chip">{{ row.consumer_id }}</span>
          </template>
        </el-table-column>

        <el-table-column label="领取时间" min-width="180">
          <template #default="{ row }">{{ dateTime(row.claimed_at) }}</template>
        </el-table-column>

        <el-table-column label="状态" width="110">
          <template #default>
            <span class="admin-pill success"><i></i>领取成功</span>
          </template>
        </el-table-column>
      </el-table>

      <div class="admin-table-foot">每位消费者每张优惠券限领一次 · 领取记录不可删除</div>
    </section>
  </section>
</template>

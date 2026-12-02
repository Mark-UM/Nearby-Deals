<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../../api'
import { money, discount, dateOnly } from '../../format'
import Icon from '../../components/Icon.vue'

const items = ref([])
const stores = ref([])
const products = ref([])
const loading = ref(false)
const error = ref('')
const search = ref('')
const stateFilter = ref('')
const typeFilter = ref('')
const dialog = ref(false)
const saving = ref(false)
const editing = ref(null)
const formRef = ref()
const pending = ref(null)

const form = reactive({
  name: '',
  category: '餐饮美食',
  type: 'amount',
  amount_yuan: 20,
  discount_percent: 85,
  min_spend_yuan: 50,
  stock_total: 100,
  dates: [],
  status: 'active',
  description: '',
  store_ids: [],
  product_ids: [],
})

const categories = ['餐饮美食', '咖啡茶饮', '生活零售', '休闲体验']
const stateLabels = {
  available: '发放中',
  upcoming: '未开始',
  expired: '已过期',
  disabled: '已停用',
  sold_out: '已领完',
}
const stateTones = {
  available: 'success',
  upcoming: 'warning',
  expired: 'neutral',
  disabled: 'neutral',
  sold_out: 'warning',
}

const filtered = computed(() =>
  items.value.filter(
    x =>
      (!search.value.trim() ||
        `${x.name} ${x.category}`.toLowerCase().includes(search.value.trim().toLowerCase())) &&
      (!stateFilter.value || x.state === stateFilter.value) &&
      (!typeFilter.value || x.type === typeFilter.value),
  ),
)

const activeCount = computed(() => items.value.filter(x => x.state === 'available').length)
const selectedActiveStores = computed(
  () => stores.value.filter(x => form.store_ids.includes(x.id) && x.status === 'active').length,
)

const rules = {
  name: [
    { required: true, whitespace: true, message: '请输入优惠券名称', trigger: 'blur' },
    { max: 100, message: '名称最多 100 个字符', trigger: 'blur' },
  ],
  category: [
    { required: true, whitespace: true, message: '请选择或输入分类', trigger: 'change' },
    { max: 40, message: '分类最多 40 个字符', trigger: 'change' },
  ],
  amount_yuan: [
    {
      validator: (_r, v, cb) => {
        if (form.type !== 'amount') return cb()
        if (!Number.isFinite(v) || v <= 0) return cb(new Error('优惠金额必须大于 0'))
        if (form.min_spend_yuan > 0 && v > form.min_spend_yuan) {
          return cb(new Error('满减金额不能超过使用门槛；无门槛券请将门槛设为 0'))
        }
        cb()
      },
      trigger: 'change',
    },
  ],
  discount_percent: [
    {
      validator: (_r, v, cb) =>
        cb(
          form.type !== 'discount' || (Number.isInteger(v) && v >= 1 && v <= 99)
            ? undefined
            : new Error('折扣比例需为 1–99 的整数'),
        ),
      trigger: 'change',
    },
  ],
  min_spend_yuan: [
    {
      validator: (_r, v, cb) =>
        cb(Number.isFinite(v) && v >= 0 ? undefined : new Error('使用门槛不能小于 0')),
      trigger: 'change',
    },
  ],
  stock_total: [
    {
      validator: (_r, v, cb) =>
        cb(
          Number.isInteger(v) && v >= Math.max(1, editing.value?.claimed_count || 0)
            ? undefined
            : new Error(`库存需为正整数，且不能小于已领取数量 ${editing.value?.claimed_count || 0}`),
        ),
      trigger: 'change',
    },
  ],
  dates: [
    {
      validator: (_r, v, cb) =>
        cb(
          Array.isArray(v) && v.length === 2 && v[0] && v[1] && new Date(v[1]) > new Date(v[0])
            ? undefined
            : new Error('请选择有效时间，结束时间必须晚于开始时间'),
        ),
      trigger: 'change',
    },
  ],
  store_ids: [{ type: 'array', required: true, min: 1, message: '请至少选择一家适用门店', trigger: 'change' }],
  product_ids: [{ type: 'array', required: true, min: 1, message: '请至少选择一个适用商品', trigger: 'change' }],
}

watch(
  () => form.min_spend_yuan,
  () => {
    if (dialog.value && form.type === 'amount') {
      nextTick(() => formRef.value?.validateField('amount_yuan').catch(() => {}))
    }
  },
)

watch(
  () => form.type,
  () => {
    if (dialog.value) {
      nextTick(() => formRef.value?.clearValidate(['amount_yuan', 'discount_percent']))
    }
  },
)

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [c, s, p] = await Promise.all([
      api('/admin/coupons'),
      api('/admin/stores'),
      api('/admin/products'),
    ])
    items.value = c.items
    stores.value = s.items
    products.value = p.items
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function openEditor(row = null) {
  editing.value = row
  const now = new Date()
  const end = new Date(now.getTime() + 30 * 86400000)
  Object.assign(
    form,
    row
      ? {
          name: row.name,
          category: row.category,
          type: row.type,
          amount_yuan: (row.amount_cents || 0) / 100,
          discount_percent: row.discount_percent || 85,
          min_spend_yuan: row.min_spend_cents / 100,
          stock_total: row.stock_total,
          dates: [new Date(row.start_at), new Date(row.end_at)],
          status: row.status,
          description: row.description,
          store_ids: [...(row.store_ids || row.stores.map(x => x.id))],
          product_ids: [...(row.product_ids || row.products.map(x => x.id))],
        }
      : {
          name: '',
          category: '餐饮美食',
          type: 'amount',
          amount_yuan: 20,
          discount_percent: 85,
          min_spend_yuan: 50,
          stock_total: 100,
          dates: [now, end],
          status: 'active',
          description: '',
          store_ids: [],
          product_ids: [],
        },
  )
  dialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}

async function save() {
  if (!(await formRef.value?.validate().catch(() => false))) return
  saving.value = true
  const body = {
    name: form.name.trim(),
    category: form.category.trim(),
    type: form.type,
    amount_cents: form.type === 'amount' ? Math.round(form.amount_yuan * 100) : null,
    discount_percent: form.type === 'discount' ? form.discount_percent : null,
    min_spend_cents: Math.round(form.min_spend_yuan * 100),
    stock_total: form.stock_total,
    start_at: new Date(form.dates[0]).toISOString(),
    end_at: new Date(form.dates[1]).toISOString(),
    status: form.status,
    description: form.description.trim(),
    store_ids: form.store_ids,
    product_ids: form.product_ids,
  }
  try {
    await api(editing.value ? `/admin/coupons/${editing.value.id}` : '/admin/coupons', {
      method: editing.value ? 'PUT' : 'POST',
      body,
    })
    ElMessage.success(editing.value ? '优惠券已更新，消费者端同步生效' : '优惠券已创建')
    dialog.value = false
    await load()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    saving.value = false
  }
}

async function toggle(row) {
  pending.value = row.id
  try {
    await api(`/admin/coupons/${row.id}/status`, {
      method: 'PATCH',
      body: { status: row.status === 'active' ? 'disabled' : 'active' },
    })
    ElMessage.success(row.status === 'active' ? '优惠券已停用，领取记录已保留' : '优惠券已启用')
    await load()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    pending.value = null
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`确认删除「${row.name}」？该操作无法撤销。`, '删除优惠券', {
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  pending.value = row.id
  try {
    await api(`/admin/coupons/${row.id}`, { method: 'DELETE' })
    ElMessage.success('优惠券已删除')
    await load()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    pending.value = null
  }
}

onMounted(load)
</script>

<template>
  <section class="admin-page">
    <div class="admin-page-heading">
      <div>
        <h1>优惠券管理</h1>
        <p>把好优惠，送到附近的人手中。</p>
      </div>
      <el-button type="primary" size="large" @click="openEditor()">
        <Icon name="plus" :size="18" />创建优惠券
      </el-button>
    </div>

    <div class="admin-inline-stats">
      <span>全部优惠券 <strong>{{ items.length }}</strong></span>
      <span><i class="admin-status-dot"></i>发放中 <strong>{{ activeCount }}</strong></span>
      <span>累计领取 <strong>{{ items.reduce((n, x) => n + x.claimed_count, 0) }}</strong></span>
    </div>

    <section class="admin-panel">
      <div class="admin-toolbar">
        <div class="admin-filter-group">
          <el-input
            v-model="search"
            clearable
            placeholder="搜索优惠券名称或分类"
            class="admin-search"
            aria-label="搜索优惠券"
          >
            <template #prefix><Icon name="search" :size="17" /></template>
          </el-input>
          <el-select
            v-model="stateFilter"
            placeholder="全部状态"
            clearable
            aria-label="筛选优惠券状态"
            class="admin-select-filter"
          >
            <el-option v-for="(label, key) in stateLabels" :key="key" :value="key" :label="label" />
          </el-select>
          <el-select
            v-model="typeFilter"
            placeholder="全部券种"
            clearable
            aria-label="筛选优惠券类型"
            class="admin-select-filter"
          >
            <el-option label="满减券" value="amount" />
            <el-option label="折扣券" value="discount" />
          </el-select>
        </div>
        <el-button :loading="loading" aria-label="刷新优惠券" @click="load">
          <Icon name="refresh" :size="17" />
        </el-button>
      </div>

      <div v-if="error" class="admin-error">
        <p>{{ error }}</p>
        <el-button @click="load">重新加载</el-button>
      </div>

      <template v-else>
        <el-table
          v-loading="loading"
          :data="filtered"
          class="admin-table admin-desktop-table"
          empty-text="没有符合条件的优惠券，试试更换筛选条件或创建优惠券"
        >
          <el-table-column label="优惠券" min-width="235">
            <template #default="{ row }">
              <div class="admin-coupon-name">
                <span class="admin-cell-icon"><Icon name="ticket" :size="21" /></span>
                <div>
                  <strong>{{ row.name }}</strong>
                  <small>{{ row.category }}<span class="admin-text-dot">·</span>{{ row.type === 'amount' ? '满减券' : '折扣券' }}</small>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="优惠内容" min-width="130">
            <template #default="{ row }">
              <strong class="admin-discount-value">
                {{ row.type === 'amount' ? `¥${money(row.amount_cents)}` : discount(row.discount_percent) }}
              </strong>
              <small class="admin-cell-sub">
                {{ row.min_spend_cents ? `满 ¥${money(row.min_spend_cents)} 可用` : '无使用门槛' }}
              </small>
            </template>
          </el-table-column>

          <el-table-column label="适用范围" min-width="130">
            <template #default="{ row }">
              <el-popover trigger="hover" placement="top" :width="300">
                <template #reference>
                  <div class="admin-scope-trigger" tabindex="0">
                    <span>{{ row.store_ids?.length || row.stores?.length || 0 }} 家门店</span>
                    <small class="admin-cell-sub">{{ row.product_ids?.length || row.products?.length || 0 }} 个商品</small>
                  </div>
                </template>
                <div class="admin-scope-popover">
                  <p class="scope-popover-title">适用门店（{{ row.stores?.length || 0 }}）</p>
                  <ul>
                    <li v-for="s in row.stores || []" :key="`s-${s.id}`">
                      <span>{{ s.name }}</span>
                      <em :class="s.status === 'active' ? 'is-active' : 'is-disabled'">
                        {{ s.status === 'active' ? '营业中' : '已停用' }}
                      </em>
                    </li>
                  </ul>
                  <p class="scope-popover-title">适用商品（{{ row.products?.length || 0 }}）</p>
                  <ul>
                    <li v-for="p in row.products || []" :key="`p-${p.id}`">
                      <span>{{ p.name }}</span>
                      <em :class="p.status === 'active' ? 'is-active' : 'is-disabled'">
                        ¥{{ money(p.price_cents) }}{{ p.status === 'disabled' ? ' · 停用' : '' }}
                      </em>
                    </li>
                  </ul>
                </div>
              </el-popover>
            </template>
          </el-table-column>

          <el-table-column label="领取 / 总库存" min-width="142">
            <template #default="{ row }">
              <div class="admin-stock-label">
                <strong>{{ row.claimed_count }}</strong>
                <span>/ {{ row.stock_total }}</span>
              </div>
              <el-progress
                :percentage="Math.min(100, Math.round((row.claimed_count / row.stock_total) * 100))"
                :show-text="false"
                :stroke-width="4"
                :color="row.remaining_stock === 0 ? '#8c948c' : '#c44423'"
              />
            </template>
          </el-table-column>

          <el-table-column label="有效期" min-width="138">
            <template #default="{ row }">
              <span class="admin-cell-date">{{ dateOnly(row.start_at) }}</span>
              <small class="admin-cell-sub">至 {{ dateOnly(row.end_at) }}</small>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="108">
            <template #default="{ row }">
              <span class="admin-pill" :class="stateTones[row.state]">
                <i></i>{{ stateLabels[row.state] || row.state }}
              </span>
            </template>
          </el-table-column>

          <el-table-column label="操作" width="170" fixed="right">
            <template #default="{ row }">
              <div class="admin-row-actions">
                <el-button link type="primary" @click="openEditor(row)">编辑</el-button>
                <el-popconfirm
                  v-if="row.status === 'active'"
                  title="停用后新用户不可再领，已有领取记录会保留，确认停用？"
                  confirm-button-text="确认停用"
                  cancel-button-text="取消"
                  width="240"
                  @confirm="toggle(row)"
                >
                  <template #reference>
                    <el-button link :loading="pending === row.id">停用</el-button>
                  </template>
                </el-popconfirm>
                <el-button v-else link :loading="pending === row.id" @click="toggle(row)">启用</el-button>
                <el-tooltip
                  :content="row.claimed_count ? '已有领取记录，请使用停用保留历史' : '删除优惠券'"
                  placement="top"
                >
                  <span>
                    <el-button
                      link
                      type="danger"
                      :disabled="row.claimed_count > 0 || pending === row.id"
                      @click="remove(row)"
                    >
                      删除
                    </el-button>
                  </span>
                </el-tooltip>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <!-- Mobile adaptive card view (<= 700px) -->
        <div v-loading="loading" class="admin-mobile-cards">
          <el-empty
            v-if="!filtered.length"
            description="没有符合条件的优惠券，试试更换筛选条件或创建优惠券"
            :image-size="60"
          />
          <article v-for="row in filtered" :key="`m-${row.id}`" class="admin-mobile-card">
            <div class="admin-mobile-card-head">
              <div class="admin-coupon-name">
                <span class="admin-cell-icon"><Icon name="ticket" :size="19" /></span>
                <div>
                  <strong>{{ row.name }}</strong>
                  <small>{{ row.category }}<span class="admin-text-dot">·</span>{{ row.type === 'amount' ? '满减券' : '折扣券' }}</small>
                </div>
              </div>
              <span class="admin-pill" :class="stateTones[row.state]">
                <i></i>{{ stateLabels[row.state] || row.state }}
              </span>
            </div>

            <div class="admin-mobile-card-metrics">
              <div>
                <strong class="admin-discount-value">
                  {{ row.type === 'amount' ? `¥${money(row.amount_cents)}` : discount(row.discount_percent) }}
                </strong>
                <small>{{ row.min_spend_cents ? `满 ¥${money(row.min_spend_cents)} 可用` : '无使用门槛' }}</small>
              </div>
              <div class="admin-mobile-card-scope">
                <span>{{ row.store_ids?.length || row.stores?.length || 0 }} 家门店 · {{ row.product_ids?.length || row.products?.length || 0 }} 个商品</span>
                <small>{{ dateOnly(row.start_at) }} 至 {{ dateOnly(row.end_at) }}</small>
              </div>
            </div>

            <div class="admin-mobile-card-stock">
              <div class="admin-stock-label">
                <span>已领取 <strong>{{ row.claimed_count }}</strong> / {{ row.stock_total }}</span>
                <small>剩余 {{ row.remaining_stock }} 张</small>
              </div>
              <el-progress
                :percentage="Math.min(100, Math.round((row.claimed_count / row.stock_total) * 100))"
                :show-text="false"
                :stroke-width="4"
                :color="row.remaining_stock === 0 ? '#8c948c' : '#c44423'"
              />
            </div>

            <div class="admin-mobile-card-actions">
              <el-button size="small" plain type="primary" @click="openEditor(row)">编辑</el-button>
              <el-popconfirm
                v-if="row.status === 'active'"
                title="停用后新用户不可再领，已有领取记录会保留，确认停用？"
                confirm-button-text="确认停用"
                cancel-button-text="取消"
                width="240"
                @confirm="toggle(row)"
              >
                <template #reference>
                  <el-button size="small" plain :loading="pending === row.id">停用</el-button>
                </template>
              </el-popconfirm>
              <el-button v-else size="small" plain :loading="pending === row.id" @click="toggle(row)">启用</el-button>
              <el-button
                size="small"
                plain
                type="danger"
                :disabled="row.claimed_count > 0 || pending === row.id"
                @click="remove(row)"
              >
                {{ row.claimed_count > 0 ? '已领不可删' : '删除' }}
              </el-button>
            </div>
          </article>
        </div>
      </template>

      <div class="admin-table-foot">
        <span>共 {{ filtered.length }} 张优惠券</span>
        <span>门店与商品配置修改后即时生效</span>
      </div>
    </section>

    <el-dialog
      v-model="dialog"
      :title="editing ? '编辑优惠券' : '创建优惠券'"
      width="820px"
      class="admin-dialog"
      :close-on-click-modal="false"
      :close-on-press-escape="!saving"
      :show-close="!saving"
      destroy-on-close
    >
      <p class="admin-dialog-intro">设置优惠规则与适用范围，5 km 内的消费者即可发现。</p>
      <el-alert
        v-if="editing?.claimed_count"
        title="修改规则将同步影响已领券；领取记录会保留。"
        type="warning"
        :closable="false"
        show-icon
        class="admin-form-alert"
      />
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        :disabled="saving"
        @submit.prevent="save"
      >
        <div class="admin-form-section">
          <h3><span>01</span>基本信息</h3>
          <div class="admin-form-grid">
            <el-form-item label="优惠券名称" prop="name" class="admin-span-2">
              <el-input
                v-model="form.name"
                placeholder="例如：邻里咖啡 · 满 50 减 20"
                maxlength="100"
                show-word-limit
              />
            </el-form-item>
            <el-form-item label="优惠分类" prop="category">
              <el-select
                v-model="form.category"
                filterable
                allow-create
                default-first-option
                placeholder="选择或输入分类"
              >
                <el-option
                  v-for="c in [...new Set([...categories, ...items.map(x => x.category)])]"
                  :key="c"
                  :value="c"
                  :label="c"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="发放状态">
              <el-radio-group v-model="form.status">
                <el-radio-button value="active">启用</el-radio-button>
                <el-radio-button value="disabled">停用</el-radio-button>
              </el-radio-group>
            </el-form-item>
          </div>
        </div>

        <div class="admin-form-section">
          <h3><span>02</span>优惠规则</h3>
          <el-form-item label="优惠券类型">
            <el-radio-group v-model="form.type">
              <el-radio-button value="amount">满减券</el-radio-button>
              <el-radio-button value="discount">折扣券</el-radio-button>
            </el-radio-group>
          </el-form-item>
          <div class="admin-form-grid">
            <el-form-item v-if="form.type === 'amount'" label="减免金额（元）" prop="amount_yuan">
              <el-input-number
                v-model="form.amount_yuan"
                :min="0.01"
                :max="1000000"
                :precision="2"
                :step="1"
                controls-position="right"
              />
            </el-form-item>
            <el-form-item v-else label="支付比例（%）" prop="discount_percent">
              <el-input-number
                v-model="form.discount_percent"
                :min="1"
                :max="99"
                :precision="0"
                controls-position="right"
              />
              <span class="admin-field-help">
                支付原价的 {{ form.discount_percent }}%，即 {{ discount(form.discount_percent) }}
              </span>
            </el-form-item>
            <el-form-item label="使用门槛（元）" prop="min_spend_yuan">
              <el-input-number
                v-model="form.min_spend_yuan"
                :min="0"
                :max="1000000"
                :precision="2"
                controls-position="right"
              />
              <span class="admin-field-help">填 0 表示无门槛</span>
            </el-form-item>
            <el-form-item label="发放总库存" prop="stock_total">
              <el-input-number
                v-model="form.stock_total"
                :min="Math.max(1, editing?.claimed_count || 0)"
                :max="1000000"
                :precision="0"
                controls-position="right"
              />
              <span v-if="editing" class="admin-field-help">
                已领取 {{ editing.claimed_count }} 张，库存不得低于此数量
              </span>
            </el-form-item>
            <el-form-item label="有效时间（本地时间）" prop="dates" class="admin-span-2">
              <el-date-picker
                v-model="form.dates"
                type="datetimerange"
                popper-class="admin-date-popper"
                range-separator="至"
                start-placeholder="开始时间"
                end-placeholder="结束时间"
                format="YYYY-MM-DD HH:mm"
                :clearable="true"
              />
            </el-form-item>
          </div>
        </div>

        <div class="admin-form-section">
          <h3><span>03</span>适用范围</h3>
          <el-form-item label="适用门店" prop="store_ids">
            <el-select
              v-model="form.store_ids"
              multiple
              filterable
              placeholder="选择一家或多家适用门店"
              collapse-tags
              collapse-tags-tooltip
              :max-collapse-tags="3"
            >
              <el-option
                v-for="s in stores"
                :key="s.id"
                :label="`${s.name}${s.status === 'disabled' ? '（已停用）' : ''}`"
                :value="s.id"
              >
                <span>{{ s.name }}</span>
                <span class="admin-option-note">{{ s.status === 'active' ? '营业中' : '已停用' }}</span>
              </el-option>
            </el-select>
            <span class="admin-field-help">
              已选 {{ form.store_ids.length }} 家，其中 {{ selectedActiveStores }} 家启用。仅启用门店参与 5 km 匹配。
            </span>
            <span v-if="!stores.length" class="admin-field-warning">请先在门店管理中新增门店。</span>
          </el-form-item>

          <el-form-item label="适用商品" prop="product_ids">
            <el-select
              v-model="form.product_ids"
              multiple
              filterable
              placeholder="选择一个或多个适用商品"
              collapse-tags
              collapse-tags-tooltip
              :max-collapse-tags="3"
            >
              <el-option
                v-for="p in products"
                :key="p.id"
                :label="`${p.name}${p.status === 'disabled' ? '（已停用）' : ''}`"
                :value="p.id"
              >
                <span>{{ p.name }}</span>
                <span class="admin-option-note">
                  ¥{{ money(p.price_cents) }}{{ p.status === 'disabled' ? ' · 已停用' : '' }}
                </span>
              </el-option>
            </el-select>
            <span v-if="!products.length" class="admin-field-warning">请先在商品管理中新增商品。</span>
          </el-form-item>

          <el-form-item label="使用说明">
            <el-input
              v-model="form.description"
              type="textarea"
              :rows="3"
              maxlength="2000"
              show-word-limit
              placeholder="说明适用限制、是否可叠加等使用规则"
            />
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <div class="admin-dialog-footer">
          <span>保存后立即影响消费者端</span>
          <div>
            <el-button :disabled="saving" @click="dialog = false">取消</el-button>
            <el-button type="primary" :loading="saving" @click="save">
              {{ editing ? '保存修改' : '创建优惠券' }}
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </section>
</template>

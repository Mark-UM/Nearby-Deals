<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../../api'
import { money } from '../../format'
import Icon from '../../components/Icon.vue'

const items = ref([])
const loading = ref(false)
const error = ref('')
const search = ref('')
const status = ref('')
const category = ref('')
const dialog = ref(false)
const saving = ref(false)
const editing = ref(null)
const formRef = ref()
const pending = ref(null)

const form = reactive({ name: '', category: '咖啡茶饮', price_yuan: 28, status: 'active' })
const defaults = ['咖啡茶饮', '餐饮美食', '生活零售', '休闲体验']

const categories = computed(() => [...new Set([...defaults, ...items.value.map(x => x.category)])])
const filtered = computed(() =>
  items.value.filter(
    x =>
      (!search.value.trim() || x.name.toLowerCase().includes(search.value.trim().toLowerCase())) &&
      (!status.value || x.status === status.value) &&
      (!category.value || x.category === category.value),
  ),
)
const activeCount = computed(() => items.value.filter(x => x.status === 'active').length)

const rules = {
  name: [
    { required: true, whitespace: true, message: '请输入商品名称', trigger: 'blur' },
    { max: 100, message: '名称最多 100 个字符', trigger: 'blur' },
  ],
  category: [
    { required: true, whitespace: true, message: '请选择或输入商品分类', trigger: 'change' },
    { max: 40, message: '分类最多 40 个字符', trigger: 'change' },
  ],
  price_yuan: [
    {
      validator: (_r, v, cb) =>
        cb(Number.isFinite(v) && v >= 0 ? undefined : new Error('请输入不小于 0 的商品价格')),
      trigger: 'change',
    },
  ],
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = (await api('/admin/products')).items
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function openEditor(row = null) {
  editing.value = row
  Object.assign(
    form,
    row
      ? { name: row.name, category: row.category, price_yuan: row.price_cents / 100, status: row.status }
      : { name: '', category: '咖啡茶饮', price_yuan: 28, status: 'active' },
  )
  dialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}

async function save() {
  if (!(await formRef.value?.validate().catch(() => false))) return
  saving.value = true
  try {
    await api(editing.value ? `/admin/products/${editing.value.id}` : '/admin/products', {
      method: editing.value ? 'PUT' : 'POST',
      body: {
        name: form.name.trim(),
        category: form.category.trim(),
        price_cents: Math.round(form.price_yuan * 100),
        status: form.status,
      },
    })
    ElMessage.success(editing.value ? '商品已更新，优惠券详情同步生效' : '商品已创建')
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
    await api(`/admin/products/${row.id}/status`, {
      method: 'PATCH',
      body: { status: row.status === 'active' ? 'disabled' : 'active' },
    })
    ElMessage.success(row.status === 'active' ? '商品已停用，已有优惠券关联保留' : '商品已启用')
    await load()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    pending.value = null
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(
      `确认删除「${row.name}」？若商品已关联优惠券，需要先解除关联或改为停用。`,
      '删除商品',
      { confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning' },
    )
  } catch {
    return
  }
  pending.value = row.id
  try {
    await api(`/admin/products/${row.id}`, { method: 'DELETE' })
    ElMessage.success('商品已删除')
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
        <h1>商品管理</h1>
        <p>为每一份优惠，准备值得被发现的好商品。</p>
      </div>
      <el-button type="primary" size="large" @click="openEditor()">
        <Icon name="plus" :size="18" />新增商品
      </el-button>
    </div>

    <div class="admin-inline-stats">
      <span>全部商品 <strong>{{ items.length }}</strong></span>
      <span><i class="admin-status-dot"></i>在售商品 <strong>{{ activeCount }}</strong></span>
      <span>商品分类 <strong>{{ new Set(items.map(x => x.category)).size }}</strong></span>
    </div>

    <section class="admin-panel">
      <div class="admin-toolbar">
        <div class="admin-filter-group">
          <el-input
            v-model="search"
            clearable
            placeholder="搜索商品名称"
            class="admin-search"
            aria-label="搜索商品"
          >
            <template #prefix><Icon name="search" :size="17" /></template>
          </el-input>
          <el-select
            v-model="category"
            clearable
            placeholder="全部分类"
            class="admin-select-filter"
            aria-label="筛选商品分类"
          >
            <el-option v-for="c in categories" :key="c" :value="c" :label="c" />
          </el-select>
          <el-select
            v-model="status"
            clearable
            placeholder="全部状态"
            class="admin-select-filter"
            aria-label="筛选商品状态"
          >
            <el-option label="在售" value="active" />
            <el-option label="已停用" value="disabled" />
          </el-select>
        </div>
        <el-button :loading="loading" aria-label="刷新商品" @click="load">
          <Icon name="refresh" :size="17" />
        </el-button>
      </div>

      <div v-if="error" class="admin-error">
        <p>{{ error }}</p>
        <el-button @click="load">重新加载</el-button>
      </div>

      <el-table
        v-else
        v-loading="loading"
        :data="filtered"
        class="admin-table"
        empty-text="没有符合条件的商品，试试更换筛选条件或新增商品"
      >
        <el-table-column label="商品" min-width="250">
          <template #default="{ row }">
            <div class="admin-coupon-name">
              <span class="admin-cell-icon product">
                <Icon
                  :name="
                    row.category === '咖啡茶饮'
                      ? 'coffee'
                      : row.category === '餐饮美食'
                        ? 'utensils'
                        : row.category === '生活零售'
                          ? 'shopping-bag'
                          : 'package'
                  "
                  :size="21"
                />
              </span>
              <div>
                <strong>{{ row.name }}</strong>
                <small>商品 #{{ String(row.id).padStart(3, '0') }}</small>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="category" label="分类" min-width="135">
          <template #default="{ row }">
            <span class="admin-category-chip">{{ row.category }}</span>
          </template>
        </el-table-column>

        <el-table-column label="商品价格" min-width="135">
          <template #default="{ row }">
            <strong class="admin-product-price"><small>¥</small> {{ money(row.price_cents) }}</strong>
          </template>
        </el-table-column>

        <el-table-column label="关联优惠券" width="112">
          <template #default="{ row }">
            <span class="admin-assoc-count">{{ row.coupon_count ?? 0 }} 张</span>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="116">
          <template #default="{ row }">
            <span class="admin-pill" :class="row.status === 'active' ? 'success' : 'neutral'">
              <i></i>{{ row.status === 'active' ? '在售' : '已停用' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="175" fixed="right">
          <template #default="{ row }">
            <div class="admin-row-actions">
              <el-button link type="primary" @click="openEditor(row)">编辑</el-button>
              <el-button link :loading="pending === row.id" @click="toggle(row)">
                {{ row.status === 'active' ? '停用' : '启用' }}
              </el-button>
              <el-tooltip
                :content="
                  row.coupon_count
                    ? `已关联 ${row.coupon_count} 张优惠券，请先解除关联或改为停用`
                    : '删除商品'
                "
                placement="top"
              >
                <span>
                  <el-button
                    link
                    type="danger"
                    :disabled="(row.coupon_count || 0) > 0 || pending === row.id"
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

      <div class="admin-table-foot">
        <span>共 {{ filtered.length }} 个商品</span>
        <span>在优惠券管理中配置适用商品</span>
      </div>
    </section>

    <el-dialog
      v-model="dialog"
      :title="editing ? '编辑商品' : '新增商品'"
      width="560px"
      class="admin-dialog"
      :close-on-click-modal="false"
      :show-close="!saving"
      :close-on-press-escape="!saving"
      destroy-on-close
    >
      <p class="admin-dialog-intro">商品信息将展示在关联优惠券的详情中。</p>
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        :disabled="saving"
        @submit.prevent="save"
      >
        <el-form-item label="商品名称" prop="name">
          <el-input v-model="form.name" maxlength="100" show-word-limit placeholder="例如：燕麦拿铁 · 大杯" />
        </el-form-item>
        <div class="admin-form-grid">
          <el-form-item label="商品分类" prop="category">
            <el-select
              v-model="form.category"
              filterable
              allow-create
              default-first-option
              placeholder="选择或输入分类"
            >
              <el-option v-for="c in categories" :key="c" :value="c" :label="c" />
            </el-select>
          </el-form-item>
          <el-form-item label="价格（元）" prop="price_yuan">
            <el-input-number
              v-model="form.price_yuan"
              :min="0"
              :max="1000000"
              :precision="2"
              :step="1"
              controls-position="right"
            />
          </el-form-item>
        </div>
        <el-form-item label="商品状态">
          <el-radio-group v-model="form.status">
            <el-radio-button value="active">在售</el-radio-button>
            <el-radio-button value="disabled">已停用</el-radio-button>
          </el-radio-group>
          <span class="admin-field-help">停用后仍保留已有优惠券关联，详情中会显示停用状态。</span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="saving" @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">
          {{ editing ? '保存修改' : '创建商品' }}
        </el-button>
      </template>
    </el-dialog>
  </section>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../../api'
import { distance, haversineKm } from '../../format'
import Icon from '../../components/Icon.vue'

const items = ref([])
const loading = ref(false)
const error = ref('')
const search = ref('')
const status = ref('')
const dialog = ref(false)
const saving = ref(false)
const editing = ref(null)
const formRef = ref()
const pending = ref(null)

const form = reactive({ name: '', address: '', lat: 23.1291, lng: 113.327, status: 'active' })

const DEMO_CENTERS = [
  { label: '晴川商业中心', lat: 23.1291, lng: 113.327 },
  { label: '南岸江畔街区', lat: 23.105, lng: 113.26 },
]

const filtered = computed(() =>
  items.value.filter(
    x =>
      (!search.value.trim() ||
        `${x.name} ${x.address}`.toLowerCase().includes(search.value.trim().toLowerCase())) &&
      (!status.value || x.status === status.value),
  ),
)

const activeCount = computed(() => items.value.filter(x => x.status === 'active').length)

const distancePreviews = computed(() => {
  const lat = Number(form.lat)
  const lng = Number(form.lng)
  const valid =
    Number.isFinite(lat) && lat >= -90 && lat <= 90 && Number.isFinite(lng) && lng >= -180 && lng <= 180
  return DEMO_CENTERS.map(center => {
    const km = valid ? haversineKm(center.lat, center.lng, lat, lng) : null
    return {
      label: center.label,
      km,
      inRange: km !== null && km <= 5,
    }
  })
})

const rules = {
  name: [
    { required: true, whitespace: true, message: '请输入门店名称', trigger: 'blur' },
    { max: 100, message: '名称最多 100 个字符', trigger: 'blur' },
  ],
  address: [{ required: true, whitespace: true, message: '请输入门店地址', trigger: 'blur' }],
  lat: [
    {
      validator: (_r, v, cb) =>
        cb(Number.isFinite(v) && v >= -90 && v <= 90 ? undefined : new Error('纬度必须在 -90 到 90 之间')),
      trigger: 'change',
    },
  ],
  lng: [
    {
      validator: (_r, v, cb) =>
        cb(Number.isFinite(v) && v >= -180 && v <= 180 ? undefined : new Error('经度必须在 -180 到 180 之间')),
      trigger: 'change',
    },
  ],
}

function applyCenterCoords(center) {
  form.lat = center.lat
  form.lng = center.lng
  nextTick(() => formRef.value?.validateField(['lat', 'lng']).catch(() => {}))
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    items.value = (await api('/admin/stores')).items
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
      ? { name: row.name, address: row.address, lat: row.lat, lng: row.lng, status: row.status }
      : { name: '', address: '', lat: 23.1291, lng: 113.327, status: 'active' },
  )
  dialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}

async function save() {
  if (!(await formRef.value?.validate().catch(() => false))) return
  saving.value = true
  try {
    await api(editing.value ? `/admin/stores/${editing.value.id}` : '/admin/stores', {
      method: editing.value ? 'PUT' : 'POST',
      body: { ...form, name: form.name.trim(), address: form.address.trim() },
    })
    ElMessage.success(editing.value ? '门店已更新，位置匹配即时生效' : '门店已创建')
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
    await api(`/admin/stores/${row.id}/status`, {
      method: 'PATCH',
      body: { status: row.status === 'active' ? 'disabled' : 'active' },
    })
    ElMessage.success(row.status === 'active' ? '门店已停用，不再参与附近优惠匹配' : '门店已启用')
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
      `确认删除「${row.name}」？若门店已关联优惠券，需要先解除关联或改为停用。`,
      '删除门店',
      { confirmButtonText: '确认删除', cancelButtonText: '取消', type: 'warning' },
    )
  } catch {
    return
  }
  pending.value = row.id
  try {
    await api(`/admin/stores/${row.id}`, { method: 'DELETE' })
    ElMessage.success('门店已删除')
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
        <h1>门店管理</h1>
        <p>每家门店，都是附近优惠的一个连接点。</p>
      </div>
      <el-button type="primary" size="large" @click="openEditor()">
        <Icon name="plus" :size="18" />新增门店
      </el-button>
    </div>

    <div class="admin-inline-stats">
      <span>全部门店 <strong>{{ items.length }}</strong></span>
      <span><i class="admin-status-dot"></i>营业中 <strong>{{ activeCount }}</strong></span>
      <span>已停用 <strong>{{ items.length - activeCount }}</strong></span>
    </div>

    <div class="admin-notice">
      <Icon name="location" :size="19" />
      <span>以门店 WGS84 经纬度计算 5 km 地表距离。修改坐标或停用门店，将实时影响消费者端的优惠匹配。</span>
    </div>

    <section class="admin-panel">
      <div class="admin-toolbar">
        <div class="admin-filter-group">
          <el-input
            v-model="search"
            clearable
            placeholder="搜索门店名称或地址"
            class="admin-search"
            aria-label="搜索门店"
          >
            <template #prefix><Icon name="search" :size="17" /></template>
          </el-input>
          <el-select
            v-model="status"
            clearable
            placeholder="全部状态"
            class="admin-select-filter"
            aria-label="筛选门店状态"
          >
            <el-option label="营业中" value="active" />
            <el-option label="已停用" value="disabled" />
          </el-select>
        </div>
        <el-button :loading="loading" aria-label="刷新门店" @click="load">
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
        empty-text="没有符合条件的门店，试试更换筛选条件或新增门店"
      >
        <el-table-column label="门店" min-width="230">
          <template #default="{ row }">
            <div class="admin-coupon-name">
              <span class="admin-cell-icon store"><Icon name="store" :size="20" /></span>
              <div>
                <strong>{{ row.name }}</strong>
                <small>门店 #{{ String(row.id).padStart(3, '0') }}</small>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="address" label="详细地址" min-width="220" show-overflow-tooltip />

        <el-table-column label="地理坐标" min-width="158">
          <template #default="{ row }">
            <span class="admin-mono">{{ Math.abs(row.lng).toFixed(6) }} {{ row.lng < 0 ? 'W' : 'E' }}</span>
            <small class="admin-cell-sub admin-mono">
              {{ Math.abs(row.lat).toFixed(6) }} {{ row.lat < 0 ? 'S' : 'N' }}
            </small>
          </template>
        </el-table-column>

        <el-table-column label="关联优惠券" width="112">
          <template #default="{ row }">
            <span class="admin-assoc-count">{{ row.coupon_count ?? 0 }} 张</span>
          </template>
        </el-table-column>

        <el-table-column label="状态" width="112">
          <template #default="{ row }">
            <span class="admin-pill" :class="row.status === 'active' ? 'success' : 'neutral'">
              <i></i>{{ row.status === 'active' ? '营业中' : '已停用' }}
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
                    : '删除门店'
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
        <span>共 {{ filtered.length }} 家门店</span>
        <span>已关联优惠券的门店可停用，解除关联后可删除</span>
      </div>
    </section>

    <el-dialog
      v-model="dialog"
      :title="editing ? '编辑门店' : '新增门店'"
      width="640px"
      class="admin-dialog"
      :close-on-click-modal="false"
      :show-close="!saving"
      :close-on-press-escape="!saving"
      destroy-on-close
    >
      <p class="admin-dialog-intro">填写准确的门店信息，让附近的消费者发现你。</p>
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        :disabled="saving"
        @submit.prevent="save"
      >
        <el-form-item label="门店名称" prop="name">
          <el-input v-model="form.name" maxlength="100" show-word-limit placeholder="例如：禾木咖啡 · 中心店" />
        </el-form-item>
        <el-form-item label="详细地址" prop="address">
          <el-input v-model="form.address" maxlength="300" placeholder="填写完整的街道、门牌及楼层信息" />
        </el-form-item>

        <div class="admin-demo-fill-row">
          <span>快捷填入演示中心坐标：</span>
          <el-button
            v-for="center in DEMO_CENTERS"
            :key="center.label"
            size="small"
            plain
            @click="applyCenterCoords(center)"
          >
            {{ center.label }}
          </el-button>
        </div>

        <div class="admin-form-grid">
          <el-form-item label="经度（-180 ～ 180）" prop="lng">
            <el-input-number
              v-model="form.lng"
              :min="-180"
              :max="180"
              :precision="6"
              :step="0.001"
              controls-position="right"
            />
          </el-form-item>
          <el-form-item label="纬度（-90 ～ 90）" prop="lat">
            <el-input-number
              v-model="form.lat"
              :min="-90"
              :max="90"
              :precision="6"
              :step="0.001"
              controls-position="right"
            />
          </el-form-item>
        </div>

        <div class="admin-distance-preview">
          <p class="admin-distance-preview-title">实时距离预览（WGS84 地表直线）：</p>
          <div class="admin-distance-rows">
            <div v-for="preview in distancePreviews" :key="preview.label" class="admin-distance-row">
              <span>距{{ preview.label }}</span>
              <div>
                <strong>{{ preview.km !== null ? distance(preview.km) : '坐标待修正' }}</strong>
                <em v-if="preview.km !== null" class="admin-distance-tag" :class="{ 'in-range': preview.inRange }">
                  {{ preview.inRange ? '≤ 5 km 匹配' : '> 5 km 范围外' }}
                </em>
              </div>
            </div>
          </div>
        </div>

        <div class="admin-coordinate-help">
          <Icon name="map-pin" :size="18" />
          <p>
            坐标体系为 WGS84。新建时预填商业中心演示坐标，<strong>请根据门店实际位置修改</strong>。无需地图服务或 API Key。
          </p>
        </div>

        <el-form-item label="门店状态">
          <el-radio-group v-model="form.status">
            <el-radio-button value="active">营业中</el-radio-button>
            <el-radio-button value="disabled">已停用</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="saving" @click="dialog = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">
          {{ editing ? '保存修改' : '创建门店' }}
        </el-button>
      </template>
    </el-dialog>
  </section>
</template>

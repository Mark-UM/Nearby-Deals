<script setup>
import { nextTick, onUnmounted, ref, watch } from 'vue'
import Icon from './Icon.vue'
import { useLocation } from '../composables/useLocation'

const {
  position,
  source,
  positions,
  loading,
  locating,
  error,
  configError,
  accuracy,
  showPicker,
  initialize,
  selectDemo,
  selectCustom,
  locate,
} = useLocation()

const modalRef = ref(null)
const customOpen = ref(false)
const customLat = ref('23.1291')
const customLng = ref('113.3270')
const customError = ref('')
let previousActiveElement = null
let backdropMousedown = false

const CUSTOM_PRESETS = [
  { label: '4.9 km 内（晴川店）', lat: 23.1742, lng: 113.3260 },
  { label: '5.1 km 外（晴川店）', lat: 23.1760, lng: 113.3260 },
]

function close() {
  backdropMousedown = false
  showPicker.value = false
}

function onBackdropMouseDown() {
  backdropMousedown = true
}

function onBackdropClick() {
  if (backdropMousedown) close()
  backdropMousedown = false
}

function choose(item) {
  selectDemo(item)
  close()
}

function fillFromCurrent() {
  if (!position.value) return
  customLat.value = String(Number(position.value.lat).toFixed(6))
  customLng.value = String(Number(position.value.lng).toFixed(6))
  customError.value = ''
}

function fillPreset(preset) {
  customLat.value = String(preset.lat)
  customLng.value = String(preset.lng)
  customError.value = ''
}

function applyCustom() {
  customError.value = ''
  if (String(customLat.value).trim() === '' || String(customLng.value).trim() === '') {
    customError.value = '请填写完整的纬度和经度'
    return
  }
  try {
    selectCustom(customLat.value, customLng.value, '自定义位置')
    close()
  } catch (err) {
    customError.value = err.message
  }
}

function getFocusableElements() {
  if (!modalRef.value) return []
  const selector =
    'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
  return [...modalRef.value.querySelectorAll(selector)].filter(el => el.offsetParent !== null)
}

function handleKeydown(event) {
  if (!showPicker.value) return
  if (event.key === 'Escape') {
    event.preventDefault()
    close()
    return
  }
  if (event.key === 'Tab') {
    const focusable = getFocusableElements()
    if (!focusable.length) {
      event.preventDefault()
      modalRef.value?.focus()
      return
    }
    const first = focusable[0]
    const last = focusable[focusable.length - 1]
    if (event.shiftKey) {
      if (document.activeElement === first || document.activeElement === modalRef.value) {
        event.preventDefault()
        last.focus()
      }
    } else if (document.activeElement === last || !modalRef.value?.contains(document.activeElement)) {
      event.preventDefault()
      first.focus()
    }
  }
}

function lockBodyScroll(locked) {
  if (typeof document === 'undefined') return
  document.body.style.overflow = locked ? 'hidden' : ''
}

watch(showPicker, async (open) => {
  backdropMousedown = false
  if (open) {
    previousActiveElement = document.activeElement
    if (position.value) {
      customLat.value = String(Number(position.value.lat).toFixed(6))
      customLng.value = String(Number(position.value.lng).toFixed(6))
    }
    customError.value = ''
    lockBodyScroll(true)
    window.addEventListener('keydown', handleKeydown)
    await nextTick()
    modalRef.value?.focus()
  } else {
    lockBodyScroll(false)
    window.removeEventListener('keydown', handleKeydown)
    if (previousActiveElement && typeof previousActiveElement.focus === 'function') {
      previousActiveElement.focus()
    }
    previousActiveElement = null
  }
})

onUnmounted(() => {
  lockBodyScroll(false)
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<template>
  <Teleport to="body">
    <Transition name="location-fade">
      <div
        v-if="showPicker"
        class="location-backdrop"
        @mousedown.self="onBackdropMouseDown"
        @click.self="onBackdropClick"
      >
        <div
          ref="modalRef"
          class="location-dialog location-modal"
          role="dialog"
          aria-modal="true"
          aria-labelledby="location-modal-title"
          tabindex="-1"
        >
          <div class="location-modal-head">
            <h2 id="location-modal-title">从哪里，发现附近？</h2>
            <button type="button" class="location-close-btn" aria-label="关闭位置弹窗" @click="close">
              <Icon name="close" :size="18" />
            </button>
          </div>

          <div class="location-dialog-content">
            <p class="location-intro">优惠券会根据当前位置与适用门店的距离匹配。选择演示位置，即可完整体验。</p>

            <div class="location-section-heading">
              <span>演示位置</span>
              <span class="subtle-label">虚构门店与商品</span>
            </div>

            <p v-if="loading" class="muted">正在加载演示位置…</p>
            <div v-if="configError" class="inline-alert" role="alert">
              <span>{{ configError }}</span>
              <button type="button" @click="initialize">重试</button>
            </div>

            <div class="demo-position-list">
              <button
                v-for="(item, index) in positions"
                :key="item.id"
                type="button"
                class="demo-position"
                :class="{ selected: source === 'demo' && position?.id === item.id }"
                @click="choose(item)"
              >
                <span class="position-number">0{{ index + 1 }}</span>
                <span class="position-description">
                  <strong>{{ item.name }}</strong>
                  <small>{{ item.description }}</small>
                </span>
                <Icon :name="source === 'demo' && position?.id === item.id ? 'check' : 'chevron-right'" :size="18" />
              </button>
            </div>

            <div class="real-location-block">
              <div class="real-location-title">
                <Icon name="location" :size="19" />
                <strong>使用我的真实位置</strong>
              </div>
              <p>仅在你授权后获取设备位置。本应用不保存你的真实坐标；真实位置可能没有测试门店。</p>
              <button
                type="button"
                class="consumer-button primary full-width"
                :disabled="locating"
                @click="locate"
              >
                <Icon name="location" :size="17" />
                {{ locating ? '正在获取位置…' : source === 'real' ? '刷新真实定位' : '授权浏览器定位' }}
              </button>
              <p v-if="source === 'real' && accuracy" class="accuracy-note">
                当前定位精度约 {{ Math.round(accuracy) }} 米。距离计算以浏览器返回坐标为准。
              </p>
            </div>

            <div class="custom-coord-block">
              <button
                type="button"
                class="custom-coord-toggle"
                :aria-expanded="customOpen"
                @click="customOpen = !customOpen"
              >
                <span>
                  <Icon name="compass" :size="16" />
                  自定义经纬度（测试用）
                </span>
                <Icon :name="customOpen ? 'chevron-down' : 'chevron-right'" :size="16" />
              </button>

              <form v-if="customOpen" class="custom-coord-panel" @submit.prevent="applyCustom">
                <p class="custom-coord-hint">用于测试 5 km 精确边界或新建门店坐标；仅保留在当前会话。</p>
                <div class="custom-coord-presets">
                  <button
                    v-if="position"
                    type="button"
                    class="coord-chip"
                    @click="fillFromCurrent"
                  >
                    填入当前坐标
                  </button>
                  <button
                    v-for="preset in CUSTOM_PRESETS"
                    :key="preset.label"
                    type="button"
                    class="coord-chip"
                    @click="fillPreset(preset)"
                  >
                    {{ preset.label }}
                  </button>
                </div>
                <div class="custom-coord-inputs">
                  <label>
                    <span>纬度（-90 ~ 90）</span>
                    <input
                      v-model="customLat"
                      type="number"
                      step="0.000001"
                      min="-90"
                      max="90"
                      placeholder="23.1291"
                    />
                  </label>
                  <label>
                    <span>经度（-180 ~ 180）</span>
                    <input
                      v-model="customLng"
                      type="number"
                      step="0.000001"
                      min="-180"
                      max="180"
                      placeholder="113.3270"
                    />
                  </label>
                </div>
                <p v-if="customError" class="custom-coord-error" role="alert">{{ customError }}</p>
                <button type="submit" class="consumer-button secondary full-width">
                  应用坐标
                </button>
              </form>
            </div>

            <div v-if="error" class="inline-alert location-error" role="alert">
              <Icon name="alert-circle" :size="18" />
              <span>
                {{ error }}
                {{
                  position
                    ? `当前仍使用${
                        source === 'real' ? '上次真实位置' : source === 'custom' ? '自定义坐标' : '标记的演示位置'
                      }。`
                    : '当前尚未选定位置。'
                }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

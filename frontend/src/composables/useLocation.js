import { reactive, toRefs } from 'vue'
import { api } from '../api'

// Real and custom locations stay in memory only. We only persist the chosen demo ID.
const state = reactive({
  position: null,
  source: 'demo', // 'demo' | 'real' | 'custom'
  positions: [],
  loading: false,
  locating: false,
  error: '',
  configError: '',
  accuracy: null,
  showPicker: false,
})

let initialization = null
let requestVersion = 0
let attemptedManualLocation = false

function savedDemo() {
  try {
    return localStorage.getItem('nearby-demo-position')
  } catch {
    return null
  }
}

async function initialize() {
  if (state.positions.length) return
  if (initialization) return initialization
  state.loading = true
  state.configError = ''
  initialization = (async () => {
    try {
      const config = await api('/config')
      state.positions = config.demo_positions || []
      if (!state.position && state.positions.length && !attemptedManualLocation) {
        selectDemo(state.positions.find(p => p.id === savedDemo()) || state.positions[0])
      }
      if (!state.positions.length) {
        state.configError = '暂时没有可用的演示位置，请稍后重试。'
      }
    } catch (error) {
      state.configError = error.message || '无法加载位置设置，请确认服务已启动。'
    } finally {
      state.loading = false
      initialization = null
    }
  })()
  return initialization
}

function selectDemo(position) {
  requestVersion += 1
  state.position = { ...position }
  state.source = 'demo'
  state.error = ''
  state.accuracy = null
  state.locating = false
  try {
    localStorage.setItem('nearby-demo-position', position.id)
  } catch {
    /* Storage is optional. */
  }
}

function selectCustom(lat, lng, label = '自定义测试坐标') {
  const parsedLat = Number(lat)
  const parsedLng = Number(lng)
  if (!Number.isFinite(parsedLat) || parsedLat < -90 || parsedLat > 90) {
    throw new Error('纬度必须在 -90 到 90 之间')
  }
  if (!Number.isFinite(parsedLng) || parsedLng < -180 || parsedLng > 180) {
    throw new Error('经度必须在 -180 到 180 之间')
  }
  attemptedManualLocation = true
  requestVersion += 1
  state.position = {
    id: 'custom',
    name: String(label || '自定义测试坐标').trim() || '自定义测试坐标',
    description: `${parsedLat.toFixed(4)}, ${parsedLng.toFixed(4)}`,
    lat: parsedLat,
    lng: parsedLng,
  }
  state.source = 'custom'
  state.error = ''
  state.accuracy = null
  state.locating = false
}

function locate() {
  attemptedManualLocation = true
  const version = ++requestVersion
  state.error = ''
  if (!navigator.geolocation) {
    state.error = '当前浏览器不支持定位。请选择一个明确标记的演示位置继续体验。'
    return
  }
  if (!window.isSecureContext) {
    state.error = '真实定位需要 HTTPS 或 localhost 环境。当前可使用演示位置。'
    return
  }
  state.locating = true
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      if (version !== requestVersion) return
      state.position = {
        id: 'device',
        name: '当前设备位置',
        description: '浏览器真实定位',
        lat: coords.latitude,
        lng: coords.longitude,
      }
      state.source = 'real'
      state.accuracy = coords.accuracy
      state.locating = false
      state.showPicker = false
    },
    error => {
      if (version !== requestVersion) return
      const messages = {
        1: '定位权限被拒绝。你可以在浏览器设置中允许定位，或主动选择演示位置。',
        2: '设备暂时无法获取位置。请检查系统定位设置，或选择演示位置。',
        3: '获取位置超时。请重试，或选择演示位置。',
      }
      state.error = messages[error.code] || '定位失败。请重试，或选择演示位置。'
      state.locating = false
      // Keep the previous, explicitly labelled source. Never fabricate a successful fix.
    },
    { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
  )
}

export function useLocation() {
  return { ...toRefs(state), initialize, selectDemo, selectCustom, locate }
}

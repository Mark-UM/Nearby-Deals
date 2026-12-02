<script setup>
import { computed, ref } from 'vue'
import { distance, haversineKm } from '../format'

const props = defineProps({
  position: { type: Object, required: true },
  stores: { type: Array, default: () => [] },
  selectedStoreId: { type: Number, default: null },
  compact: { type: Boolean, default: false },
})

const emit = defineEmits(['select'])

const hoveredId = ref(null)

const CENTER = 140
const R5 = 96
const R_OUT = 118
const MIN_GAP = 18

const rings = [
  { km: 1, r: R5 * 0.2, label: '1 km', major: false },
  { km: 3, r: R5 * 0.6, label: '3 km', major: false },
  { km: 5, r: R5, label: '5 km', major: true },
]

function clampPoint(pt) {
  const vx = pt.cx - CENTER
  const vy = pt.cy - CENTER
  const r = Math.hypot(vx, vy)
  if (pt.inRange) {
    if (r < 0.001) {
      pt.cx = CENTER + Math.cos(pt.angle) * 14
      pt.cy = CENTER - Math.sin(pt.angle) * 14
      return
    }
    const clampedR = Math.max(14, Math.min(R5 - 4, r))
    if (clampedR !== r) {
      pt.cx = CENTER + (vx / r) * clampedR
      pt.cy = CENTER + (vy / r) * clampedR
    }
  } else {
    const safeR = r < 0.001 ? 1 : r
    pt.cx = CENTER + (vx / safeR) * R_OUT
    pt.cy = CENTER + (vy / safeR) * R_OUT
  }
}

const plottedStores = computed(() => {
  const pos = props.position
  if (!pos || !Number.isFinite(Number(pos.lat)) || !Number.isFinite(Number(pos.lng))) return []
  const posLat = Number(pos.lat)
  const posLng = Number(pos.lng)
  const cosLat = Math.cos((posLat * Math.PI) / 180)

  const points = (props.stores || [])
    .filter(store => Number.isFinite(Number(store.lat)) && Number.isFinite(Number(store.lng)))
    .map(store => {
      const sLat = Number(store.lat)
      const sLng = Number(store.lng)
      const distKm =
        store.distance_km != null && Number.isFinite(Number(store.distance_km))
          ? Number(store.distance_km)
          : haversineKm(posLat, posLng, sLat, sLng)

      const dx = (sLng - posLng) * cosLat
      const dy = sLat - posLat
      const angle = Math.atan2(dy, dx)
      const inRange = distKm <= 5
      const r = inRange
        ? distKm === 0
          ? 0
          : Math.max(16, Math.pow(distKm / 5, 0.72) * R5)
        : R_OUT
      const cx = CENTER + Math.cos(angle) * r
      const cy = CENTER - Math.sin(angle) * r

      const isActive = store.status === 'active'
      const kind = !isActive ? 'disabled' : inRange ? 'nearby' : 'outside'
      const statusLabel = !isActive ? '已停用' : inRange ? '5 km 内' : '超出 5 km'

      return {
        store,
        id: store.id,
        name: store.name,
        distKm,
        inRange,
        angle,
        cx,
        cy,
        kind,
        statusLabel,
      }
    })

  // Deterministic repulsion pass so closely clustered stores stay individually clickable
  for (let iter = 0; iter < 4; iter++) {
    for (let i = 0; i < points.length; i++) {
      for (let j = i + 1; j < points.length; j++) {
        const a = points[i]
        const b = points[j]
        let dx = b.cx - a.cx
        let dy = b.cy - a.cy
        let dist = Math.hypot(dx, dy)
        if (dist >= MIN_GAP) continue
        if (dist < 0.001) {
          const fallbackAngle = (i + 1) * 2.39996
          dx = Math.cos(fallbackAngle)
          dy = Math.sin(fallbackAngle)
          dist = 1
        }
        const overlap = (MIN_GAP - dist) * 0.5
        const ux = dx / dist
        const uy = dy / dist
        a.cx -= ux * overlap
        a.cy -= uy * overlap
        b.cx += ux * overlap
        b.cy += uy * overlap
        clampPoint(a)
        clampPoint(b)
      }
    }
  }

  return points
})

const hasOutside = computed(() => !props.compact || plottedStores.value.some(item => item.kind === 'outside'))
const hasDisabled = computed(() => !props.compact || plottedStores.value.some(item => item.kind === 'disabled'))

const activeItem = computed(() => {
  if (hoveredId.value != null) {
    return plottedStores.value.find(item => item.id === hoveredId.value) || null
  }
  if (props.selectedStoreId != null) {
    return plottedStores.value.find(item => item.id === props.selectedStoreId) || null
  }
  return null
})
</script>

<template>
  <div class="nearby-radar" :class="{ 'is-compact': compact }">
    <div class="radar-canvas-wrap">
      <svg
        class="radar-svg"
        viewBox="0 0 280 280"
        role="img"
        :aria-label="`以${position.name || '当前位置'}为圆心的 5 公里门店距离示意图，共 ${plottedStores.length} 家门店`"
      >
        <circle :cx="CENTER" :cy="CENTER" :r="R_OUT" class="radar-outer-halo" />
        <line :x1="CENTER" y1="16" :x2="CENTER" y2="264" class="radar-axis" />
        <line x1="16" :y1="CENTER" x2="264" :y2="CENTER" class="radar-axis" />
        <text :x="CENTER" y="13" text-anchor="middle" class="radar-cardinal">N</text>

        <g v-for="ring in rings" :key="ring.km">
          <circle
            :cx="CENTER"
            :cy="CENTER"
            :r="ring.r"
            :class="['radar-ring', { 'is-major': ring.major }]"
          />
          <text
            :x="CENTER + 4"
            :y="CENTER - ring.r + 12"
            :class="['radar-ring-label', { 'is-major': ring.major }]"
          >
            {{ ring.label }}
          </text>
        </g>

        <!-- Current consumer position -->
        <g class="radar-origin">
          <circle :cx="CENTER" :cy="CENTER" r="14" class="radar-origin-pulse" />
          <circle :cx="CENTER" :cy="CENTER" r="5" class="radar-origin-dot" />
          <title>当前位置：{{ position.name || '已定位' }}</title>
        </g>

        <!-- Store markers with 36x36 SVG hit targets -->
        <g
          v-for="item in plottedStores"
          :key="item.id"
          class="radar-pin"
          :class="[`kind-${item.kind}`, { 'is-selected': selectedStoreId === item.id, 'is-hovered': hoveredId === item.id }]"
          tabindex="0"
          role="button"
          :aria-label="`${item.name}，${distance(item.distKm)}，${item.statusLabel}`"
          :aria-pressed="selectedStoreId === item.id"
          @click="emit('select', item.store)"
          @keydown.enter.prevent="emit('select', item.store)"
          @keydown.space.prevent="emit('select', item.store)"
          @mouseenter="hoveredId = item.id"
          @mouseleave="hoveredId = null"
          @focus="hoveredId = item.id"
          @blur="hoveredId = null"
        >
          <title>{{ item.name }} · {{ distance(item.distKm) }} · {{ item.statusLabel }}</title>
          <circle :cx="item.cx" :cy="item.cy" r="18" class="radar-pin-hit" />
          <circle
            v-if="selectedStoreId === item.id || hoveredId === item.id"
            :cx="item.cx"
            :cy="item.cy"
            r="12"
            class="radar-pin-halo"
          />
          <circle :cx="item.cx" :cy="item.cy" r="10.5" class="radar-pin-focus-ring" />
          <circle
            :cx="item.cx"
            :cy="item.cy"
            :r="selectedStoreId === item.id ? 7 : 5.5"
            class="radar-pin-dot"
          />
        </g>
      </svg>
    </div>

    <div class="radar-readout" aria-live="polite">
      <template v-if="activeItem">
        <span class="radar-readout-name">{{ activeItem.name }}</span>
        <span class="radar-readout-meta">
          <strong>{{ distance(activeItem.distKm) }}</strong>
          <em :class="`tag-${activeItem.kind}`">{{ activeItem.statusLabel }}</em>
        </span>
      </template>
      <span v-else class="radar-readout-placeholder">
        {{ plottedStores.length ? '点击或悬停门店圆点，按方位筛选与查看距离' : '当前范围内暂无可标示的门店' }}
      </span>
    </div>

    <div class="radar-legend">
      <span><i class="legend-dot origin"></i>当前位置</span>
      <span><i class="legend-dot nearby"></i>5 km 内营业</span>
      <span v-if="hasOutside"><i class="legend-dot outside"></i>超 5 km</span>
      <span v-if="hasDisabled"><i class="legend-dot disabled"></i>已停用</span>
    </div>
  </div>
</template>

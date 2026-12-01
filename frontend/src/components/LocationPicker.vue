<script setup>
import Icon from './Icon.vue'
import { useLocation } from '../composables/useLocation'

const { position, source, positions, loading, locating, error, configError, accuracy, showPicker, initialize, selectDemo, locate } = useLocation()

function choose(item) {
  selectDemo(item)
  showPicker.value = false
}
</script>

<template>
  <el-dialog v-model="showPicker" title="从哪里，发现附近？" width="520px" class="location-dialog" :append-to-body="true">
    <div class="location-dialog-content">
      <p class="location-intro">优惠券会根据当前位置与适用门店的距离匹配。选择演示位置，即可完整体验。</p>
      <div class="location-section-heading"><span>演示位置</span><span class="subtle-label">虚构门店与商品</span></div>
      <p v-if="loading" class="muted">正在加载演示位置…</p>
      <div v-if="configError" class="inline-alert" role="alert"><span>{{ configError }}</span><button @click="initialize">重试</button></div>
      <div class="demo-position-list">
        <button v-for="(item, index) in positions" :key="item.id" class="demo-position" :class="{ selected: source === 'demo' && position?.id === item.id }" @click="choose(item)">
          <span class="position-number">0{{ index + 1 }}</span>
          <span class="position-description"><strong>{{ item.name }}</strong><small>{{ item.description }}</small></span>
          <Icon :name="source === 'demo' && position?.id === item.id ? 'check' : 'chevron-right'" :size="18" />
        </button>
      </div>
      <div class="real-location-block">
        <div><Icon name="location" :size="19" /><strong>使用我的真实位置</strong></div>
        <p>仅在你授权后获取设备位置。本应用不保存你的真实坐标；真实位置可能没有测试门店。</p>
        <button class="consumer-button primary full-width" :disabled="locating" @click="locate"><Icon name="location" :size="17" />{{ locating ? '正在获取位置…' : source === 'real' ? '刷新真实定位' : '授权浏览器定位' }}</button>
        <p v-if="source === 'real' && accuracy" class="accuracy-note">当前定位精度约 {{ Math.round(accuracy) }} 米。距离计算以浏览器返回坐标为准。</p>
      </div>
      <div v-if="error" class="inline-alert location-error" role="alert"><Icon name="alert-circle" :size="18" /><span>{{ error }}{{ position ? `当前仍使用${source === 'real' ? '上次真实位置' : '标记的演示位置'}。` : '当前尚未选定位置。' }}</span></div>
    </div>
  </el-dialog>
</template>

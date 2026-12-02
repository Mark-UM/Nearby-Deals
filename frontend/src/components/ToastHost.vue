<script setup>
import Icon from './Icon.vue'
import { useToast } from '../composables/useToast'

const { toasts, dismiss } = useToast()

function iconFor(type) {
  if (type === 'success') return 'check'
  if (type === 'error') return 'alert-circle'
  return 'info'
}
</script>

<template>
  <Teleport to="body">
    <div class="toast-stack" aria-live="polite" aria-atomic="false">
      <TransitionGroup name="toast-fade">
        <div
          v-for="item in toasts"
          :key="item.id"
          class="toast-item"
          :class="`toast-${item.type}`"
          :role="item.type === 'error' ? 'alert' : 'status'"
        >
          <Icon :name="iconFor(item.type)" :size="17" />
          <span>{{ item.message }}</span>
          <button type="button" class="toast-close" aria-label="关闭提示" @click="dismiss(item.id)">
            <Icon name="close" :size="14" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

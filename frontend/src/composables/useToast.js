import { readonly, ref } from 'vue'

const items = ref([])
let nextId = 1

function dismiss(id) {
  const target = items.value.find(item => item.id === id)
  if (target?.timer) clearTimeout(target.timer)
  items.value = items.value.filter(item => item.id !== id)
}

function push(type, message, duration = 3500) {
  const text = String(message || '').trim()
  if (!text) return null
  const id = nextId++
  const timer = duration > 0 ? setTimeout(() => dismiss(id), duration) : null
  const next = [...items.value, { id, type, message: text, timer }]
  while (next.length > 3) {
    const removed = next.shift()
    if (removed?.timer) clearTimeout(removed.timer)
  }
  items.value = next
  return id
}

const toast = {
  success: (message, duration) => push('success', message, duration),
  error: (message, duration) => push('error', message, duration),
  info: (message, duration) => push('info', message, duration),
}

export function useToast() {
  return { toasts: readonly(items), toast, dismiss }
}

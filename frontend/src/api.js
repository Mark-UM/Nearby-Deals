import { ref } from 'vue'

// A stable local demo identity, not a login or an authorization mechanism.
const KEY = 'nearby-consumer-id'
const ID_PATTERN = /^[A-Za-z0-9_-]{3,64}$/
export const DEMO_CONSUMER_PRESETS = ['demo-guest', 'demo-neighbor-1', 'demo-neighbor-2']

let initialIdentity = 'demo-guest'
try {
  const saved = localStorage.getItem(KEY)
  if (saved && ID_PATTERN.test(saved)) initialIdentity = saved
  localStorage.setItem(KEY, initialIdentity)
} catch {
  /* Private browsing may forbid storage; the demo identity stays stable. */
}

export const consumerId = ref(initialIdentity)

export function setConsumerId(nextId) {
  const normalized = String(nextId || '').trim()
  if (!ID_PATTERN.test(normalized)) {
    throw new Error('演示用户标识需为 3–64 位字母、数字、下划线或连字符')
  }
  consumerId.value = normalized
  try {
    localStorage.setItem(KEY, normalized)
  } catch {
    /* Storage is optional. */
  }
  return normalized
}

function readableError(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map(e => `${(e.loc || []).filter(v => v !== 'body' && v !== 'query').join(' · ')}：${e.msg}`)
      .join('；')
  }
  return '请求未完成，请稍后重试。'
}

export async function api(path, options = {}) {
  const { body, headers, ...rest } = options
  let response
  try {
    response = await fetch(`/api${path}`, {
      ...rest,
      headers: {
        'X-Consumer-ID': consumerId.value,
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...headers,
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
      cache: 'no-store',
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('无法连接服务，请确认后端已启动，然后重试。')
  }
  let result
  try {
    result = await response.json()
  } catch {
    throw new Error('服务返回了无法识别的响应，请确认访问的是本项目服务。')
  }
  if (!response.ok) {
    const error = new Error(readableError(result.detail || result.message))
    error.status = response.status
    throw error
  }
  return result
}

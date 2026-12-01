// A stable local demo identity, not a login or an authorization mechanism.
const KEY = 'nearby-consumer-id'
let identity = 'demo-guest'
try {
  const saved = localStorage.getItem(KEY)
  if (saved && /^[A-Za-z0-9_-]{3,64}$/.test(saved)) identity = saved
  localStorage.setItem(KEY, identity)
} catch { /* Private browsing may forbid storage; the demo identity stays stable. */ }
export const consumerId = identity

function readableError(detail) {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(e => `${(e.loc || []).filter(v => v !== 'body' && v !== 'query').join(' · ')}：${e.msg}`).join('；')
  return '请求未完成，请稍后重试。'
}

export async function api(path, options = {}) {
  const { body, headers, ...rest } = options
  let response
  try {
    response = await fetch(`/api${path}`, {
      ...rest,
      headers: { 'X-Consumer-ID': consumerId, ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}), ...headers },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
      cache: 'no-store',
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('无法连接服务，请确认后端已启动，然后重试。')
  }
  let result
  try { result = await response.json() } catch { throw new Error('服务返回了无法识别的响应，请确认访问的是本项目服务。') }
  if (!response.ok) {
    const error = new Error(readableError(result.detail || result.message))
    error.status = response.status
    throw error
  }
  return result
}

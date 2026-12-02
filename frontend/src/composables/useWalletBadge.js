import { ref, watch } from 'vue'
import { api, consumerId } from '../api'

const validCount = ref(null)
const badgePulse = ref(false)
let loadedIdentity = null
let inFlight = null
let pulseTimer = null

function triggerPulse() {
  badgePulse.value = false
  if (pulseTimer) clearTimeout(pulseTimer)
  requestAnimationFrame(() => {
    badgePulse.value = true
    pulseTimer = setTimeout(() => {
      badgePulse.value = false
      pulseTimer = null
    }, 650)
  })
}

export function syncWalletCount(items) {
  if (!Array.isArray(items)) return
  validCount.value = items.filter(item => item.wallet_status === 'valid').length
  loadedIdentity = consumerId.value
}

export async function refreshWalletBadge(force = false) {
  const current = consumerId.value
  if (!force && loadedIdentity === current && validCount.value !== null) return
  if (inFlight && !force) return inFlight

  inFlight = (async () => {
    try {
      const data = await api('/me/coupons')
      if (consumerId.value === current) {
        syncWalletCount(data.items || [])
      }
    } catch {
      /* Ignore silent background badge errors; wallet view handles full errors. */
    } finally {
      inFlight = null
    }
  })()

  return inFlight
}

export function notifyClaimed() {
  if (typeof validCount.value === 'number') {
    validCount.value += 1
  } else {
    refreshWalletBadge(true)
  }
  triggerPulse()
}

watch(consumerId, () => {
  loadedIdentity = null
  refreshWalletBadge(true)
})

export function useWalletBadge() {
  return { validCount, badgePulse, syncWalletCount, refreshWalletBadge, notifyClaimed }
}

const number = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 })
const EARTH_RADIUS_KM = 6371.0088

export const money = cents => number.format((Number(cents) || 0) / 100)
export const discount = percent => `${number.format(Number(percent) / 10)}折`
export const dateTime = value =>
  value
    ? new Date(value).toLocaleString('zh-CN', {
        hour12: false,
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      })
    : '—'
export const dateOnly = value =>
  value
    ? new Date(value).toLocaleDateString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
      })
    : '—'
export const distance = km =>
  km === null || km === undefined
    ? '距离待定位'
    : km < 1
      ? `${Math.round(km * 1000)} m`
      : `${Number(km).toFixed(1)} km`
export const couponValue = coupon =>
  coupon.type === 'discount' ? number.format(coupon.discount_percent / 10) : money(coupon.amount_cents)
export const couponThreshold = coupon =>
  coupon.min_spend_cents > 0 ? `满${money(coupon.min_spend_cents)}元可用` : '无门槛使用'

export function haversineKm(lat1, lng1, lat2, lng2) {
  const toRad = deg => (deg * Math.PI) / 180
  const rLat1 = toRad(lat1)
  const rLat2 = toRad(lat2)
  const dLat = rLat2 - rLat1
  const dLng = toRad(lng2 - lng1)
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(rLat1) * Math.cos(rLat2) * Math.sin(dLng / 2) ** 2
  return EARTH_RADIUS_KM * (2 * Math.atan2(Math.sqrt(Math.max(0, Math.min(1, a))), Math.sqrt(Math.max(0, 1 - a))))
}

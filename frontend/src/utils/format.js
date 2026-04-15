/**
 * MORO Frontend Utilities
 */

/** Format minutes into human-readable string */
export function formatDuration(minutes) {
  const m = Math.round(minutes)
  if (m < 60) return `${m} min`
  const h = Math.floor(m / 60)
  const rem = m % 60
  return rem > 0 ? `${h}h ${rem}m` : `${h}h`
}

/** Format distance */
export function formatDistance(km) {
  if (km < 1) return `${(km * 1000).toFixed(0)} m`
  return `${km.toFixed(1)} km`
}

/** Format CO2 in grams or kg */
export function formatEmissions(kg) {
  if (kg < 0.1) return `${(kg * 1000).toFixed(0)} g CO₂`
  return `${kg.toFixed(3)} kg CO₂`
}

/** Format fare */
export function formatFare(inr) {
  return `₹ ${Math.round(inr)}`
}

/** Interpolate between two hex colors by t ∈ [0,1] */
export function lerpColor(colorA, colorB, t) {
  const parse = hex => [
    parseInt(hex.slice(1, 3), 16),
    parseInt(hex.slice(3, 5), 16),
    parseInt(hex.slice(5, 7), 16),
  ]
  const [r1, g1, b1] = parse(colorA)
  const [r2, g2, b2] = parse(colorB)
  const r = Math.round(r1 + (r2 - r1) * t)
  const g = Math.round(g1 + (g2 - g1) * t)
  const b = Math.round(b1 + (b2 - b1) * t)
  return `#${r.toString(16).padStart(2,'0')}${g.toString(16).padStart(2,'0')}${b.toString(16).padStart(2,'0')}`
}

/** Build a human-readable route summary string */
export function routeSummary(route) {
  const m = route.metrics
  return [
    formatDuration(m.time_minutes),
    formatDistance(m.distance_km),
    formatEmissions(m.emissions_kg),
    formatFare(m.cost_inr),
  ].join(' · ')
}

/** Debounce a function */
export function debounce(fn, delay) {
  let timer
  return (...args) => {
    clearTimeout(timer)
    timer = setTimeout(() => fn(...args), delay)
  }
}

/** Clamp a number between lo and hi */
export function clamp(value, lo, hi) {
  return Math.max(lo, Math.min(hi, value))
}

/** Normalize a value from [min, max] to [0, 1] */
export function normalize(value, min, max) {
  if (max === min) return 0
  return clamp((value - min) / (max - min), 0, 1)
}

/** Build a color-coded ranking label */
export function rankLabel(rank, total, higherIsBetter = false) {
  if (total <= 1) return null
  const best = higherIsBetter ? total : 1
  const worst = higherIsBetter ? 1 : total
  if (rank === best) return { text: '★ Best', color: '#00ff88' }
  if (rank === worst) return { text: 'Worst', color: '#ff4466' }
  return { text: `#${rank} of ${total}`, color: '#8892a4' }
}

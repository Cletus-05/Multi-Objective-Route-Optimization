/**
 * TradeOffChart
 * Shows a grouped horizontal bar chart comparing all routes
 * across a selected metric. Lets users visually see trade-offs.
 */
import { useState } from 'react'
import styles from './TradeOffChart.module.css'

const METRICS = [
  { key: 'time_minutes',        label: 'Travel Time',   unit: 'min', color: '#ff4444', higherIsBetter: false },
  { key: 'distance_km',         label: 'Distance',      unit: 'km',  color: '#aaaaff', higherIsBetter: false },
  { key: 'emissions_kg',        label: 'CO₂ Emissions', unit: 'g',   color: '#44bb44', higherIsBetter: false, scale: 1000 },
  { key: 'transfers',           label: 'Transfers',     unit: '',    color: '#4488ff', higherIsBetter: false },
  { key: 'waiting_time_minutes',label: 'Wait Time',     unit: 'min', color: '#ffaa00', higherIsBetter: false },
  { key: 'cost_inr',            label: 'Fare',          unit: '₹',   color: '#ffb800', higherIsBetter: false },
  { key: 'demand_score',        label: 'Demand',        unit: '%',   color: '#aa44ff', higherIsBetter: true,  scale: 100 },
]

export default function TradeOffChart({ routes }) {
  const [activeMetric, setActiveMetric] = useState(METRICS[0])

  if (!routes || routes.length === 0) return null

  const { key, unit, color, higherIsBetter, scale = 1 } = activeMetric

  const values = routes.map(r => (r.metrics[key] ?? 0) * scale)
  const maxVal = Math.max(...values, 0.001)

  return (
    <div className={styles.wrapper}>
      {/* Metric selector tabs */}
      <div className={styles.tabs}>
        {METRICS.map(m => (
          <button
            key={m.key}
            className={`${styles.tab} ${activeMetric.key === m.key ? styles.tabActive : ''}`}
            style={{ '--tab-color': m.color }}
            onClick={() => setActiveMetric(m)}
          >
            {m.label}
          </button>
        ))}
      </div>

      {/* Bars */}
      <div className={styles.bars}>
        {routes.map((route, i) => {
          const val = values[i]
          const frac = val / maxVal
          const isBest = higherIsBetter
            ? val === Math.max(...values)
            : val === Math.min(...values)

          return (
            <div key={route.id} className={styles.barRow}>
              {/* Route label */}
              <div className={styles.barLabel}>
                <span className={styles.barDot} style={{ background: route.color }} />
                <span className={styles.barName}>{route.label.replace(/^[^ ]+ /, '')}</span>
              </div>

              {/* Bar track */}
              <div className={styles.barTrack}>
                <div
                  className={styles.barFill}
                  style={{
                    width: `${frac * 100}%`,
                    background: color,
                    opacity: isBest ? 1 : 0.45,
                  }}
                />
              </div>

              {/* Value */}
              <div className={styles.barValue} style={{ color: isBest ? color : 'var(--text-muted)' }}>
                {formatValue(val, unit, key)}
                {isBest && <span className={styles.bestTag}>★</span>}
              </div>
            </div>
          )
        })}
      </div>

      <div className={styles.hint}>
        {higherIsBetter ? '★ = highest is best' : '★ = lowest is best'}
      </div>
    </div>
  )
}

function formatValue(val, unit, key) {
  if (key === 'emissions_kg') return `${val.toFixed(0)} g`
  if (key === 'demand_score') return `${val.toFixed(0)}%`
  if (key === 'distance_km') return `${val.toFixed(1)} km`
  if (key === 'cost_inr') return `₹${val.toFixed(0)}`
  if (Number.isInteger(val)) return `${val}${unit ? ' ' + unit : ''}`
  return `${val.toFixed(1)}${unit ? ' ' + unit : ''}`
}

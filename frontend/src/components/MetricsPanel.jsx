import styles from './MetricsPanel.module.css'
import FeedbackButton from './FeedbackButton.jsx'

export default function MetricsPanel({ route, allRoutes, tradeOffSummary }) {
  const m = route.metrics
  const rankings = buildRankings(route, allRoutes)

  return (
    <div className={styles.panel}>

      {/* ── Route identity ── */}
      <div className={styles.routeHeader} style={{ '--rc': route.color }}>
        <div className={styles.routeColorBar} />
        <div className={styles.routeInfo}>
          <div className={styles.routeId}>Route {route.id}</div>
          <div className={styles.routeLabel}>{route.label}</div>
          <div className={styles.routeDesc}>{route.description}</div>
        </div>
      </div>

      {/* ── Score ── */}
      <div className={styles.scoreSection}>
        <div className={styles.scoreLine}>
          <span className={styles.scoreLabel}>Optimization Score</span>
          <span className={styles.scoreValue} style={{ color: route.color }}>
            {((1 - route.score) * 100).toFixed(0)}
          </span>
        </div>
        <div className={styles.scoreBar}>
          <div
            className={styles.scoreFill}
            style={{ width: `${(1 - route.score) * 100}%`, background: route.color }}
          />
        </div>
        {route.pareto_rank === 1 && (
          <div className={styles.paretoLabel}>◈ Pareto Optimal Front</div>
        )}
      </div>

      {/* ── Detailed metrics ── */}
      <div className={styles.sectionTitle}>METRICS</div>
      <div className={styles.metricsGrid}>
        <MetricRow
          icon="⏱" label="Travel Time"
          value={`${m.time_minutes.toFixed(0)} min`}
          rank={rankings.time} count={allRoutes.length}
          color="#ff4444"
        />
        <MetricRow
          icon="📏" label="Distance"
          value={`${m.distance_km.toFixed(2)} km`}
          rank={rankings.distance} count={allRoutes.length}
          color="#aaaaff"
        />
        <MetricRow
          icon="🌿" label="CO₂ Emissions"
          value={`${(m.emissions_kg * 1000).toFixed(0)} g CO₂`}
          rank={rankings.emissions} count={allRoutes.length}
          color="#44bb44"
        />
        <MetricRow
          icon="🔄" label="Transfers"
          value={`${m.transfers} change${m.transfers !== 1 ? 's' : ''}`}
          rank={rankings.transfers} count={allRoutes.length}
          color="#4488ff"
        />
        <MetricRow
          icon="⏳" label="Waiting Time"
          value={`${m.waiting_time_minutes.toFixed(0)} min`}
          rank={rankings.waiting} count={allRoutes.length}
          color="#ffaa00"
        />
        <MetricRow
          icon="₹" label="Fare Estimate"
          value={`₹ ${m.cost_inr.toFixed(0)}`}
          rank={rankings.cost} count={allRoutes.length}
          color="#ffb800"
        />
        <MetricRow
          icon="📊" label="Demand Score"
          value={`${(m.demand_score * 100).toFixed(0)}%`}
          rank={rankings.demand} count={allRoutes.length}
          color="#aa44ff"
          higherIsBetter
        />
      </div>

      {/* ── Journey segments ── */}
      {route.segments && route.segments.length > 0 && (
        <>
          <div className={styles.sectionTitle}>JOURNEY SEGMENTS</div>
          <div className={styles.segments}>
            {route.segments.map((seg, i) => (
              <div key={i} className={styles.segment}>
                <div className={styles.segMode} style={{ background: getModeColor(seg.mode) }}>
                  {getModeIcon(seg.mode)}
                </div>
                <div className={styles.segInfo}>
                  <div className={styles.segStops}>
                    {seg.from_stop} → {seg.to_stop}
                  </div>
                  <div className={styles.segMeta}>
                    {seg.mode.toUpperCase()}
                    {seg.route_name ? ` · ${seg.route_name}` : ''}
                    {seg.duration_minutes > 0 ? ` · ${seg.duration_minutes.toFixed(0)} min` : ''}
                  </div>
                </div>
                {i < route.segments.length - 1 && <div className={styles.segConnector} />}
              </div>
            ))}
          </div>
        </>
      )}

      {/* ── Trade-off summary ── */}
      {tradeOffSummary && (
        <>
          <div className={styles.sectionTitle}>TRADE-OFF ANALYSIS</div>
          <div className={styles.summary}>{tradeOffSummary}</div>
        </>
      )}

      {/* ── Radar chart ── */}
      <div className={styles.sectionTitle}>OBJECTIVE RADAR</div>
      <RadarChart route={route} allRoutes={allRoutes} />

      {/* ── User feedback → GNN fine-tune ── */}
      <div className={styles.sectionTitle}>RATE THIS ROUTE</div>
      <FeedbackButton routeId={route.id} preference="balanced" />

    </div>
  )
}

/* ─────────────────────────────────────────────────────────────────────
   Sub-components
───────────────────────────────────────────────────────────────────── */

function MetricRow({ icon, label, value, rank, count, color, higherIsBetter }) {
  const rl = count <= 1 ? ''
    : rank === 1 ? '★ Best'
    : rank === count ? 'Worst'
    : `#${rank} of ${count}`
  const rc = rank === 1
    ? (higherIsBetter ? color : '#00ff88')
    : rank === count ? '#ff4466'
    : 'var(--text-muted)'

  return (
    <div className={styles.metricRow}>
      <span className={styles.metricIcon}>{icon}</span>
      <div className={styles.metricContent}>
        <div className={styles.metricLabelRow}>
          <span className={styles.metricLabel}>{label}</span>
          {rl && <span className={styles.metricRank} style={{ color: rc }}>{rl}</span>}
        </div>
        <div className={styles.metricValueRow}>
          <span className={styles.metricValue} style={{ color }}>{value}</span>
          <BarMini rank={rank} count={count} color={color} higherIsBetter={higherIsBetter} />
        </div>
      </div>
    </div>
  )
}

function BarMini({ rank, count, color, higherIsBetter }) {
  const fraction = count <= 1 ? 1
    : higherIsBetter ? rank / count
    : (count - rank + 1) / count
  return (
    <div className={styles.barMini}>
      <div className={styles.barMiniFill}
        style={{ width: `${fraction * 100}%`, background: color }}
      />
    </div>
  )
}

function RadarChart({ route, allRoutes }) {
  const m = route.metrics
  const keys = ['time_minutes','distance_km','emissions_kg','transfers','waiting_time_minutes','cost_inr']
  const labels = ['Time','Dist','CO₂','Xfers','Wait','Cost']

  const maxes = keys.map(k => Math.max(...allRoutes.map(r => r.metrics[k] || 0), 1))
  const values = keys.map((k, i) => 1 - Math.min(m[k] / maxes[i], 1))

  const cx = 90, cy = 90, r = 65, n = keys.length
  const points = values.map((v, i) => {
    const a = (i / n) * Math.PI * 2 - Math.PI / 2
    return [cx + Math.cos(a) * v * r, cy + Math.sin(a) * v * r]
  })
  const polygon = points.map(p => p.join(',')).join(' ')

  const gridPts = (f) => Array.from({ length: n }, (_, i) => {
    const a = (i / n) * Math.PI * 2 - Math.PI / 2
    return `${cx + Math.cos(a) * r * f},${cy + Math.sin(a) * r * f}`
  }).join(' ')

  return (
    <svg viewBox="0 0 180 180" className={styles.radar}>
      {[0.25, 0.5, 0.75, 1].map(f => (
        <polygon key={f} points={gridPts(f)}
          fill="none" stroke="var(--border)" strokeWidth="0.5" />
      ))}
      {Array.from({ length: n }, (_, i) => {
        const a = (i / n) * Math.PI * 2 - Math.PI / 2
        return (
          <line key={i}
            x1={cx} y1={cy}
            x2={cx + Math.cos(a) * r} y2={cy + Math.sin(a) * r}
            stroke="var(--border)" strokeWidth="0.5"
          />
        )
      })}
      <polygon points={polygon}
        fill={route.color} fillOpacity="0.18"
        stroke={route.color} strokeWidth="1.5"
      />
      {labels.map((label, i) => {
        const a = (i / n) * Math.PI * 2 - Math.PI / 2
        const lx = cx + Math.cos(a) * (r + 13)
        const ly = cy + Math.sin(a) * (r + 13)
        return (
          <text key={i} x={lx} y={ly}
            textAnchor="middle" dominantBaseline="middle"
            fill="var(--text-muted)" fontSize="7" fontFamily="Space Mono"
          >
            {label}
          </text>
        )
      })}
      {/* Value dots */}
      {points.map(([px, py], i) => (
        <circle key={i} cx={px} cy={py} r="2.5"
          fill={route.color} opacity="0.8" />
      ))}
    </svg>
  )
}

/* ─────────────────────────────────────────────────────────────────────
   Helpers
───────────────────────────────────────────────────────────────────── */

function buildRankings(route, allRoutes) {
  const rank = (key, higherIsBetter = false) => {
    const sorted = [...allRoutes].sort((a, b) =>
      higherIsBetter
        ? b.metrics[key] - a.metrics[key]
        : a.metrics[key] - b.metrics[key]
    )
    return sorted.findIndex(r => r.id === route.id) + 1
  }
  return {
    time:      rank('time_minutes'),
    distance:  rank('distance_km'),
    emissions: rank('emissions_kg'),
    transfers: rank('transfers'),
    waiting:   rank('waiting_time_minutes'),
    cost:      rank('cost_inr'),
    demand:    rank('demand_score', true),
  }
}

function getModeColor(mode) {
  const map = {
    bus: '#1a4a2e', metro: '#1a2a4a', ferry: '#1a3a4a',
    walk: '#2a2a1a', road: '#2a2a2a', auto: '#3a2a1a',
  }
  return map[mode] || '#2a2a2a'
}

function getModeIcon(mode) {
  const map = {
    bus: '🚌', metro: '🚇', ferry: '⛴',
    walk: '🚶', road: '🚗', auto: '🛺',
  }
  return map[mode] || '🚌'
}

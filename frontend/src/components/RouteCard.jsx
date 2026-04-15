import styles from './RouteCard.module.css'

export default function RouteCard({
  route, isSelected, isHovered, isDimmed, index,
  onSelect, onHover, onLeave
}) {
  const m = route.metrics

  return (
    <div
      className={[
        styles.card,
        isSelected ? styles.cardSelected : '',
        isHovered ? styles.cardHovered : '',
        isDimmed ? styles.cardDimmed : '',
      ].join(' ')}
      style={{ '--route-color': route.color, animationDelay: `${index * 60}ms` }}
      onClick={onSelect}
      onMouseEnter={onHover}
      onMouseLeave={onLeave}
    >
      {/* Color accent bar */}
      <div className={styles.accentBar} />

      {/* Header row */}
      <div className={styles.cardHeader}>
        <div className={styles.routeId} style={{ color: route.color }}>
          R{route.id}
        </div>
        <div className={styles.routeLabel}>{route.label}</div>
        {isSelected && <div className={styles.selectedBadge}>ACTIVE</div>}
      </div>

      {/* Metrics row - compact */}
      <div className={styles.metricsRow}>
        <MetricChip icon="⏱" value={`${m.time_minutes.toFixed(0)}m`} label="time" />
        <MetricChip icon="📏" value={`${m.distance_km.toFixed(1)}km`} label="dist" />
        <MetricChip icon="🌿" value={`${(m.emissions_kg * 1000).toFixed(0)}g`} label="CO₂" color="#44bb44" />
        <MetricChip icon="₹" value={`${m.cost_inr.toFixed(0)}`} label="fare" />
      </div>

      {/* Secondary row */}
      <div className={styles.secondaryRow}>
        <span className={styles.badge}>
          🔄 {m.transfers} transfer{m.transfers !== 1 ? 's' : ''}
        </span>
        <span className={styles.badge}>
          ⏳ {m.waiting_time_minutes.toFixed(0)}m wait
        </span>
        <span className={styles.badge} style={{ color: '#4488ff' }}>
          📊 {(m.demand_score * 100).toFixed(0)}% demand
        </span>
      </div>

      {/* Pareto rank */}
      {route.pareto_rank === 1 && (
        <div className={styles.paretoTag}>◈ PARETO OPTIMAL</div>
      )}
    </div>
  )
}

function MetricChip({ icon, value, label, color }) {
  return (
    <div className={styles.chip} style={{ '--chip-color': color || 'var(--text-secondary)' }}>
      <span className={styles.chipIcon}>{icon}</span>
      <span className={styles.chipValue}>{value}</span>
      <span className={styles.chipLabel}>{label}</span>
    </div>
  )
}

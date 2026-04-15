import styles from './Header.module.css'

export default function Header({ serverStatus }) {
  const statusConfig = {
    ready:    { color: '#00ff88', label: 'SYSTEM READY',   dot: true },
    loading:  { color: '#ffb800', label: 'INITIALIZING',   dot: true },
    checking: { color: '#4488ff', label: 'CONNECTING',     dot: true },
    offline:  { color: '#ff4466', label: 'SERVER OFFLINE', dot: false },
  }
  const status = statusConfig[serverStatus] || statusConfig.checking

  return (
    <header className={styles.header}>
      <div className={styles.left}>
        <div className={styles.logo}>
          <span className={styles.logoIcon}>◈</span>
          <span className={styles.logoText}>MORO</span>
          <span className={styles.logoSub}>Multi-Objective Route Optimizer</span>
        </div>
      </div>

      <div className={styles.center}>
        <span className={styles.tagline}>
          NSGA-II · ACO · GNN · Kochi Transit Network
        </span>
      </div>

      <div className={styles.right}>
        <div className={styles.statusBadge} style={{ '--status-color': status.color }}>
          {status.dot && <span className={styles.statusDot} />}
          <span className={styles.statusLabel}>{status.label}</span>
        </div>
      </div>
    </header>
  )
}

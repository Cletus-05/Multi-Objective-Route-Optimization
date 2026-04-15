import styles from './StatusBar.module.css'

export default function StatusBar({ routeCount, loading, serverStatus, computationMeta, isDemoMode }) {
  return (
    <div className={styles.bar}>
      <div className={styles.left}>
        <span className={styles.item}>
          <span className={styles.dot} style={{
            background: serverStatus === 'ready'    ? '#00ff88' :
                        serverStatus === 'loading'  ? '#ffb800' :
                        serverStatus === 'offline'  ? '#ff4466' : '#4488ff'
          }} />
          {serverStatus === 'ready'   ? 'Graph loaded' :
           serverStatus === 'loading' ? 'Graph initializing…' :
           serverStatus === 'offline' ? 'Server offline' : 'Connecting…'}
        </span>

        {routeCount > 0 && (
          <span className={styles.item} style={{ color: 'var(--accent-cyan)' }}>
            {routeCount} routes {isDemoMode ? '(demo)' : 'computed'}
          </span>
        )}

        {loading && (
          <span className={styles.item} style={{ color: 'var(--accent-amber)' }}>
            ⟳ Running NSGA-II · ACO · GNN…
          </span>
        )}
      </div>

      <div className={styles.right}>
        {computationMeta && !isDemoMode && (
          <span className={styles.item}>
            {computationMeta.time_ms.toFixed(0)} ms
          </span>
        )}
        {isDemoMode && (
          <span className={styles.item} style={{ color: 'var(--accent-amber)' }}>
            DEMO MODE
          </span>
        )}
        <span className={styles.item}>Kochi, Kerala · India</span>
        <span className={styles.item} style={{ color: 'var(--text-muted)' }}>MORO v1.0</span>
      </div>
    </div>
  )
}

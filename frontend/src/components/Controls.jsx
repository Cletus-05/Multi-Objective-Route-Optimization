import { useState } from 'react'
import styles from './Controls.module.css'

// Kochi landmark presets
const KOCHI_PRESETS = [
  { label: 'Ernakulam Junction', coords: [9.9816, 76.2999] },
  { label: 'Vytilla Hub',        coords: [9.9414, 76.3175] },
  { label: 'Lulu Mall',          coords: [9.9630, 76.3249] },
  { label: 'Aluva',              coords: [10.1004, 76.3571] },
  { label: 'Kakkanad',           coords: [10.0103, 76.3497] },
  { label: 'Fort Kochi',         coords: [9.9657, 76.2424] },
  { label: 'Mattancherry',       coords: [9.9577, 76.2580] },
  { label: 'Kalamassery',        coords: [10.0539, 76.3225] },
  { label: 'Edapally',           coords: [10.0214, 76.3073] },
  { label: 'MG Road',            coords: [9.9757, 76.2908] },
]

const PREFERENCES = [
  { id: 'fast',      icon: '⚡', label: 'Fastest',         desc: 'Min. travel time' },
  { id: 'eco',       icon: '🌿', label: 'Eco-Friendly',    desc: 'Min. CO₂ emissions' },
  { id: 'cheap',     icon: '💰', label: 'Cheapest',        desc: 'Min. fare cost' },
  { id: 'transfers', icon: '🔄', label: 'Least Transfers', desc: 'Min. vehicle changes' },
  { id: 'balanced',  icon: '⚖️', label: 'Balanced',        desc: 'Best trade-off' },
]

export default function Controls({ onSearch, loading, serverStatus }) {
  const [source, setSource] = useState('')
  const [destination, setDestination] = useState('')
  const [sourceCoords, setSourceCoords] = useState(null)
  const [destCoords, setDestCoords] = useState(null)
  const [preference, setPreference] = useState('balanced')
  const [sourceOpen, setSourceOpen] = useState(false)
  const [destOpen, setDestOpen] = useState(false)
  const [manualMode, setManualMode] = useState(false)
  const [manualSrc, setManualSrc] = useState('')
  const [manualDst, setManualDst] = useState('')

  const handleSearch = () => {
    let src = sourceCoords
    let dst = destCoords

    if (manualMode) {
      try {
        src = manualSrc.split(',').map(Number)
        dst = manualDst.split(',').map(Number)
        if (src.length !== 2 || dst.length !== 2) throw new Error()
      } catch {
        alert('Enter valid coordinates: lat,lon')
        return
      }
    }

    if (!src || !dst) {
      alert('Please select source and destination')
      return
    }

    onSearch({ source: src, destination: dst, preference })
  }

  const selectPreset = (field, preset) => {
    if (field === 'source') {
      setSource(preset.label)
      setSourceCoords(preset.coords)
      setSourceOpen(false)
    } else {
      setDestination(preset.label)
      setDestCoords(preset.coords)
      setDestOpen(false)
    }
  }

  const swapLocations = () => {
    const tmpLabel = source
    const tmpCoords = sourceCoords
    setSource(destination)
    setSourceCoords(destCoords)
    setDestination(tmpLabel)
    setDestCoords(tmpCoords)
  }

  const isReady = serverStatus === 'ready'

  return (
    <div className={styles.controls}>
      <div className={styles.sectionLabel}>
        <span className={styles.sectionIcon}>▸</span> ROUTE INPUT
      </div>

      {/* Mode toggle */}
      <div className={styles.modeToggle}>
        <button
          className={`${styles.modeBtn} ${!manualMode ? styles.modeBtnActive : ''}`}
          onClick={() => setManualMode(false)}
        >
          Preset Locations
        </button>
        <button
          className={`${styles.modeBtn} ${manualMode ? styles.modeBtnActive : ''}`}
          onClick={() => setManualMode(true)}
        >
          GPS Coordinates
        </button>
      </div>

      {manualMode ? (
        <div className={styles.coordInputs}>
          <div className={styles.coordField}>
            <label className={styles.coordLabel}>SOURCE (lat, lon)</label>
            <input
              className={styles.coordInput}
              value={manualSrc}
              onChange={e => setManualSrc(e.target.value)}
              placeholder="9.9816, 76.2999"
            />
          </div>
          <div className={styles.coordField}>
            <label className={styles.coordLabel}>DESTINATION (lat, lon)</label>
            <input
              className={styles.coordInput}
              value={manualDst}
              onChange={e => setManualDst(e.target.value)}
              placeholder="10.1004, 76.3571"
            />
          </div>
        </div>
      ) : (
        <div className={styles.locationInputs}>
          {/* Source */}
          <div className={styles.locationField}>
            <div className={styles.locationPin} style={{ color: '#00ff88' }}>◉</div>
            <div className={styles.locationDropdown}>
              <button
                className={`${styles.locationBtn} ${sourceCoords ? styles.locationBtnFilled : ''}`}
                onClick={() => { setSourceOpen(!sourceOpen); setDestOpen(false) }}
              >
                {source || 'Select origin…'}
              </button>
              {sourceOpen && (
                <div className={styles.dropdownMenu}>
                  {KOCHI_PRESETS.map(p => (
                    <button
                      key={p.label}
                      className={styles.dropdownItem}
                      onClick={() => selectPreset('source', p)}
                    >
                      {p.label}
                      <span className={styles.dropdownCoords}>
                        {p.coords[0].toFixed(3)}, {p.coords[1].toFixed(3)}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Swap */}
          <button className={styles.swapBtn} onClick={swapLocations} title="Swap source and destination">
            ⇅
          </button>

          {/* Destination */}
          <div className={styles.locationField}>
            <div className={styles.locationPin} style={{ color: '#ff4466' }}>◉</div>
            <div className={styles.locationDropdown}>
              <button
                className={`${styles.locationBtn} ${destCoords ? styles.locationBtnFilled : ''}`}
                onClick={() => { setDestOpen(!destOpen); setSourceOpen(false) }}
              >
                {destination || 'Select destination…'}
              </button>
              {destOpen && (
                <div className={styles.dropdownMenu}>
                  {KOCHI_PRESETS.map(p => (
                    <button
                      key={p.label}
                      className={styles.dropdownItem}
                      onClick={() => selectPreset('destination', p)}
                    >
                      {p.label}
                      <span className={styles.dropdownCoords}>
                        {p.coords[0].toFixed(3)}, {p.coords[1].toFixed(3)}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Preference selector */}
      <div className={styles.sectionLabel} style={{ marginTop: 12 }}>
        <span className={styles.sectionIcon}>▸</span> OPTIMIZATION PRIORITY
      </div>

      <div className={styles.preferenceGrid}>
        {PREFERENCES.map(pref => (
          <button
            key={pref.id}
            className={`${styles.prefCard} ${preference === pref.id ? styles.prefCardActive : ''}`}
            onClick={() => setPreference(pref.id)}
            style={{ '--pref-color': getPrefColor(pref.id) }}
          >
            <span className={styles.prefIcon}>{pref.icon}</span>
            <span className={styles.prefLabel}>{pref.label}</span>
            <span className={styles.prefDesc}>{pref.desc}</span>
          </button>
        ))}
      </div>

      {/* Search button */}
      <button
        className={`${styles.searchBtn} ${!isReady ? styles.searchBtnDisabled : ''}`}
        onClick={handleSearch}
        disabled={loading || !isReady}
      >
        {loading ? (
          <span className={styles.searchBtnLoading}>
            <span className={styles.spinner} /> Computing Routes…
          </span>
        ) : (
          <span>
            ◈ FIND OPTIMAL ROUTES
          </span>
        )}
      </button>

      {!isReady && (
        <p className={styles.serverWarning}>
          {serverStatus === 'offline' ? '⚠ Server offline' : '⟳ Server initializing…'}
        </p>
      )}
    </div>
  )
}

function getPrefColor(id) {
  const map = { fast: '#ff4444', eco: '#44bb44', cheap: '#ffaa00', transfers: '#4488ff', balanced: '#aa44ff' }
  return map[id] || '#ffffff'
}

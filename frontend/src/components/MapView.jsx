import { useEffect, useRef, useState } from 'react'
import styles from './MapView.module.css'

// Leaflet is loaded via CDN in index.html
const KOCHI_CENTER = [9.9816, 76.2999]
const KOCHI_ZOOM = 12

const TILE_URLS = {
  dark: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
  darkAttrib: '© <a href="https://carto.com/">CARTO</a> © <a href="https://openstreetmap.org">OpenStreetMap</a>',
}

export default function MapView({ routes, selectedRoute, hoveredRoute, onSelectRoute, loading }) {
  const mapContainerRef = useRef(null)
  const mapRef = useRef(null)
  const polylineRefs = useRef({})
  const markerRefs = useRef({})
  const [mapReady, setMapReady] = useState(false)

  // Initialize Leaflet map
  useEffect(() => {
    if (!mapContainerRef.current || mapRef.current) return

    const L = window.L
    if (!L) {
      console.error('Leaflet not loaded')
      return
    }

    const map = L.map(mapContainerRef.current, {
      center: KOCHI_CENTER,
      zoom: KOCHI_ZOOM,
      zoomControl: true,
      attributionControl: true,
    })

    L.tileLayer(TILE_URLS.dark, {
      attribution: TILE_URLS.darkAttrib,
      maxZoom: 19,
      subdomains: 'abcd',
    }).addTo(map)

    mapRef.current = map
    setMapReady(true)

    return () => {
      map.remove()
      mapRef.current = null
    }
  }, [])

  // Draw/update route polylines
  useEffect(() => {
    if (!mapReady || !mapRef.current) return
    const L = window.L
    const map = mapRef.current

    // Remove old polylines
    Object.values(polylineRefs.current).forEach(pl => pl.remove())
    Object.values(markerRefs.current).forEach(m => m.remove())
    polylineRefs.current = {}
    markerRefs.current = {}

    if (!routes || routes.length === 0) return

    const allCoords = []

    routes.forEach((route) => {
      if (!route.geometry || route.geometry.length < 2) return

      const latlngs = route.geometry.map(([lat, lon]) => [lat, lon])
      allCoords.push(...latlngs)

      const isSelected = selectedRoute === route.id
      const isHovered = hoveredRoute === route.id
      const isDimmed = selectedRoute !== null && !isSelected

      const weight = isSelected ? 6 : isHovered ? 5 : 3
      const opacity = isDimmed ? 0.25 : isSelected ? 0.95 : 0.7
      const dashArray = null

      const polyline = L.polyline(latlngs, {
        color: route.color,
        weight,
        opacity,
        dashArray,
        lineCap: 'round',
        lineJoin: 'round',
      })

      polyline.on('click', () => onSelectRoute(route.id))
      polyline.on('mouseover', () => {
        if (!selectedRoute || selectedRoute !== route.id) {
          polyline.setStyle({ weight: weight + 2, opacity: 0.9 })
        }
        polyline.bindTooltip(
          `<div style="font-family:monospace;font-size:11px">
            <strong style="color:${route.color}">${route.label}</strong><br/>
            ⏱ ${route.metrics.time_minutes.toFixed(0)} min &nbsp;
            📏 ${route.metrics.distance_km.toFixed(1)} km &nbsp;
            ₹ ${route.metrics.cost_inr.toFixed(0)}
          </div>`,
          { sticky: true, className: 'moro-tooltip' }
        ).openTooltip()
      })
      polyline.on('mouseout', () => {
        polyline.setStyle({ weight, opacity })
        polyline.closeTooltip()
      })

      polyline.addTo(map)
      polylineRefs.current[route.id] = polyline
    })

    // Source/dest markers for first route with geometry
    const firstRoute = routes.find(r => r.geometry?.length >= 2)
    if (firstRoute) {
      const [srcLat, srcLon] = firstRoute.geometry[0]
      const [dstLat, dstLon] = firstRoute.geometry[firstRoute.geometry.length - 1]

      const makeIcon = (color, label) => L.divIcon({
        className: '',
        html: `<div style="
          width:28px;height:28px;
          background:${color};
          border:3px solid #fff;
          border-radius:50%;
          display:flex;align-items:center;justify-content:center;
          font-family:monospace;font-size:9px;font-weight:700;
          color:#000;
          box-shadow:0 2px 8px rgba(0,0,0,0.5),0 0 12px ${color};
        ">${label}</div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14],
      })

      const srcMarker = L.marker([srcLat, srcLon], { icon: makeIcon('#00ff88', 'A') })
        .addTo(map)
        .bindPopup('<span style="font-family:monospace;font-size:11px">📍 <b>Origin</b></span>')
      const dstMarker = L.marker([dstLat, dstLon], { icon: makeIcon('#ff4466', 'B') })
        .addTo(map)
        .bindPopup('<span style="font-family:monospace;font-size:11px">🏁 <b>Destination</b></span>')

      markerRefs.current['src'] = srcMarker
      markerRefs.current['dst'] = dstMarker
    }

    // Fit bounds
    if (allCoords.length > 0) {
      const bounds = L.latLngBounds(allCoords)
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 15 })
    }
  }, [routes, mapReady])

  // Update styles on selection/hover change without redrawing
  useEffect(() => {
    if (!mapReady) return
    routes.forEach(route => {
      const pl = polylineRefs.current[route.id]
      if (!pl) return
      const isSelected = selectedRoute === route.id
      const isDimmed = selectedRoute !== null && !isSelected
      pl.setStyle({
        weight: isSelected ? 6 : 3,
        opacity: isDimmed ? 0.2 : isSelected ? 0.95 : 0.7,
      })
      if (isSelected) pl.bringToFront()
    })
  }, [selectedRoute, hoveredRoute, mapReady, routes])

  return (
    <div className={styles.mapWrapper}>
      <div ref={mapContainerRef} className={styles.map} />

      {/* Legend */}
      {routes.length > 0 && (
        <div className={styles.legend}>
          {routes.map(route => (
            <div
              key={route.id}
              className={`${styles.legendItem} ${selectedRoute === route.id ? styles.legendItemActive : ''}`}
              onClick={() => onSelectRoute(route.id)}
              style={{ '--legend-color': route.color }}
            >
              <span className={styles.legendDot} />
              <span className={styles.legendLabel}>{route.label.replace(/^[^ ]+ /, '')}</span>
            </div>
          ))}
        </div>
      )}

      {/* Map overlay text */}
      {routes.length === 0 && !loading && (
        <div className={styles.emptyOverlay}>
          <div className={styles.emptyIcon}>◈</div>
          <div className={styles.emptyTitle}>MORO ROUTE ENGINE</div>
          <div className={styles.emptySubtitle}>
            Enter origin + destination<br />to generate optimal routes
          </div>
          <div className={styles.emptyHint}>
            Powered by NSGA-II · ACO · GNN
          </div>
        </div>
      )}

      {loading && (
        <div className={styles.loadingOverlay}>
          <div className={styles.loadingRing} />
          <span className={styles.loadingMsg}>Computing routes…</span>
        </div>
      )}
    </div>
  )
}

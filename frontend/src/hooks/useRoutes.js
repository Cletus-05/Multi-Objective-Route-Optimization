/**
 * useRoutes — custom hook encapsulating route fetch state,
 * selection, hover, and history tracking.
 */
import { useState, useCallback, useRef } from 'react'
import { fetchRoutes } from '../services/api.js'

export function useRoutes() {
  const [routes, setRoutes]           = useState([])
  const [selectedRoute, setSelected]  = useState(null)
  const [hoveredRoute, setHovered]    = useState(null)
  const [loading, setLoading]         = useState(false)
  const [error, setError]             = useState(null)
  const [meta, setMeta]               = useState(null)
  const [tradeOffSummary, setSummary] = useState('')
  const [isDemoMode, setDemoMode]     = useState(false)
  const [history, setHistory]         = useState([])
  const abortRef                      = useRef(null)

  const search = useCallback(async ({ source, destination, preference }) => {
    if (abortRef.current) abortRef.current.abort()
    abortRef.current = new AbortController()

    setLoading(true)
    setError(null)
    setRoutes([])
    setSelected(null)
    setDemoMode(false)

    try {
      const data = await fetchRoutes({ source, destination, preference })
      setRoutes(data.routes)
      setSummary(data.trade_off_summary || '')
      setMeta({ time_ms: data.computation_time_ms ?? 0, count: data.routes.length })
      setDemoMode(!!data._demo)
      if (data.routes.length > 0) setSelected(data.routes[0].id)
      setHistory(prev => [
        { source, destination, preference, timestamp: Date.now(), routeCount: data.routes.length },
        ...prev.slice(0, 9),
      ])
    } catch (err) {
      if (err.name === 'CanceledError' || err.name === 'AbortError') return
      const msg = err.response?.data?.detail || err.message || 'Route computation failed'
      setError(msg)
    } finally {
      setLoading(false)
    }
  }, [])

  const selectRoute  = useCallback((id) => setSelected(prev => prev === id ? null : id), [])
  const hoverRoute   = useCallback((id) => setHovered(id), [])
  const clearRoutes  = useCallback(() => {
    setRoutes([]); setSelected(null); setHovered(null); setError(null); setMeta(null); setDemoMode(false)
  }, [])

  const activeRoute = routes.find(r => r.id === selectedRoute) ?? null

  return {
    routes, selectedRoute, hoveredRoute, activeRoute,
    loading, error, meta, tradeOffSummary, isDemoMode, history,
    search, selectRoute, hoverRoute, clearRoutes,
  }
}

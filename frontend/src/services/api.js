import { DEMO_META, DEMO_ROUTES } from '../utils/demoData.js'

import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 90000,
  headers: { 'Content-Type': 'application/json' },
})

// Request interceptor — log in dev
api.interceptors.request.use(config => {
  if (import.meta.env.DEV) {
    console.debug(`[MORO API] ${config.method?.toUpperCase()} ${config.url}`, config.data || '')
  }
  return config
})

// Response interceptor — normalize timeout errors
api.interceptors.response.use(
  res => res,
  err => {
    if (err.code === 'ECONNABORTED') {
      err.message = 'Request timed out. The optimization is taking too long.'
    }
    return Promise.reject(err)
  }
)

export async function fetchRoutes({ source, destination, preference, maxRoutes = 5 }) {
  try {
    const { data } = await api.post('/routes', {
      source,
      destination,
      preference,
      max_routes: maxRoutes,
    })
    return data
  } catch (err) {
    if (!err.response) {
      console.warn('[MORO] Backend unreachable — using demo data')
      return {
        routes: DEMO_ROUTES,
        trade_off_summary: DEMO_META.trade_off_summary,
        computation_time_ms: 0,
        _demo: true,
      }
    }
    throw err
  }
}

export async function fetchGraphStats() {
  const { data } = await api.get('/graph/stats')
  return data
}

export async function fetchPreferences() {
  const { data } = await api.get('/preferences')
  return data
}

export async function submitFeedback({ routeId, rating, preference }) {
  const { data } = await api.post('/feedback', {
    route_id: routeId,
    rating,
    preference,
  })
  return data
}

// FIXED: uses /health which is now proxied by vite to localhost:8000
// Falls back to direct URL if proxy fails
export async function checkHealth() {
  try {
    const { data } = await axios.get('/health', { timeout: 5000 })
    return data
  } catch {
    try {
      // direct fallback — works on any port
      const { data } = await axios.get('http://localhost:8000/health', { timeout: 5000 })
      return data
    } catch {
      return { status: 'offline', graph_loaded: false }
    }
  }
}

export default api

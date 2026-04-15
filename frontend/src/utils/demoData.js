/**
 * MORO Demo Data
 * Realistic mock routes for Ernakulam Junction → Vytilla Hub (Kochi)
 * Used when the backend is unavailable (demo mode).
 */

export const DEMO_ROUTES = [
  {
    id: 1,
    label: "⚡ Fastest Route",
    description: "Minimizes total travel time including waiting",
    color: "#FF4444",
    geometry: [
      [9.9816, 76.2999],
      [9.9757, 76.2908],
      [9.9669, 76.2942],
      [9.9931, 76.2917],
      [9.9886, 76.3068],
      [9.9630, 76.3249],
      [9.9414, 76.3175],
    ],
    metrics: {
      time_minutes: 24.0,
      distance_km: 8.4,
      emissions_kg: 0.748,
      transfers: 1,
      waiting_time_minutes: 6.0,
      cost_inr: 42.0,
      demand_score: 0.78,
    },
    segments: [
      { mode: "bus", from_stop: "Ernakulam Junction", to_stop: "Palarivattom", route_name: "BUS-2", duration_minutes: 14 },
      { mode: "bus", from_stop: "Palarivattom", to_stop: "Vytilla Hub", route_name: "BUS-1", duration_minutes: 10 },
    ],
    pareto_rank: 1,
    score: 0.18,
  },
  {
    id: 2,
    label: "🌿 Eco-Friendly Route",
    description: "Lowest CO₂ emissions – best for the environment",
    color: "#44BB44",
    geometry: [
      [9.9816, 76.2999],
      [9.9757, 76.2908],
      [9.9886, 76.3068],
      [9.9407, 76.3163],
      [9.9414, 76.3175],
    ],
    metrics: {
      time_minutes: 31.0,
      distance_km: 9.1,
      emissions_kg: 0.228,
      transfers: 1,
      waiting_time_minutes: 5.0,
      cost_inr: 28.0,
      demand_score: 0.82,
    },
    segments: [
      { mode: "bus", from_stop: "Ernakulam Junction", to_stop: "Palarivattom", route_name: "BUS-2", duration_minutes: 14 },
      { mode: "metro", from_stop: "Palarivattom", to_stop: "Vyttila Metro", route_name: "METRO-1", duration_minutes: 8 },
      { mode: "walk", from_stop: "Vyttila Metro", to_stop: "Vytilla Hub", route_name: "", duration_minutes: 4 },
    ],
    pareto_rank: 1,
    score: 0.22,
  },
  {
    id: 3,
    label: "💰 Cheapest Route",
    description: "Minimizes fare and travel cost",
    color: "#FFAA00",
    geometry: [
      [9.9816, 76.2999],
      [9.9669, 76.2942],
      [9.9490, 76.2979],
      [9.9319, 76.3120],
      [9.9414, 76.3175],
    ],
    metrics: {
      time_minutes: 44.0,
      distance_km: 11.2,
      emissions_kg: 0.310,
      transfers: 2,
      waiting_time_minutes: 12.0,
      cost_inr: 18.0,
      demand_score: 0.55,
    },
    segments: [
      { mode: "walk", from_stop: "Ernakulam Junction", to_stop: "Kadavanthra", route_name: "", duration_minutes: 12 },
      { mode: "bus", from_stop: "Kadavanthra", to_stop: "Thevara", route_name: "BUS-3", duration_minutes: 8 },
      { mode: "bus", from_stop: "Thevara", to_stop: "Vytilla Hub", route_name: "BUS-1", duration_minutes: 14 },
    ],
    pareto_rank: 1,
    score: 0.28,
  },
  {
    id: 4,
    label: "🔄 Least Transfers",
    description: "Fewest vehicle changes – most comfortable",
    color: "#4488FF",
    geometry: [
      [9.9816, 76.2999],
      [9.9757, 76.2908],
      [9.9669, 76.2942],
      [9.9490, 76.2979],
      [9.9414, 76.3175],
    ],
    metrics: {
      time_minutes: 38.0,
      distance_km: 10.5,
      emissions_kg: 0.935,
      transfers: 0,
      waiting_time_minutes: 8.0,
      cost_inr: 55.0,
      demand_score: 0.60,
    },
    segments: [
      { mode: "auto", from_stop: "Ernakulam Junction", to_stop: "Vytilla Hub", route_name: "Direct Auto", duration_minutes: 30 },
    ],
    pareto_rank: 2,
    score: 0.31,
  },
  {
    id: 5,
    label: "⚖️ Balanced Route",
    description: "Best overall trade-off across all objectives",
    color: "#AA44FF",
    geometry: [
      [9.9816, 76.2999],
      [9.9757, 76.2908],
      [9.9931, 76.2917],
      [9.9886, 76.3068],
      [9.9407, 76.3163],
      [9.9414, 76.3175],
    ],
    metrics: {
      time_minutes: 28.0,
      distance_km: 9.3,
      emissions_kg: 0.412,
      transfers: 1,
      waiting_time_minutes: 7.0,
      cost_inr: 32.0,
      demand_score: 0.74,
    },
    segments: [
      { mode: "bus", from_stop: "Ernakulam Junction", to_stop: "MG Road", route_name: "BUS-2", duration_minutes: 8 },
      { mode: "metro", from_stop: "MG Road", to_stop: "Vyttila Metro", route_name: "METRO-1", duration_minutes: 12 },
      { mode: "walk", from_stop: "Vyttila Metro", to_stop: "Vytilla Hub", route_name: "", duration_minutes: 4 },
    ],
    pareto_rank: 1,
    score: 0.25,
  },
]

export const DEMO_META = {
  trade_off_summary:
    "Found 5 route options (demo mode). Travel time ranges from 24 to 44 minutes. " +
    "Fares range from ₹18 to ₹55. The eco-friendly option emits only 228 g CO₂ via Metro. " +
    "The fastest route uses express bus connections via Palarivattom. " +
    "Use the route cards to compare and choose based on your priority.",
  computation_time_ms: 0,
  count: 5,
}

# MORO — Multi-Objective Route Optimization System

> **"Google Maps + Multi-Objective AI Decision Engine"**  
> Generates up to 5 Pareto-optimal routes for Kochi transit using NSGA-II, ACO, and GNN.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│  Frontend: React + Vite + Leaflet.js                            │
│  Port 5173  ──(proxy)──►  Backend: FastAPI                      │
│                            Port 8000                            │
│                             │                                   │
│                    ┌────────┴────────┐                          │
│                    │  Graph Engine   │                          │
│                    │ OSM + GTFS data │                          │
│                    └────────┬────────┘                          │
│                             │                                   │
│             ┌───────────────┼───────────────┐                   │
│          NSGA-II           ACO             GNN                  │
│       (Pareto front)  (Exploration)  (Edge weights)             │
└─────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### 1. Clone / Extract the project

```bash
cd MORO/
```

### 2. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate.bat     # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# (Optional) Add GTFS data
mkdir -p data/gtfs
# Place Kochi GTFS files (stops.txt, routes.txt, trips.txt, stop_times.txt) into data/gtfs/
# Download from: https://gtfs.kerala.gov.in/ or use synthetic data (auto-generated)

# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend will:
1. Try to download OSM data for Kochi via OSMnx (requires internet)
2. Fall back to a realistic synthetic road network if unavailable
3. Load your GTFS files or generate synthetic Kochi transit data
4. Cache the graph to `data/cache/moro_graph.pkl` for fast restarts

**Backend API Docs:** http://localhost:8000/docs

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

**App:** http://localhost:5173

---

## GTFS Data for Kochi

You can use real Kochi GTFS data for accurate results:

| Source | URL |
|--------|-----|
| Kerala GTFS | https://transitfeeds.com/l/kerala |
| OpenMobilityData | https://transitfeeds.com/ |
| KSRTC Open Data | https://www.keralartc.com |

Place extracted files in `backend/data/gtfs/`:
```
backend/data/gtfs/
├── stops.txt
├── routes.txt
├── trips.txt
├── stop_times.txt
├── agency.txt          (optional)
├── calendar.txt        (optional)
├── shapes.txt          (optional)
└── frequencies.txt     (optional)
```

If no GTFS files are found, the system auto-generates synthetic data representing Kochi's actual transit network (5 routes, 15 stops, realistic schedules).

---

## API Reference

### `POST /api/routes`

Generate optimal routes between two points.

**Request:**
```json
{
  "source": [9.9816, 76.2999],
  "destination": [9.9414, 76.3175],
  "preference": "eco",
  "max_routes": 5
}
```

**Preference options:** `fast` | `eco` | `cheap` | `transfers` | `balanced`

**Response:**
```json
{
  "routes": [
    {
      "id": 1,
      "label": "⚡ Fastest Route",
      "description": "Minimizes total travel time including waiting",
      "color": "#FF4444",
      "geometry": [[9.9816, 76.2999], [9.97, 76.295], ...],
      "metrics": {
        "time_minutes": 28.5,
        "distance_km": 12.3,
        "emissions_kg": 0.0185,
        "transfers": 1,
        "waiting_time_minutes": 7.5,
        "cost_inr": 45.0,
        "demand_score": 0.72
      },
      "segments": [...],
      "pareto_rank": 1,
      "score": 0.312
    }
  ],
  "trade_off_summary": "Found 5 route options. Travel time ranges...",
  "computation_time_ms": 340.2
}
```

### `GET /api/graph/stats`
Returns node/edge count of loaded transport graph.

### `GET /api/preferences`
Returns list of available optimization preferences.

### `GET /health`
Server health check including graph status.

---

## ML Architecture

### GNN (Graph Neural Network)
- **Type:** Edge-feature MLP with 2 hidden layers  
- **Input:** 7-dim edge features: [distance, time, emissions, cost, waiting, demand, mode_encoding]
- **Output:** Scalar learned weight per edge (0-1)
- **Purpose:** Dynamically reweight edges based on demand patterns
- **Training:** Self-supervised using demand-correlation pseudo-labels

### NSGA-II (Non-Dominated Sorting Genetic Algorithm II)
- **Population:** 40 candidate paths
- **Generations:** 25 per request
- **Objectives:** [time, distance, emissions, transfers, waiting, cost]
- **Output:** Pareto-optimal front (non-dominated solutions)
- **Crossover:** Shared-node path segment exchange
- **Mutation:** Random detour via neighboring nodes

### ACO (Ant Colony Optimization)
- **Ants:** 15 per iteration
- **Iterations:** 20 per request
- **Pheromone:** Accumulates on good routes, evaporates at rate ρ=0.1
- **Heuristic:** 1/travel_time (faster edges preferred)
- **Purpose:** Route space exploration + diversity

---

## Project Structure

```
MORO/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app + lifespan
│   │   ├── api/routes.py            # POST /routes endpoint
│   │   ├── services/
│   │   │   ├── graph_builder.py     # OSM + GTFS → NetworkX graph
│   │   │   ├── gnn_model.py         # PyTorch edge weight GNN
│   │   │   ├── optimization_nsga2.py # NSGA-II multi-obj optimization
│   │   │   ├── optimization_aco.py  # Ant Colony route exploration
│   │   │   ├── route_selector.py    # Merge + rank + label routes
│   │   │   └── feature_engineering.py # Feature computation helpers
│   │   ├── models/schemas.py        # Pydantic request/response models
│   │   └── utils/helpers.py         # Utility functions
│   ├── data/
│   │   ├── gtfs/                    # GTFS transit files (add yours here)
│   │   └── cache/                   # Auto-generated graph cache
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── App.jsx                  # Root layout + state
    │   ├── components/
    │   │   ├── Header.jsx           # Top bar with status
    │   │   ├── Controls.jsx         # Search inputs + preference selector
    │   │   ├── MapView.jsx          # Leaflet map + polyline rendering
    │   │   ├── RouteList.jsx        # Scrollable route card list
    │   │   ├── RouteCard.jsx        # Compact route summary card
    │   │   ├── MetricsPanel.jsx     # Detailed metrics + radar chart
    │   │   └── StatusBar.jsx        # Bottom status line
    │   ├── services/api.js          # Axios API client
    │   └── index.css                # Global styles + design tokens
    ├── index.html
    ├── vite.config.js
    └── package.json
```

---

## Objectives & Trade-offs

Each of the 5 generated routes optimizes a different objective:

| Route | Primary Objective | Color |
|-------|------------------|-------|
| ⚡ Fastest | Minimize travel time | Red `#FF4444` |
| 🌿 Eco-Friendly | Minimize CO₂ emissions | Green `#44BB44` |
| 💰 Cheapest | Minimize fare cost | Amber `#FFAA00` |
| 🔄 Least Transfers | Minimize vehicle changes | Blue `#4488FF` |
| ⚖️ Balanced | Pareto-optimal trade-off | Purple `#AA44FF` |

### Emission Model
```
CO₂ (kg) = distance_km × emission_factor (kg/km)

Bus:   0.089 kg/km
Metro: 0.025 kg/km  (most efficient)
Ferry: 0.120 kg/km
Auto:  0.140 kg/km
Walk:  0.000 kg/km  (zero emission)
```

---

## Configuration

### Backend `.env`
```env
GTFS_DIR=./data/gtfs        # Path to GTFS directory
CACHE_DIR=./data/cache      # Graph cache location
HOST=0.0.0.0
PORT=8000
WORKERS=1
LOG_LEVEL=info
```

### Frontend `.env`
```env
VITE_API_URL=/api           # Backend API URL (use /api for proxy)
```

---

## Performance Notes

| Component | Typical Time |
|-----------|-------------|
| Graph build (OSM, first run) | 30–120s |
| Graph load from cache | 1–3s |
| NSGA-II (40 pop, 25 gen) | 0.1–0.5s |
| ACO (15 ants, 20 iter) | 0.1–0.3s |
| GNN inference | < 50ms |
| Total API response | 200–800ms |

---

## Production Deployment

### Backend (Docker)
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

### Frontend (Build)
```bash
npm run build
# Serve dist/ with nginx or any static host
```

### Nginx reverse proxy (recommended)
```nginx
location /api/ {
    proxy_pass http://localhost:8000/api/;
}
location / {
    root /var/www/moro/dist;
    try_files $uri $uri/ /index.html;
}
```

---

## License
MIT — Built for research and educational purposes.
#   M u l t i - O b j e c t i v e - R o u t e - O p t i m i z a t i o n  
 
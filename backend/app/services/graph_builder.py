"""
MORO - Graph Builder
Loads OSM road network + GTFS transit data into a unified weighted NetworkX graph.
"""

import os
import math
import pickle
from pathlib import Path
from typing import Optional, Tuple, Dict, Any

import numpy as np
import networkx as nx
import pandas as pd
from loguru import logger

try:
    import osmnx as ox
    OSMNX_AVAILABLE = True
except ImportError:
    OSMNX_AVAILABLE = False
    logger.warning("OSMnx not available, using synthetic graph")

GTFS_DIR = Path(os.getenv("GTFS_DIR", "./data/gtfs"))
CACHE_DIR = Path(os.getenv("CACHE_DIR", "./data/cache"))
CACHE_DIR.mkdir(parents=True, exist_ok=True)

KOCHI_PLACE = "Kochi, Kerala, India"

EMISSION_FACTORS = {
    "bus": 0.089, "auto": 0.14, "walk": 0.0,
    "metro": 0.025, "ferry": 0.12, "road": 0.10, "default": 0.10,
}

FARE_PER_KM = {
    "bus": 1.0, "auto": 12.0, "walk": 0.0,
    "metro": 2.0, "ferry": 3.0, "default": 2.0,
}


def scalar(val, default=0.0):
    """
    Safely convert a value that may be a numpy array, list, or scalar
    into a plain Python float. OSMnx stores some edge attributes as
    arrays when there are parallel edges — this prevents the
    'truth value of array is ambiguous' error.
    """
    if val is None:
        return default
    if isinstance(val, (list, tuple)):
        val = val[0] if len(val) > 0 else default
    try:
        v = float(np.ravel(val)[0]) if hasattr(val, '__len__') else float(val)
        return v if not math.isnan(v) else default
    except Exception:
        return default


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


class GraphBuilder:
    def __init__(self):
        self.G: Optional[nx.MultiDiGraph] = None
        self._gtfs: Dict[str, pd.DataFrame] = {}
        self._stops_index: Dict[str, Any] = {}

    # ------------------------------------------------------------------ #
    # Public API                                                           #
    # ------------------------------------------------------------------ #

    def build(self) -> nx.MultiDiGraph:
        cache_path = CACHE_DIR / "moro_graph.pkl"
        if cache_path.exists():
            logger.info("Loading cached graph from {}", cache_path)
            with open(cache_path, "rb") as f:
                self.G = pickle.load(f)
            return self.G

        logger.info("Building unified graph (OSM + GTFS)...")
        self.G = self._build_osm_graph()
        self._load_gtfs()
        self._integrate_gtfs()
        self._enrich_edge_attributes()

        with open(cache_path, "wb") as f:
            pickle.dump(self.G, f)
        logger.success("Graph cached to {}", cache_path)
        return self.G

    def get_nearest_node(self, lat: float, lon: float) -> int:
        if self.G is None:
            raise RuntimeError("Graph not built yet")
        if OSMNX_AVAILABLE:
            try:
                return ox.distance.nearest_nodes(self.G, lon, lat)
            except Exception:
                pass
        # Fallback: brute-force nearest
        best, best_dist = None, float("inf")
        for node, data in self.G.nodes(data=True):
            d = haversine(lat, lon,
                          scalar(data.get("y"), 0),
                          scalar(data.get("x"), 0))
            if d < best_dist:
                best, best_dist = node, d
        return best

    # ------------------------------------------------------------------ #
    # OSM Graph                                                            #
    # ------------------------------------------------------------------ #

    def _build_osm_graph(self) -> nx.MultiDiGraph:
        if OSMNX_AVAILABLE:
            try:
                logger.info("Downloading OSM network for {}...", KOCHI_PLACE)
                G = ox.graph_from_place(KOCHI_PLACE, network_type="all",
                                         retain_all=False, simplify=True)
                G = ox.add_edge_speeds(G)
                G = ox.add_edge_travel_times(G)
                logger.success("OSM graph: {} nodes, {} edges",
                               G.number_of_nodes(), G.number_of_edges())
                return G
            except Exception as e:
                logger.warning("OSMnx failed ({}), using synthetic graph", e)

        return self._build_synthetic_graph()

    def _build_synthetic_graph(self) -> nx.MultiDiGraph:
        logger.info("Building synthetic Kochi road network...")
        G = nx.MultiDiGraph()
        G.graph["crs"] = "EPSG:4326"

        nodes = [
            (1,  "Ernakulam Junction", 9.9816, 76.2999),
            (2,  "MG Road",            9.9757, 76.2908),
            (3,  "Lulu Mall",          9.9630, 76.3249),
            (4,  "Vytilla Hub",        9.9414, 76.3175),
            (5,  "Edapally Junction",  10.0214, 76.3073),
            (6,  "Aluva",              10.1004, 76.3571),
            (7,  "Kakkanad",           10.0103, 76.3497),
            (8,  "Fort Kochi",         9.9657, 76.2424),
            (9,  "Mattancherry",       9.9577, 76.2580),
            (10, "Willingdon Island",  9.9617, 76.2747),
            (11, "Kalamassery",        10.0539, 76.3225),
            (12, "Thrikkakara",        10.0275, 76.3405),
            (13, "Palarivattom",       9.9886, 76.3068),
            (14, "Vyttila Metro",      9.9407, 76.3163),
            (15, "Maradu",             9.9319, 76.3120),
            (16, "Tripunithura",       9.9452, 76.3494),
            (17, "Thevara",            9.9490, 76.2979),
            (18, "Kadavanthra",        9.9669, 76.2942),
            (19, "Kaloor",             9.9931, 76.2917),
            (20, "Angamaly",           10.1961, 76.3888),
        ]
        for nid, name, lat, lon in nodes:
            G.add_node(nid, y=lat, x=lon, name=name, osmid=nid)

        edges = [
            (1,2,900,30),(2,1,900,30),(2,18,700,25),(18,2,700,25),
            (18,19,1200,35),(19,18,1200,35),(19,13,900,30),(13,19,900,30),
            (13,7,4000,50),(7,13,4000,50),(7,12,2800,45),(12,7,2800,45),
            (12,5,2500,50),(5,12,2500,50),(5,11,4000,60),(11,5,4000,60),
            (11,6,5500,60),(6,11,5500,60),(6,20,12000,80),(20,6,12000,80),
            (1,17,1500,25),(17,1,1500,25),(17,15,1800,30),(15,17,1800,30),
            (15,14,600,20),(14,15,600,20),(14,4,300,20),(4,14,300,20),
            (4,16,4800,50),(16,4,4800,50),(4,3,3200,40),(3,4,3200,40),
            (3,7,3500,45),(7,3,3500,45),(1,10,2000,25),(10,1,2000,25),
            (10,9,1200,20),(9,10,1200,20),(9,8,1500,20),(8,9,1500,20),
            (2,17,2200,25),(17,2,2200,25),
        ]
        for u, v, length, speed in edges:
            tt = (length / 1000) / speed * 60
            G.add_edge(u, v, key=0, length=float(length),
                       speed_kph=float(speed), travel_time=float(tt),
                       mode="road")

        logger.success("Synthetic graph: {} nodes, {} edges",
                       G.number_of_nodes(), G.number_of_edges())
        return G

    # ------------------------------------------------------------------ #
    # GTFS Loading                                                         #
    # ------------------------------------------------------------------ #

    def _load_gtfs(self):
        if not GTFS_DIR.exists():
            logger.warning("GTFS dir not found; using synthetic data")
            self._create_synthetic_gtfs()
            return

        required = ["stops.txt", "routes.txt", "trips.txt", "stop_times.txt"]
        missing = [f for f in required if not (GTFS_DIR / f).exists()]
        if missing:
            logger.warning("Missing GTFS files {}; using synthetic data", missing)
            self._create_synthetic_gtfs()
            return

        try:
            self._gtfs["stops"]      = pd.read_csv(GTFS_DIR / "stops.txt")
            self._gtfs["routes"]     = pd.read_csv(GTFS_DIR / "routes.txt")
            self._gtfs["trips"]      = pd.read_csv(GTFS_DIR / "trips.txt")
            self._gtfs["stop_times"] = pd.read_csv(GTFS_DIR / "stop_times.txt")
            if (GTFS_DIR / "frequencies.txt").exists():
                self._gtfs["frequencies"] = pd.read_csv(GTFS_DIR / "frequencies.txt")
            logger.success("GTFS loaded: {} stops, {} routes",
                           len(self._gtfs["stops"]), len(self._gtfs["routes"]))
        except Exception as e:
            logger.warning("GTFS parse error ({}); using synthetic data", e)
            self._create_synthetic_gtfs()

    def _create_synthetic_gtfs(self):
        stops_data = [
            {"stop_id": "S1",  "stop_name": "Ernakulam Junction", "stop_lat": 9.9816,  "stop_lon": 76.2999, "node_id": 1},
            {"stop_id": "S2",  "stop_name": "MG Road",            "stop_lat": 9.9757,  "stop_lon": 76.2908, "node_id": 2},
            {"stop_id": "S3",  "stop_name": "Lulu Mall",          "stop_lat": 9.9630,  "stop_lon": 76.3249, "node_id": 3},
            {"stop_id": "S4",  "stop_name": "Vytilla Hub",        "stop_lat": 9.9414,  "stop_lon": 76.3175, "node_id": 4},
            {"stop_id": "S5",  "stop_name": "Edapally",           "stop_lat": 10.0214, "stop_lon": 76.3073, "node_id": 5},
            {"stop_id": "S6",  "stop_name": "Aluva",              "stop_lat": 10.1004, "stop_lon": 76.3571, "node_id": 6},
            {"stop_id": "S7",  "stop_name": "Kakkanad",           "stop_lat": 10.0103, "stop_lon": 76.3497, "node_id": 7},
            {"stop_id": "S11", "stop_name": "Kalamassery",        "stop_lat": 10.0539, "stop_lon": 76.3225, "node_id": 11},
            {"stop_id": "S13", "stop_name": "Palarivattom",       "stop_lat": 9.9886,  "stop_lon": 76.3068, "node_id": 13},
            {"stop_id": "S14", "stop_name": "Vyttila Metro",      "stop_lat": 9.9407,  "stop_lon": 76.3163, "node_id": 14},
        ]
        routes_data = [
            {"route_id": "R1", "route_short_name": "BUS-1",   "route_long_name": "Aluva-Vytilla",       "route_type": 3},
            {"route_id": "R2", "route_short_name": "BUS-2",   "route_long_name": "Ernakulam-Kakkanad",  "route_type": 3},
            {"route_id": "R3", "route_short_name": "METRO-1", "route_long_name": "Kochi Metro Line 1",  "route_type": 1},
        ]
        trips_data, stop_times_data, tc = [], [], 1
        route_stops = {
            "R1": ["S6","S11","S5","S13","S7","S4"],
            "R2": ["S1","S2","S13","S7"],
            "R3": ["S6","S11","S5","S13","S14","S4"],
        }
        headways = {"R1": 20, "R2": 15, "R3": 10}
        for route_id, stop_seq in route_stops.items():
            for dep_offset in range(0, 720, headways[route_id]):
                tid = f"T{tc}"
                trips_data.append({"trip_id": tid, "route_id": route_id, "service_id": "WD"})
                cur = 6 * 60 + dep_offset
                for seq, sid in enumerate(stop_seq):
                    arr = cur + seq * 8
                    dep = arr + 1
                    stop_times_data.append({
                        "trip_id": tid, "stop_id": sid,
                        "stop_sequence": seq,
                        "arrival_time":   f"{arr//60:02d}:{arr%60:02d}:00",
                        "departure_time": f"{dep//60:02d}:{dep%60:02d}:00",
                    })
                    cur = dep
                tc += 1
        self._gtfs["stops"]      = pd.DataFrame(stops_data)
        self._gtfs["routes"]     = pd.DataFrame(routes_data)
        self._gtfs["trips"]      = pd.DataFrame(trips_data)
        self._gtfs["stop_times"] = pd.DataFrame(stop_times_data)
        logger.info("Synthetic GTFS created")

    # ------------------------------------------------------------------ #
    # GTFS → Graph Integration                                             #
    # ------------------------------------------------------------------ #

    def _integrate_gtfs(self):
        stops      = self._gtfs["stops"]
        routes_df  = self._gtfs["routes"]
        trips      = self._gtfs["trips"]
        stop_times = self._gtfs["stop_times"]

        stop_to_node = {}
        for _, stop in stops.iterrows():
            if "node_id" in stop.index and not pd.isna(stop.get("node_id")):
                node_id = int(stop["node_id"])
                if not self.G.has_node(node_id):
                    self.G.add_node(node_id,
                                    y=float(stop["stop_lat"]),
                                    x=float(stop["stop_lon"]),
                                    name=str(stop["stop_name"]))
                stop_to_node[str(stop["stop_id"])] = node_id
            else:
                try:
                    node_id = self.get_nearest_node(
                        float(stop["stop_lat"]), float(stop["stop_lon"]))
                    stop_to_node[str(stop["stop_id"])] = node_id
                except Exception:
                    pass

        self._stops_index = stop_to_node

        trip_route = dict(zip(trips["trip_id"].astype(str),
                              trips["route_id"].astype(str)))

        route_type_map = {3: "bus", 1: "metro", 4: "ferry", 2: "rail", 0: "tram"}
        route_mode = {}
        for _, row in routes_df.iterrows():
            rt = int(row.get("route_type", 3)) if not pd.isna(row.get("route_type", 3)) else 3
            route_mode[str(row["route_id"])] = route_type_map.get(rt, "bus")

        pair_stats = {}
        for trip_id, group in stop_times.groupby("trip_id"):
            group = group.sort_values("stop_sequence")
            route_id = trip_route.get(str(trip_id), "unknown")
            mode     = route_mode.get(route_id, "bus")
            stops_list = group["stop_id"].astype(str).tolist()
            dep_times  = group["departure_time"].tolist()

            for i in range(len(stops_list) - 1):
                u_node = stop_to_node.get(stops_list[i])
                v_node = stop_to_node.get(stops_list[i + 1])
                if u_node is None or v_node is None:
                    continue
                key = (u_node, v_node, route_id)
                t1 = self._parse_time(dep_times[i])
                t2 = self._parse_time(dep_times[i + 1])
                travel_min = max(1.0, t2 - t1)
                if key not in pair_stats:
                    pair_stats[key] = {"times": [], "mode": mode, "route_id": route_id}
                pair_stats[key]["times"].append(travel_min)

        for (u, v, route_id), stats in pair_stats.items():
            avg_time = float(np.mean(stats["times"]))
            mode     = stats["mode"]
            u_data   = self.G.nodes[u] if self.G.has_node(u) else {}
            v_data   = self.G.nodes[v] if self.G.has_node(v) else {}
            dist     = haversine(
                scalar(u_data.get("y"), 0), scalar(u_data.get("x"), 0),
                scalar(v_data.get("y"), 0), scalar(v_data.get("x"), 0))

            route_trips = trips[trips["route_id"].astype(str) == route_id]
            headway = max(5.0, 720.0 / len(route_trips)) if len(route_trips) > 1 else 15.0
            waiting = headway / 2

            self.G.add_edge(u, v,
                            key=route_id,
                            length=float(dist * 1000),
                            travel_time=float(avg_time),
                            mode=mode,
                            route_id=route_id,
                            waiting_time=float(waiting),
                            speed_kph=float((dist / avg_time * 60) if avg_time > 0 else 20))

        logger.info("Integrated {} GTFS transit edges", len(pair_stats))

    def _parse_time(self, time_str: str) -> float:
        try:
            parts = str(time_str).split(":")
            return int(parts[0]) * 60 + int(parts[1])
        except Exception:
            return 0.0

    # ------------------------------------------------------------------ #
    # Edge Attribute Enrichment                                            #
    # ------------------------------------------------------------------ #

    def _enrich_edge_attributes(self):
        """
        Add emissions, cost, demand to every edge.
        Uses scalar() on all edge attribute reads to handle OSMnx
        storing values as lists/arrays for parallel edges.
        """
        for u, v, key, data in self.G.edges(keys=True, data=True):
            mode     = str(data.get("mode", "road"))
            length_m = scalar(data.get("length"), 0.0)
            dist_km  = length_m / 1000.0

            # ── Travel time ────────────────────────────────────────────
            tt = scalar(data.get("travel_time"), None)
            if tt is None or tt <= 0:
                speed = scalar(data.get("speed_kph"), 30.0)
                if speed <= 0:
                    speed = 30.0
                tt = (dist_km / speed * 60.0) if dist_km > 0 else 1.0
            data["travel_time"] = float(tt)

            # ── Emissions ──────────────────────────────────────────────
            ef = EMISSION_FACTORS.get(mode, EMISSION_FACTORS["default"])
            data["emissions"] = float(dist_km * ef)

            # ── Cost ───────────────────────────────────────────────────
            fare = FARE_PER_KM.get(mode, FARE_PER_KM["default"])
            data["cost"] = 0.0 if mode == "walk" else float(max(5.0, dist_km * fare))

            # ── Waiting time ───────────────────────────────────────────
            wt = scalar(data.get("waiting_time"), None)
            data["waiting_time"] = float(wt) if wt is not None else 0.0

            # ── Demand score ───────────────────────────────────────────
            hub_nodes = {1, 4, 5, 6, 7, 14}
            demand = 0.7 if (u in hub_nodes or v in hub_nodes) else 0.3
            if mode in ("metro", "ferry"):
                demand = min(1.0, demand + 0.2)
            data["demand"] = float(demand)

            # ── GNN feature vector ─────────────────────────────────────
            mode_enc = {"walk": 0, "bus": 1, "metro": 2,
                        "ferry": 3, "auto": 4, "road": 5}.get(mode, 5)
            data["feature_vector"] = np.array([
                dist_km,
                data["travel_time"],
                data["emissions"],
                data["cost"],
                data["waiting_time"],
                data["demand"],
                float(mode_enc),
            ], dtype=np.float32)

        logger.info("Edge attributes enriched (emissions, cost, demand)")

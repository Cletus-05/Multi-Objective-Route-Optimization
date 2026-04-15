"""
MORO - Route Selector

Merges NSGA-II (Pareto front) + ACO (exploration) results,
deduplicates, labels, and ranks routes by user preference.

Fixed for real Kochi OSM graph (17332 nodes, 69423 edges):
  - Robust geometry extraction from OSM node attributes
  - Safe segment extraction with missing-name fallback
  - Relaxed deduplication to always return max_routes
  - Normalization guard for uniform objective distributions
"""

from __future__ import annotations

import math
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass

import numpy as np
import networkx as nx
from loguru import logger

from app.services.optimization_nsga2 import Individual, evaluate_path
from app.services.optimization_aco import AntPath


# ── Preference weight vectors ──────────────────────────────────────────
# Weights order: [time, distance, emissions, transfers, waiting, cost]
PREFERENCE_PROFILES: Dict[str, np.ndarray] = {
    "fast":      np.array([0.50, 0.15, 0.05, 0.10, 0.15, 0.05]),
    "eco":       np.array([0.10, 0.15, 0.50, 0.05, 0.05, 0.15]),
    "cheap":     np.array([0.10, 0.05, 0.05, 0.10, 0.10, 0.60]),
    "transfers": np.array([0.20, 0.05, 0.05, 0.55, 0.10, 0.05]),
    "balanced":  np.array([0.20, 0.15, 0.20, 0.15, 0.15, 0.15]),
}

ROUTE_ARCHETYPES = [
    {
        "label": "⚡ Fastest Route",
        "description": "Minimizes total travel time including waiting",
        "color": "#FF4444",
        "weights": np.array([0.60, 0.05, 0.05, 0.10, 0.15, 0.05]),
    },
    {
        "label": "🌿 Eco-Friendly Route",
        "description": "Lowest CO₂ emissions – best for the environment",
        "color": "#44BB44",
        "weights": np.array([0.05, 0.10, 0.60, 0.05, 0.05, 0.15]),
    },
    {
        "label": "💰 Cheapest Route",
        "description": "Minimizes fare and travel cost",
        "color": "#FFAA00",
        "weights": np.array([0.10, 0.05, 0.05, 0.05, 0.05, 0.70]),
    },
    {
        "label": "🔄 Least Transfers",
        "description": "Fewest vehicle changes – most comfortable",
        "color": "#4488FF",
        "weights": np.array([0.15, 0.05, 0.05, 0.60, 0.10, 0.05]),
    },
    {
        "label": "⚖️ Balanced Route",
        "description": "Best overall trade-off across all objectives",
        "color": "#AA44FF",
        "weights": np.array([0.20, 0.15, 0.20, 0.15, 0.15, 0.15]),
    },
]

PREFERENCE_ARCHETYPE_MAP = {
    "fast": 0, "eco": 1, "cheap": 2, "transfers": 3, "balanced": 4
}


@dataclass
class CandidateRoute:
    path: List[int]
    objectives: np.ndarray   # [time, dist, em, transfers, wait, cost]
    source_algorithm: str    # "nsga2" | "aco"
    pareto_rank: int = 1


class RouteSelector:
    """
    Combines NSGA-II + ACO candidates and assigns each of the 5 archetypes
    to the best-scoring candidate for that objective profile.
    """

    def __init__(self, G: nx.MultiDiGraph):
        self.G = G

    # ------------------------------------------------------------------ #
    # Public API                                                           #
    # ------------------------------------------------------------------ #

    def select(
        self,
        nsga2_individuals: List[Individual],
        aco_paths: List[AntPath],
        preference: str = "balanced",
        max_routes: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Returns list of route dicts with geometry + metrics, ready for API.
        Always attempts to return max_routes results.
        """
        candidates = self._collect_candidates(nsga2_individuals, aco_paths)

        if not candidates:
            logger.warning("No valid candidates — returning empty route list")
            return []

        logger.debug("RouteSelector: {} total candidates", len(candidates))

        obj_matrix = np.array([c.objectives for c in candidates])
        obj_norm   = self._normalize_objectives(obj_matrix)

        archetypes = self._ordered_archetypes(preference, max_routes)
        selected_routes: List[Dict[str, Any]] = []
        used_path_keys: set = set()

        for archetype in archetypes:
            candidate, score = self._best_for_archetype(
                archetype["weights"], candidates, obj_norm, used_path_keys
            )
            if candidate is None:
                logger.warning("No candidate found for archetype: {}", archetype["label"])
                continue

            used_path_keys.add(self._path_key(candidate.path))
            geometry = self._path_to_geometry(candidate.path)

            if len(geometry) < 2:
                logger.warning(
                    "Archetype '{}': geometry too short ({} points), skipping",
                    archetype["label"], len(geometry)
                )
                continue

            obj = candidate.objectives
            route = {
                "id":          len(selected_routes) + 1,
                "label":       archetype["label"],
                "description": archetype["description"],
                "color":       archetype["color"],
                "geometry":    geometry,
                "metrics": {
                    "time_minutes":         round(float(obj[0]), 1),
                    "distance_km":          round(float(obj[1]), 2),
                    "emissions_kg":         round(float(obj[2]), 4),
                    "transfers":            int(obj[3]),
                    "waiting_time_minutes": round(float(obj[4]), 1),
                    "cost_inr":             round(float(obj[5]), 2),
                    "demand_score":         round(self._compute_demand(candidate.path), 2),
                },
                "segments":    self._extract_segments(candidate.path),
                "pareto_rank": candidate.pareto_rank,
                "score":       round(score, 4),
            }
            selected_routes.append(route)

            if len(selected_routes) >= max_routes:
                break

        logger.info("RouteSelector: returning {} routes", len(selected_routes))
        return selected_routes

    # ------------------------------------------------------------------ #
    # Candidate collection                                                 #
    # ------------------------------------------------------------------ #

    def _collect_candidates(
        self,
        nsga2_individuals: List[Individual],
        aco_paths: List[AntPath],
    ) -> List[CandidateRoute]:
        candidates: List[CandidateRoute] = []

        for ind in nsga2_individuals:
            if (
                ind.objectives is not None
                and ind.objectives[0] < 1e8
                and len(ind.path) >= 2
            ):
                candidates.append(CandidateRoute(
                    path=ind.path,
                    objectives=ind.objectives.copy(),
                    source_algorithm="nsga2",
                    pareto_rank=ind.rank,
                ))

        for ant in aco_paths:
            if ant.time < 1e8 and len(ant.path) >= 2:
                candidates.append(CandidateRoute(
                    path=ant.path,
                    objectives=np.array([
                        ant.time, ant.distance, ant.emissions,
                        ant.transfers, ant.waiting, ant.fare
                    ], dtype=float),
                    source_algorithm="aco",
                    pareto_rank=2,
                ))

        return candidates

    # ------------------------------------------------------------------ #
    # Normalization                                                        #
    # ------------------------------------------------------------------ #

    def _normalize_objectives(self, obj_matrix: np.ndarray) -> np.ndarray:
        """
        Min-max normalize each objective column to [0, 1].
        Guard against zero range (all candidates identical on an objective).
        """
        obj_min   = obj_matrix.min(axis=0)
        obj_max   = obj_matrix.max(axis=0)
        obj_range = obj_max - obj_min
        # Where range is zero, division would give NaN — set to 1 so result is 0
        obj_range[obj_range < 1e-9] = 1.0
        return (obj_matrix - obj_min) / obj_range

    # ------------------------------------------------------------------ #
    # Archetype ordering                                                   #
    # ------------------------------------------------------------------ #

    def _ordered_archetypes(self, preference: str, max_routes: int) -> List[Dict]:
        archetypes    = ROUTE_ARCHETYPES[:max_routes]
        preferred_idx = PREFERENCE_ARCHETYPE_MAP.get(preference, 4)
        preferred_idx = min(preferred_idx, len(archetypes) - 1)
        return (
            [archetypes[preferred_idx]]
            + [a for i, a in enumerate(archetypes) if i != preferred_idx]
        )

    # ------------------------------------------------------------------ #
    # Archetype scoring                                                    #
    # ------------------------------------------------------------------ #

    def _best_for_archetype(
        self,
        weights: np.ndarray,
        candidates: List[CandidateRoute],
        obj_norm: np.ndarray,
        used_path_keys: set,
    ):
        """
        Returns (best_candidate, best_score).
        Pass 1: prefer unused paths.
        Pass 2: allow reuse if nothing unique is available.
        """
        best_score, best_candidate = float("inf"), None

        # Pass 1 — unique paths only
        for i, cand in enumerate(candidates):
            if self._path_key(cand.path) in used_path_keys:
                continue
            score = float(obj_norm[i] @ weights)
            if score < best_score:
                best_score, best_candidate = score, cand

        # Pass 2 — relax uniqueness
        if best_candidate is None:
            best_score = float("inf")
            for i, cand in enumerate(candidates):
                score = float(obj_norm[i] @ weights)
                if score < best_score:
                    best_score, best_candidate = score, cand

        return best_candidate, best_score

    # ------------------------------------------------------------------ #
    # Geometry extraction                                                  #
    # ------------------------------------------------------------------ #

    def _path_to_geometry(self, path: List[int]) -> List[List[float]]:
        """
        Convert node path → [[lat, lon], ...].
        Handles OSMnx graphs (y=lat, x=lon) and custom attribute names.
        Filters out nodes outside the Kochi bounding box.
        """
        coords = []
        for node in path:
            if not self.G.has_node(node):
                continue
            data = self.G.nodes[node]

            # OSMnx convention: y = latitude, x = longitude
            lat = data.get("y") or data.get("lat") or data.get("latitude")
            lon = data.get("x") or data.get("lon") or data.get("longitude")

            if lat is None or lon is None:
                continue

            lat, lon = float(lat), float(lon)

            # Sanity check: must be within Kerala/Kochi bounding box
            if not (8.0 < lat < 12.0 and 75.0 < lon < 78.0):
                continue

            coords.append([round(lat, 6), round(lon, 6)])

        return coords

    # ------------------------------------------------------------------ #
    # Demand score                                                         #
    # ------------------------------------------------------------------ #

    def _compute_demand(self, path: List[int]) -> float:
        """Average demand score along path edges."""
        demands = []
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            if not self.G.has_edge(u, v):
                continue
            edges = self.G[u][v]
            best  = min(edges.values(), key=lambda d: d.get("travel_time", 1e9))
            demands.append(float(best.get("demand", 0.3)))
        return float(np.mean(demands)) if demands else 0.3

    # ------------------------------------------------------------------ #
    # Segment extraction                                                   #
    # ------------------------------------------------------------------ #

    def _extract_segments(self, path: List[int]) -> List[Dict[str, Any]]:
        """
        Group consecutive same-mode edges into journey segments.
        Safe for OSM graphs where most nodes have no 'name' attribute.
        """
        if len(path) < 2:
            return []

        segments: List[Dict[str, Any]] = []
        current_mode:   Optional[str]  = None
        seg_start_node: int            = path[0]
        seg_time:       float          = 0.0
        seg_route_name: str            = ""

        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]

            if not self.G.has_edge(u, v):
                continue

            edges = self.G[u][v]
            best  = min(edges.values(), key=lambda d: d.get("travel_time", 1e9))

            mode       = best.get("mode", "road")
            route_name = str(best.get("route_id", best.get("name", "")))
            seg_time  += float(best.get("travel_time", 1.0))

            if current_mode is None:
                current_mode   = mode
                seg_route_name = route_name

            is_last = (i == len(path) - 2)

            if mode != current_mode or is_last:
                flush_end = v if (is_last and mode == current_mode) else u
                segments.append({
                    "mode":             current_mode,
                    "from_stop":        self._node_name(seg_start_node),
                    "to_stop":          self._node_name(flush_end),
                    "route_name":       seg_route_name,
                    "duration_minutes": round(seg_time, 1),
                })
                current_mode   = mode
                seg_start_node = u
                seg_route_name = route_name
                seg_time       = float(best.get("travel_time", 1.0))

        return segments

    def _node_name(self, node_id: int) -> str:
        """
        Get a human-readable label for a node.
        OSM nodes rarely have names — falls back to coordinates.
        """
        if not self.G.has_node(node_id):
            return f"Node {node_id}"

        data = self.G.nodes[node_id]

        for attr in ("name", "stop_name", "ref", "street_name"):
            val = data.get(attr)
            if val and str(val).strip():
                return str(val).strip()

        lat = data.get("y") or data.get("lat")
        lon = data.get("x") or data.get("lon")
        if lat is not None and lon is not None:
            return f"{float(lat):.4f}, {float(lon):.4f}"

        return f"Node {node_id}"

    # ------------------------------------------------------------------ #
    # Path fingerprint                                                     #
    # ------------------------------------------------------------------ #

    def _path_key(self, path: List[int]) -> str:
        """Fingerprint for deduplication — uses first 4 + last 4 nodes."""
        if len(path) <= 8:
            return str(path)
        return f"{path[:4]}...{path[-4:]}"


# ── Module-level helpers ───────────────────────────────────────────────

def generate_trade_off_summary(routes: List[Dict[str, Any]]) -> str:
    """Generate a natural-language summary of route trade-offs."""
    if not routes:
        return "No routes found."

    times     = [r["metrics"]["time_minutes"] for r in routes]
    costs     = [r["metrics"]["cost_inr"]     for r in routes]
    emissions = [r["metrics"]["emissions_kg"] for r in routes]

    return (
        f"Found {len(routes)} route options. "
        f"Travel time ranges from {min(times):.0f} to {max(times):.0f} minutes. "
        f"Fares range from ₹{min(costs):.0f} to ₹{max(costs):.0f}. "
        f"The eco-friendly option emits only {min(emissions):.3f} kg CO₂. "
        "Use the route cards to compare and choose based on your priority."
    )

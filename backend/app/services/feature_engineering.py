"""
MORO - Feature Engineering

Derives additional features from raw graph data for GNN training
and optimization scoring.
"""

from __future__ import annotations

import math
from typing import List, Dict, Any, Tuple, Optional

import numpy as np
import networkx as nx


def compute_node_centrality(G: nx.MultiDiGraph, sample_size: int = 200) -> Dict[int, float]:
    """
    Approximates betweenness centrality for a subset of nodes.
    Full computation is O(VE) — too slow for large graphs.
    """
    nodes = list(G.nodes())
    if len(nodes) <= sample_size:
        return nx.betweenness_centrality(G, weight="travel_time", normalized=True)
    
    # Approximate using random subset
    sample = np.random.choice(nodes, size=sample_size, replace=False).tolist()
    centrality = nx.betweenness_centrality_subset(
        G, sources=sample, targets=sample, weight="travel_time", normalized=True
    )
    return centrality


def compute_edge_features(G: nx.MultiDiGraph, centrality: Dict[int, float]) -> None:
    """Enrich edges with centrality-based features."""
    for u, v, key, data in G.edges(keys=True, data=True):
        c_u = centrality.get(u, 0.0)
        c_v = centrality.get(v, 0.0)
        data["centrality_score"] = (c_u + c_v) / 2

        # Update feature vector
        fv = data.get("feature_vector")
        if fv is not None and len(fv) >= 7:
            # Append centrality as 8th feature (GNN can use 8 dims)
            pass  # Keep 7-dim for now


def normalize_objectives(objectives: np.ndarray, bounds: Optional[np.ndarray] = None) -> np.ndarray:
    """Min-max normalize a 6-dim objective vector."""
    if bounds is None:
        return objectives
    lo, hi = bounds[0], bounds[1]
    return np.clip((objectives - lo) / (hi - lo + 1e-9), 0, 1)


def preference_weight_vector(preference: str) -> np.ndarray:
    """Return normalized weight vector for a named preference."""
    from app.services.route_selector import PREFERENCE_PROFILES
    weights = PREFERENCE_PROFILES.get(preference, PREFERENCE_PROFILES["balanced"])
    return weights / weights.sum()


def demand_from_frequency(trips_per_hour: float) -> float:
    """
    Convert service frequency to a normalized demand score.
    Higher frequency → higher demand.
    """
    if trips_per_hour <= 0:
        return 0.1
    return min(1.0, trips_per_hour / 6.0)  # 6 trips/hour = max score


def co2_emissions(distance_km: float, mode: str) -> float:
    """CO₂ = distance × emission factor (kg)."""
    factors = {
        "bus": 0.089, "auto": 0.14, "walk": 0.0,
        "metro": 0.025, "ferry": 0.12, "road": 0.12, "default": 0.10
    }
    return distance_km * factors.get(mode, factors["default"])


def fare_estimate(distance_km: float, mode: str, n_transfers: int = 0) -> float:
    """Estimate fare in INR."""
    per_km = {"bus": 1.0, "auto": 12.0, "walk": 0.0, "metro": 2.0, "ferry": 3.0}
    base = {"bus": 5.0, "auto": 30.0, "walk": 0.0, "metro": 10.0, "ferry": 10.0}
    km_rate = per_km.get(mode, 2.0)
    base_fare = base.get(mode, 5.0)
    return max(0, base_fare + distance_km * km_rate + n_transfers * 5)

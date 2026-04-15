#!/usr/bin/env python3
"""
MORO — Graph + Optimization Unit Tests
Run from backend/:
    python -m pytest tests/ -v
or directly:
    python tests/test_core.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np


# ── Graph Builder ──────────────────────────────────────────────────────

def test_synthetic_graph_builds():
    from app.services.graph_builder import GraphBuilder
    builder = GraphBuilder()
    # Force synthetic (skip OSMnx download)
    G = builder._build_synthetic_graph()
    assert G.number_of_nodes() >= 15, "Expected ≥15 nodes"
    assert G.number_of_edges() >= 30, "Expected ≥30 edges"
    # Every node has coordinates
    for _, data in G.nodes(data=True):
        assert "y" in data and "x" in data, "Node missing lat/lon"
    print("✓ Synthetic graph builds correctly")


def test_gtfs_synthetic_creates_data():
    from app.services.graph_builder import GraphBuilder
    builder = GraphBuilder()
    builder._create_synthetic_gtfs()
    assert "stops" in builder._gtfs
    assert "routes" in builder._gtfs
    assert "trips" in builder._gtfs
    assert "stop_times" in builder._gtfs
    assert len(builder._gtfs["stops"]) >= 10
    assert len(builder._gtfs["routes"]) >= 5
    print("✓ Synthetic GTFS creates valid data")


def test_haversine():
    from app.services.graph_builder import haversine
    # Ernakulam to Vytilla ≈ 8.5 km
    d = haversine(9.9816, 76.2999, 9.9414, 76.3175)
    assert 5 < d < 15, f"Unexpected distance: {d}"
    print(f"✓ Haversine: Ernakulam→Vytilla = {d:.2f} km")


# ── Optimization ───────────────────────────────────────────────────────

def test_nsga2_finds_routes():
    from app.services.graph_builder import GraphBuilder
    from app.services.optimization_nsga2 import NSGA2Router

    builder = GraphBuilder()
    G = builder._build_synthetic_graph()
    builder.G = G
    builder._create_synthetic_gtfs()
    builder._integrate_gtfs()
    builder._enrich_edge_attributes()

    nsga2 = NSGA2Router(G, pop_size=20, generations=10)
    results = nsga2.run(1, 4, max_routes=5)

    assert len(results) >= 1, "NSGA-II returned no routes"
    for ind in results:
        assert len(ind.path) >= 2, "Route too short"
        assert ind.objectives[0] < 1e8, "Invalid time objective"
    print(f"✓ NSGA-II found {len(results)} Pareto-optimal routes")


def test_aco_finds_routes():
    from app.services.graph_builder import GraphBuilder
    from app.services.optimization_aco import ACORouter

    builder = GraphBuilder()
    G = builder._build_synthetic_graph()
    builder.G = G
    builder._create_synthetic_gtfs()
    builder._integrate_gtfs()
    builder._enrich_edge_attributes()

    aco = ACORouter(G, n_ants=10, n_iterations=10)
    results = aco.run(1, 6, max_routes=5)

    assert len(results) >= 1, "ACO returned no paths"
    for path in results:
        assert path.time < 1e8, "Invalid path time"
    print(f"✓ ACO found {len(results)} diverse paths")


def test_route_selector_labels_routes():
    from app.services.graph_builder import GraphBuilder
    from app.services.optimization_nsga2 import NSGA2Router
    from app.services.optimization_aco import ACORouter
    from app.services.route_selector import RouteSelector

    builder = GraphBuilder()
    G = builder._build_synthetic_graph()
    builder.G = G
    builder._create_synthetic_gtfs()
    builder._integrate_gtfs()
    builder._enrich_edge_attributes()

    nsga2 = NSGA2Router(G, pop_size=20, generations=10)
    aco = ACORouter(G, n_ants=10, n_iterations=10)
    individuals = nsga2.run(1, 7, max_routes=5)
    ant_paths = aco.run(1, 7, max_routes=5)

    selector = RouteSelector(G)
    routes = selector.select(individuals, ant_paths, preference="balanced", max_routes=5)

    assert len(routes) >= 1, "No routes selected"
    for r in routes:
        assert "label" in r
        assert "color" in r
        assert "geometry" in r
        assert len(r["geometry"]) >= 2
        assert "metrics" in r
        m = r["metrics"]
        assert m["time_minutes"] >= 0
        assert m["distance_km"] >= 0
    print(f"✓ RouteSelector labeled {len(routes)} routes correctly")


# ── GNN ────────────────────────────────────────────────────────────────

def test_gnn_initializes():
    from app.services.graph_builder import GraphBuilder
    from app.services.gnn_model import GNNEdgeWeightModel

    builder = GraphBuilder()
    G = builder._build_synthetic_graph()
    builder.G = G
    builder._enrich_edge_attributes()

    gnn = GNNEdgeWeightModel(input_dim=7, hidden_dim=32, output_dim=1)
    gnn.initialize_weights(G)

    weights = [d.get("gnn_weight") for _, _, d in G.edges(data=True)]
    assert all(w is not None for w in weights), "Some edges missing GNN weight"
    assert all(0 <= w <= 1 for w in weights), "GNN weights out of [0,1] range"
    print(f"✓ GNN assigned weights to {len(weights)} edges (range: "
          f"{min(weights):.3f}–{max(weights):.3f})")


# ── Runner ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    tests = [
        test_haversine,
        test_synthetic_graph_builds,
        test_gtfs_synthetic_creates_data,
        test_nsga2_finds_routes,
        test_aco_finds_routes,
        test_route_selector_labels_routes,
        test_gnn_initializes,
    ]

    passed = failed = 0
    print("\n\033[1m══ MORO Unit Tests ══\033[0m\n")
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"\033[91m✗ {test.__name__}: {e}\033[0m")
            import traceback; traceback.print_exc()
            failed += 1

    print(f"\n\033[1m{'─'*35}\033[0m")
    if failed == 0:
        print(f"\033[92m\033[1m  ALL {passed} TESTS PASSED ✓\033[0m\n")
    else:
        print(f"\033[91m\033[1m  {failed} FAILED / {passed} PASSED\033[0m\n")
    sys.exit(0 if failed == 0 else 1)

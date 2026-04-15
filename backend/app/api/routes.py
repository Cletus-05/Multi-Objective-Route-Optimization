"""
MORO - API Routes
"""

import time
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from loguru import logger

from app.models.schemas import RouteRequest, RoutesResponse, RouteResponse, RouteMetrics, ErrorResponse
from app.services.optimization_nsga2 import NSGA2Router
from app.services.optimization_aco import ACORouter
from app.services.route_selector import RouteSelector, generate_trade_off_summary, PREFERENCE_PROFILES

router = APIRouter()


def get_app_state():
    """Dependency to access global app state."""
    from app.main import app_state
    return app_state


@router.post(
    "/routes",
    response_model=RoutesResponse,
    summary="Generate multi-objective optimal routes",
    description="Uses NSGA-II + ACO + GNN to find up to 5 Pareto-optimal routes",
)
async def get_routes(
    request: RouteRequest,
    state: dict = Depends(get_app_state),
):
    start_time = time.time()

    G = state.get("graph")
    if G is None:
        raise HTTPException(status_code=503, detail="Graph not loaded. Server is initializing.")

    graph_builder = state.get("graph_builder")
    gnn = state.get("gnn")

    try:
        # 1. Find nearest graph nodes to source/destination
        src_lat, src_lon = request.source
        dst_lat, dst_lon = request.destination

        source_node = graph_builder.get_nearest_node(src_lat, src_lon)
        dest_node = graph_builder.get_nearest_node(dst_lat, dst_lon)

        logger.info("Route request: {} → {} | preference={} | src_node={} dst_node={}",
                    request.source, request.destination, request.preference, source_node, dest_node)

        if source_node == dest_node:
            raise HTTPException(status_code=400, detail="Source and destination are the same location.")

        # 2. Apply GNN-updated edge weights if available
        if gnn:
            gnn.initialize_weights(G)

        # 3. Preference weight vector
        pref_weights = PREFERENCE_PROFILES.get(request.preference.value, PREFERENCE_PROFILES["balanced"])

        # 4. Run NSGA-II
        nsga2 = NSGA2Router(G, pop_size=40, generations=25)
        nsga2_individuals = nsga2.run(source_node, dest_node, max_routes=request.max_routes)

        # 5. Run ACO
        aco = ACORouter(G, n_ants=15, n_iterations=20)
        aco_paths = aco.run(source_node, dest_node, preference_weights=pref_weights, max_routes=request.max_routes)

        logger.info("NSGA-II found {} routes, ACO found {} routes",
                    len(nsga2_individuals), len(aco_paths))

        # 6. Select and merge
        selector = RouteSelector(G)
        selected = selector.select(
            nsga2_individuals, aco_paths,
            preference=request.preference.value,
            max_routes=request.max_routes,
        )

        if not selected:
            raise HTTPException(status_code=404, detail="No routes found between the specified locations.")

        # 7. Build response
        routes = []
        for r in selected:
            metrics = RouteMetrics(**r["metrics"])
            routes.append(RouteResponse(
                id=r["id"],
                label=r["label"],
                description=r["description"],
                color=r["color"],
                geometry=r["geometry"],
                metrics=metrics,
                segments=r.get("segments", []),
                pareto_rank=r.get("pareto_rank", 1),
                score=r.get("score", 0.0),
            ))

        trade_off_summary = generate_trade_off_summary(selected)
        elapsed_ms = (time.time() - start_time) * 1000

        logger.success("Returned {} routes in {:.0f}ms", len(routes), elapsed_ms)

        return RoutesResponse(
            routes=routes,
            trade_off_summary=trade_off_summary,
            computation_time_ms=round(elapsed_ms, 1),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Route computation error: {}", e)
        raise HTTPException(status_code=500, detail=f"Route computation failed: {str(e)}")


@router.get("/graph/stats", summary="Get graph statistics")
async def graph_stats(state: dict = Depends(get_app_state)):
    G = state.get("graph")
    if G is None:
        return {"status": "not_loaded"}
    return {
        "nodes": G.number_of_nodes(),
        "edges": G.number_of_edges(),
        "status": "ready",
    }


class FeedbackRequest(BaseModel):
    route_id: int
    rating: int = Field(ge=1, le=5, description="User rating 1-5")
    preference: str = "balanced"


@router.post("/feedback", summary="Submit route feedback to update GNN")
async def submit_feedback(
    req: FeedbackRequest,
    state: dict = Depends(get_app_state),
):
    """
    Accepts user feedback on a route.
    Uses the rating to fine-tune GNN edge weights via online learning.
    """
    G = state.get("graph")
    gnn = state.get("gnn")

    if G is None or gnn is None:
        raise HTTPException(status_code=503, detail="System not ready")

    # Simulate feedback signal: high rating → reinforce edge weights
    reward = (req.rating - 3) / 2.0   # [-1, 1]
    feedback_signal = {f"route_{req.route_id}": reward}

    try:
        gnn.update_weights(G, feedback_signal)
        return {"status": "ok", "message": f"GNN updated with rating {req.rating}/5"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/preferences", summary="List available preferences")
async def list_preferences():
    return {
        "preferences": [
            {"id": "fast", "label": "Fastest", "description": "Minimize total travel time"},
            {"id": "eco", "label": "Eco-Friendly", "description": "Minimize CO₂ emissions"},
            {"id": "cheap", "label": "Cheapest", "description": "Minimize fare and cost"},
            {"id": "transfers", "label": "Least Transfers", "description": "Minimize vehicle changes"},
            {"id": "balanced", "label": "Balanced", "description": "Optimal trade-off across all objectives"},
        ]
    }

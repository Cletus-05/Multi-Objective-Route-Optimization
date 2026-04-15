"""
MORO - Multi-Objective Route Optimization System
FastAPI Application Entry Point
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger
import sys

from app.api.routes import router
from app.services.graph_builder import GraphBuilder
from app.services.gnn_model import GNNEdgeWeightModel

# Configure logging
logger.remove()
logger.add(sys.stdout, colorize=True, format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}")

# Global state for loaded graph
app_state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize system resources on startup."""
    logger.info("🚀 MORO System Starting...")
    
    try:
        # Build unified graph from OSM + GTFS
        builder = GraphBuilder()
        graph = builder.build()
        app_state["graph"] = graph
        app_state["graph_builder"] = builder
        
        # Initialize & pre-warm GNN model
        gnn = GNNEdgeWeightModel(input_dim=7, hidden_dim=64, output_dim=1)
        gnn.initialize_weights(graph)
        app_state["gnn"] = gnn
        
        logger.success("✅ Graph loaded: {} nodes, {} edges", 
                       graph.number_of_nodes(), graph.number_of_edges())
        logger.success("✅ GNN model initialized")
        
    except Exception as e:
        logger.error(f"Startup error: {e}")
        # Continue with fallback mode
        app_state["graph"] = None
        app_state["gnn"] = None

    yield

    logger.info("👋 MORO shutting down...")
    app_state.clear()


app = FastAPI(
    title="MORO - Multi-Objective Route Optimization",
    description="Intelligent route recommendation using NSGA-II, ACO, and GNN",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure specifically in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")


@app.get("/health")
async def health():
    graph = app_state.get("graph")
    return {
        "status": "healthy",
        "graph_loaded": graph is not None,
        "nodes": graph.number_of_nodes() if graph else 0,
        "edges": graph.number_of_edges() if graph else 0,
    }

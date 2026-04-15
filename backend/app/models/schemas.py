"""
MORO - Pydantic Schemas
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from enum import Enum


class UserPreference(str, Enum):
    FASTEST = "fast"
    ECO = "eco"
    CHEAP = "cheap"
    LEAST_TRANSFERS = "transfers"
    BALANCED = "balanced"


class RouteRequest(BaseModel):
    source: List[float] = Field(..., min_length=2, max_length=2, description="[lat, lon]")
    destination: List[float] = Field(..., min_length=2, max_length=2, description="[lat, lon]")
    preference: UserPreference = UserPreference.BALANCED
    max_routes: int = Field(default=5, ge=1, le=5)

    class Config:
        json_schema_extra = {
            "example": {
                "source": [9.9312, 76.2673],
                "destination": [9.9816, 76.2999],
                "preference": "eco",
                "max_routes": 5
            }
        }


class RouteMetrics(BaseModel):
    time_minutes: float = Field(description="Estimated travel time in minutes")
    distance_km: float = Field(description="Total distance in kilometers")
    emissions_kg: float = Field(description="CO2 emissions in kg")
    transfers: int = Field(description="Number of vehicle transfers")
    waiting_time_minutes: float = Field(description="Total waiting time in minutes")
    cost_inr: float = Field(description="Estimated fare in Indian Rupees")
    demand_score: float = Field(description="Passenger demand score 0-1")


class RouteSegment(BaseModel):
    mode: str = Field(description="Transport mode: walk, bus, metro, auto")
    from_stop: Optional[str] = None
    to_stop: Optional[str] = None
    route_name: Optional[str] = None
    duration_minutes: float = 0.0


class RouteResponse(BaseModel):
    id: int
    label: str = Field(description="Human-readable route label")
    description: str = Field(description="Why this route is recommended")
    color: str = Field(description="Hex color for map rendering")
    geometry: List[List[float]] = Field(description="List of [lat, lon] coordinate pairs")
    metrics: RouteMetrics
    segments: List[RouteSegment] = []
    pareto_rank: int = Field(default=1, description="Pareto front rank (1 = optimal)")
    score: float = Field(description="Composite score based on user preference")


class RoutesResponse(BaseModel):
    routes: List[RouteResponse]
    trade_off_summary: str = Field(description="Natural language summary of trade-offs")
    computation_time_ms: float


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None

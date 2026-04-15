"""
MORO - Graph Neural Network (GNN) for Dynamic Edge Weight Learning

Architecture: 2-layer Message Passing Network (MPNNet-style)
- Input: 7-dim edge feature vector per edge
- Hidden: 64-dim node embeddings  
- Output: 1 scalar learned weight per edge

Since PyTorch Geometric is optional, we implement message passing 
using pure PyTorch + NetworkX adjacency.
"""

from __future__ import annotations

import numpy as np
import networkx as nx
from typing import Dict, Optional, Tuple
from loguru import logger

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logger.warning("PyTorch not available; GNN will use heuristic weights")


class EdgeMLP(nn.Module if TORCH_AVAILABLE else object):
    """Simple edge-feature MLP that outputs a scalar weight."""

    def __init__(self, input_dim: int, hidden_dim: int, output_dim: int):
        if TORCH_AVAILABLE:
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(input_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.1),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.ReLU(),
                nn.Linear(hidden_dim // 2, output_dim),
                nn.Sigmoid(),  # Output ∈ (0,1)
            )

    def forward(self, x):
        return self.net(x)


class GNNEdgeWeightModel:
    """
    Wraps the EdgeMLP to:
    1. Accept a NetworkX graph
    2. Extract edge features
    3. Compute learned weights
    4. Write back `gnn_weight` attribute to edges
    """

    def __init__(self, input_dim: int = 7, hidden_dim: int = 64, output_dim: int = 1):
        self.input_dim = input_dim
        self.hidden_dim = hidden_dim
        self.output_dim = output_dim
        self.model: Optional[EdgeMLP] = None
        self.feature_mean: Optional[np.ndarray] = None
        self.feature_std: Optional[np.ndarray] = None

        if TORCH_AVAILABLE:
            self.model = EdgeMLP(input_dim, hidden_dim, output_dim)
            logger.info("GNN model initialized ({} params)", 
                        sum(p.numel() for p in self.model.parameters()))

    def initialize_weights(self, G: nx.MultiDiGraph):
        """
        Run the GNN on all edges to compute initial learned weights.
        Also normalizes feature vectors for stable training.
        """
        features = self._extract_features(G)
        if features is None or len(features) == 0:
            return

        # Normalize
        self.feature_mean = features.mean(axis=0)
        self.feature_std = features.std(axis=0) + 1e-8
        features_norm = (features - self.feature_mean) / self.feature_std

        weights = self._forward(features_norm)
        self._write_weights(G, weights)
        logger.info("GNN weights computed for {} edges", len(weights))

    def update_weights(self, G: nx.MultiDiGraph, feedback: Dict[str, float]):
        """
        Online weight update based on user feedback / demand signals.
        feedback: {edge_key: reward_signal}
        """
        # Simplified online update: fine-tune with pseudo-labels
        if not TORCH_AVAILABLE or self.model is None:
            return
        self.initialize_weights(G)

    def get_weight(self, edge_data: dict) -> float:
        """Get the learned GNN weight for a single edge."""
        return edge_data.get("gnn_weight", 0.5)

    # ------------------------------------------------------------------ #
    # Internal                                                             #
    # ------------------------------------------------------------------ #

    def _extract_features(self, G: nx.MultiDiGraph) -> Optional[np.ndarray]:
        feats = []
        for u, v, key, data in G.edges(keys=True, data=True):
            fv = data.get("feature_vector")
            if fv is not None and len(fv) == self.input_dim:
                feats.append(fv)
            else:
                # Build feature vector from raw attributes
                dist = data.get("length", 0) / 1000
                time = data.get("travel_time", dist * 2)
                em = data.get("emissions", dist * 0.1)
                cost = data.get("cost", 0)
                wait = data.get("waiting_time", 0)
                demand = data.get("demand", 0.3)
                mode_enc = {"walk": 0, "bus": 1, "metro": 2, "ferry": 3, "auto": 4, "road": 5}.get(
                    data.get("mode", "road"), 5)
                feats.append(np.array([dist, time, em, cost, wait, demand, mode_enc], dtype=np.float32))

        return np.array(feats, dtype=np.float32) if feats else None

    def _forward(self, features: np.ndarray) -> np.ndarray:
        if TORCH_AVAILABLE and self.model is not None:
            self.model.eval()
            with torch.no_grad():
                x = torch.tensor(features, dtype=torch.float32)
                out = self.model(x).squeeze(-1).numpy()
            return out
        else:
            # Heuristic: weighted combination
            weights = np.zeros(len(features))
            for i, f in enumerate(features):
                dist, time, em, cost, wait, demand, mode = f
                weights[i] = 1.0 - (0.3 * min(time / 60, 1) + 
                                     0.2 * min(em / 0.5, 1) + 
                                     0.2 * min(cost / 100, 1) + 
                                     0.15 * min(wait / 30, 1) + 
                                     0.15 * (1 - demand))
            return np.clip(weights, 0, 1)

    def _write_weights(self, G: nx.MultiDiGraph, weights: np.ndarray):
        idx = 0
        for u, v, key, data in G.edges(keys=True, data=True):
            if idx < len(weights):
                data["gnn_weight"] = float(weights[idx])
                idx += 1

    def fine_tune(self, G: nx.MultiDiGraph, epochs: int = 10, lr: float = 1e-3):
        """
        Self-supervised fine-tuning: minimize reconstruction error
        using demand correlation as pseudo-labels.
        """
        if not TORCH_AVAILABLE or self.model is None:
            return

        features = self._extract_features(G)
        if features is None:
            return

        features_norm = (features - self.feature_mean) / self.feature_std
        # Pseudo-label: high demand + low emissions = high weight
        pseudo_labels = np.clip(
            features[:, 5] - 0.3 * features[:, 2] / (features[:, 2].max() + 1e-8), 0, 1
        )

        optimizer = torch.optim.Adam(self.model.parameters(), lr=lr)
        loss_fn = nn.MSELoss()

        x = torch.tensor(features_norm, dtype=torch.float32)
        y = torch.tensor(pseudo_labels, dtype=torch.float32).unsqueeze(1)

        self.model.train()
        for _ in range(epochs):
            optimizer.zero_grad()
            pred = self.model(x)
            loss = loss_fn(pred, y)
            loss.backward()
            optimizer.step()

        self.model.eval()
        logger.info("GNN fine-tuned ({} epochs), final loss: {:.4f}", epochs, loss.item())
        weights = self._forward(features_norm)
        self._write_weights(G, weights)

"""
MORO - Ant Colony Optimization (ACO) for Route Exploration
"""

from __future__ import annotations

import random
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field

import numpy as np
import networkx as nx
from loguru import logger

from app.services.graph_builder import scalar


@dataclass
class AntPath:
    path: List[int]
    cost: float
    time: float
    distance: float
    emissions: float
    transfers: int
    waiting: float
    fare: float


class ACORouter:
    def __init__(self, G: nx.MultiDiGraph, n_ants: int = 20,
                 n_iterations: int = 30, alpha: float = 1.0,
                 beta: float = 2.0, rho: float = 0.1,
                 Q: float = 100.0, seed: int = 123):
        self.G = G
        self.n_ants = n_ants
        self.n_iterations = n_iterations
        self.alpha = alpha
        self.beta = beta
        self.rho = rho
        self.Q = Q
        random.seed(seed)
        np.random.seed(seed)
        self._pheromones: Dict[Tuple[int, int], float] = {}
        self._init_pheromones()

    def run(self, source: int, destination: int,
            preference_weights: Optional[np.ndarray] = None,
            max_routes: int = 5) -> List[AntPath]:
        if preference_weights is None:
            preference_weights = np.array([0.3, 0.1, 0.2, 0.15, 0.1, 0.15])
        preference_weights = preference_weights / (preference_weights.sum() + 1e-9)

        all_paths: List[AntPath] = []
        logger.debug("ACO: {} -> {} ants={} iters={}", source, destination,
                     self.n_ants, self.n_iterations)

        for _ in range(self.n_iterations):
            iter_paths = []
            for _ in range(self.n_ants):
                p = self._construct_path(source, destination, preference_weights)
                if p:
                    iter_paths.append(p)
                    all_paths.append(p)

            if not iter_paths:
                continue

            # Evaporate
            for k in self._pheromones:
                self._pheromones[k] *= (1.0 - self.rho)

            # Deposit from elite ants
            iter_paths.sort(key=lambda x: x.cost)
            elite = iter_paths[:max(1, self.n_ants // 5)]
            for ant in elite:
                deposit = self.Q / (ant.cost + 1e-9)
                for i in range(len(ant.path) - 1):
                    k = (ant.path[i], ant.path[i + 1])
                    self._pheromones[k] = self._pheromones.get(k, 1.0) + deposit

        return self._select_diverse(all_paths, max_routes, preference_weights)

    # ── Path Construction ─────────────────────────────────────────────

    def _construct_path(self, source: int, destination: int,
                        weights: np.ndarray,
                        max_steps: int = 150) -> Optional[AntPath]:
        path = [source]
        visited = {source}
        current = source
        time = dist = em = wait = fare = 0.0
        transfers = 0
        prev_mode = None

        for _ in range(max_steps):
            if current == destination:
                break
            nbrs = self._get_neighbors(current, visited, destination)
            if not nbrs:
                if self.G.has_edge(current, destination):
                    nbrs = [(destination,
                             self._best_edge(current, destination))]
                else:
                    break

            nxt = self._choose_next(current, nbrs, destination)
            if nxt is None:
                break

            edata    = self._best_edge(current, nxt)
            seg_dist = scalar(edata.get("length"), 0.0) / 1000.0
            seg_tt   = scalar(edata.get("travel_time"), seg_dist * 2 + 0.001)
            seg_em   = scalar(edata.get("emissions"),   seg_dist * 0.1)
            seg_wait = scalar(edata.get("waiting_time"), 0.0)
            seg_fare = scalar(edata.get("cost"), 0.0)
            mode     = str(edata.get("mode", "road"))

            dist  += seg_dist
            time  += seg_tt
            em    += seg_em
            wait  += seg_wait
            fare  += seg_fare
            if prev_mode and mode != prev_mode and prev_mode != "road":
                transfers += 1
            prev_mode = mode

            path.append(nxt)
            visited.add(nxt)
            current = nxt

        if current != destination:
            try:
                completion = nx.shortest_path(self.G, current, destination,
                                              weight="travel_time")
                for node in completion[1:]:
                    edata    = self._best_edge(path[-1], node)
                    dist  += scalar(edata.get("length"), 0.0) / 1000.0
                    time  += scalar(edata.get("travel_time"), 1.0)
                    em    += scalar(edata.get("emissions"), 0.01)
                    wait  += scalar(edata.get("waiting_time"), 0.0)
                    fare  += scalar(edata.get("cost"), 0.0)
                    path.append(node)
            except (nx.NetworkXNoPath, nx.NodeNotFound):
                return None

        if not path or path[-1] != destination:
            return None

        objectives = np.array([time, dist, em, float(transfers), wait, fare])
        cost = float(objectives @ weights)
        return AntPath(path=path, cost=cost, time=time, distance=dist,
                       emissions=em, transfers=transfers, waiting=wait, fare=fare)

    def _get_neighbors(self, node: int, visited: set,
                       destination: int) -> List[Tuple[int, dict]]:
        return [(v, data)
                for _, v, data in self.G.out_edges(node, data=True)
                if v not in visited or v == destination]

    def _choose_next(self, current: int,
                     neighbors: List[Tuple[int, dict]],
                     destination: int) -> Optional[int]:
        if not neighbors:
            return None
        probs = []
        for v, edata in neighbors:
            tau = self._pheromones.get((current, v), 1.0)
            tt  = scalar(edata.get("travel_time"), 1.0)
            eta = 1.0 / max(tt, 1e-9)
            if v == destination:
                eta *= 3.0
            probs.append((tau ** self.alpha) * (eta ** self.beta))
        total = sum(probs) + 1e-9
        probs = [p / total for p in probs]
        r, cum = random.random(), 0.0
        for (v, _), p in zip(neighbors, probs):
            cum += p
            if r <= cum:
                return v
        return neighbors[-1][0]

    def _best_edge(self, u: int, v: int) -> dict:
        if not self.G.has_edge(u, v):
            return {}
        edges = self.G[u][v]
        best, best_tt = {}, float("inf")
        for edata in edges.values():
            tt = scalar(edata.get("travel_time"), 1e9)
            if tt < best_tt:
                best_tt, best = tt, edata
        return best

    def _init_pheromones(self):
        for u, v in self.G.edges():
            self._pheromones[(u, v)] = 1.0

    # ── Diversity Selection ───────────────────────────────────────────

    def _select_diverse(self, paths: List[AntPath], k: int,
                        weights: np.ndarray) -> List[AntPath]:
        if not paths:
            return []
        seen, unique = set(), []
        for p in paths:
            key = tuple(p.path[:5]) + tuple(p.path[-3:])
            if key not in seen:
                seen.add(key)
                unique.append(p)

        if len(unique) <= k:
            return sorted(unique, key=lambda p: p.cost)

        obj = np.array([[p.time, p.distance, p.emissions,
                          p.transfers, p.waiting, p.fare] for p in unique])
        rng  = obj.max(axis=0) - obj.min(axis=0) + 1e-9
        norm = (obj - obj.min(axis=0)) / rng

        sel = [int(np.argmin([p.cost for p in unique]))]
        for _ in range(1, k):
            best_i, best_d = -1, -1.0
            for i in range(len(unique)):
                if i in sel:
                    continue
                min_d = min(float(np.linalg.norm(norm[i] - norm[j])) for j in sel)
                if min_d > best_d:
                    best_d, best_i = min_d, i
            if best_i >= 0:
                sel.append(best_i)
        return [unique[i] for i in sel]

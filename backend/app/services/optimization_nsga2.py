"""
MORO - NSGA-II Multi-Objective Route Optimization
"""

from __future__ import annotations

import random
from typing import List, Optional
from dataclasses import dataclass, field

import numpy as np
import networkx as nx
from loguru import logger

from app.services.graph_builder import scalar


@dataclass(eq=False)
class Individual:
    """A candidate route solution."""
    path: List[int]
    objectives: np.ndarray = field(default_factory=lambda: np.zeros(6))
    rank: int = 0
    crowding_distance: float = 0.0
    dominated_by: int = 0
    dominates: List[int] = field(default_factory=list)

    def __lt__(self, other: "Individual") -> bool:
        if self.rank != other.rank:
            return self.rank < other.rank
        return self.crowding_distance > other.crowding_distance


def _best_edge_data(G: nx.MultiDiGraph, u: int, v: int) -> dict:
    """Return the best (lowest travel_time) edge dict between u and v."""
    edges = G[u][v]
    best = None
    best_tt = float("inf")
    for edata in edges.values():
        tt = scalar(edata.get("travel_time"), 1e9)
        if tt < best_tt:
            best_tt = tt
            best = edata
    return best or {}


def evaluate_path(G: nx.MultiDiGraph, path: List[int]) -> np.ndarray:
    """Compute all 6 objectives for a path. Uses scalar() on all edge reads."""
    BAD = np.array([1e9, 1e9, 1e9, 100.0, 1e9, 1e9])
    time_min = dist_km = emissions = waiting = cost = 0.0
    transfers = 0
    prev_mode = None

    for i in range(len(path) - 1):
        u, v = path[i], path[i + 1]
        if not G.has_node(u) or not G.has_node(v):
            return BAD
        if not G.has_edge(u, v):
            return BAD

        d        = _best_edge_data(G, u, v)
        seg_dist = scalar(d.get("length"), 0.0) / 1000.0
        seg_tt   = scalar(d.get("travel_time"), seg_dist * 2 + 0.001)
        seg_em   = scalar(d.get("emissions"),  seg_dist * 0.1)
        seg_wait = scalar(d.get("waiting_time"), 0.0)
        seg_cost = scalar(d.get("cost"), 0.0)
        mode     = str(d.get("mode", "road"))

        dist_km   += seg_dist
        time_min  += seg_tt
        emissions += seg_em
        waiting   += seg_wait
        cost      += seg_cost

        if prev_mode is not None and mode != prev_mode and prev_mode != "road":
            transfers += 1
        prev_mode = mode

    return np.array([time_min, dist_km, emissions, float(transfers), waiting, cost])


class NSGA2Router:
    def __init__(self, G: nx.MultiDiGraph, pop_size: int = 40,
                 generations: int = 30, mutation_rate: float = 0.3, seed: int = 42):
        self.G = G
        self.pop_size = pop_size
        self.generations = generations
        self.mutation_rate = mutation_rate
        random.seed(seed)
        np.random.seed(seed)
        self._nodes = list(G.nodes())

    def run(self, source: int, destination: int, max_routes: int = 5) -> List[Individual]:
        if source == destination:
            return []
        logger.debug("NSGA-II: {} -> {} pop={} gen={}", source, destination,
                     self.pop_size, self.generations)

        population = self._initialize_population(source, destination)
        if not population:
            logger.warning("NSGA-II: could not initialize population")
            return []

        for _ in range(self.generations):
            offspring  = self._create_offspring(population, source, destination)
            combined   = population + offspring
            population = self._select_next_generation(combined)

        pareto = [ind for ind in population if ind.rank == 1]
        if not pareto:
            pareto = sorted(population, key=lambda x: x.rank)

        diverse = self._select_diverse(pareto, max_routes)
        logger.debug("NSGA-II: {} Pareto routes found", len(diverse))
        return diverse[:max_routes]

    # ── Initialization ────────────────────────────────────────────────

    def _initialize_population(self, src: int, dst: int) -> List[Individual]:
        pop = []
        for weight in ["travel_time", "length", None]:
            try:
                path = (nx.shortest_path(self.G, src, dst, weight=weight)
                        if weight else nx.shortest_path(self.G, src, dst))
                ind = Individual(path=path,
                                 objectives=evaluate_path(self.G, path))
                if ind.objectives[0] < 1e8:
                    pop.append(ind)
            except (nx.NetworkXNoPath, nx.NodeNotFound, Exception):
                pass

        attempts = 0
        while len(pop) < self.pop_size and attempts < self.pop_size * 10:
            attempts += 1
            path = self._random_path(src, dst)
            if path and len(path) >= 2:
                ind = Individual(path=path,
                                 objectives=evaluate_path(self.G, path))
                if ind.objectives[0] < 1e8:
                    pop.append(ind)
        return pop

    def _random_path(self, src: int, dst: int) -> Optional[List[int]]:
        try:
            n_wp = random.randint(0, 2)
            if n_wp == 0:
                return nx.shortest_path(self.G, src, dst, weight="travel_time")
            waypoints = random.sample(
                [n for n in self._nodes if n != src and n != dst],
                min(n_wp, max(1, len(self._nodes) - 2)))
            full = [src]
            for wp in waypoints:
                try:
                    seg = nx.shortest_path(self.G, full[-1], wp, weight="travel_time")
                    full.extend(seg[1:])
                except (nx.NetworkXNoPath, nx.NodeNotFound):
                    pass
            seg = nx.shortest_path(self.G, full[-1], dst, weight="travel_time")
            full.extend(seg[1:])
            return full
        except (nx.NetworkXNoPath, nx.NodeNotFound, Exception):
            return None

    # ── Genetic Operators ─────────────────────────────────────────────

    def _create_offspring(self, pop: List[Individual], src: int, dst: int) -> List[Individual]:
        offspring = []
        for _ in range(len(pop) // 2):
            p1, p2 = random.sample(pop, 2)
            child = self._crossover(p1.path, p2.path)
            if random.random() < self.mutation_rate:
                child = self._mutate(child, src, dst)
            if child and len(child) >= 2:
                obj = evaluate_path(self.G, child)
                if obj[0] < 1e8:
                    offspring.append(Individual(path=child, objectives=obj))
        return offspring

    def _crossover(self, p1: List[int], p2: List[int]) -> List[int]:
        shared = set(p1[1:-1]) & set(p2[1:-1])
        if not shared:
            return p1[:]
        pivot = random.choice(list(shared))
        return p1[:p1.index(pivot)] + p2[p2.index(pivot):]

    def _mutate(self, path: List[int], src: int, dst: int) -> List[int]:
        if len(path) < 3:
            return path[:]
        idx = random.randint(1, len(path) - 2)
        u, v = path[idx - 1], path[idx + 1]
        try:
            nbrs = list(self.G.neighbors(u))
            if not nbrs:
                return path[:]
            detour = random.choice(nbrs)
            s1 = nx.shortest_path(self.G, u, detour, weight="travel_time")
            s2 = nx.shortest_path(self.G, detour, v, weight="travel_time")
            return path[:idx] + s1[1:] + s2[1:] + path[idx + 1:]
        except (nx.NetworkXNoPath, nx.NodeNotFound, Exception):
            return path[:]

    # ── Non-Dominated Sorting ─────────────────────────────────────────

    def _select_next_generation(self, combined: List[Individual]) -> List[Individual]:
        fronts = self._fast_non_dominated_sort(combined)
        next_gen: List[Individual] = []
        for front in fronts:
            if len(next_gen) + len(front) <= self.pop_size:
                next_gen.extend(front)
            else:
                remaining = self.pop_size - len(next_gen)
                self._crowding_distance_assignment(front)
                front.sort(reverse=True, key=lambda x: x.crowding_distance)
                next_gen.extend(front[:remaining])
                break
        return next_gen

    def _fast_non_dominated_sort(self, pop: List[Individual]) -> List[List[Individual]]:
        for ind in pop:
            ind.dominated_by = 0
            ind.dominates = []
        fronts: List[List[Individual]] = [[]]
        for i, p in enumerate(pop):
            for j, q in enumerate(pop):
                if i == j:
                    continue
                if self._dominates(p.objectives, q.objectives):
                    p.dominates.append(j)
                elif self._dominates(q.objectives, p.objectives):
                    p.dominated_by += 1
            if p.dominated_by == 0:
                p.rank = 1
                fronts[0].append(p)
        cur = 0
        while fronts[cur]:
            nxt: List[Individual] = []
            for p in fronts[cur]:
                for j in p.dominates:
                    q = pop[j]
                    q.dominated_by -= 1
                    if q.dominated_by == 0:
                        q.rank = cur + 2
                        nxt.append(q)
            fronts.append(nxt)
            cur += 1
        return [f for f in fronts if f]

    def _dominates(self, a: np.ndarray, b: np.ndarray) -> bool:
        return bool(np.all(a <= b)) and bool(np.any(a < b))

    def _crowding_distance_assignment(self, front: List[Individual]):
        n = len(front)
        if n == 0:
            return
        for ind in front:
            ind.crowding_distance = 0.0
        for obj_idx in range(6):
            front.sort(key=lambda x: float(x.objectives[obj_idx]))
            front[0].crowding_distance  = float("inf")
            front[-1].crowding_distance = float("inf")
            obj_range = float(front[-1].objectives[obj_idx] - front[0].objectives[obj_idx]) + 1e-9
            for i in range(1, n - 1):
                front[i].crowding_distance += (
                    float(front[i+1].objectives[obj_idx]) -
                    float(front[i-1].objectives[obj_idx])
                ) / obj_range

    def _select_diverse(self, candidates: List[Individual], k: int) -> List[Individual]:
        if len(candidates) <= k:
            return candidates

        selected = [candidates[0]]
        selected_ids = {id(candidates[0])}  # use object identity instead of equality

        for _ in range(1, k):
            best_candidate = None
            best_min_dist = -1.0

            for c in candidates:
                if id(c) in selected_ids:   # ← FIXED: use id() not 'in'
                    continue
            min_dist = min(
                np.linalg.norm(c.objectives - s.objectives)
                for s in selected
            )
            if min_dist > best_min_dist:
                best_min_dist = min_dist
                best_candidate = c

            if best_candidate is None:
                break
            selected.append(best_candidate)
            selected_ids.add(id(best_candidate))

        return selected

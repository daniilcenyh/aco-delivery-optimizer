"""Modified Ant Colony Optimization for the Orienteering Problem."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import numpy as np

from app.config import Settings, get_settings

DEPOT_INDEX = 0
MANDATORY_PENALTY = -1e9


@dataclass
class OptimizationResult:
    """Internal optimization result."""

    sequence: list[int]
    total_time: float
    total_priority: int
    visited_orders: list[int]
    mandatory_fulfilled: list[int]
    optional_visited: list[int]
    fitness: float
    iterations: int
    execution_time_ms: float


class AntColonyOptimizer:
    """
    ACO solver for orienteering with time limit, mandatory and optional orders.

    Implements formulas from Chapter 2:
    - Transition probability with priority factor (Section 2.5.1)
    - Satiation (time budget) check (Section 2.5.2)
    - Global pheromone update (Section 2.5.4)
    """

    def __init__(
        self,
        travel_matrix: np.ndarray,
        service_times: np.ndarray,
        priorities: np.ndarray,
        mandatory: np.ndarray,
        time_limit: float,
        order_id_map: list[int] | None = None,
        settings: Settings | None = None,
        rng: np.random.Generator | None = None,
    ) -> None:
        self.C = np.asarray(travel_matrix, dtype=np.float64)
        self.S = np.asarray(service_times, dtype=np.float64)
        self.P = np.asarray(priorities, dtype=np.float64)
        self.mandatory = np.asarray(mandatory, dtype=bool)
        self.time_limit = float(time_limit)
        self.settings = settings or get_settings()
        self.rng = rng or np.random.default_rng()

        self.n_nodes = self.C.shape[0]
        if self.C.shape != (self.n_nodes, self.n_nodes):
            raise ValueError("travel_matrix must be square")
        if len(self.S) != self.n_nodes or len(self.P) != self.n_nodes:
            raise ValueError("service_times and priorities length must match matrix size")
        if len(self.mandatory) != self.n_nodes:
            raise ValueError("mandatory length must match matrix size")

        # Map internal index -> external order id (depot uses id 0)
        self.order_id_map = order_id_map or list(range(self.n_nodes))

        self.alpha = self.settings.alpha
        self.beta = self.settings.beta
        self.gamma = self.settings.gamma
        self.rho = self.settings.rho
        self.n_ants = self.settings.n_ants
        self.max_iterations = self.settings.max_iterations
        self.stagnation_limit = self.settings.stagnation_limit
        self.tau_0 = self.settings.tau_0
        self.Q = self.settings.Q

        self.tau = np.full((self.n_nodes, self.n_nodes), self.tau_0, dtype=np.float64)
        np.fill_diagonal(self.tau, 0.0)
        self._eta = self._compute_heuristic()

        self.mandatory_indices = [
            i for i in range(1, self.n_nodes) if self.mandatory[i]
        ]

    def _compute_heuristic(self) -> np.ndarray:
        """eta_ij = 1 / (c_ij + s_j), depot service time is 0."""
        eta = np.zeros_like(self.C, dtype=np.float64)
        for i in range(self.n_nodes):
            for j in range(self.n_nodes):
                if i == j:
                    continue
                cost = self.C[i, j] + self.S[j]
                eta[i, j] = 1.0 / cost if cost > 0 else 1.0
        return eta

    def _can_visit(
        self,
        current: int,
        target: int,
        current_time: float,
    ) -> bool:
        """Satiation check: can visit target and return to depot within time limit."""
        if current == target:
            return False
        arrival_time = current_time + self.C[current, target] + self.S[target]
        return arrival_time + self.C[target, DEPOT_INDEX] <= self.time_limit

    def _allowed_nodes(
        self,
        current: int,
        visited: set[int],
        current_time: float,
    ) -> list[int]:
        """Nodes reachable from current position respecting time budget."""
        allowed: list[int] = []
        for j in range(1, self.n_nodes):
            if j in visited:
                continue
            if self._can_visit(current, j, current_time):
                allowed.append(j)
        return allowed

    def _transition_probabilities(
        self,
        current: int,
        allowed: list[int],
    ) -> np.ndarray:
        """
        P_ij^k = (tau_ij^alpha * eta_ij^beta * p_j^gamma) / sum(...)

        Section 2.5.1 of the coursework.
        """
        if not allowed:
            return np.array([], dtype=np.float64)

        weights = np.empty(len(allowed), dtype=np.float64)
        for idx, j in enumerate(allowed):
            priority_factor = max(self.P[j], 1e-6) ** self.gamma
            weights[idx] = (
                (self.tau[current, j] ** self.alpha)
                * (self._eta[current, j] ** self.beta)
                * priority_factor
            )

        total = weights.sum()
        if total <= 0:
            return np.full(len(allowed), 1.0 / len(allowed))
        return weights / total

    def _select_next_node(
        self,
        current: int,
        allowed: list[int],
    ) -> int:
        """Probabilistically select next node from allowed set."""
        probs = self._transition_probabilities(current, allowed)
        choice_idx = self.rng.choice(len(allowed), p=probs)
        return allowed[choice_idx]

    def _route_time(self, route: list[int]) -> float:
        """Compute total time for a closed route starting/ending at depot."""
        if len(route) < 2:
            return 0.0
        total = 0.0
        for i in range(len(route) - 1):
            frm, to = route[i], route[i + 1]
            total += self.C[frm, to]
            if to != DEPOT_INDEX:
                total += self.S[to]
        return total

    def _route_priority(self, route: list[int]) -> int:
        """Sum priorities of visited non-depot nodes."""
        visited = set(route) - {DEPOT_INDEX}
        return int(sum(self.P[i] for i in visited))

    def _fitness(self, route: list[int], mandatory_ok: bool) -> float:
        """
        Fitness = total_priority / total_time (Section 2.5.3).

        Invalid routes (missing mandatory) receive a large penalty.
        """
        if not mandatory_ok:
            return MANDATORY_PENALTY
        total_time = self._route_time(route)
        if total_time <= 0:
            return 0.0
        return self._route_priority(route) / total_time

    def _build_ant_route(self) -> tuple[list[int], bool]:
        """
        Construct a single ant route.

        Mandatory nodes must all be visited; otherwise route is invalid.
        """
        route = [DEPOT_INDEX]
        visited: set[int] = {DEPOT_INDEX}
        current = DEPOT_INDEX
        current_time = 0.0

        unvisited_mandatory = set(self.mandatory_indices)

        while True:
            allowed = self._allowed_nodes(current, visited, current_time)

            # Prefer mandatory nodes while they remain unvisited
            if unvisited_mandatory:
                mandatory_allowed = [n for n in allowed if n in unvisited_mandatory]
                if not mandatory_allowed:
                    # Cannot reach remaining mandatory nodes in time
                    return route + [DEPOT_INDEX], False
                allowed = mandatory_allowed

            if not allowed:
                break

            next_node = self._select_next_node(current, allowed)
            current_time += self.C[current, next_node] + self.S[next_node]
            route.append(next_node)
            visited.add(next_node)
            unvisited_mandatory.discard(next_node)
            current = next_node

        route.append(DEPOT_INDEX)
        mandatory_ok = unvisited_mandatory == set()
        return route, mandatory_ok

    def _update_pheromone(self, best_route: list[int], best_priority: float) -> None:
        """
        Global pheromone update using best route of iteration.

        Evaporation: tau_ij = (1 - rho) * tau_ij
        Deposit: Delta tau_ij = Q * P_total / L_total
        """
        self.tau *= 1.0 - self.rho

        total_time = self._route_time(best_route)
        if total_time <= 0 or best_priority <= 0:
            return

        delta = self.Q * best_priority / total_time
        for i in range(len(best_route) - 1):
            frm, to = best_route[i], best_route[i + 1]
            self.tau[frm, to] += delta
            self.tau[to, frm] += delta

    def optimize(self) -> OptimizationResult:
        """Run ACO until stagnation or max iterations."""
        start = time.perf_counter()

        best_route: list[int] = [DEPOT_INDEX, DEPOT_INDEX]
        best_priority = 0
        best_fitness = MANDATORY_PENALTY
        stagnation = 0
        iterations_done = 0

        for iteration in range(1, self.max_iterations + 1):
            iterations_done = iteration
            iteration_best_route = best_route
            iteration_best_priority = best_priority
            iteration_best_fitness = best_fitness

            for _ in range(self.n_ants):
                route, mandatory_ok = self._build_ant_route()
                priority = self._route_priority(route) if mandatory_ok else 0
                fitness = self._fitness(route, mandatory_ok)

                if fitness > iteration_best_fitness or (
                    fitness == iteration_best_fitness and priority > iteration_best_priority
                ):
                    iteration_best_route = route
                    iteration_best_priority = priority
                    iteration_best_fitness = fitness

            if iteration_best_fitness > best_fitness or (
                iteration_best_fitness == best_fitness
                and iteration_best_priority > best_priority
            ):
                best_route = iteration_best_route
                best_priority = iteration_best_priority
                best_fitness = iteration_best_fitness
                stagnation = 0
            else:
                stagnation += 1

            if iteration_best_fitness > MANDATORY_PENALTY:
                self._update_pheromone(iteration_best_route, iteration_best_priority)

            if stagnation >= self.stagnation_limit:
                break

        elapsed_ms = (time.perf_counter() - start) * 1000
        return self._format_result(
            best_route,
            best_priority,
            best_fitness,
            iterations_done,
            elapsed_ms,
        )

    def _format_result(
        self,
        route: list[int],
        total_priority: int,
        fitness: float,
        iterations: int,
        execution_time_ms: float,
    ) -> OptimizationResult:
        """Convert internal route to external IDs."""
        external_sequence = [self.order_id_map[i] for i in route]
        visited_internal = [i for i in route if i != DEPOT_INDEX]
        visited_orders = [self.order_id_map[i] for i in visited_internal]

        mandatory_fulfilled = [
            self.order_id_map[i]
            for i in visited_internal
            if self.mandatory[i]
        ]
        optional_visited = [
            self.order_id_map[i]
            for i in visited_internal
            if not self.mandatory[i]
        ]

        total_time = self._route_time(route)
        if fitness <= MANDATORY_PENALTY / 2:
            fitness = 0.0

        return OptimizationResult(
            sequence=external_sequence,
            total_time=round(total_time, 2),
            total_priority=total_priority,
            visited_orders=visited_orders,
            mandatory_fulfilled=mandatory_fulfilled,
            optional_visited=optional_visited,
            fitness=round(fitness, 6),
            iterations=iterations,
            execution_time_ms=round(execution_time_ms, 2),
        )


def validate_mandatory_feasibility(
    travel_matrix: np.ndarray,
    service_times: np.ndarray,
    mandatory: np.ndarray,
    time_limit: float,
) -> tuple[bool, float, str | None]:
    """
    Check whether all mandatory orders can fit within time_limit.

    Uses a greedy nearest-neighbor lower bound starting from depot.
    """
    mandatory_indices = [i for i in range(1, len(mandatory)) if mandatory[i]]
    if not mandatory_indices:
        return True, 0.0, None

    remaining = set(mandatory_indices)
    current = DEPOT_INDEX
    current_time = 0.0

    while remaining:
        best_node = None
        best_cost = float("inf")
        for node in remaining:
            travel = travel_matrix[current, node]
            service = service_times[node]
            return_to_depot = travel_matrix[node, DEPOT_INDEX]
            total = current_time + travel + service + return_to_depot
            if total <= time_limit and travel + service < best_cost:
                best_cost = travel + service
                best_node = node

        if best_node is None:
            min_time = _estimate_mandatory_min_time(
                travel_matrix, service_times, mandatory_indices
            )
            return (
                False,
                min_time,
                f"Mandatory orders cannot be completed within time_limit={time_limit}s. "
                f"Estimated minimum time: {min_time:.0f}s",
            )

        current_time += travel_matrix[current, best_node] + service_times[best_node]
        current = best_node
        remaining.remove(best_node)

    current_time += travel_matrix[current, DEPOT_INDEX]
    return True, current_time, None


def _estimate_mandatory_min_time(
    travel_matrix: np.ndarray,
    service_times: np.ndarray,
    mandatory_indices: list[int],
) -> float:
    """Rough lower bound: depot -> each mandatory -> depot (sequential)."""
    total = 0.0
    current = DEPOT_INDEX
    for node in mandatory_indices:
        total += travel_matrix[current, node] + service_times[node]
        current = node
    total += travel_matrix[current, DEPOT_INDEX]
    return total


def build_optimizer_arrays(
    request_data: dict[str, Any],
    travel_matrix: np.ndarray,
) -> dict[str, Any]:
    """Prepare numpy arrays and id mapping from API request."""
    orders = request_data["orders"]
    n_nodes = len(orders) + 1

    service_times = np.zeros(n_nodes, dtype=np.float64)
    priorities = np.zeros(n_nodes, dtype=np.float64)
    mandatory = np.zeros(n_nodes, dtype=bool)
    order_id_map = [0]

    # Sort orders by id for stable indexing (depot is always index 0)
    sorted_orders = sorted(orders, key=lambda o: o["id"])
    id_to_index = {0: 0}

    for idx, order in enumerate(sorted_orders, start=1):
        service_times[idx] = order["service_time"]
        priorities[idx] = order["priority"]
        mandatory[idx] = order["mandatory"]
        order_id_map.append(order["id"])
        id_to_index[order["id"]] = idx

    return {
        "travel_matrix": travel_matrix,
        "service_times": service_times,
        "priorities": priorities,
        "mandatory": mandatory,
        "order_id_map": order_id_map,
        "id_to_index": id_to_index,
    }

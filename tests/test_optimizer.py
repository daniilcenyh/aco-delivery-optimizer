"""Unit tests for AntColonyOptimizer."""

import numpy as np
import pytest

from app.config import Settings
from app.optimizer import (
    AntColonyOptimizer,
    validate_mandatory_feasibility,
)


@pytest.fixture
def basic_optimizer() -> AntColonyOptimizer:
    """Small optimizer instance for unit tests."""
    matrix = np.array(
        [
            [0, 100, 200, 150],
            [100, 0, 80, 120],
            [200, 80, 0, 90],
            [150, 120, 90, 0],
        ],
        dtype=np.float64,
    )
    service = np.array([0, 300, 200, 250], dtype=np.float64)
    priorities = np.array([0, 10, 5, 8], dtype=np.float64)
    mandatory = np.array([False, True, False, True], dtype=bool)

    settings = Settings(n_ants=3, max_iterations=10, stagnation_limit=5, use_redis=False)
    rng = np.random.default_rng(42)

    return AntColonyOptimizer(
        travel_matrix=matrix,
        service_times=service,
        priorities=priorities,
        mandatory=mandatory,
        time_limit=5000,
        order_id_map=[0, 1, 2, 3],
        settings=settings,
        rng=rng,
    )


class TestSatiationCheck:
    """Tests for time budget (satiation) constraint."""

    def test_can_visit_within_limit(self, basic_optimizer: AntColonyOptimizer) -> None:
        assert basic_optimizer._can_visit(0, 1, 0.0)

    def test_cannot_visit_when_time_exceeded(self, basic_optimizer: AntColonyOptimizer) -> None:
        assert not basic_optimizer._can_visit(0, 2, 4800.0)

    def test_allowed_nodes_excludes_visited(self, basic_optimizer: AntColonyOptimizer) -> None:
        allowed = basic_optimizer._allowed_nodes(0, {0, 1}, 0.0)
        assert 1 not in allowed
        assert 2 in allowed or 3 in allowed


class TestTransitionProbability:
    """Tests for modified transition probability (Section 2.5.1)."""

    def test_probabilities_sum_to_one(self, basic_optimizer: AntColonyOptimizer) -> None:
        allowed = [1, 2, 3]
        probs = basic_optimizer._transition_probabilities(0, allowed)
        assert len(probs) == 3
        assert np.isclose(probs.sum(), 1.0)

    def test_higher_priority_increases_probability(self, basic_optimizer: AntColonyOptimizer) -> None:
        allowed = [1, 2]
        probs = basic_optimizer._transition_probabilities(0, allowed)
        # Node 1 has priority 10, node 2 has priority 5
        assert probs[0] > probs[1]

    def test_empty_allowed_returns_empty(self, basic_optimizer: AntColonyOptimizer) -> None:
        probs = basic_optimizer._transition_probabilities(0, [])
        assert len(probs) == 0


class TestRouteBuilding:
    """Tests for ant route construction."""

    def test_route_starts_and_ends_at_depot(self, basic_optimizer: AntColonyOptimizer) -> None:
        route, _ = basic_optimizer._build_ant_route()
        assert route[0] == 0
        assert route[-1] == 0

    def test_route_respects_time_limit(self, basic_optimizer: AntColonyOptimizer) -> None:
        route, mandatory_ok = basic_optimizer._build_ant_route()
        if mandatory_ok:
            total_time = basic_optimizer._route_time(route)
            assert total_time <= basic_optimizer.time_limit

    def test_mandatory_nodes_included_when_feasible(
        self, basic_optimizer: AntColonyOptimizer
    ) -> None:
        for _ in range(10):
            route, mandatory_ok = basic_optimizer._build_ant_route()
            if mandatory_ok:
                visited = set(route)
                assert 1 in visited
                assert 3 in visited
                break
        else:
            pytest.fail("No valid route with mandatory nodes found in 10 attempts")


class TestOptimization:
    """Integration tests for full optimization run."""

    def test_optimize_returns_result(self, basic_optimizer: AntColonyOptimizer) -> None:
        result = basic_optimizer.optimize()
        assert result.sequence[0] == 0
        assert result.sequence[-1] == 0
        assert result.total_time >= 0
        assert result.iterations > 0
        assert result.execution_time_ms >= 0

    def test_mandatory_fulfilled_when_feasible(
        self, basic_optimizer: AntColonyOptimizer
    ) -> None:
        result = basic_optimizer.optimize()
        assert set(basic_optimizer.mandatory_indices).issubset(
            {basic_optimizer.order_id_map.index(o) for o in result.mandatory_fulfilled}
            if result.mandatory_fulfilled
            else set()
        ) or len(result.mandatory_fulfilled) >= len(basic_optimizer.mandatory_indices)


class TestMandatoryValidation:
    """Tests for pre-optimization mandatory feasibility check."""

    def test_feasible_mandatory_orders(self) -> None:
        matrix = np.array([[0, 100], [100, 0]], dtype=np.float64)
        service = np.array([0, 300], dtype=np.float64)
        mandatory = np.array([False, True], dtype=bool)
        ok, _, msg = validate_mandatory_feasibility(matrix, service, mandatory, 1000)
        assert ok is True
        assert msg is None

    def test_infeasible_mandatory_orders(self) -> None:
        matrix = np.array([[0, 500], [500, 0]], dtype=np.float64)
        service = np.array([0, 600], dtype=np.float64)
        mandatory = np.array([False, True], dtype=bool)
        ok, est_time, msg = validate_mandatory_feasibility(matrix, service, mandatory, 500)
        assert ok is False
        assert est_time > 500
        assert msg is not None

    def test_no_mandatory_always_feasible(self) -> None:
        matrix = np.array([[0, 100], [100, 0]], dtype=np.float64)
        service = np.array([0, 300], dtype=np.float64)
        mandatory = np.array([False, False], dtype=bool)
        ok, _, msg = validate_mandatory_feasibility(matrix, service, mandatory, 100)
        assert ok is True

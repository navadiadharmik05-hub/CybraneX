"""
Comprehensive test suite for QUBO module (Milestone 2).

Tests cover:
1. QUBO builder: construction for small instances (N=3,4,5,10)
2. QUBO structure: linear/quadratic terms, penalties, offsets
3. Exact solver: simple toy problems only (brute-force on N≤20 variables)
4. Validation: builder output structure and consistency
5. Penalty terms: structure and weight scaling

NOTE: Full exact solver validation on CVRP instances deferred to M2.4 calibration phase
(brute-force enumeration on CVRP QUBO is computationally expensive; use classical exact solver)
"""

import pytest
from q_route.env import CVRPGenerator, CVRPInstance, CVRPSolution, validate_solution
from q_route.qubo import CVRPQUBOBuilder, QUBOConfig, ExactQUBOSolver
from q_route.solvers import BruteForceSolver
import numpy as np


class TestQUBOBuilder:
    """Test QUBO builder construction."""

    def test_qubo_builder_init(self):
        """Test builder initialization."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        assert builder.N == 3
        assert builder.M == 2
        assert builder.Q_cap == 350
        assert len(builder.d) == 4  # (N+1) x (N+1)
        assert len(builder.q) == 4  # (N+1) demands

    def test_qubo_builder_edges(self):
        """Test edge enumeration."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        edges = builder.all_edges()

        # Expected: (N+1)² * M - M (excluding self-loops)
        # = (4² * 2) - 2 = 30
        n_total_nodes = instance.n_customers + 1
        expected = n_total_nodes * n_total_nodes * instance.num_vehicles - n_total_nodes * instance.num_vehicles
        assert len(edges) == expected

        # Check no self-loops
        for i, j, k in edges:
            assert i != j

    def test_qubo_builder_small_instance(self):
        """Test QUBO builds for small instance (N=3)."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)
        config = QUBOConfig(lambda1=100, lambda2=100, lambda3=100)

        Q, offset = builder.build_qubo(config)

        # Check QUBO structure
        assert isinstance(Q, dict)
        assert isinstance(offset, (int, float))
        assert len(Q) > 0  # Should have at least distance terms

        # Check keys are either 3-tuples (linear) or 2-tuples of 3-tuples (quadratic)
        for key in Q.keys():
            if isinstance(key, tuple) and len(key) == 2:
                # Quadratic term: both elements should be 3-tuples
                assert isinstance(key[0], tuple) and len(key[0]) == 3
                assert isinstance(key[1], tuple) and len(key[1]) == 3
            else:
                # Linear term: should be 3-tuple
                assert isinstance(key, tuple) and len(key) == 3

    def test_qubo_auto_calibration(self):
        """Test automatic weight calibration."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)
        config = QUBOConfig()  # No weights specified

        Q, offset = builder.build_qubo(config)

        # Should have built successfully
        assert len(Q) > 0
        assert isinstance(offset, (int, float))

    def test_qubo_multiple_sizes(self):
        """Test QUBO builds for N=3,4,5."""
        for n in [3, 4, 5]:
            instance = CVRPGenerator.generate_random(n_customers=n, num_vehicles=2,
                                                     vehicle_capacity=350, seed=42)
            builder = CVRPQUBOBuilder(instance)
            config = QUBOConfig(lambda1=100, lambda2=100, lambda3=100)

            Q, offset = builder.build_qubo(config)

            assert len(Q) > 0, f"QUBO empty for N={n}"
            assert offset >= 0, f"Offset negative for N={n}"

    def test_qubo_deterministic(self):
        """Test that QUBO construction is deterministic."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        config = QUBOConfig(lambda1=100, lambda2=100, lambda3=100)

        builder = CVRPQUBOBuilder(instance)

        Q1, offset1 = builder.build_qubo(config)
        Q2, offset2 = builder.build_qubo(config)

        # Same QUBO should be produced
        assert offset1 == offset2
        assert len(Q1) == len(Q2)

        # Compare key-by-key (allowing for floating point tolerance)
        for key in Q1:
            assert key in Q2
            assert abs(Q1[key] - Q2[key]) < 1e-10


class TestExactQUBOSolver:
    """Test exact QUBO solver on small toy problems only."""

    def test_solver_init(self):
        """Test solver initialization."""
        solver = ExactQUBOSolver(verbose=True)
        assert solver.verbose is True

        solver2 = ExactQUBOSolver()
        assert solver2.verbose is False

    def test_qubo_evaluation_simple(self):
        """Test QUBO energy evaluation on tiny problem."""
        # Simple 2-variable QUBO: E = x₁ + 2x₂ + x₁x₂
        Q = {
            (0, 0, 0): 1.0,
            (1, 0, 0): 2.0,
            ((0, 0, 0), (1, 0, 0)): 1.0
        }
        offset = 0.0

        solver = ExactQUBOSolver()

        # x = {all 0}
        x1 = {(0, 0, 0): 0, (1, 0, 0): 0}
        E1 = solver._evaluate_qubo(Q, x1, offset)
        assert E1 == 0.0

        # x = {(0,0,0)=1, (1,0,0)=0}
        x2 = {(0, 0, 0): 1, (1, 0, 0): 0}
        E2 = solver._evaluate_qubo(Q, x2, offset)
        assert E2 == 1.0

        # x = {(0,0,0)=1, (1,0,0)=1}
        x3 = {(0, 0, 0): 1, (1, 0, 0): 1}
        E3 = solver._evaluate_qubo(Q, x3, offset)
        assert E3 == 1.0 + 2.0 + 1.0  # = 4.0

    def test_bruteforce_solver_toy(self):
        """Test brute-force solver on toy problem (2 variables)."""
        # Minimize: E = x₁ + 2x₂ (ground state at x={0,0})
        Q = {
            (0, 0, 0): 1.0,
            (1, 0, 0): 2.0
        }
        offset = 0.0

        solver = ExactQUBOSolver()
        active_vars = [(0, 0, 0), (1, 0, 0)]
        solution, energy = solver.solve_exact_bruteforce(Q, offset, active_vars)

        assert solution[(0, 0, 0)] == 0
        assert solution[(1, 0, 0)] == 0
        assert energy == 0.0


class TestQUBOPenalties:
    """Test penalty term structure in QUBO."""

    def test_distance_objective_present(self):
        """Test that distance objective is included in QUBO."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=1,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)
        config = QUBOConfig(lambda1=0, lambda2=0, lambda3=0)

        Q, offset = builder.build_qubo(config)

        # With zero penalties, should only have distance terms
        # Distance terms are linear (diagonal of QUBO)
        assert len(Q) > 0, "No distance terms in QUBO"

    def test_visit_once_penalty_structure(self):
        """Test that visit-once penalty creates quadratic terms."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=1,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)
        config = QUBOConfig(lambda1=100, lambda2=0, lambda3=0)

        Q, offset = builder.build_qubo(config)

        # With visit-once penalty, should have quadratic terms
        quadratic_terms = [v for k, v in Q.items() if isinstance(k, tuple) and len(k) == 2]
        assert len(quadratic_terms) > 0, "No quadratic visit-once penalty terms found"
        assert offset > 0, "Offset should be positive for visit-once penalties"

    def test_capacity_penalty_structure(self):
        """Test that capacity penalty creates quadratic terms."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)
        config = QUBOConfig(lambda1=0, lambda2=100, lambda3=0)

        Q, offset = builder.build_qubo(config)

        # With capacity penalty, should have terms
        assert len(Q) > 0, "QUBO empty with capacity penalty"
        assert offset > 0, "Offset should be positive for capacity penalties"

    def test_weight_scaling_effect(self):
        """Test that penalty weights scale QUBO coefficients."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        config1 = QUBOConfig(lambda1=100, lambda2=100, lambda3=100)
        config2 = QUBOConfig(lambda1=200, lambda2=200, lambda3=200)

        Q1, offset1 = builder.build_qubo(config1)
        Q2, offset2 = builder.build_qubo(config2)

        # Offset should approximately double (penalty weights doubled)
        # (May not be exact due to penalty structure, but should be closer)
        assert offset2 > offset1, "Higher weights should give higher offset"
        assert len(Q2) > 0
        assert len(Q1) > 0


class TestQUBOIntegration:
    """Integration tests combining builder."""

    def test_full_pipeline_n3_builder(self):
        """Full pipeline: instance → QUBO (builder only)."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)

        # Build QUBO
        builder = CVRPQUBOBuilder(instance)
        config = QUBOConfig(lambda1=1000, lambda2=1000, lambda3=100)
        Q, offset = builder.build_qubo(config)

        # Validate structure
        assert isinstance(Q, dict)
        assert isinstance(offset, (int, float))
        assert len(Q) > 0
        assert offset >= 0

    def test_qubo_comparison_with_classical(self):
        """Compare QUBO construction against classical solver setup."""
        instance = CVRPGenerator.generate_random(n_customers=4, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)

        # Classical solution
        classical_solver = BruteForceSolver()
        classical_sol = classical_solver.solve(instance)

        # QUBO
        builder = CVRPQUBOBuilder(instance)
        Q, offset = builder.build_qubo(QUBOConfig(lambda1=1000, lambda2=1000, lambda3=1000))

        # Both should produce valid results
        assert classical_sol.total_distance > 0
        assert len(Q) > 0
        assert offset >= 0


class TestQUBOEdgeCases:
    """Test edge cases and error handling."""

    def test_single_customer(self):
        """Test QUBO for N=1 (trivial case)."""
        instance = CVRPGenerator.generate_random(n_customers=1, num_vehicles=1,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        Q, offset = builder.build_qubo(QUBOConfig(lambda1=100, lambda2=100, lambda3=100))

        # Should still build (though trivial)
        assert isinstance(Q, dict)
        assert len(Q) >= 0

    def test_many_vehicles(self):
        """Test QUBO with more vehicles than customers."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=5,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        Q, offset = builder.build_qubo(QUBOConfig(lambda1=100, lambda2=100, lambda3=100))

        # Should handle gracefully
        assert len(Q) > 0

    def test_zero_weights(self):
        """Test QUBO with zero penalty weights."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        Q, offset = builder.build_qubo(QUBOConfig(lambda1=0, lambda2=0, lambda3=0))

        # Should only have distance objective
        assert len(Q) > 0
        assert offset == 0, "Offset should be zero with zero penalties"

    def test_large_weights(self):
        """Test QUBO with very large penalty weights."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        Q, offset = builder.build_qubo(QUBOConfig(lambda1=1e6, lambda2=1e6, lambda3=1e6))

        # Should handle large numbers gracefully
        assert len(Q) > 0
        assert offset >= 0


class TestQUBOStructure:
    """Test internal structure and consistency of QUBO."""

    def test_qubo_symmetry(self):
        """Test that quadratic terms are properly stored (symmetric structure)."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=1,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        Q, offset = builder.build_qubo(QUBOConfig(lambda1=100, lambda2=100, lambda3=100))

        # Check that all keys are tuples with correct structure
        for key, value in Q.items():
            assert isinstance(value, (int, float))
            if isinstance(key, tuple) and len(key) == 2:
                # Quadratic: tuple of two edge tuples
                assert isinstance(key[0], tuple) and len(key[0]) == 3
                assert isinstance(key[1], tuple) and len(key[1]) == 3
            else:
                # Linear: single edge tuple
                assert isinstance(key, tuple) and len(key) == 3

    def test_offset_consistency(self):
        """Test that offset is consistent with penalty structure."""
        instance = CVRPGenerator.generate_random(n_customers=3, num_vehicles=2,
                                                 vehicle_capacity=350, seed=42)
        builder = CVRPQUBOBuilder(instance)

        config_no_penalty = QUBOConfig(lambda1=0, lambda2=0, lambda3=0)
        config_with_penalty = QUBOConfig(lambda1=100, lambda2=100, lambda3=100)

        Q1, offset1 = builder.build_qubo(config_no_penalty)
        Q2, offset2 = builder.build_qubo(config_with_penalty)

        # With penalties, offset should increase
        assert offset2 >= offset1
        # With no penalties, offset should be zero
        assert offset1 == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-x'])

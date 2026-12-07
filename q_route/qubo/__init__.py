"""
Q-Route QUBO Module

Quadratic Unconstrained Binary Optimization (QUBO) formulations for CVRP.

This module provides:
- CVRPQUBOBuilder: Convert CVRP instances to QUBO format
- ExactQUBOSolver: Solve QUBO instances exactly (for validation)
- Penalty calibration: Grid search for optimal constraint weights
"""

from q_route.qubo.builder import CVRPQUBOBuilder, QUBOConfig
from q_route.qubo.exact_solver import ExactQUBOSolver, compare_qubo_vs_classical

__all__ = [
    'CVRPQUBOBuilder',
    'QUBOConfig',
    'ExactQUBOSolver',
    'compare_qubo_vs_classical',
]

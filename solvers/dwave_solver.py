from __future__ import annotations

import os

import dimod
from dwave.system import LeapHybridCQMSampler

from .base import SolverInput, SolverResult


class DWaveCQMSolver:
    name = "dwave"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.getenv("API_KEY")
        if not self.api_key:
            raise ValueError("API_KEY is required for D-Wave backend")

    def solve(self, problem: SolverInput) -> SolverResult:
        binaries = [dimod.Binary(f"{i}") for i in range(problem.qubo_size)]
        cqm = dimod.ConstrainedQuadraticModel()
        cqm.set_objective(
            dimod.quicksum(
                binaries[i] * binaries[j] * problem.qubo[(i, j)] for (i, j) in problem.qubo.keys()
            )
        )
        for lhs, rhs in problem.constraints:
            cqm.add_constraint(dimod.quicksum(binaries[i] * lhs[i] for i in lhs.keys()) <= rhs)

        sampler = LeapHybridCQMSampler(token=self.api_key)
        sampleset = sampler.sample_cqm(cqm)
        feasible = sampleset.filter(lambda row: row.is_feasible)
        sample = feasible.first.sample if len(feasible) else sampleset.first.sample

        return SolverResult(
            test_case_number=problem.test_case_number,
            assignment={str(k): int(v) for k, v in sample.items()},
            backend=self.name,
        )

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Protocol, Tuple


Constraint = Tuple[Dict[int, int], int]
QuboTerm = Dict[Tuple[int, int], int]


@dataclass
class SolverInput:
    test_case_number: int
    qubo_size: int
    constraints: List[Constraint]
    qubo: QuboTerm


@dataclass
class SolverResult:
    test_case_number: int
    assignment: Dict[str, int]
    backend: str


class SolverBackend(Protocol):
    name: str

    def solve(self, problem: SolverInput) -> SolverResult:
        ...

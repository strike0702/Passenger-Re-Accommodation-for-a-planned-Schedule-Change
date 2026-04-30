from __future__ import annotations

from ortools.sat.python import cp_model

from .base import SolverInput, SolverResult


class OrToolsFallbackSolver:
    """
    Lightweight classical fallback solver.

    This is intentionally minimal for now:
    - It enforces all <= constraints
    - It minimizes the provided quadratic objective by linearizing x_i*x_j
      using auxiliary variables y_ij.
    """

    name = "ortools"

    def __init__(self, max_time_seconds: int = 30) -> None:
        self.max_time_seconds = max_time_seconds

    def solve(self, problem: SolverInput) -> SolverResult:
        model = cp_model.CpModel()

        x = {i: model.NewBoolVar(f"x_{i}") for i in range(problem.qubo_size)}
        y = {}
        objective_terms = []

        for (i, j), w in problem.qubo.items():
            if i == j:
                objective_terms.append(w * x[i])
                continue

            key = (i, j)
            y[key] = model.NewBoolVar(f"y_{i}_{j}")
            model.Add(y[key] <= x[i])
            model.Add(y[key] <= x[j])
            model.Add(y[key] >= x[i] + x[j] - 1)
            objective_terms.append(w * y[key])

        for lhs, rhs in problem.constraints:
            model.Add(sum(coeff * x[var] for var, coeff in lhs.items()) <= rhs)

        model.Minimize(sum(objective_terms))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = float(self.max_time_seconds)
        status = solver.Solve(model)

        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            assignment = {str(i): 0 for i in range(problem.qubo_size)}
        else:
            assignment = {str(i): int(solver.Value(x[i])) for i in range(problem.qubo_size)}

        return SolverResult(
            test_case_number=problem.test_case_number,
            assignment=assignment,
            backend=self.name,
        )

import os
from dotenv import load_dotenv
import concurrent.futures
import argparse
from pathlib import Path

import yaml

from solvers.base import SolverInput
from solvers.dwave_solver import DWaveCQMSolver
from solvers.ortools_solver import OrToolsFallbackSolver

# Read the QUBO input with multiple test cases
def read_test_cases(file_path):
    test_cases = []
    with open(file_path, 'r') as file:
        lines = file.readlines()
        t = int(lines[0].strip())  # Total number of test cases
        i = 1
        for _ in range(t):
            test_case_number = int(lines[i].strip())
            i+=1
            n_constraints = int(lines[i].strip())
            i+=1
            constraints = []
            for j in range(n_constraints):
                w = int(lines[i].strip())
                i += 1
                n = int(lines[i].strip())
                i += 1
                constraint = dict()
                for k in range(n):
                    cur = list(map(int,lines[i].split()))
                    constraint[cur[0]] = cur[1]
                    i += 1
                constraints.append([constraint,w])
            qubo_size = int(lines[i].strip())
            i += 1
            n = int(lines[i].strip())
            i += 1
            qubo = dict()
            for j in range(n):
                cur = list(map(int,lines[i].split()))
                qubo[(cur[0],cur[1])] = cur[2]
                i += 1
            test_cases.append((test_case_number, qubo_size, constraints, qubo))
    return test_cases

# Solve the Optimisation using D-Wave Leap Hybrid Solver for a single test case
def load_solver_config(config_path: str | None):
    default_path = Path("configs/solver.yaml")
    path = Path(config_path) if config_path else default_path
    if not path.exists():
        return {
            "default_backend": "dwave",
            "backends": {
                "ortools": {"enabled": True, "max_time_seconds": 30},
                "dwave": {"enabled": True, "use_env_api_key": True},
            },
            "fallback_order": ["dwave", "ortools"],
        }
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_backend_chain(config, api_key):
    backends = []
    backend_cfg = config.get("backends", {})
    fallback_order = config.get("fallback_order", [config.get("default_backend", "dwave")])

    for name in fallback_order:
        if name == "ortools" and backend_cfg.get("ortools", {}).get("enabled", True):
            max_time = backend_cfg.get("ortools", {}).get("max_time_seconds", 30)
            backends.append(OrToolsFallbackSolver(max_time_seconds=max_time))
        elif name == "dwave" and backend_cfg.get("dwave", {}).get("enabled", True):
            try:
                backends.append(DWaveCQMSolver(api_key=api_key))
            except Exception:
                continue
    return backends


def solve(test_case, backend_chain):
    test_case_number, qubo_size, constraints, qubo = test_case
    problem = SolverInput(
        test_case_number=test_case_number,
        qubo_size=qubo_size,
        constraints=[(c[0], c[1]) for c in constraints],
        qubo=qubo,
    )

    last_err = None
    for backend in backend_chain:
        try:
            result = backend.solve(problem)
            print(f"{test_case_number}: solved with backend={result.backend}")
            return result.test_case_number, result.assignment
        except Exception as exc:
            last_err = exc
            print(f"{test_case_number}: backend={backend.name} failed ({exc})")

    raise RuntimeError(f"All configured backends failed for test case {test_case_number}: {last_err}")

def main():
    parser = argparse.ArgumentParser(description="Solve QUBO problems using D-Wave Leap Hybrid Solver.")
    parser.add_argument("--input_file_path", required=True, help="input for qubo")
    parser.add_argument("--output_file_path", required=True, help="input for qubo")
    parser.add_argument("--solver_config", default=None, help="path to solver config yaml")
    args = parser.parse_args()

    load_dotenv(override=True)

    api_key = os.getenv('API_KEY')
    input_file_path = args.input_file_path
    output_file_path = args.output_file_path
    solver_config = load_solver_config(args.solver_config)
    backend_chain = build_backend_chain(solver_config, api_key)

    test_cases = read_test_cases(input_file_path)

    with concurrent.futures.ThreadPoolExecutor() as executor:
        # Submit each test case solver task concurrently
        futures = [executor.submit(solve, test_case, backend_chain) for test_case in test_cases]

        # Wait for all tasks to complete
        concurrent.futures.wait(futures)

        # Get the results
        results = [future.result() for future in futures]

        # Do something with the results, e.g., write to output files
        with open(output_file_path, "w") as file:
            file.write(str(len(test_cases))+"\n")
            for test_case_number, result in results:
                n = len(result)
                file.write(str(n)+"\n")
                # print(result)
                for j in range(n):
                    # print(test_case_number, j)
                    file.write(str(int(result[str(j)])))
                file.write("\n")
            file.close()

if __name__ == "__main__":
    main()

# Modernization Plan: Passenger Re-Accommodation for a Planned Schedule Change

## 1. Purpose

This document captures a repo-specific modernization plan for the existing project. The current implementation is a strong research / hackathon-style prototype that models airline passenger reaccommodation as a graph optimization problem and solves derived optimization instances using D-Wave's hybrid quantum tooling. The goal of modernization is **not** to discard that work, but to evolve it into a maintainable, reproducible, benchmarkable, and production-friendly platform.

---

## 2. Current system snapshot

The repository currently implements a batch pipeline:

1. **Excel ingestion** using Python and pandas
2. **CSV parsing + graph construction** using C++
3. **Graph to QUBO / constrained model conversion** using C++
4. **Remote solving** using Python + D-Wave Ocean
5. **Edge decoding + report generation** using C++ / Python

### Current workflow from the repo

- `Parser/Drivers/excelToCsv.py`
- `Parser/Drivers/parser.cpp`
- `GraphQUBO/graphToQubo.cpp`
- `QUBO/QUBOSolver.py`
- `GraphQUBO/binaryToEdges.cpp`
- `Parser/Drivers/output.cpp`
- `Parser/Drivers/txtToExcel.py`
- `Makefile` orchestrates the complete run

### Strengths of the current design

- Clear end-to-end idea from affected flights to reaccommodation output
- Good decomposition of the problem into graph + optimization stages
- Strong research framing in `README.md` and `Report.pdf`
- Reasonable use of C++ for performance-sensitive graph construction
- D-Wave integration shows experimental ambition and originality

### Main limitations observed

- Unpinned Python dependencies
- Ad hoc C++ compilation from `Makefile`
- File-based coupling through custom text intermediates
- Heavy use of global state in headers and shared maps
- Business rules and scoring largely embedded in code/constants
- Little to no automated testing, CI, or benchmarking infrastructure
- Solver flow is tightly tied to a single remote optimization provider
- Outputs are batch artifacts rather than service-oriented APIs

---

## 3. Repo-specific findings

### Build and dependency management

- Python dependencies are currently specified only as:
  - `Parser/requirements.txt`: `pandas`, `openpyxl`, `matplotlib`
  - `QUBO/requirements.txt`: `dwave-ocean-sdk`, `python-dotenv`
- These are not version pinned.
- `Makefile` uses direct `pip install -r ...` and raw `g++ ... -std=c++17` calls.
- No lockfile, no virtual environment management standard, no container setup.

### Architecture and code organization

- The system is split across `Parser/`, `GraphQUBO/`, and `QUBO/`, but cross-stage integration is done primarily by files.
- `Parser/Drivers/parser.cpp` and `Parser/Drivers/output.cpp` depend on shared global data structures from headers.
- Header files under `Parser/DataModels` and `Parser/Utils/Graph/Helpers/data.h` expose a large amount of mutable global state.
- The pipeline is procedural; there is no orchestration layer, API contract layer, or reusable service boundary.

### Optimization layer

- `GraphQUBO/graphToQubo.cpp` generates serialized optimization instances.
- `QUBO/QUBOSolver.py` reconstructs a constrained quadratic model using `LeapHybridCQMSampler`.
- Although the repo is framed around QUBO, the current solver path already resembles a constrained-model workflow rather than a pure QUBO-only stack.
- There is no abstraction layer for swapping solver backends.

### Rules and scoring

- Rule and scoring logic are embedded in C++ constants / macros.
- `Parser/Utils/constants.h` includes simulation toggles such as `RANDOM_INPUT_SIMULATION`, probability constants, and scoring parameters.
- `Parser/Utils/Graph/Helpers/scoring.h` encodes scoring behavior directly in code.
- This makes policy updates harder and limits airline-specific customization.

### Data and interoperability

- Stages communicate through files like:
  - `graph.txt`
  - `graphMapping.txt`
  - `quboInput.txt`
  - `quboOutput.txt`
  - `edges.txt`
  - `solution.txt`
- These are efficient for prototyping but brittle for testing, validation, and API integration.

### Developer experience and operations

- No CI/CD pipeline
- No formal code formatting or linting configuration
- No test harness
- No structured logging or experiment tracking
- `.env`-style secrets usage is present, but there is no fuller operational guidance

---

## 4. Modernization goals

The modernization effort should optimize for the following outcomes:

1. **Reproducibility** — reliable setup across machines and over time
2. **Maintainability** — modular code with clear ownership boundaries
3. **Extensibility** — easy addition of new rules, solvers, and data sources
4. **Benchmarkability** — measurable comparison across solver strategies
5. **Explainability** — ability to justify assignments and trade-offs
6. **Operational readiness** — ability to expose the system as a service
7. **Research preservation** — retain the quantum / QUBO contribution as an optional backend

---

## 5. Recommended target architecture

The best long-term direction is a **solver-agnostic reaccommodation platform** with pluggable classical and quantum backends.

### Suggested logical modules

- `domain/`
  - Flight, inventory, PNR, passenger, journey, rule, solution models
- `ingestion/`
  - Excel / CSV readers, schema validation, standardization
- `graph/`
  - Candidate generation, graph construction, connectivity logic
- `optimization/`
  - Solver-independent model builder and objective assembly
- `solvers/`
  - OR-Tools / MIP backend
  - D-Wave backend
  - optional research export backend for QUBO artifacts
- `reporting/`
  - Excel export, JSON export, KPI reports, explanation output
- `api/`
  - Scenario submission, job status, result retrieval
- `ui/` (optional)
  - Dashboard for exploring disruptions, candidate options, and KPIs

### Recommended primary technologies

#### Python

- **Python 3.12+**
- **uv** or **Poetry** for dependency + lockfile management
- **FastAPI** for service layer
- **Pydantic v2** for typed data contracts and settings
- **Polars** and **PyArrow** for faster data processing and interchange
- **DuckDB** for analytics and local scenario analysis
- **pytest** for tests
- **ruff**, **black**, **mypy** for code quality

#### C++

- **C++20/23**
- **CMake + Ninja** for building
- **clang-format** and **clang-tidy** for quality
- Keep C++ only where it offers clear performance value
- Consider exposing performance-critical pieces with **pybind11** rather than file handoffs

#### Optimization

- **Google OR-Tools CP-SAT** as the primary classical baseline
- Optionally **Pyomo + HiGHS/Gurobi** for richer MIP experimentation
- **D-Wave Ocean** retained as a hybrid / research backend

#### DevOps

- **Docker** for reproducible execution
- **GitHub Actions** for CI
- **pre-commit** for local checks

---

## 6. Component-by-component upgrade map

| Current component | Current role | Recommended change |
|---|---|---|
| `Makefile` | ad hoc orchestration | Keep a lightweight Makefile only as a thin wrapper around `uv`, `cmake`, tests, and Docker tasks |
| `Parser/Drivers/excelToCsv.py` | Excel to CSV conversion | Replace with a typed ingestion package supporting Excel/CSV/Parquet and validation |
| `Parser/Drivers/parser.cpp` | parsing + graph creation | Refactor into a library module with explicit inputs/outputs and fewer globals |
| `GraphQUBO/graphToQubo.cpp` | graph to optimization serialization | Convert into a reusable model-builder library; expose structured model artifacts |
| `QUBO/QUBOSolver.py` | D-Wave solve | Move behind a solver interface; add classical baseline and local fallback |
| `GraphQUBO/binaryToEdges.cpp` | decode selected variables | Treat as part of solution decoding with typed solution models |
| `Parser/Drivers/output.cpp` | result/statistics generation | Move into a reporting module with structured KPIs and explanation generation |
| `Parser/Drivers/txtToExcel.py` | final Excel + charts | Replace with reporting service that emits Excel, JSON, and optional dashboard data |

---

## 7. Key modernization recommendations

### A. Reproducibility and developer tooling

#### Problems today

- Raw `pip install` without version locks
- No standard local environment management
- Direct `g++` invocation without reusable build configuration
- No CI/CD or automated validation

#### Changes to make

1. Add `pyproject.toml`
2. Pin Python dependencies and generate a lockfile
3. Add `CMakeLists.txt`
4. Standardize build targets for parser / graph / solver utilities
5. Add `Dockerfile` and `.dockerignore`
6. Add GitHub Actions workflows for:
   - Python lint/test
   - C++ build
   - smoke test of the pipeline
7. Add `pre-commit` hooks

#### Expected impact

- Easier onboarding
- Safer upgrades
- Lower environment drift

---

### B. Remove fragile file-based coupling

#### Problems today

- Multiple custom intermediate text formats
- Harder debugging and test isolation
- Difficult to integrate with APIs or downstream systems

#### Changes to make

1. Introduce typed intermediate models:
   - candidate itineraries
   - capacity snapshots
   - disrupted journeys
   - solver input model
   - solver output model
2. Persist intermediates using:
   - JSON for debugging / external consumption
   - Parquet or Arrow for efficient internal storage
3. Reserve plain-text artifacts only for diagnostic exports

#### Expected impact

- Easier validation
- Easier incremental testing
- Cleaner service integration

---

### C. Refactor shared global state into explicit domain models

#### Problems today

- Maps and shared state spread across headers
- Tight coupling between pipeline stages
- Harder to reason about data ownership and mutation

#### Changes to make

1. Introduce explicit domain objects for:
   - `Schedule`
   - `Inventory`
   - `Passenger`
   - `PNR`
   - `Journey`
   - `AffectedJourney`
   - `CandidateSolution`
2. Pass state through context objects or immutable snapshots
3. Split parsing, graph generation, and reporting concerns
4. Introduce unit-testable functions instead of large driver mains

#### Expected impact

- Lower bug surface area
- Easier code review and maintenance
- Better compatibility with APIs and tests

---

### D. Externalize business rules and scoring

#### Problems today

- Scoring weights and thresholds are code-level constants
- Rule changes require code changes / recompilation
- Limited auditability for airline-specific policies

#### Changes to make

1. Move rules into configuration files such as:
   - `configs/rules.yaml`
   - `configs/scoring.yaml`
   - `configs/solver.yaml`
2. Add configuration validation using Pydantic
3. Support versioned rule sets and named policy bundles
4. Emit rule version metadata with each run

#### Expected impact

- Faster experimentation
- Easier customization
- Better governance and explainability

---

### E. Rebuild the optimization layer around solver abstraction

#### Problems today

- Solver path is tightly coupled to D-Wave
- No direct benchmark comparison with strong classical baselines
- Limited fallback if remote solver is unavailable

#### Recommended future model

Create a common solver interface:

```text
build_problem(instance) -> OptimizationModel
solve(model, backend=...) -> Solution
decode(solution) -> ReaccommodationPlan
score(plan) -> Metrics
```

#### Backends to support

1. **Classical production backend**
   - OR-Tools CP-SAT preferred for assignment + constraints
2. **MIP backend**
   - Pyomo + HiGHS / Gurobi for experimentation and enterprise settings
3. **Quantum / hybrid backend**
   - D-Wave Ocean for research and hybrid benchmarking
4. **Export backend**
   - optional QUBO / CQM export for papers and analysis

#### Why this is important

The repo's original QUBO framing remains valuable, but a 2026 production system should generally use:

- a **classical solver by default**, and
- a **quantum / hybrid backend as an optional research mode**.

That approach improves reliability, cost control, explainability, and vendor independence.

---

### F. Strengthen data validation and quality assurance

#### Problems today

- Excel inputs are treated as raw operational input with minimal validation
- Limited guardrails for malformed data or inconsistent inventory/capacity conditions

#### Changes to make

1. Add schema checks for each inbound dataset
2. Validate referential integrity across schedule / inventory / booking / passenger data
3. Add sanity checks for:
   - missing IDs
   - invalid date sequences
   - oversold inconsistencies
   - impossible connections
   - cabin capacity mismatches
4. Produce machine-readable validation reports

#### Suggested tooling

- **Pydantic** for record-level validation
- **Pandera** or **Great Expectations** for dataframe-level checks

---

### G. Improve reporting and explainability

#### Problems today

- Final outputs are mostly Excel sheets and charts
- Explanations for why a PNR received a particular assignment are implicit rather than explicit

#### Changes to make

1. Generate structured outputs:
   - JSON results
   - explanation payloads
   - KPI summary tables
2. Provide per-PNR explanation fields such as:
   - selected itinerary
   - rule constraints satisfied
   - delay impact
   - class / loyalty rationale
   - whether default solution was chosen
3. Keep Excel export for business users, but treat it as a view, not the primary data model

---

### H. Add service interfaces and optional UI

#### Recommended direction

Expose the system as a service rather than only a script chain.

#### API capabilities

- submit disruption scenario
- upload or reference input data
- trigger optimization run
- poll status
- retrieve ranked assignments and KPIs
- compare solver backends

#### UI capabilities (optional)

- impacted flights and PNR counts
- ranked solution views
- filters by cabin, loyalty, SSR, airport, disruption type
- solver comparison dashboard
- explanation panel per passenger / itinerary

#### Suggested stack

- **FastAPI** backend
- **Next.js** frontend if a web UI is desired

---

### I. Improve operational robustness

#### Problems today

- Remote solver dependency introduces runtime risk
- API key handling is basic
- No explicit retry, circuit breaker, or fallback behavior

#### Changes to make

1. Standardize secrets management
2. Add retry + timeout + backoff for remote solver calls
3. Add local fallback solver path
4. Add structured logs and run metadata
5. Persist artifacts by run ID

---

## 8. Proposed phased roadmap

## Phase 0 — Baseline freeze and audit (1 week)

### Objective

Preserve the current behavior and capture it as a benchmark baseline.

### Tasks

- Freeze one or two representative sample datasets
- Record current runtime flow and environment assumptions
- Define baseline KPIs:
  - total affected journeys
  - total solved journeys / PNRs
  - default-solution adherence
  - average delay
  - runtime per stage
  - solver runtime / cost if applicable
- Store example outputs as reference artifacts

### Deliverables

- `docs/current-architecture.md`
- `docs/baseline-metrics.md`
- sample run artifacts

### Success criteria

- Old pipeline can be benchmarked consistently before refactoring begins

---

## Phase 1 — Tooling and reproducibility (1-2 weeks)

### Objective

Make the project easy to build, run, and validate on modern systems.

### Tasks

- Add `pyproject.toml`
- Pin and lock Python dependencies
- Add `CMakeLists.txt`
- Add Docker support
- Add GitHub Actions
- Add `pre-commit`
- Standardize artifact directories such as:
  - `data/`
  - `artifacts/`
  - `configs/`
  - `tests/`

### Deliverables

- reproducible local setup
- reproducible CI build
- one-command dev setup

### Success criteria

- New contributor can run the project in under 15 minutes from a clean machine

---

## Phase 2 — Data contracts and validation (2 weeks)

### Objective

Replace brittle ingestion and intermediate exchange with typed, validated data flow.

### Tasks

- Define schema models for all inputs and outputs
- Replace raw Excel-to-CSV-only flow with validated ingestion pipeline
- Introduce JSON / Parquet intermediate artifacts
- Add validation reports and failure modes

### Deliverables

- typed models
- ingestion package
- validation reports
- stage-wise artifacts

### Success criteria

- Input errors fail early and clearly
- Each stage is independently testable

---

## Phase 3 — Config-driven rules and scoring (1-2 weeks)

### Objective

Separate business logic from compiled source code.

### Tasks

- Move scoring weights into config
- Move solver configuration into config
- Move disruption simulation toggles into config or test-only modules
- Add config version metadata to outputs

### Deliverables

- `configs/scoring.yaml`
- `configs/rules.yaml`
- `configs/solver.yaml`

### Success criteria

- Airline policy updates no longer require recompiling core code

---

## Phase 4 — Solver abstraction and classical baseline (2-4 weeks)

### Objective

Make optimization backend-pluggable and production-friendlier.

### Tasks

- Define solver interface
- Refactor D-Wave integration behind that interface
- Add OR-Tools CP-SAT backend
- Optionally add Pyomo + HiGHS backend
- Add benchmark harness comparing all backends
- Add fallback behavior and warm-start capability

### Deliverables

- `optimization/`
- `solvers/base.py`
- `solvers/dwave.py`
- `solvers/ortools.py`
- benchmark report

### Success criteria

- Same scenario can run on multiple backends with comparable metrics

---

## Phase 5 — Modularization of graph and decoding pipeline (2-3 weeks)

### Objective

Turn graph construction and solution decoding into reusable library components.

### Tasks

- Split large driver logic into functions / classes
- Remove unnecessary global state
- Optionally expose C++ core through pybind11
- Add unit tests for graph generation and decoding

### Deliverables

- reusable graph/model library
- tests for graph and decoding components

### Success criteria

- Core algorithms can be invoked programmatically, not just through shell pipeline steps

---

## Phase 6 — API and job orchestration (2-3 weeks)

### Objective

Expose optimization runs as asynchronous jobs.

### Tasks

- Build FastAPI endpoints
- Add run submission, run status, result retrieval
- Persist artifacts and metadata by run ID
- Provide downloadable Excel and JSON outputs

### Deliverables

- FastAPI app
- OpenAPI documentation
- asynchronous run orchestration

### Success criteria

- External clients can submit and retrieve scenarios without invoking shell scripts directly

---

## Phase 7 — Dashboard and analytics (2-4 weeks)

### Objective

Improve usability for operations and experimentation.

### Tasks

- Build scenario dashboard
- Add KPI visualization
- Add solver comparison screens
- Add explanation views per assignment

### Deliverables

- web UI
- interactive analytics layer

### Success criteria

- Operations users can review solutions without reading raw output files

---

## Phase 8 — Advanced optimization and research extensions (ongoing)

### Candidate directions

- rolling-horizon reaccommodation
- robust optimization under uncertain downstream delays
- fairness constraints across loyalty / cabin / SSR groups
- dynamic re-optimization when inventory changes
- learning-to-rank or weight tuning from historical decisions
- graph decomposition or region-wise decomposition for larger instances

---

## 9. Testing and benchmarking strategy

### Automated test layers

1. **Unit tests**
   - parsing
   - scoring
   - time difference calculations
   - graph generation
   - solution decoding
2. **Integration tests**
   - end-to-end small scenario run
3. **Regression tests**
   - ensure modernized results remain comparable to baseline
4. **Benchmark tests**
   - runtime and quality comparisons across solver backends

### Suggested benchmark metrics

- percentage of affected journeys solved
- percentage of passengers solved
- default-solution adherence rate
- average delay
- 95th percentile delay
- cabin downgrade / upgrade counts
- solver runtime
- total run cost (if remote solver usage is billed)

---

## 10. High-ROI quick wins

If only a limited amount of time is available, prioritize the following in order:

1. Add reproducible packaging and CI
2. Pin dependencies and containerize the project
3. Externalize scoring and rules into config
4. Add a classical baseline solver
5. Replace text intermediates with structured artifacts

These steps provide the highest improvement in engineering quality with the least disruption to the core research logic.

---

## 11. Risks and mitigations

| Risk | Why it matters | Mitigation |
|---|---|---|
| Full rewrite temptation | Can delay value delivery and lose original logic | Use incremental refactor with a preserved baseline |
| Solver migration changes results | Hard to compare old vs new behavior | Keep benchmark datasets and regression metrics |
| D-Wave dependency remains operationally fragile | Remote failures can block runs | Add classical fallback backend |
| Excessive C++ rewrite scope | High cost and slower iteration | Keep only performance-critical parts in C++ |
| Business rule drift | Results become hard to audit | Version configs and emit rule metadata |

---

## 12. Recommended implementation order

If this project is actively revived now, the recommended execution order is:

1. **Freeze baseline behavior**
2. **Modernize tooling and repo hygiene**
3. **Introduce typed schemas and validation**
4. **Externalize rules and scoring**
5. **Add classical solver backend and solver interface**
6. **Refactor graph / decoder into reusable modules**
7. **Expose API and optional UI**

This sequence balances safety, speed, and long-term value.

---

## 13. Final recommendation

The best way to position this project today is:

> **A modern passenger reaccommodation optimization platform with pluggable classical and quantum backends.**

That framing preserves the original quantum-optimization contribution while aligning the engineering stack with modern expectations for reproducibility, maintainability, and production readiness.

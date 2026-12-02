# Implementation Plan: skeleton-dependency-graph

## Overview

Implement the `skeleton` pure-Python library in four modules (`_models.py`, `_algorithms.py`, `_export.py`, `__init__.py`) plus a full test suite. Work proceeds bottom-up: data models and error classes first, then algorithms, then DOT export, then the public API surface, then tests. The 350-line non-test source budget is tracked across the four source files.

## Tasks

- [x] 1. Set up package structure and error hierarchy
  - Create the `skeleton/` directory with empty `__init__.py` and stub private modules (`_models.py`, `_algorithms.py`, `_export.py`).
  - In `skeleton/_models.py`, define `SkeletonError` and its four subclasses: `DuplicateIdError` (`.duplicate_ids: list[str]`), `UnknownDependencyError` (`.referencing_id: str`, `.missing_id: str`), `CycleError` (`.cycle: list[str]`), and `PlanError`.
  - Each subclass must call `super().__init__(message)` so `str(err)` is human-readable and structured attributes remain machine-readable.
  - _Requirements: 3.2, 4.2, 5.2, 5.3_

- [x] 2. Implement the `Item` frozen dataclass
  - [x] 2.1 Write the `Item` frozen dataclass in `skeleton/_models.py`
    - `@dataclass(frozen=True)` with fields: `id: str`, `name: str`, `weight: float`, `needs: tuple[str, ...] = field(default_factory=tuple)`, `meta: dict = field(default_factory=dict)`.
    - `__post_init__` validator: `id` and `name` non-empty and ≤ 255 chars; `weight` numeric in `[0.0, 999_999_999.99]`; `needs` coerced to `tuple` of strings; `meta` is a `dict`; raise `ValueError("field '{name}': ...")` on any violation.
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

  - [x] 2.2 Write unit tests for `Item` in `tests/test_models.py`
    - Test all valid field types and defaults.
    - Test immutability (`FrozenInstanceError` on assignment).
    - Test each `ValueError` case (empty id, name too long, weight out of range, wrong type for needs, non-dict meta).
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5_

- [x] 3. Implement `Graph` construction and validation
  - [x] 3.1 Write the `Graph` class in `skeleton/_models.py`
    - Constructor accepts `Iterable[Item | dict]`; converts dicts to `Item` (raises `ValueError` on bad dicts).
    - Three-stage validation in fixed order: (1) duplicate-id check → `DuplicateIdError` with all duplicate ids; (2) unknown-dependency check → `UnknownDependencyError` on first violation; (3) iterative DFS cycle detection (three-colour white/grey/black) → `CycleError` with reconstructed cycle path where first == last and length ≥ 3.
    - Expose `.items` as `MappingProxyType`-backed read-only mapping; assignment raises `TypeError`.
    - _Requirements: 2.1, 2.2, 2.3, 2.6, 3.1, 3.2, 4.1, 4.3, 5.1, 5.2, 5.4_

  - [x] 3.2 Add `Graph.from_json` class method in `skeleton/_models.py`
    - Accepts a JSON string (detected via `json.loads`) or a `str`/`Path` file path.
    - Raises descriptive `ValueError` for malformed JSON, missing file, or non-JSON file content before attempting graph construction.
    - _Requirements: 2.4, 2.5_

  - [x] 3.3 Write unit tests for `Graph` in `tests/test_models.py` and `tests/test_validation.py`
    - Test construction from `Item` objects and from dicts.
    - Test `from_json` with a string, a temp file, malformed JSON, missing file.
    - Test all three validation errors with correct structured attributes.
    - Test that validation order is enforced (duplicate ids before unknown deps before cycles).
    - Test read-only `.items` mapping.
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 3.1, 4.1, 4.3, 5.1, 5.4_

- [x] 4. Implement `Report` frozen dataclass
  - Add `Report` as `@dataclass(frozen=True)` in `skeleton/_models.py` with fields: `earliest_start`, `earliest_finish`, `latest_start`, `latest_finish`, `slack` (each `dict[str, float]`), `critical: list[str]`, `total_duration: float`, `bottlenecks: list[str]`.
  - _Requirements: 10.1_

- [~] 5. Checkpoint — verify package imports and data models
  - Ensure `from skeleton._models import Item, Graph, Report, SkeletonError, DuplicateIdError, UnknownDependencyError, CycleError, PlanError` works without import errors.
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Implement graph analysis algorithms
  - [x] 6.1 Implement `topological_order` in `skeleton/_algorithms.py`
    - Kahn's algorithm: build in-degree map and successor adjacency list; seed queue with zero-in-degree items sorted for determinism; pop, append, decrement, enqueue.
    - _Requirements: 6.1, 6.2, 6.3_

  - [x] 6.2 Write property test for topological order in `tests/test_properties.py`
    - **Property 1: Topological order respects every dependency edge**
    - Use `valid_graphs()` Hypothesis strategy (see design §Testing Strategy).
    - `# Feature: skeleton-dependency-graph, Property 1: topological order respects every dependency edge`
    - Assert `index[dep] < index[item.id]` for every `(item, dep)` pair.
    - **Validates: Requirements 6.1, 6.3**

  - [x] 6.3 Implement `layers` in `skeleton/_algorithms.py`
    - Iterative in-degree removal: layer 0 = zero-in-degree items; remove them, recompute; repeat until all items placed.
    - _Requirements: 7.1, 7.2, 7.3_

  - [x] 6.4 Implement `ancestors` and `descendants` in `skeleton/_algorithms.py`
    - BFS/DFS over reversed graph for `ancestors`; forward graph for `descendants`; exclude the query node; raise `UnknownDependencyError` if `item_id` not in graph.
    - _Requirements: 8.1, 8.2, 8.3_

  - [x] 6.5 Implement `bottleneck` in `skeleton/_algorithms.py`
    - Return `len(descendants(graph, item_id))`; raise `UnknownDependencyError` if not in graph.
    - _Requirements: 9.1, 9.2, 9.3_

  - [x] 6.6 Write unit tests for algorithms in `tests/test_algorithms.py`
    - Test `topological_order` on empty graph, single node, diamond, linear chain.
    - Test `layers` on diamond and parallel chains; verify every item in exactly one layer.
    - Test `ancestors` and `descendants` including transitive cases and `UnknownDependencyError`.
    - Test `bottleneck` on a node with many descendants and a leaf node (returns 0).
    - _Requirements: 6.1, 7.1, 7.2, 7.3, 8.1, 8.2, 8.3, 9.1, 9.2, 9.3_

- [x] 7. Implement schedule analysis (CPM)
  - [x] 7.1 Implement `analyze` in `skeleton/_algorithms.py`
    - Forward pass in topological order: `earliest_start[i] = max(earliest_finish[p] for p in i.needs)` (0 for roots); `earliest_finish[i] = earliest_start[i] + i.weight`; `total_duration = max(earliest_finish.values())`.
    - Backward pass in reverse topological order: `latest_finish[i] = min(latest_start[s] for s in successors[i])` (total_duration for sinks); `latest_start[i] = latest_finish[i] - i.weight`; `slack[i] = latest_start[i] - earliest_start[i]`.
    - Build `critical` list (slack == 0) and `bottlenecks` list (bottleneck_score > 0).
    - Handle empty graph: return `Report` with total_duration=0 and empty lists.
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7_

  - [x] 7.2 Write property test for critical items and slack in `tests/test_properties.py`
    - **Property 2: All critical items have zero slack and no item has negative slack**
    - `# Feature: skeleton-dependency-graph, Property 2: all critical items have zero slack and no item has negative slack`
    - **Validates: Requirements 10.2, 10.4, 10.6**

  - [x] 7.3 Write property test for total duration in `tests/test_properties.py`
    - **Property 3: Total duration equals the longest weighted path**
    - `# Feature: skeleton-dependency-graph, Property 3: total duration equals the longest weighted path`
    - **Validates: Requirements 10.3, 10.7**

  - [x] 7.4 Implement `delay_effect` in `skeleton/_algorithms.py`
    - Construct a temporary graph with the target item's weight increased by `extra` (without mutating the original); call `analyze` twice and return `(old_duration, new_duration)`.
    - Raise `UnknownDependencyError` if `item_id` not in graph.
    - _Requirements: 11.1, 11.2, 11.3_

  - [x] 7.5 Implement `explain` in `skeleton/_algorithms.py`
    - For a critical item: return a string containing the item's id and stating it is on the critical path.
    - For a non-critical item: return a string containing the id, its numeric slack, and its bottleneck score.
    - Raise `UnknownDependencyError` if `item_id` not in graph.
    - _Requirements: 12.1, 12.2, 12.3_

  - [x] 7.6 Write unit tests for schedule analysis in `tests/test_schedule.py`
    - Test `analyze` on empty graph, single-node graph, linear chain, diamond (verify slack and critical).
    - Test `delay_effect` including zero extra and missing item error.
    - Test `explain` for critical and non-critical items and missing item error.
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 11.1, 11.2, 11.3, 12.1, 12.2, 12.3_

- [~] 8. Checkpoint — verify algorithm correctness
  - Ensure all tests pass, ask the user if questions arise.

- [ ] 9. Implement the greedy capacity-constrained planner
  - [x] 9.1 Implement `plan` in `skeleton/_algorithms.py`
    - Raise `PlanError` immediately if `capacity <= 0`.
    - Raise `PlanError` if any item's cost exceeds `capacity`.
    - When `cost` is `None`, use `item.weight` as cost.
    - Maintain a priority queue of "ready" items (all prerequisites placed); priority key `(slack, -bottleneck_score, item_id)`.
    - Greedily fill each period: pop the highest-priority ready item that fits; open a new period when nothing fits.
    - Docstring must state the result is a greedy heuristic and is not guaranteed to be optimal.
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.7, 13.8_

  - [-] 9.2 Write property test for `plan` in `tests/test_properties.py`
    - **Property 5: Plan never exceeds capacity, contains every item exactly once, and respects topological order**
    - `# Feature: skeleton-dependency-graph, Property 5: plan never exceeds capacity, contains every item exactly once, and respects topological order`
    - Generate valid graphs where every item's cost ≤ capacity and capacity > 0.
    - **Validates: Requirements 13.1, 13.2, 13.3**

  - [-] 9.3 Write unit tests for `plan` in `tests/test_plan.py`
    - Test that every item appears exactly once.
    - Test that no period exceeds capacity.
    - Test topological ordering is respected across periods.
    - Test `PlanError` for `capacity <= 0` and for single item cost > capacity.
    - Test custom `cost` callable.
    - _Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.7, 13.8_

- [ ] 10. Implement DOT export
  - [x] 10.1 Implement `to_dot` in `skeleton/_export.py`
    - Return a string starting with `digraph`, one node entry per item labeled with item id, one directed edge per `needs` dependency.
    - When `highlight` contains graph-present ids, set at least one DOT node attribute (`fillcolor`, `style`, or `color`) on each highlighted node.
    - When `highlight` is not supplied, no highlight attributes are set.
    - Silently ignore highlight ids not in the graph.
    - _Requirements: 14.1, 14.2, 14.3, 14.4_

  - [-] 10.2 Write unit tests for `to_dot` in `tests/test_export.py`
    - Test DOT string starts with `digraph`.
    - Test one node entry per item and one edge per dependency.
    - Test highlighted nodes have an attribute; non-highlighted nodes do not.
    - Test unknown highlight ids are ignored without error.
    - _Requirements: 14.1, 14.2, 14.3, 14.4_

- [ ] 11. Wire the public API in `skeleton/__init__.py`
  - [ ] 11.1 Populate `skeleton/__init__.py` with re-exports
    - Import and re-export from `_models` and `_algorithms` and `_export` using an explicit `__all__` list: `Item`, `Graph`, `Report`, `SkeletonError`, `DuplicateIdError`, `UnknownDependencyError`, `CycleError`, `PlanError`, `topological_order`, `layers`, `ancestors`, `descendants`, `bottleneck`, `analyze`, `delay_effect`, `explain`, `plan`, `to_dot`.
    - No logic, no UI imports, no global mutable state.
    - _Requirements: 15.1, 15.2_

  - [~] 11.2 Verify the 350-line source budget
    - Count total lines across `skeleton/_models.py`, `skeleton/_algorithms.py`, `skeleton/_export.py`, and `skeleton/__init__.py` (blank lines and comments included).
    - Assert the total is ≤ 350 lines (use a one-line script or a test assert).
    - _Requirements: 15.3_

- [ ] 12. Add Hypothesis shared strategy and remaining property test
  - [~] 12.1 Add `valid_graphs()` Hypothesis composite strategy to `tests/test_properties.py`
    - Implement the composite strategy from design §Hypothesis strategies: `n` items with ids `i0`…`i(n-1)`, random names/weights, DAG structure by ensuring item `k` only depends on items with index < k.
    - _Requirements: 16.1, 16.2, 16.3, 16.4, 16.5_

  - [~] 12.2 Write property test for cycle detection in `tests/test_properties.py`
    - **Property 4: Adding a back-edge to a linear chain always raises CycleError**
    - `# Feature: skeleton-dependency-graph, Property 4: adding a back-edge to a linear chain always raises CycleError`
    - Generate linear chains of length ≥ 2; add one back-edge from last to any earlier item; assert `CycleError` is raised with `cycle[0] == cycle[-1]` and `len(cycle) >= 3`.
    - **Validates: Requirements 5.1, 5.2**

- [~] 13. Final checkpoint — full test suite green
  - Run the complete test suite (`pytest tests/ --tb=short`).
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP delivery.
- Each task references specific requirements for traceability.
- Checkpoints provide early validation gates before moving to the next layer.
- Property tests use Hypothesis with `@settings(max_examples=100)` per the design.
- The 350-line source budget (Requirement 15.3) must be monitored throughout; keep `__init__.py` to re-exports only and keep algorithm implementations terse.
- `_algorithms.py` imports only from `_models.py`; `_export.py` imports only from `_models.py`; circular imports are forbidden.
- Property 4's test does not use `valid_graphs()` — it generates linear chains explicitly.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["2.1", "4"] },
    { "id": 1, "tasks": ["2.2", "3.1"] },
    { "id": 2, "tasks": ["3.2", "6.1", "6.3", "6.4"] },
    { "id": 3, "tasks": ["3.3", "6.5", "6.2"] },
    { "id": 4, "tasks": ["6.6", "7.1"] },
    { "id": 5, "tasks": ["7.2", "7.3", "7.4", "7.5"] },
    { "id": 6, "tasks": ["7.6", "9.1", "10.1"] },
    { "id": 7, "tasks": ["9.2", "9.3", "10.2", "11.1"] },
    { "id": 8, "tasks": ["11.2", "12.1"] },
    { "id": 9, "tasks": ["12.2"] }
  ]
}
```

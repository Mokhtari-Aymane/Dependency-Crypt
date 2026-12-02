# Design Document

## Overview

`skeleton` is a pure-Python library for building, validating, and analysing directed acyclic dependency graphs (DAGs). It is framework-agnostic: no UI code, no global mutable state, no application-domain concepts from its two consumer apps (Course Explorer and Project Planner). Every public function is a pure function over immutable data structures.

The library provides:
- An immutable `Item` node type and a validated `Graph` collection.
- Structural validation with descriptive, structured errors (duplicate ids, unknown dependencies, cycles).
- Graph analysis algorithms: topological order (Kahn's), layer decomposition, ancestor/descendant traversal, bottleneck scoring.
- Schedule analysis via the Critical Path Method (CPM): earliest/latest start, slack, critical items, total duration.
- Delay-effect simulation, plain-language explanations, and a greedy capacity-constrained planner.
- DOT export for Graphviz rendering.

**Size constraint**: The entire non-test source must stay under 350 lines (including blank lines and comments).

---

## Architecture

```mermaid
graph TD
    Consumer["Consumer Apps\n(Course Explorer / Project Planner)"]
    Init["skeleton/__init__.py\n(public re-exports)"]
    Models["skeleton/_models.py\n(Item, Graph, Report, errors)"]
    Algorithms["skeleton/_algorithms.py\n(topological_order, layers,\nancestors, descendants,\nbottleneck, analyze,\ndelay_effect, explain, plan)"]
    Export["skeleton/_export.py\n(to_dot)"]

    Consumer --> Init
    Init --> Models
    Init --> Algorithms
    Init --> Export
    Algorithms --> Models
    Export --> Models
```

The package is split into three private modules plus the public `__init__.py`:

| Module | Responsibility |
|---|---|
| `_models.py` | `Item` dataclass, `Graph` class, `Report` dataclass, all error classes |
| `_algorithms.py` | All graph algorithms and schedule functions |
| `_export.py` | DOT string generation |
| `__init__.py` | Re-exports every public symbol; nothing else |

This split keeps each file small and aids the 350-line budget. `_models.py` owns no algorithms; `_algorithms.py` imports only from `_models.py`.

---

## Components and Interfaces

### Public API signatures

```python
# --- Data types ---
class Item:                        # frozen dataclass
    id:     str                    # non-empty, ≤ 255 chars
    name:   str                    # non-empty, ≤ 255 chars
    weight: float                  # 0.0 – 999_999_999.99
    needs:  tuple[str, ...]        # prerequisite ids, default ()
    meta:   dict                   # free dict, default {}

class Graph:
    def __init__(self, items: Iterable[Item | dict]) -> None: ...
    @classmethod
    def from_json(cls, source: str | Path) -> "Graph": ...
    @property
    def items(self) -> Mapping[str, Item]: ...  # read-only

@dataclass(frozen=True)
class Report:
    earliest_start:  dict[str, float]
    earliest_finish: dict[str, float]
    latest_start:    dict[str, float]
    latest_finish:   dict[str, float]
    slack:           dict[str, float]
    critical:        list[str]
    total_duration:  float
    bottlenecks:     list[str]       # items with bottleneck_score > 0

# --- Error hierarchy ---
class SkeletonError(Exception): ...
class DuplicateIdError(SkeletonError):
    duplicate_ids: list[str]
class UnknownDependencyError(SkeletonError):
    referencing_id: str
    missing_id: str
class CycleError(SkeletonError):
    cycle: list[str]
class PlanError(SkeletonError): ...

# --- Functions ---
def topological_order(graph: Graph) -> list[str]: ...
def layers(graph: Graph) -> list[set[str]]: ...
def ancestors(graph: Graph, item_id: str) -> set[str]: ...
def descendants(graph: Graph, item_id: str) -> set[str]: ...
def bottleneck(graph: Graph, item_id: str) -> int: ...
def analyze(graph: Graph) -> Report: ...
def delay_effect(graph: Graph, item_id: str, extra: float) -> tuple[float, float]: ...
def explain(graph: Graph, item_id: str) -> str: ...
def plan(
    graph: Graph,
    capacity: float,
    cost: Callable[[str], float] | None = None,
) -> list[list[str]]: ...
def to_dot(graph: Graph, highlight: Iterable[str] = ()) -> str: ...
```

### Module-level `__all__` in `__init__.py`

```python
__all__ = [
    "Item", "Graph", "Report",
    "SkeletonError", "DuplicateIdError", "UnknownDependencyError",
    "CycleError", "PlanError",
    "topological_order", "layers",
    "ancestors", "descendants", "bottleneck",
    "analyze", "delay_effect", "explain",
    "plan", "to_dot",
]
```

---

## Data Models

### `Item` — frozen dataclass

`Item` is implemented as a `@dataclass(frozen=True)` with a `__post_init__` validator. `frozen=True` makes all attributes read-only at the C level (raises `FrozenInstanceError` on assignment). The validator checks:
- `id` and `name`: non-empty strings, len ≤ 255.
- `weight`: numeric (int or float), in range [0.0, 999_999_999.99].
- `needs`: coerced to `tuple` on construction; elements must be strings.
- `meta`: must be a `dict`.

```python
@dataclass(frozen=True)
class Item:
    id:     str
    name:   str
    weight: float
    needs:  tuple[str, ...] = field(default_factory=tuple)
    meta:   dict            = field(default_factory=dict)

    def __post_init__(self) -> None:
        # validate each field; raise ValueError naming the bad field
        ...
```

Because `meta` is a mutable dict inside a frozen dataclass, the frozen constraint only prevents replacing the reference — callers can still mutate the dict contents. This is acceptable: the library makes no guarantees about the contents of `meta`.

### `Graph` — validated collection

`Graph` holds items in a private `dict[str, Item]` wrapped in a `MappingProxyType` for the read-only `.items` property. Construction runs three validation passes in order:

1. **Duplicate-id check** — collect all ids; if `len(ids) != len(set(ids))`, raise `DuplicateIdError` listing every duplicated id.
2. **Unknown-dependency check** — for each item, for each id in `needs`, verify it exists in the id set; raise `UnknownDependencyError` on first violation (reports referencing id and missing id).
3. **Cycle detection** — iterative DFS with three-colour marking (white/grey/black); on back-edge detection, reconstruct the cycle path and raise `CycleError`.

`from_json` accepts either a JSON string (detected by trying `json.loads`) or a file path string / `Path` object. It raises descriptive errors for malformed JSON or missing files before attempting graph construction.

### `Report` — frozen dataclass

```python
@dataclass(frozen=True)
class Report:
    earliest_start:  dict[str, float]
    earliest_finish: dict[str, float]
    latest_start:    dict[str, float]
    latest_finish:   dict[str, float]
    slack:           dict[str, float]
    critical:        list[str]       # ids where slack == 0.0
    total_duration:  float
    bottlenecks:     list[str]       # ids where bottleneck_score > 0
```

`Report` is frozen to prevent accidental mutation by consumers.

### Error class hierarchy

```
Exception
└── SkeletonError
    ├── DuplicateIdError     .duplicate_ids: list[str]
    ├── UnknownDependencyError  .referencing_id: str, .missing_id: str
    ├── CycleError           .cycle: list[str]
    └── PlanError
```

All error classes call `super().__init__(message)` so `str(err)` is human-readable, while structured attributes remain machine-readable.

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Topological order respects every dependency edge

*For any* valid generated graph, every item `a` that appears in another item `b`'s `needs` list SHALL have an index strictly less than `b`'s index in the list returned by `topological_order(graph)`.

**Validates: Requirements 6.1, 6.3**

### Property 2: All critical items have zero slack and no item has negative slack

*For any* valid generated graph, the `Report` returned by `analyze(graph)` SHALL satisfy: every id in `report.critical` has `report.slack[id] == 0.0`, and every id in the graph has `report.slack[id] >= 0.0`.

**Validates: Requirements 10.2, 10.4, 10.6**

### Property 3: Total duration equals the longest weighted path

*For any* valid generated graph, `report.total_duration` returned by `analyze(graph)` SHALL equal the maximum over all items of the sum of weights along the longest path from a root to that item (inclusive).

**Validates: Requirements 10.3, 10.7**

### Property 4: Adding a back-edge to a linear chain always raises CycleError

*For any* generated linear chain of two or more items (each item declares the previous as its sole prerequisite), constructing a `Graph` with an additional edge from the last item back to any earlier item SHALL raise `CycleError` whose `cycle` attribute is a list where the first and last element are identical and the list length is at least 3.

**Validates: Requirements 5.1, 5.2**

### Property 5: Plan never exceeds capacity, contains every item exactly once, and respects topological order

*For any* valid generated graph where every item's cost does not exceed the given capacity and capacity is positive, `plan(graph, capacity)` SHALL return a list of periods such that: the total cost within any period does not exceed `capacity`; every item id appears exactly once across all periods; and for every item `b` whose `needs` contains item `a`, `a` appears in a strictly earlier period than `b`.

**Validates: Requirements 13.1, 13.2, 13.3**

---

## Error Handling

### Validation ordering

Graph construction always runs in this fixed order and stops at the first failing stage:

1. `DuplicateIdError` — before any graph structure is built.
2. `UnknownDependencyError` — after ids are confirmed unique.
3. `CycleError` — only when the graph is structurally sound.

This ordering means consumers can fix errors one stage at a time.

### Function-level errors

| Function | Condition | Error |
|---|---|---|
| `ancestors`, `descendants`, `bottleneck`, `explain`, `delay_effect` | `item_id` not in graph | `UnknownDependencyError` |
| `plan` | `capacity <= 0` | `PlanError("capacity must be positive")` |
| `plan` | single item cost > capacity | `PlanError("item {id} cost exceeds capacity")` |
| `Graph.from_json` | bad JSON string or missing/bad file | `ValueError` with cause description |
| `Item.__post_init__` | field type or range violation | `ValueError("field '{name}': ...")` |

### `to_dot` with unknown highlight ids

`to_dot` silently ignores highlight ids not present in the graph (Requirement 14.4). No error is raised.

---

## Testing Strategy

### File structure

```
tests/
├── test_models.py          # Item and Graph unit tests
├── test_validation.py      # DuplicateIdError, UnknownDependencyError, CycleError
├── test_algorithms.py      # topological_order, layers, ancestors, descendants, bottleneck
├── test_schedule.py        # analyze, delay_effect, explain
├── test_plan.py            # plan greedy heuristic
├── test_export.py          # to_dot
└── test_properties.py      # Hypothesis property-based tests (5 properties)
```

### Dual testing approach

**Unit tests** cover:
- Specific examples demonstrating correct behavior (e.g., a 3-item diamond graph).
- Integration points (e.g., `Graph.from_json` reading a real temp file).
- Edge cases: empty graph, single node, all-critical graph, equal-weight items.
- All error conditions with exact error types and structured attributes.

**Property-based tests** (Hypothesis, minimum 100 iterations each) cover the 5 correctness properties defined above.

### Hypothesis strategies

```python
# Shared generator for valid graphs used across all 5 properties
@st.composite
def valid_graphs(draw) -> Graph:
    n = draw(st.integers(1, 15))
    ids = [f"i{k}" for k in range(n)]
    names = [draw(st.text(min_size=1, max_size=50)) for _ in ids]
    weights = [draw(st.floats(0.0, 1000.0, allow_nan=False)) for _ in ids]
    # build a DAG: item k may only depend on items with index < k
    needs = []
    for k in range(n):
        preds = draw(st.lists(
            st.sampled_from(ids[:k]) if k > 0 else st.nothing(),
            max_size=k,
            unique=True,
        ))
        needs.append(tuple(preds))
    items = [Item(id=ids[k], name=names[k], weight=weights[k], needs=needs[k])
             for k in range(n)]
    return Graph(items)
```

### Property test tags

Each property test is tagged with a comment in this format:

```
# Feature: skeleton-dependency-graph, Property N: <property_text>
```

For example:

```python
@given(valid_graphs())
@settings(max_examples=100)
def test_topo_order_respects_edges(graph):
    # Feature: skeleton-dependency-graph, Property 1: topological order respects every dependency edge
    order = topological_order(graph)
    index = {item_id: i for i, item_id in enumerate(order)}
    for item in graph.items.values():
        for dep in item.needs:
            assert index[dep] < index[item.id]
```

### Algorithm sketches (reference for implementation)

**Kahn's topological sort** (`topological_order`):
1. Build an in-degree map and an adjacency list of successors.
2. Seed a queue with all zero-in-degree items (sorted for determinism).
3. Pop an item, append its id to the result, decrement successor in-degrees, enqueue newly zero items.
4. If the result length < number of items, a cycle exists (should not occur after validation).

**DFS cycle detection** (`Graph.__init__`):
- Three-colour iterative DFS: white (unvisited), grey (on current stack), black (done).
- When a grey node is encountered during traversal, a back-edge is found; reconstruct the cycle by walking the parent-pointer map until the grey node is revisited.
- Cycle list must end with the same id it starts with.

**Layer decomposition** (`layers`):
- Compute in-degrees; layer 0 = items with in-degree 0.
- Remove layer-0 items and recompute; repeat until all items are assigned.

**Ancestors / descendants**:
- BFS/DFS over the reversed graph (`ancestors`) or forward graph (`descendants`).
- Exclude the query node from the result.

**CPM forward pass** (`analyze`):
- Process items in topological order.
- `earliest_start[item] = max(earliest_finish[pred] for pred in item.needs)` (0 for roots).
- `earliest_finish[item] = earliest_start[item] + item.weight`.
- `total_duration = max(earliest_finish.values())`.

**CPM backward pass** (`analyze`):
- Process items in reverse topological order.
- `latest_finish[item] = min(latest_start[succ] for succ in successors[item])` (total_duration for sinks).
- `latest_start[item] = latest_finish[item] − item.weight`.
- `slack[item] = latest_start[item] − earliest_start[item]`.

**Greedy plan** (`plan`):
- Maintain a priority queue of "ready" items (all prerequisites placed).
- Priority key: `(slack, -bottleneck_score, item_id)` — lowest slack first, then highest bottleneck, then lex id.
- Greedily fill each period: pop the highest-priority ready item that fits; open a new period when nothing fits.
- Raise `PlanError` immediately if any item's cost > capacity.

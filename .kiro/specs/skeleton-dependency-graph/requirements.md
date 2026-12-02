# Requirements Document

## Introduction

The `skeleton` package is a pure-Python, reusable library for building, validating, and analysing directed acyclic dependency graphs. It is framework-agnostic and contains no UI code. Two independent applications (Course Explorer and Project Planner) will import it; neither application's concepts leak into the library. The package provides a data model, validation with descriptive errors, graph analysis, schedule planning, and DOT export — all as pure functions with no global state.

## Glossary

- **Item**: A node in a dependency graph. Has an `id`, `name`, `weight`, `needs` (prerequisite ids), and `meta` (free dict).
- **Graph**: A collection of `Item` objects forming a directed acyclic graph (DAG).
- **Skeleton**: The reusable core library package (`skeleton/`).
- **DuplicateIdError**: Raised when two items in the same graph share an `id`.
- **UnknownDependencyError**: Raised when an item's `needs` references an `id` not present in the graph.
- **CycleError**: Raised when a cycle is detected; carries the cycle path with the first and last id being the same.
- **PlanError**: Raised when a single item's cost exceeds the period capacity.
- **Report**: A data structure returned by `analyze()` containing schedule metrics for every item and the graph as a whole.
- **Topological Order**: A linear ordering of items where every item appears before all items that depend on it.
- **Layer**: A set of items whose prerequisites are all satisfied by previous layers and that may therefore execute in parallel.
- **Slack**: The amount of time an item can be delayed without extending the total duration.
- **Critical Item**: An item with zero slack that lies on the longest path through the graph.
- **Bottleneck Score**: The count of items that are transitively blocked by a given item.
- **Slack formula**: Slack = latest_start − earliest_start.

---

## Requirements

### Requirement 1: Item Data Model

**User Story:** As a library consumer, I want a well-defined `Item` type, so that I can represent nodes in a dependency graph with consistent structure.

#### Acceptance Criteria

1. THE `Item` SHALL have exactly five fields: `id` (non-empty string, maximum 255 characters), `name` (non-empty string, maximum 255 characters), `weight` (numeric, value in the range 0.0 to 999999999.99 inclusive, unit defined by the caller), `needs` (tuple of prerequisite item id strings), and `meta` (dict, defaults to empty).
2. WHEN an attempt is made to modify any field of a constructed `Item`, THE `Item` SHALL raise an error indicating the object is immutable and leave all field values unchanged.
3. WHEN `needs` is not supplied, THE `Item` SHALL default `needs` to an empty tuple.
4. WHEN `meta` is not supplied, THE `Item` SHALL default `meta` to an empty dict.
5. IF any field value supplied at construction does not conform to its specified type or range, THEN THE `Item` SHALL raise an error indicating which field failed validation and not construct the object.

---

### Requirement 2: Graph Construction

**User Story:** As a library consumer, I want to build a `Graph` from items or raw dicts, and load one from JSON, so that I can feed data from any source.

#### Acceptance Criteria

1. WHEN `Graph` is constructed from a sequence of `Item` objects, THE `Graph` SHALL store all items indexed by their `id` field, with the stored count equal to the number of items in the input sequence.
2. WHEN `Graph` is constructed from a list of dicts where every dict contains the fields required by `Item`, THE `Graph` SHALL convert each dict to an `Item` before storing.
3. IF `Graph` is constructed from a list of dicts and any dict is missing a required `Item` field or contains a value of the wrong type for that field, THEN THE `Graph` SHALL raise a `ValueError` without storing any items.
4. WHEN a valid JSON string or a path to an existing JSON file is provided to `Graph.from_json()`, THE `Graph` SHALL deserialise each JSON object into an `Item` and construct a graph whose item count equals the number of JSON objects in the input.
5. IF the argument to `Graph.from_json()` is a malformed JSON string, a path to a non-existent file, or a path to a file whose content is not valid JSON, THEN THE `Graph` SHALL raise an error indicating the cause without constructing a partial graph.
6. THE `Graph` SHALL expose its items as a read-only mapping from `id` to `Item` such that any attempt to add, remove, or replace an entry raises an error.

---

### Requirement 3: Validation — Duplicate IDs

**User Story:** As a library consumer, I want clear errors on bad input, so that I can fix data problems quickly.

#### Acceptance Criteria

1. WHEN two or more items in a graph share the same `id`, THE `Graph` SHALL raise `DuplicateIdError` exposing each conflicting `id` as a structured attribute on the error (not solely in the message string), reporting all duplicate `id` values present, not only the first pair detected.
2. THE `DuplicateIdError` SHALL be a subclass of a package-level `SkeletonError` base class.

---

### Requirement 4: Validation — Unknown Dependencies

**User Story:** As a library consumer, I want to know when a `needs` reference points to a nonexistent item, so that I can detect missing nodes.

#### Acceptance Criteria

1. WHEN an item's `needs` contains an `id` not present in the graph, THE `Graph` SHALL raise `UnknownDependencyError` exposing the referencing item's `id` and the missing `id` as distinct structured attributes on the error (not solely in the message string).
2. THE `UnknownDependencyError` SHALL be a subclass of `SkeletonError`.
3. THE `Graph` SHALL perform duplicate-`id` validation before unknown-dependency validation, so that a graph containing both errors raises `DuplicateIdError` and not `UnknownDependencyError`.

---

### Requirement 5: Validation — Cycle Detection

**User Story:** As a library consumer, I want cycle errors to include the cycle path, so that I can trace the circular dependency without manual investigation.

#### Acceptance Criteria

1. WHEN the dependency graph contains one or more cycles, THE `Graph` SHALL raise `CycleError` carrying exactly one cycle as a list of `id` values where the first and last element are identical and the list contains at least three elements (minimum: `[a, b, a]`).
2. THE `CycleError` SHALL expose the cycle path on a `cycle` attribute.
3. THE `CycleError` SHALL be a subclass of `SkeletonError`.
4. THE `Graph` SHALL perform cycle detection only after duplicate-`id` and unknown-dependency validation both pass, so that a graph containing earlier-stage errors raises those errors instead of `CycleError`.

---

### Requirement 6: Topological Order

**User Story:** As a library consumer, I want a topological ordering of items, so that I can process items in dependency-safe sequence.

#### Acceptance Criteria

1. WHEN `topological_order(graph)` is called on a valid DAG, THE `Skeleton` SHALL return a list of all item ids (one entry per item, length equal to the number of items in the graph) where every item appears before all items whose `needs` list contains it.
2. THE `topological_order` function SHALL implement Kahn's algorithm.
3. FOR ALL valid graphs, for every item `b` whose `needs` contains item `a`, the index of `a` SHALL be less than the index of `b` in the returned list.

---

### Requirement 7: Layer Decomposition

**User Story:** As a library consumer, I want to group items into parallel-executable layers, so that I can assign concurrent work batches.

#### Acceptance Criteria

1. WHEN `layers(graph)` is called, THE `Skeleton` SHALL return a list of sets of item ids where items with no prerequisites appear in the first set (index 0) and each subsequent set contains only items whose prerequisites all appear in earlier sets.
2. THE `layers` function SHALL guarantee that every item appears in exactly one layer.
3. THE `layers` function SHALL guarantee that no item appears in a layer earlier than any of its prerequisites.

---

### Requirement 8: Ancestors and Descendants

**User Story:** As a library consumer, I want to query the full set of ancestors and descendants of an item, so that I can reason about ripple effects.

#### Acceptance Criteria

1. WHEN `ancestors(graph, item_id)` is called, THE `Skeleton` SHALL return the set of all item ids (excluding `item_id` itself) that transitively appear in the `needs` chain leading to `item_id`.
2. WHEN `descendants(graph, item_id)` is called, THE `Skeleton` SHALL return the set of all item ids (excluding `item_id` itself) that have `item_id` in their transitive `needs` chain.
3. IF `item_id` is not in the graph, THEN both `ancestors` and `descendants` SHALL raise `UnknownDependencyError` naming the missing id.

---

### Requirement 9: Bottleneck Score

**User Story:** As a library consumer, I want a bottleneck score per item, so that I can identify which items block the most downstream work.

#### Acceptance Criteria

1. WHEN `bottleneck(graph, item_id)` is called, THE `Skeleton` SHALL return the count of items in `descendants(graph, item_id)`.
2. IF `item_id` has no descendants, THEN THE `Skeleton` SHALL return zero from `bottleneck`.
3. IF `item_id` is not in the graph, THEN THE `Skeleton` SHALL raise `UnknownDependencyError` naming the missing id.

---

### Requirement 10: Schedule Analysis

**User Story:** As a library consumer, I want a full schedule analysis, so that I can determine critical items, slack, and total duration.

#### Acceptance Criteria

1. WHEN `analyze(graph)` is called on a valid non-empty `Graph`, THE `Skeleton` SHALL return a `Report` containing: earliest start, earliest finish, latest start, latest finish, and slack for each item; a list of critical item ids; total duration; and a list of ids of items whose bottleneck score is greater than zero.
2. THE `Report` SHALL compute slack for each item as `latest_start − earliest_start`, where latest start is derived from a backward pass using the total duration as the project end point.
3. THE `Report` SHALL define total duration as the maximum earliest finish across all items.
4. THE `Report` SHALL define an item as critical when its slack equals zero.
5. WHEN `analyze(graph)` is called on an empty `Graph` (zero items), THE `Skeleton` SHALL return a `Report` with total duration of zero, an empty critical items list, and an empty bottleneck items list.
6. FOR ALL items in a valid `Report`, slack SHALL be non-negative.
7. FOR ALL valid graphs, total duration SHALL equal the length of the longest weighted path (sum of weights) through the graph.

---

### Requirement 11: Delay Effect

**User Story:** As a library consumer, I want to simulate a delay on an item, so that I can see how it shifts the total duration.

#### Acceptance Criteria

1. WHEN `delay_effect(graph, item_id, extra)` is called with `extra` ≥ 0, THE `Skeleton` SHALL return a tuple of `(old_duration, new_duration)` where `new_duration` reflects `item_id`'s weight increased by `extra` without modifying the original `Graph`.
2. WHEN `extra` is zero, `old_duration` SHALL equal `new_duration`.
3. IF `item_id` is not present in the graph, THEN THE `Skeleton` SHALL raise `UnknownDependencyError` naming the missing id.

---

### Requirement 12: Plain-Language Explanation

**User Story:** As a library consumer, I want a human-readable sentence about an item's schedule status, so that I can display it in a UI without reimplementing schedule logic.

#### Acceptance Criteria

1. WHEN `explain(graph, item_id)` is called for a critical item, THE `Skeleton` SHALL return a string that includes the item's id and states that the item is on the critical path.
2. WHEN `explain(graph, item_id)` is called for a non-critical item, THE `Skeleton` SHALL return a string that includes the item's id, its numeric slack value, and the count of items it transitively blocks (its bottleneck score).
3. IF `item_id` is not present in the graph, THEN THE `Skeleton` SHALL raise `UnknownDependencyError` naming the missing id.

---

### Requirement 13: Capacity-Constrained Planning

**User Story:** As a library consumer, I want a greedy plan that fits items into periods without exceeding a capacity limit, so that I can build a resource-aware schedule.

#### Acceptance Criteria

1. WHEN `plan(graph, capacity, cost)` is called, THE `Skeleton` SHALL return a list of periods, each period being a list of item ids, such that the sum of costs within any period does not exceed `capacity`.
2. THE `plan` function SHALL respect topological order: no item is placed in a period before all its prerequisites are placed in earlier periods.
3. THE `plan` function SHALL place every item in exactly one period.
4. THE `plan` function SHALL use a greedy heuristic that prioritises ready items by lowest slack first, then highest bottleneck score, then lexicographically smallest id as a final tie-break.
5. IF a single item's cost exceeds `capacity`, THEN THE `Skeleton` SHALL raise `PlanError` naming the item.
6. IF `capacity` is less than or equal to zero, THEN THE `Skeleton` SHALL raise `PlanError` indicating that capacity must be a positive value.
7. WHEN `cost` is not provided, THE `plan` function SHALL use each item's `weight` as its cost.
8. THE `plan` function's docstring SHALL state that the result is a greedy heuristic and is not guaranteed to be optimal.

---

### Requirement 14: DOT Export

**User Story:** As a library consumer, I want to export a graph to Graphviz DOT format, so that I can render it in any tool that accepts DOT.

#### Acceptance Criteria

1. WHEN `to_dot(graph, highlight)` is called, THE `Skeleton` SHALL return a string that opens with `digraph`, contains one node entry per item labeled with the item's id, and contains one directed edge per declared dependency reflecting each item's `needs` relationships.
2. WHEN `highlight` contains item ids present in the graph, THE `Skeleton` SHALL set at least one DOT node attribute (such as `style`, `fillcolor`, or `color`) on each highlighted node to distinguish it from non-highlighted nodes.
3. WHEN `highlight` is not supplied, THE `Skeleton` SHALL return a DOT string where no node has highlight-specific attributes set.
4. WHEN `highlight` contains an id not present in the graph, THE `Skeleton` SHALL ignore that id without raising an error.

---

### Requirement 15: Public API Surface

**User Story:** As a library consumer, I want a single import point, so that I do not need to know the internal module layout.

#### Acceptance Criteria

1. THE `skeleton/__init__.py` SHALL export: `Item`, `Graph`, `Report`, `SkeletonError`, `DuplicateIdError`, `UnknownDependencyError`, `CycleError`, `PlanError`, `topological_order`, `layers`, `ancestors`, `descendants`, `bottleneck`, `analyze`, `delay_effect`, `explain`, `plan`, `to_dot`.
2. THE `skeleton` package SHALL contain no UI framework imports, no global mutable state, and no application-domain concepts.
3. THE `skeleton` package core implementation SHALL NOT exceed 350 lines, counted across all non-test Python source files including blank lines and comments.

---

### Requirement 16: Property-Based Test Coverage

**User Story:** As a maintainer, I want property-based tests with Hypothesis, so that the invariants of the library hold across a wide range of generated inputs.

#### Acceptance Criteria

1. THE test suite SHALL include a property that verifies topological order respects every dependency edge for all valid generated graphs.
2. THE test suite SHALL include a property that verifies all critical items have zero slack and no item has negative slack for all valid generated graphs.
3. THE test suite SHALL include a property that verifies total duration equals the longest weighted path for all valid generated graphs.
4. THE test suite SHALL include a property that verifies adding a back-edge to any generated linear chain (a sequence of items where each item declares the previous as its sole prerequisite) always raises `CycleError`.
5. THE test suite SHALL include a property that verifies, for all valid generated graphs where every item's cost does not exceed the given capacity, a plan never exceeds capacity per period, contains every item exactly once, and places every item in a later period than all its prerequisites.

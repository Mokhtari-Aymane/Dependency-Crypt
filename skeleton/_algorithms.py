"""skeleton._algorithms — graph analysis and scheduling algorithms (stubs)."""
# Implementation added in tasks 6–9.

import heapq
from collections import deque
from typing import Callable

from skeleton._models import Graph, Item, PlanError, Report, UnknownDependencyError


def topological_order(graph: Graph) -> list[str]:
    """Return all item ids in topological order using Kahn's algorithm.

    Every item appears before all items whose ``needs`` list contains it.
    The graph is assumed to be a valid DAG (Graph construction enforces this).
    """
    items = graph.items

    # Build in-degree map and successor adjacency list.
    in_degree: dict[str, int] = {id_: 0 for id_ in items}
    successors: dict[str, list[str]] = {id_: [] for id_ in items}
    for item in items.values():
        for dep in item.needs:
            successors[dep].append(item.id)
            in_degree[item.id] += 1

    # Seed queue with zero-in-degree items, sorted for determinism.
    queue: deque[str] = deque(sorted(id_ for id_, deg in in_degree.items() if deg == 0))

    result: list[str] = []
    while queue:
        node = queue.popleft()
        result.append(node)
        for successor in sorted(successors[node]):
            in_degree[successor] -= 1
            if in_degree[successor] == 0:
                queue.append(successor)

    return result


def layers(graph: Graph) -> list[set[str]]:
    """Return items grouped into parallel-executable layers.

    Layer 0 contains all items with no prerequisites. Each subsequent layer
    contains items whose prerequisites all appear in earlier layers. Every
    item appears in exactly one layer.

    Uses iterative in-degree removal (the same approach as Kahn's algorithm
    but collects each wave into a set rather than a flat list).
    """
    items = graph.items

    # Build in-degree map and successor adjacency list.
    in_degree: dict[str, int] = {id_: 0 for id_ in items}
    successors: dict[str, list[str]] = {id_: [] for id_ in items}
    for item in items.values():
        for dep in item.needs:
            successors[dep].append(item.id)
            in_degree[item.id] += 1

    result: list[set[str]] = []
    current_layer = {id_ for id_, deg in in_degree.items() if deg == 0}

    while current_layer:
        result.append(current_layer)
        next_layer: set[str] = set()
        for node in current_layer:
            for successor in successors[node]:
                in_degree[successor] -= 1
                if in_degree[successor] == 0:
                    next_layer.add(successor)
        current_layer = next_layer

    return result


def ancestors(graph: Graph, item_id: str) -> set[str]:
    """Return the set of all item ids that transitively appear in item_id's needs chain.

    Performs a BFS over the reversed graph (following ``needs`` edges backwards
    from ``item_id``).  The query node itself is excluded from the result.

    Raises:
        UnknownDependencyError: if ``item_id`` is not present in the graph.
    """
    if item_id not in graph.items:
        raise UnknownDependencyError(item_id, item_id)

    # ``needs`` edges already point from dependent → prerequisite, so traversing
    # them directly gives us the reversed (prerequisite) direction we need.
    result: set[str] = set()
    queue: deque[str] = deque(graph.items[item_id].needs)
    while queue:
        current = queue.popleft()
        if current in result:
            continue
        result.add(current)
        for dep in graph.items[current].needs:
            if dep not in result:
                queue.append(dep)
    return result


def descendants(graph: Graph, item_id: str) -> set[str]:
    """Return the set of all item ids that have item_id in their transitive needs chain.

    Performs a BFS over the forward graph (following successor edges from
    ``item_id``).  The query node itself is excluded from the result.

    Raises:
        UnknownDependencyError: if ``item_id`` is not present in the graph.
    """
    if item_id not in graph.items:
        raise UnknownDependencyError(item_id, item_id)

    # Build a successor map: id → list of items that directly need it.
    successors: dict[str, list[str]] = {id_: [] for id_ in graph.items}
    for item in graph.items.values():
        for dep in item.needs:
            successors[dep].append(item.id)

    result: set[str] = set()
    queue: deque[str] = deque(successors[item_id])
    while queue:
        current = queue.popleft()
        if current in result:
            continue
        result.add(current)
        for successor in successors[current]:
            if successor not in result:
                queue.append(successor)
    return result


def bottleneck(graph: Graph, item_id: str) -> int:
    """Return the number of items that transitively depend on item_id.

    A higher value means more items are blocked on this one, making it a
    higher-priority bottleneck.  Returns 0 for leaf nodes (items no other
    item depends on).

    Raises:
        UnknownDependencyError: if ``item_id`` is not present in the graph.
            (Raised naturally by the underlying ``descendants`` call.)
    """
    return len(descendants(graph, item_id))


def analyze(graph: Graph) -> Report:
    """Return a CPM schedule analysis of *graph*.

    Performs a forward pass (earliest start/finish) and a backward pass
    (latest finish/start, slack) over items in topological order.

    Returns:
        A :class:`Report` containing timing dictionaries, the critical-path
        item list, total duration, and bottleneck items.

    For an empty graph, returns a ``Report`` with ``total_duration=0.0`` and
    all collections empty.
    """
    items = graph.items

    # Empty-graph short-circuit (Requirement 10.5).
    if not items:
        return Report(
            earliest_start={},
            earliest_finish={},
            latest_start={},
            latest_finish={},
            slack={},
            critical=[],
            total_duration=0.0,
            bottlenecks=[],
        )

    # Build successor adjacency list (needed for backward pass).
    successors: dict[str, list[str]] = {id_: [] for id_ in items}
    for item in items.values():
        for dep in item.needs:
            successors[dep].append(item.id)

    order = topological_order(graph)

    # --- Forward pass (Requirement 10.1, 10.3, 10.7) ---
    earliest_start: dict[str, float] = {}
    earliest_finish: dict[str, float] = {}

    for id_ in order:
        item = items[id_]
        if item.needs:
            es = max(earliest_finish[pred] for pred in item.needs)
        else:
            es = 0.0
        earliest_start[id_] = es
        earliest_finish[id_] = es + item.weight

    total_duration: float = max(earliest_finish.values())

    # --- Backward pass (Requirement 10.2, 10.6) ---
    latest_finish: dict[str, float] = {}
    latest_start: dict[str, float] = {}
    slack: dict[str, float] = {}

    for id_ in reversed(order):
        item = items[id_]
        succs = successors[id_]
        if succs:
            lf = min(latest_start[s] for s in succs)
        else:
            lf = total_duration
        latest_finish[id_] = lf
        ls = lf - item.weight
        latest_start[id_] = ls
        slack[id_] = ls - earliest_start[id_]

    # --- Critical items: slack == 0 (Requirement 10.4) ---
    critical: list[str] = [id_ for id_ in order if slack[id_] == 0.0]

    # --- Bottleneck items: bottleneck_score > 0 (Requirement 10.1) ---
    bottlenecks: list[str] = [
        id_ for id_ in order if bottleneck(graph, id_) > 0
    ]

    return Report(
        earliest_start=earliest_start,
        earliest_finish=earliest_finish,
        latest_start=latest_start,
        latest_finish=latest_finish,
        slack=slack,
        critical=critical,
        total_duration=total_duration,
        bottlenecks=bottlenecks,
    )


def delay_effect(graph: Graph, item_id: str, extra: float) -> tuple[float, float]:
    """Return (old_duration, new_duration) showing the impact of delaying item_id.

    Constructs a modified graph with the target item's weight increased by
    ``extra``, then compares the total duration from ``analyze`` on both graphs.
    The original graph is never mutated.

    Args:
        graph:   The original dependency graph.
        item_id: The id of the item to delay.
        extra:   The additional weight to apply to the item (should be >= 0).

    Returns:
        A tuple ``(old_duration, new_duration)`` where ``old_duration`` is the
        total duration of the unmodified graph and ``new_duration`` is the total
        duration with the item's weight increased by ``extra``.

    Raises:
        UnknownDependencyError: if ``item_id`` is not present in the graph.
    """
    if item_id not in graph.items:
        raise UnknownDependencyError(item_id, item_id)

    old_report = analyze(graph)
    old_duration = old_report.total_duration

    # Reconstruct items list replacing only the target item's weight.
    target = graph.items[item_id]
    modified_items = [
        Item(
            id=target.id,
            name=target.name,
            weight=target.weight + extra,
            needs=target.needs,
            meta=target.meta,
        )
        if item.id == item_id
        else item
        for item in graph.items.values()
    ]
    modified_graph = Graph(modified_items)

    new_duration = analyze(modified_graph).total_duration

    return (old_duration, new_duration)


def explain(graph: Graph, item_id: str) -> str:
    """Return a plain-language explanation of an item's schedule status.

    For a critical item (slack == 0): states the item is on the critical path.
    For a non-critical item: includes the numeric slack and bottleneck score.

    Args:
        graph:   The dependency graph to analyse.
        item_id: The id of the item to explain.

    Returns:
        A human-readable string describing the item's schedule status.

    Raises:
        UnknownDependencyError: if ``item_id`` is not present in the graph.
    """
    if item_id not in graph.items:
        raise UnknownDependencyError(item_id, item_id)

    report = analyze(graph)

    if item_id in report.critical:
        return f"Item '{item_id}' is on the critical path."

    item_slack = report.slack[item_id]
    item_bottleneck = bottleneck(graph, item_id)
    return (
        f"Item '{item_id}' has {item_slack} slack "
        f"and blocks {item_bottleneck} item(s) transitively."
    )


def plan(
    graph: Graph,
    capacity: float,
    cost: Callable[[Item], float] | None = None,
) -> list[list[str]]:
    """Return a greedy capacity-constrained schedule as a list of periods.

    Each period is a list of item ids whose total cost does not exceed
    ``capacity``.  Topological order is respected: no item is placed in a
    period before all its prerequisites appear in earlier periods.

    **This is a greedy heuristic and is not guaranteed to be optimal.**
    The heuristic prioritises ready items by: lowest slack first, then
    highest bottleneck score, then lexicographically smallest id.

    Args:
        graph:    The dependency graph to schedule.
        capacity: Maximum total cost per period (must be > 0).
        cost:     Optional callable that maps an ``Item`` to its cost.
                  When ``None``, each item's ``weight`` is used as its cost.

    Returns:
        A list of periods; each period is a list of item ids.

    Raises:
        PlanError: if ``capacity <= 0`` or if any single item's cost exceeds
                   ``capacity``.
    """
    if capacity <= 0:
        raise PlanError("capacity must be a positive value")

    items = graph.items
    cost_fn: Callable[[Item], float] = (lambda item: item.weight) if cost is None else cost

    # Pre-compute cost per item and validate no single item exceeds capacity.
    item_cost: dict[str, float] = {}
    for item in items.values():
        c = cost_fn(item)
        if c > capacity:
            raise PlanError(f"item {item.id} cost exceeds capacity")
        item_cost[item.id] = c

    # Pre-compute schedule metrics for priority keys.
    report = analyze(graph) if items else None
    slack_map: dict[str, float] = report.slack if report is not None else {}
    bottleneck_map: dict[str, int] = {id_: bottleneck(graph, id_) for id_ in items}

    # Build in-degree map to track prerequisite fulfilment.
    in_degree: dict[str, int] = {id_: 0 for id_ in items}
    successors: dict[str, list[str]] = {id_: [] for id_ in items}
    for item in items.values():
        for dep in item.needs:
            successors[dep].append(item.id)
            in_degree[item.id] += 1

    # Priority queue of ready items: (slack, -bottleneck_score, item_id).
    ready: list[tuple[float, int, str]] = []
    for id_, deg in in_degree.items():
        if deg == 0:
            heapq.heappush(ready, (slack_map.get(id_, 0.0), -bottleneck_map[id_], id_))

    periods: list[list[str]] = []
    placed: set[str] = set()
    total_items = len(items)

    while len(placed) < total_items:
        # Start a new period.
        current_period: list[str] = []
        period_load: float = 0.0

        # Items that were popped but didn't fit — must be re-added after period.
        deferred: list[tuple[float, int, str]] = []

        # Successors unlocked by placements in this period are deferred to the
        # next period so that every prerequisite appears in an *earlier* period.
        newly_ready: list[tuple[float, int, str]] = []

        while ready:
            slack_val, neg_bn, id_ = heapq.heappop(ready)
            c = item_cost[id_]
            if period_load + c <= capacity:
                current_period.append(id_)
                period_load += c
                placed.add(id_)
                # Unlock successors whose prerequisites are all placed, but
                # do not push them into `ready` until the next period starts.
                for succ in successors[id_]:
                    in_degree[succ] -= 1
                    if in_degree[succ] == 0:
                        newly_ready.append(
                            (slack_map.get(succ, 0.0), -bottleneck_map[succ], succ)
                        )
            else:
                deferred.append((slack_val, neg_bn, id_))

        # Restore deferred items and newly-unlocked items for the next period.
        for entry in deferred:
            heapq.heappush(ready, entry)
        for entry in newly_ready:
            heapq.heappush(ready, entry)

        if current_period:
            periods.append(current_period)
        elif ready:
            # Safety: should not happen (each item cost was validated ≤ capacity).
            # If we somehow got here, raise to avoid an infinite loop.
            raise PlanError("unable to place remaining items; this should not occur")

    return periods

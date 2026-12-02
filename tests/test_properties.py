"""Property-based tests for the skeleton library using Hypothesis."""

from hypothesis import given, settings
from hypothesis import strategies as st

from skeleton._models import Graph, Item
from skeleton._algorithms import topological_order, analyze


# ---------------------------------------------------------------------------
# Shared strategy: valid DAGs
# ---------------------------------------------------------------------------

@st.composite
def valid_graphs(draw) -> Graph:
    """Generate valid DAGs with n items (1–15).

    Items have ids i0…i(n-1). Item k may only depend on items with index < k,
    guaranteeing the graph is acyclic.
    """
    n = draw(st.integers(min_value=1, max_value=15))
    ids = [f"i{k}" for k in range(n)]
    names = [draw(st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd")), min_size=1, max_size=50)) for _ in ids]
    weights = [draw(st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False)) for _ in ids]

    needs = []
    for k in range(n):
        if k == 0:
            preds: list[str] = []
        else:
            preds = draw(
                st.lists(
                    st.sampled_from(ids[:k]),
                    max_size=k,
                    unique=True,
                )
            )
        needs.append(tuple(preds))

    items = [
        Item(id=ids[k], name=names[k], weight=weights[k], needs=needs[k])
        for k in range(n)
    ]
    return Graph(items)


# ---------------------------------------------------------------------------
# Property 1: Topological order respects every dependency edge
# ---------------------------------------------------------------------------

@given(valid_graphs())
@settings(max_examples=100)
def test_topo_order_respects_edges(graph: Graph) -> None:
    # Feature: skeleton-dependency-graph, Property 1: topological order respects every dependency edge
    # Validates: Requirements 6.1, 6.3
    order = topological_order(graph)
    index = {item_id: i for i, item_id in enumerate(order)}

    for item in graph.items.values():
        for dep in item.needs:
            assert index[dep] < index[item.id], (
                f"Dependency '{dep}' of '{item.id}' appears after it in topological order "
                f"(index[{dep!r}]={index[dep]}, index[{item.id!r}]={index[item.id]})"
            )


# ---------------------------------------------------------------------------
# Property 2: All critical items have zero slack and no item has negative slack
# ---------------------------------------------------------------------------

@given(valid_graphs())
@settings(max_examples=100)
def test_critical_items_have_zero_slack_and_no_negative_slack(graph: Graph) -> None:
    # Feature: skeleton-dependency-graph, Property 2: all critical items have zero slack and no item has negative slack
    # Validates: Requirements 10.2, 10.4, 10.6
    report = analyze(graph)

    for item_id in report.critical:
        assert abs(report.slack[item_id]) < 1e-9, (
            f"Critical item '{item_id}' has non-zero slack: {report.slack[item_id]}"
        )

    for item_id, slack_val in report.slack.items():
        assert slack_val >= -1e-9, (
            f"Item '{item_id}' has negative slack: {slack_val}"
        )


# ---------------------------------------------------------------------------
# Property 3: Total duration equals the longest weighted path
# ---------------------------------------------------------------------------

@given(valid_graphs())
@settings(max_examples=100)
def test_total_duration_equals_longest_weighted_path(graph: Graph) -> None:
    # Feature: skeleton-dependency-graph, Property 3: total duration equals the longest weighted path
    # Validates: Requirements 10.3, 10.7
    report = analyze(graph)

    # Compute the longest weighted path independently via DFS/DP from sources.
    items = graph.items

    # Build successor adjacency list.
    successors: dict[str, list[str]] = {id_: [] for id_ in items}
    for item in items.values():
        for dep in item.needs:
            successors[dep].append(item.id)

    # longest_path_ending_at[id] = maximum total weight of any path ending at id (inclusive).
    longest_path_ending_at: dict[str, float] = {}

    # Process items in topological order so dependencies are resolved first.
    topo_order = topological_order(graph)
    for id_ in topo_order:
        item = items[id_]
        if item.needs:
            best_pred = max(longest_path_ending_at[pred] for pred in item.needs)
        else:
            best_pred = 0.0
        longest_path_ending_at[id_] = best_pred + item.weight

    longest_path = max(longest_path_ending_at.values()) if longest_path_ending_at else 0.0

    assert abs(report.total_duration - longest_path) < 1e-9, (
        f"total_duration={report.total_duration} does not match "
        f"independently computed longest path={longest_path}"
    )


# ---------------------------------------------------------------------------
# Property 5: Plan never exceeds capacity, contains every item exactly once,
#              and respects topological order
# ---------------------------------------------------------------------------

@st.composite
def valid_graphs_with_capacity(draw):
    """Generate a valid DAG plus a capacity that every item's weight fits within."""
    graph = draw(valid_graphs())
    max_weight = max((item.weight for item in graph.items.values()), default=0.0)
    # capacity must be > 0 and >= the heaviest item so every item fits.
    capacity = draw(
        st.floats(
            min_value=max(max_weight, 1e-6),
            max_value=max(max_weight, 1e-6) * 10 + 1000.0,
            allow_nan=False,
            allow_infinity=False,
        )
    )
    return graph, capacity


@given(valid_graphs_with_capacity())
@settings(max_examples=100)
def test_plan_capacity_coverage_and_topological_order(args) -> None:
    # Feature: skeleton-dependency-graph, Property 5: plan never exceeds capacity, contains every item exactly once, and respects topological order
    # Validates: Requirements 13.1, 13.2, 13.3
    from skeleton._algorithms import plan

    graph, capacity = args
    periods = plan(graph, capacity)

    # 1. Every period's total weight ≤ capacity.
    for period in periods:
        total = sum(graph.items[item_id].weight for item_id in period)
        assert total <= capacity + 1e-9, (
            f"Period {period} total weight {total} exceeds capacity {capacity}"
        )

    # 2. Every item appears in exactly one period.
    all_placed = [item_id for period in periods for item_id in period]
    assert sorted(all_placed) == sorted(graph.items.keys()), (
        f"Items placed {sorted(all_placed)} != graph items {sorted(graph.items.keys())}"
    )

    # 3. No item appears in a period before all its prerequisites have appeared
    #    in strictly earlier periods.
    period_index: dict[str, int] = {}
    for p_idx, period in enumerate(periods):
        for item_id in period:
            period_index[item_id] = p_idx

    for item in graph.items.values():
        for dep in item.needs:
            assert period_index[dep] < period_index[item.id], (
                f"Prerequisite '{dep}' (period {period_index[dep]}) of "
                f"'{item.id}' (period {period_index[item.id]}) not in an earlier period"
            )

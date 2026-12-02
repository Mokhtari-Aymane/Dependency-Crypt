"""Unit tests for the ``plan`` greedy capacity-constrained planner.

Requirements: 13.1, 13.2, 13.3, 13.4, 13.5, 13.6, 13.7, 13.8
"""

import pytest

from skeleton._models import Graph, Item, PlanError
from skeleton._algorithms import plan


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_item(id_: str, weight: float = 1.0, needs: tuple[str, ...] = ()) -> Item:
    return Item(id=id_, name=id_, weight=weight, needs=needs)


def make_graph(*items: Item) -> Graph:
    return Graph(list(items))


def all_placed_ids(periods: list[list[str]]) -> list[str]:
    """Flatten all periods into a single list of item ids."""
    return [id_ for period in periods for id_ in period]


def period_index(periods: list[list[str]], item_id: str) -> int:
    """Return the period index (0-based) in which item_id was placed."""
    for i, period in enumerate(periods):
        if item_id in period:
            return i
    raise KeyError(f"{item_id!r} not found in any period")


# ---------------------------------------------------------------------------
# Requirement 13.3 — Every item appears exactly once
# ---------------------------------------------------------------------------


class TestEveryItemExactlyOnce:
    def test_single_item(self):
        """A one-item graph produces one period containing that item."""
        g = make_graph(make_item("a", weight=1.0))
        periods = plan(g, capacity=10.0)
        assert all_placed_ids(periods) == ["a"]

    def test_linear_chain(self):
        """Linear chain: each item appears exactly once."""
        a = make_item("a", weight=1.0)
        b = make_item("b", weight=1.0, needs=("a",))
        c = make_item("c", weight=1.0, needs=("b",))
        g = make_graph(a, b, c)
        periods = plan(g, capacity=10.0)
        placed = all_placed_ids(periods)
        assert sorted(placed) == ["a", "b", "c"]
        assert len(placed) == 3

    def test_diamond_graph(self):
        """Diamond (a → b, a → c, b → d, c → d): every item placed once."""
        a = make_item("a", weight=1.0)
        b = make_item("b", weight=1.0, needs=("a",))
        c = make_item("c", weight=1.0, needs=("a",))
        d = make_item("d", weight=1.0, needs=("b", "c"))
        g = make_graph(a, b, c, d)
        periods = plan(g, capacity=10.0)
        placed = all_placed_ids(periods)
        assert sorted(placed) == ["a", "b", "c", "d"]
        assert len(placed) == 4

    def test_no_duplicates_when_capacity_forces_many_periods(self):
        """When capacity is tight, items split across many periods but no item repeats."""
        items = [make_item(f"i{k}", weight=1.0) for k in range(5)]
        g = make_graph(*items)
        periods = plan(g, capacity=1.0)
        placed = all_placed_ids(periods)
        assert len(placed) == 5
        assert len(set(placed)) == 5  # no duplicates


# ---------------------------------------------------------------------------
# Requirement 13.1 — No period's total cost exceeds capacity
# ---------------------------------------------------------------------------


class TestCapacityNotExceeded:
    def test_weight_as_cost_respects_capacity(self):
        """Default cost (weight) keeps each period under capacity."""
        a = make_item("a", weight=3.0)
        b = make_item("b", weight=2.0)
        c = make_item("c", weight=4.0)
        g = make_graph(a, b, c)
        cap = 5.0
        periods = plan(g, capacity=cap)
        for period in periods:
            total = sum(g.items[id_].weight for id_ in period)
            assert total <= cap

    def test_tight_capacity_all_periods_within_limit(self):
        """With capacity equal to max item weight, periods stay within limit."""
        items = [make_item(f"i{k}", weight=float(k + 1)) for k in range(4)]
        g = make_graph(*items)
        cap = max(item.weight for item in g.items.values())
        periods = plan(g, capacity=cap)
        for period in periods:
            total = sum(g.items[id_].weight for id_ in period)
            assert total <= cap

    def test_large_capacity_no_overflow(self):
        """Very large capacity: all items fit in one period, still not exceeding it."""
        items = [make_item(f"i{k}", weight=1.0) for k in range(6)]
        g = make_graph(*items)
        cap = 100.0
        periods = plan(g, capacity=cap)
        for period in periods:
            total = sum(g.items[id_].weight for id_ in period)
            assert total <= cap


# ---------------------------------------------------------------------------
# Requirement 13.2 — Topological ordering respected
# ---------------------------------------------------------------------------


class TestTopologicalOrderingRespected:
    def test_linear_chain_ordering(self):
        """In a linear chain, each item is placed in a later period than its predecessor."""
        a = make_item("a", weight=1.0)
        b = make_item("b", weight=1.0, needs=("a",))
        c = make_item("c", weight=1.0, needs=("b",))
        g = make_graph(a, b, c)
        periods = plan(g, capacity=10.0)
        assert period_index(periods, "a") < period_index(periods, "b")
        assert period_index(periods, "b") < period_index(periods, "c")

    def test_diamond_ordering(self):
        """In a diamond, the merge node d appears after both b and c."""
        a = make_item("a", weight=1.0)
        b = make_item("b", weight=1.0, needs=("a",))
        c = make_item("c", weight=1.0, needs=("a",))
        d = make_item("d", weight=1.0, needs=("b", "c"))
        g = make_graph(a, b, c, d)
        periods = plan(g, capacity=10.0)
        assert period_index(periods, "a") < period_index(periods, "b")
        assert period_index(periods, "a") < period_index(periods, "c")
        assert period_index(periods, "b") < period_index(periods, "d")
        assert period_index(periods, "c") < period_index(periods, "d")

    def test_prerequisites_always_in_earlier_period(self):
        """For every item with prerequisites, all prerequisites precede it in period index."""
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=2.0, needs=("a",))
        c = make_item("c", weight=2.0, needs=("a",))
        d = make_item("d", weight=2.0, needs=("b", "c"))
        e = make_item("e", weight=2.0, needs=("d",))
        g = make_graph(a, b, c, d, e)
        # capacity=3 forces each item into its own period
        periods = plan(g, capacity=3.0)
        for item in g.items.values():
            for dep in item.needs:
                assert period_index(periods, dep) < period_index(periods, item.id), (
                    f"prerequisite {dep!r} not before {item.id!r}"
                )


# ---------------------------------------------------------------------------
# Requirement 13.6 — PlanError raised for capacity <= 0
# ---------------------------------------------------------------------------


class TestPlanErrorForInvalidCapacity:
    def test_zero_capacity_raises(self):
        """capacity=0 raises PlanError."""
        g = make_graph(make_item("a"))
        with pytest.raises(PlanError):
            plan(g, capacity=0)

    def test_negative_capacity_raises(self):
        """Negative capacity raises PlanError."""
        g = make_graph(make_item("a"))
        with pytest.raises(PlanError):
            plan(g, capacity=-1.0)

    def test_very_negative_capacity_raises(self):
        """Strongly negative capacity raises PlanError."""
        g = make_graph(make_item("a"))
        with pytest.raises(PlanError):
            plan(g, capacity=-999.0)

    def test_error_message_mentions_positive(self):
        """PlanError for capacity <= 0 mentions 'positive' in its message."""
        g = make_graph(make_item("a"))
        with pytest.raises(PlanError, match="positive"):
            plan(g, capacity=0)


# ---------------------------------------------------------------------------
# Requirement 13.5 — PlanError raised when a single item's cost > capacity
# ---------------------------------------------------------------------------


class TestPlanErrorForOversizedItem:
    def test_single_item_cost_exceeds_capacity(self):
        """An item with weight > capacity raises PlanError."""
        g = make_graph(make_item("heavy", weight=10.0))
        with pytest.raises(PlanError):
            plan(g, capacity=5.0)

    def test_one_oversized_among_several(self):
        """PlanError is raised even when only one item is oversized."""
        items = [
            make_item("a", weight=1.0),
            make_item("b", weight=1.0),
            make_item("big", weight=20.0),
        ]
        g = make_graph(*items)
        with pytest.raises(PlanError):
            plan(g, capacity=5.0)

    def test_error_message_names_oversized_item(self):
        """PlanError message names the oversized item's id."""
        g = make_graph(make_item("too_heavy", weight=100.0))
        with pytest.raises(PlanError, match="too_heavy"):
            plan(g, capacity=1.0)

    def test_exactly_at_capacity_does_not_raise(self):
        """An item whose cost equals exactly the capacity is accepted."""
        g = make_graph(make_item("exact", weight=5.0))
        periods = plan(g, capacity=5.0)
        assert all_placed_ids(periods) == ["exact"]


# ---------------------------------------------------------------------------
# Requirements 13.7, 13.8 — Custom cost callable
# ---------------------------------------------------------------------------


class TestCustomCostCallable:
    def test_constant_cost_callable(self):
        """cost=lambda item: 1.0 packs items differently than their weights."""
        # Items have varying weights but cost function always returns 1.0.
        a = make_item("a", weight=5.0)
        b = make_item("b", weight=5.0)
        c = make_item("c", weight=5.0)
        g = make_graph(a, b, c)
        # With weight-based cost and capacity=6, only one item fits per period.
        weight_periods = plan(g, capacity=6.0)
        # With constant cost=1.0 and capacity=6, all three fit in one period.
        cost_periods = plan(g, capacity=6.0, cost=lambda item: 1.0)
        assert len(cost_periods) < len(weight_periods)

    def test_custom_cost_still_respects_capacity(self):
        """When a custom cost callable is used, no period exceeds capacity."""
        items = [make_item(f"i{k}", weight=float(k)) for k in range(1, 6)]
        g = make_graph(*items)
        cap = 3.0
        periods = plan(g, capacity=cap, cost=lambda item: 1.0)
        for period in periods:
            total = sum(1.0 for _ in period)
            assert total <= cap

    def test_custom_cost_raises_plan_error_when_exceeds_capacity(self):
        """PlanError is raised when the custom cost of a single item > capacity."""
        g = make_graph(make_item("a", weight=1.0))
        with pytest.raises(PlanError):
            plan(g, capacity=2.0, cost=lambda item: 10.0)

    def test_custom_cost_every_item_placed_once(self):
        """With a custom cost function, every item is still placed exactly once."""
        a = make_item("a", weight=1.0)
        b = make_item("b", weight=2.0, needs=("a",))
        c = make_item("c", weight=3.0, needs=("a",))
        g = make_graph(a, b, c)
        periods = plan(g, capacity=10.0, cost=lambda item: 1.0)
        placed = all_placed_ids(periods)
        assert sorted(placed) == ["a", "b", "c"]
        assert len(placed) == 3

    def test_custom_cost_respects_topological_order(self):
        """With a custom cost function, prerequisites still precede their dependents."""
        a = make_item("a", weight=1.0)
        b = make_item("b", weight=1.0, needs=("a",))
        g = make_graph(a, b)
        periods = plan(g, capacity=10.0, cost=lambda item: 5.0)
        assert period_index(periods, "a") < period_index(periods, "b")

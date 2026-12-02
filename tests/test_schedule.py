"""Unit tests for schedule analysis: analyze, delay_effect, explain.

Requirements: 10.1–10.7, 11.1–11.3, 12.1–12.3
"""

import pytest

from skeleton._models import Graph, Item, UnknownDependencyError
from skeleton._algorithms import analyze, delay_effect, explain


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_item(id_: str, weight: float = 1.0, needs: tuple[str, ...] = ()) -> Item:
    return Item(id=id_, name=id_, weight=weight, needs=needs)


def make_graph(*items: Item) -> Graph:
    return Graph(list(items))


# ---------------------------------------------------------------------------
# analyze
# ---------------------------------------------------------------------------


class TestAnalyze:
    # --- empty graph (Requirement 10.5) ---

    def test_empty_graph_total_duration_zero(self) -> None:
        graph = make_graph()
        report = analyze(graph)
        assert report.total_duration == 0.0

    def test_empty_graph_critical_list_empty(self) -> None:
        graph = make_graph()
        report = analyze(graph)
        assert report.critical == []

    def test_empty_graph_bottlenecks_empty(self) -> None:
        graph = make_graph()
        report = analyze(graph)
        assert report.bottlenecks == []

    def test_empty_graph_all_dicts_empty(self) -> None:
        graph = make_graph()
        report = analyze(graph)
        assert report.earliest_start == {}
        assert report.earliest_finish == {}
        assert report.latest_start == {}
        assert report.latest_finish == {}
        assert report.slack == {}

    # --- single-node graph ---

    def test_single_node_total_duration(self) -> None:
        # weight=5.0, so total_duration must equal 5.0 (Requirement 10.3)
        graph = make_graph(make_item("a", weight=5.0))
        report = analyze(graph)
        assert report.total_duration == 5.0

    def test_single_node_earliest_start_zero(self) -> None:
        graph = make_graph(make_item("a", weight=5.0))
        report = analyze(graph)
        assert report.earliest_start["a"] == 0.0

    def test_single_node_earliest_finish(self) -> None:
        graph = make_graph(make_item("a", weight=5.0))
        report = analyze(graph)
        assert report.earliest_finish["a"] == 5.0

    def test_single_node_slack_is_zero(self) -> None:
        # Sole item is on the critical path → slack = 0 (Requirement 10.2, 10.4)
        graph = make_graph(make_item("a", weight=5.0))
        report = analyze(graph)
        assert report.slack["a"] == 0.0

    def test_single_node_is_critical(self) -> None:
        graph = make_graph(make_item("a", weight=5.0))
        report = analyze(graph)
        assert "a" in report.critical

    # --- linear chain ---
    #
    # Graph:  a(2) → b(3) → c(4)
    # Total duration: 2+3+4 = 9
    # All items on the critical path (slack = 0 for all)
    #
    #   ES    EF    LF    LS    slack
    # a  0     2     2     0     0
    # b  2     5     5     2     0
    # c  5     9     9     5     0

    def test_linear_chain_total_duration(self) -> None:
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        report = analyze(graph)
        assert report.total_duration == 9.0

    def test_linear_chain_earliest_start(self) -> None:
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        report = analyze(graph)
        assert report.earliest_start["a"] == 0.0
        assert report.earliest_start["b"] == 2.0
        assert report.earliest_start["c"] == 5.0

    def test_linear_chain_earliest_finish(self) -> None:
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        report = analyze(graph)
        assert report.earliest_finish["a"] == 2.0
        assert report.earliest_finish["b"] == 5.0
        assert report.earliest_finish["c"] == 9.0

    def test_linear_chain_latest_start(self) -> None:
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        report = analyze(graph)
        assert report.latest_start["a"] == 0.0
        assert report.latest_start["b"] == 2.0
        assert report.latest_start["c"] == 5.0

    def test_linear_chain_latest_finish(self) -> None:
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        report = analyze(graph)
        assert report.latest_finish["a"] == 2.0
        assert report.latest_finish["b"] == 5.0
        assert report.latest_finish["c"] == 9.0

    def test_linear_chain_all_slack_zero(self) -> None:
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        report = analyze(graph)
        for id_ in ("a", "b", "c"):
            assert report.slack[id_] == 0.0

    def test_linear_chain_all_critical(self) -> None:
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        report = analyze(graph)
        assert set(report.critical) == {"a", "b", "c"}

    # --- diamond graph ---
    #
    # top(1) → long(10), top(1) → short(1)
    # long(10) → bottom(1), short(1) → bottom(1)
    #
    # Critical path: top → long → bottom  (duration 12)
    # 'short' has slack = 10 - 1 = 9
    #
    #         ES    EF    LS    LF    slack
    # top      0     1     0     1     0   (critical)
    # long     1    11     1    11     0   (critical)
    # short    1     2    10    11     9   (non-critical)
    # bottom  11    12    11    12     0   (critical)

    def _diamond(self):
        top = Item(id="top", name="top", weight=1.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        bottom = Item(id="bottom", name="bottom", weight=1.0, needs=("long", "short"))
        return make_graph(top, long_, short, bottom)

    def test_diamond_total_duration(self) -> None:
        report = analyze(self._diamond())
        assert report.total_duration == 12.0

    def test_diamond_critical_path(self) -> None:
        # top, long, bottom are critical; short is not
        report = analyze(self._diamond())
        assert set(report.critical) == {"top", "long", "bottom"}
        assert "short" not in report.critical

    def test_diamond_short_has_positive_slack(self) -> None:
        report = analyze(self._diamond())
        assert report.slack["short"] == 9.0

    def test_diamond_critical_items_have_zero_slack(self) -> None:
        report = analyze(self._diamond())
        for id_ in report.critical:
            assert report.slack[id_] == 0.0

    def test_diamond_all_slack_non_negative(self) -> None:
        # Requirement 10.6
        report = analyze(self._diamond())
        for id_, s in report.slack.items():
            assert s >= 0.0, f"Negative slack for {id_}: {s}"

    def test_diamond_earliest_start_short(self) -> None:
        # 'short' depends on 'top' (EF=1), so ES=1
        report = analyze(self._diamond())
        assert report.earliest_start["short"] == 1.0

    def test_diamond_latest_start_short(self) -> None:
        # LS = LF - weight = 11 - 1 = 10
        report = analyze(self._diamond())
        assert report.latest_start["short"] == 10.0

    def test_diamond_bottlenecks_contains_top(self) -> None:
        # 'top' has 3 descendants → bottleneck score > 0
        report = analyze(self._diamond())
        assert "top" in report.bottlenecks

    def test_diamond_bottom_not_in_bottlenecks(self) -> None:
        # 'bottom' is a sink → bottleneck score == 0
        report = analyze(self._diamond())
        assert "bottom" not in report.bottlenecks


# ---------------------------------------------------------------------------
# delay_effect
# ---------------------------------------------------------------------------


class TestDelayEffect:
    # --- zero extra delay (Requirement 11.2) ---

    def test_zero_extra_durations_unchanged(self) -> None:
        a = make_item("a", weight=3.0)
        b = make_item("b", weight=2.0, needs=("a",))
        graph = make_graph(a, b)
        old_dur, new_dur = delay_effect(graph, "a", extra=0.0)
        assert old_dur == new_dur

    def test_zero_extra_on_non_critical_does_not_change_duration(self) -> None:
        # top → long(10), top → short(1); delay short by 0 → no change
        top = Item(id="top", name="top", weight=0.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        old_dur, new_dur = delay_effect(graph, "short", extra=0.0)
        assert old_dur == new_dur
        assert old_dur == 10.0

    # --- positive extra delay (Requirement 11.1) ---

    def test_critical_item_delay_increases_duration(self) -> None:
        a = make_item("a", weight=5.0)
        graph = make_graph(a)
        old_dur, new_dur = delay_effect(graph, "a", extra=3.0)
        assert old_dur == 5.0
        assert new_dur == 8.0

    def test_delay_on_critical_path_propagates(self) -> None:
        # a(2) → b(3) → c(4); delay b by 5 → new total = 2+8+4 = 14
        a = make_item("a", weight=2.0)
        b = make_item("b", weight=3.0, needs=("a",))
        c = make_item("c", weight=4.0, needs=("b",))
        graph = make_graph(a, b, c)
        old_dur, new_dur = delay_effect(graph, "b", extra=5.0)
        assert old_dur == 9.0
        assert new_dur == 14.0

    def test_delay_within_slack_does_not_change_duration(self) -> None:
        # top(0) → long(10), top(0) → short(1); short has slack=9
        # delaying short by 5 (< 9) should not extend total duration
        top = Item(id="top", name="top", weight=0.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        old_dur, new_dur = delay_effect(graph, "short", extra=5.0)
        assert old_dur == 10.0
        assert new_dur == 10.0

    def test_delay_exceeding_slack_extends_duration(self) -> None:
        # top(0) → long(10), top(0) → short(1); short has slack=9
        # delaying short by 15 (> 9) should extend duration by 15-9=6+1=7? No:
        # new weight of short = 16, new total = max(10, 16) = 16
        top = Item(id="top", name="top", weight=0.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        old_dur, new_dur = delay_effect(graph, "short", extra=15.0)
        assert old_dur == 10.0
        assert new_dur == 16.0

    def test_original_graph_not_mutated(self) -> None:
        a = make_item("a", weight=5.0)
        graph = make_graph(a)
        delay_effect(graph, "a", extra=10.0)
        # Original item weight is unchanged
        assert graph.items["a"].weight == 5.0

    def test_returns_tuple_of_floats(self) -> None:
        graph = make_graph(make_item("a", weight=1.0))
        result = delay_effect(graph, "a", extra=1.0)
        assert isinstance(result, tuple)
        assert len(result) == 2

    # --- missing item raises UnknownDependencyError (Requirement 11.3) ---

    def test_missing_item_raises_unknown_dependency_error(self) -> None:
        graph = make_graph(make_item("a", weight=1.0))
        with pytest.raises(UnknownDependencyError):
            delay_effect(graph, "nonexistent", extra=1.0)

    def test_missing_item_error_names_missing_id(self) -> None:
        graph = make_graph(make_item("a", weight=1.0))
        with pytest.raises(UnknownDependencyError) as exc_info:
            delay_effect(graph, "ghost", extra=0.0)
        assert exc_info.value.missing_id == "ghost"


# ---------------------------------------------------------------------------
# explain
# ---------------------------------------------------------------------------


class TestExplain:
    # --- critical item (Requirement 12.1) ---

    def test_critical_item_output_contains_id(self) -> None:
        graph = make_graph(make_item("alpha", weight=5.0))
        result = explain(graph, "alpha")
        assert "alpha" in result

    def test_critical_item_output_mentions_critical_path(self) -> None:
        graph = make_graph(make_item("alpha", weight=5.0))
        result = explain(graph, "alpha")
        assert "critical" in result.lower()

    def test_critical_item_in_chain(self) -> None:
        # a → b: both critical
        a = make_item("a", weight=3.0)
        b = make_item("b", weight=2.0, needs=("a",))
        graph = make_graph(a, b)
        result_a = explain(graph, "a")
        result_b = explain(graph, "b")
        assert "a" in result_a and "critical" in result_a.lower()
        assert "b" in result_b and "critical" in result_b.lower()

    def test_critical_item_output_is_string(self) -> None:
        graph = make_graph(make_item("x", weight=1.0))
        assert isinstance(explain(graph, "x"), str)

    # --- non-critical item (Requirement 12.2) ---

    def test_non_critical_item_output_contains_id(self) -> None:
        # top(0) → long(10), top(0) → short(1); 'short' is non-critical
        top = Item(id="top", name="top", weight=0.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        result = explain(graph, "short")
        assert "short" in result

    def test_non_critical_item_output_contains_slack(self) -> None:
        # slack for 'short' = 9.0
        top = Item(id="top", name="top", weight=0.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        result = explain(graph, "short")
        # The numeric slack (9.0) must appear in the output
        assert "9.0" in result or "9" in result

    def test_non_critical_item_output_contains_bottleneck_score(self) -> None:
        # 'short' is a leaf → bottleneck score = 0
        top = Item(id="top", name="top", weight=0.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        result = explain(graph, "short")
        assert "0" in result

    def test_non_critical_item_with_descendants(self) -> None:
        # top(0) → mid(1) → long(10), top(0) → mid(1) is not critical
        # but wait: let's make a case where non-critical has descendants
        # a(0) → b(1) → sink(10), a(0) → c(1) → sink(10)
        # Actually simpler: root(0) → branch(1), root(0) → critical(10)
        # branch has slack=9, bottleneck score=0 (leaf)
        # Let's test branch(1) → leaf(0) for bottleneck score > 0
        root = Item(id="root", name="root", weight=0.0)
        critical_ = Item(id="critical", name="critical", weight=10.0, needs=("root",))
        branch = Item(id="branch", name="branch", weight=1.0, needs=("root",))
        leaf = Item(id="leaf", name="leaf", weight=0.0, needs=("branch",))
        graph = make_graph(root, critical_, branch, leaf)
        # 'branch' has slack=9, bottleneck score=1 (blocks 'leaf')
        result = explain(graph, "branch")
        assert "branch" in result
        assert "1" in result  # bottleneck score

    def test_non_critical_output_is_string(self) -> None:
        top = Item(id="top", name="top", weight=0.0)
        long_ = Item(id="long", name="long", weight=10.0, needs=("top",))
        short = Item(id="short", name="short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        assert isinstance(explain(graph, "short"), str)

    # --- missing item raises UnknownDependencyError (Requirement 12.3) ---

    def test_missing_item_raises_unknown_dependency_error(self) -> None:
        graph = make_graph(make_item("a", weight=1.0))
        with pytest.raises(UnknownDependencyError):
            explain(graph, "nonexistent")

    def test_missing_item_error_names_missing_id(self) -> None:
        graph = make_graph(make_item("a", weight=1.0))
        with pytest.raises(UnknownDependencyError) as exc_info:
            explain(graph, "phantom")
        assert exc_info.value.missing_id == "phantom"

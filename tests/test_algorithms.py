"""Unit tests for skeleton._algorithms: topological_order, layers, ancestors, descendants, bottleneck."""

import pytest

from skeleton._models import Graph, Item, UnknownDependencyError
from skeleton._algorithms import (
    ancestors,
    bottleneck,
    descendants,
    layers,
    topological_order,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_item(id_: str, needs: tuple[str, ...] = ()) -> Item:
    return Item(id=id_, name=id_, weight=1.0, needs=needs)


def make_graph(*items: Item) -> Graph:
    return Graph(list(items))


# ---------------------------------------------------------------------------
# topological_order
# ---------------------------------------------------------------------------


class TestTopologicalOrder:
    def test_empty_graph(self) -> None:
        graph = make_graph()
        result = topological_order(graph)
        assert result == []

    def test_single_node(self) -> None:
        graph = make_graph(make_item("a"))
        result = topological_order(graph)
        assert result == ["a"]

    def test_linear_chain(self) -> None:
        # a → b → c  (c needs b, b needs a)
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("b",))
        graph = make_graph(a, b, c)
        result = topological_order(graph)
        assert result.index("a") < result.index("b")
        assert result.index("b") < result.index("c")
        assert len(result) == 3

    def test_diamond(self) -> None:
        # top → left, top → right, left → bottom, right → bottom
        top = make_item("top")
        left = make_item("left", needs=("top",))
        right = make_item("right", needs=("top",))
        bottom = make_item("bottom", needs=("left", "right"))
        graph = make_graph(top, left, right, bottom)
        result = topological_order(graph)
        assert len(result) == 4
        idx = {v: i for i, v in enumerate(result)}
        assert idx["top"] < idx["left"]
        assert idx["top"] < idx["right"]
        assert idx["left"] < idx["bottom"]
        assert idx["right"] < idx["bottom"]

    def test_all_items_present(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("a",))
        graph = make_graph(a, b, c)
        result = topological_order(graph)
        assert set(result) == {"a", "b", "c"}

    def test_deterministic_output(self) -> None:
        """Running twice on the same graph produces identical results."""
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("a",))
        graph = make_graph(a, b, c)
        assert topological_order(graph) == topological_order(graph)


# ---------------------------------------------------------------------------
# layers
# ---------------------------------------------------------------------------


class TestLayers:
    def test_diamond(self) -> None:
        # Layer 0: top; Layer 1: left, right; Layer 2: bottom
        top = make_item("top")
        left = make_item("left", needs=("top",))
        right = make_item("right", needs=("top",))
        bottom = make_item("bottom", needs=("left", "right"))
        graph = make_graph(top, left, right, bottom)
        result = layers(graph)
        assert result[0] == {"top"}
        assert result[1] == {"left", "right"}
        assert result[2] == {"bottom"}

    def test_parallel_chains(self) -> None:
        # Two independent chains: a→b and x→y
        a = make_item("a")
        b = make_item("b", needs=("a",))
        x = make_item("x")
        y = make_item("y", needs=("x",))
        graph = make_graph(a, b, x, y)
        result = layers(graph)
        assert result[0] == {"a", "x"}
        assert result[1] == {"b", "y"}

    def test_every_item_in_exactly_one_layer(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("b",))
        d = make_item("d")
        graph = make_graph(a, b, c, d)
        result = layers(graph)
        all_items: list[str] = []
        for layer in result:
            all_items.extend(layer)
        # No item appears twice
        assert len(all_items) == len(set(all_items))
        # Every item appears somewhere
        assert set(all_items) == {"a", "b", "c", "d"}

    def test_no_item_before_its_prerequisites(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("b",))
        graph = make_graph(a, b, c)
        result = layers(graph)
        layer_index = {}
        for idx, layer in enumerate(result):
            for item_id in layer:
                layer_index[item_id] = idx
        for item in graph.items.values():
            for dep in item.needs:
                assert layer_index[dep] < layer_index[item.id]

    def test_empty_graph(self) -> None:
        graph = make_graph()
        result = layers(graph)
        assert result == []

    def test_single_node(self) -> None:
        graph = make_graph(make_item("only"))
        result = layers(graph)
        assert result == [{"only"}]


# ---------------------------------------------------------------------------
# ancestors
# ---------------------------------------------------------------------------


class TestAncestors:
    def test_root_has_no_ancestors(self) -> None:
        graph = make_graph(make_item("a"))
        assert ancestors(graph, "a") == set()

    def test_direct_ancestors(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        graph = make_graph(a, b)
        assert ancestors(graph, "b") == {"a"}

    def test_transitive_ancestors(self) -> None:
        # a → b → c; ancestors of c should be {a, b}
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("b",))
        graph = make_graph(a, b, c)
        assert ancestors(graph, "c") == {"a", "b"}

    def test_diamond_ancestors(self) -> None:
        # top → left, top → right, left → bottom, right → bottom
        # ancestors of bottom: top, left, right
        top = make_item("top")
        left = make_item("left", needs=("top",))
        right = make_item("right", needs=("top",))
        bottom = make_item("bottom", needs=("left", "right"))
        graph = make_graph(top, left, right, bottom)
        assert ancestors(graph, "bottom") == {"top", "left", "right"}

    def test_query_node_excluded(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        graph = make_graph(a, b)
        result = ancestors(graph, "b")
        assert "b" not in result

    def test_unknown_item_raises(self) -> None:
        graph = make_graph(make_item("a"))
        with pytest.raises(UnknownDependencyError) as exc_info:
            ancestors(graph, "nonexistent")
        assert exc_info.value.missing_id == "nonexistent"


# ---------------------------------------------------------------------------
# descendants
# ---------------------------------------------------------------------------


class TestDescendants:
    def test_leaf_has_no_descendants(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        graph = make_graph(a, b)
        assert descendants(graph, "b") == set()

    def test_direct_descendants(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        graph = make_graph(a, b)
        assert descendants(graph, "a") == {"b"}

    def test_transitive_descendants(self) -> None:
        # a → b → c; descendants of a should be {b, c}
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("b",))
        graph = make_graph(a, b, c)
        assert descendants(graph, "a") == {"b", "c"}

    def test_diamond_descendants(self) -> None:
        # top → left, top → right, left → bottom, right → bottom
        # descendants of top: left, right, bottom
        top = make_item("top")
        left = make_item("left", needs=("top",))
        right = make_item("right", needs=("top",))
        bottom = make_item("bottom", needs=("left", "right"))
        graph = make_graph(top, left, right, bottom)
        assert descendants(graph, "top") == {"left", "right", "bottom"}

    def test_query_node_excluded(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        graph = make_graph(a, b)
        result = descendants(graph, "a")
        assert "a" not in result

    def test_unknown_item_raises(self) -> None:
        graph = make_graph(make_item("a"))
        with pytest.raises(UnknownDependencyError) as exc_info:
            descendants(graph, "nonexistent")
        assert exc_info.value.missing_id == "nonexistent"


# ---------------------------------------------------------------------------
# bottleneck
# ---------------------------------------------------------------------------


class TestBottleneck:
    def test_leaf_node_returns_zero(self) -> None:
        a = make_item("a")
        b = make_item("b", needs=("a",))
        graph = make_graph(a, b)
        assert bottleneck(graph, "b") == 0

    def test_root_with_many_descendants(self) -> None:
        # a → b → c → d; bottleneck of a = 3
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("b",))
        d = make_item("d", needs=("c",))
        graph = make_graph(a, b, c, d)
        assert bottleneck(graph, "a") == 3

    def test_bottleneck_equals_descendant_count(self) -> None:
        top = make_item("top")
        left = make_item("left", needs=("top",))
        right = make_item("right", needs=("top",))
        bottom = make_item("bottom", needs=("left", "right"))
        graph = make_graph(top, left, right, bottom)
        assert bottleneck(graph, "top") == len(descendants(graph, "top"))

    def test_mid_chain_node(self) -> None:
        # a → b → c; bottleneck of b = 1 (only c)
        a = make_item("a")
        b = make_item("b", needs=("a",))
        c = make_item("c", needs=("b",))
        graph = make_graph(a, b, c)
        assert bottleneck(graph, "b") == 1

    def test_isolated_node_returns_zero(self) -> None:
        graph = make_graph(make_item("solo"))
        assert bottleneck(graph, "solo") == 0

    def test_unknown_item_raises(self) -> None:
        graph = make_graph(make_item("a"))
        with pytest.raises(UnknownDependencyError) as exc_info:
            bottleneck(graph, "ghost")
        assert exc_info.value.missing_id == "ghost"


# ---------------------------------------------------------------------------
# explain
# ---------------------------------------------------------------------------

from skeleton._algorithms import explain


class TestExplain:
    def test_critical_item_mentions_id_and_critical_path(self) -> None:
        # Single item is trivially on the critical path.
        graph = make_graph(Item(id="a", name="A", weight=5.0))
        result = explain(graph, "a")
        assert "a" in result
        assert "critical" in result.lower()

    def test_critical_item_in_chain(self) -> None:
        # a → b: both have zero slack → both critical.
        a = Item(id="a", name="A", weight=3.0)
        b = Item(id="b", name="B", weight=2.0, needs=("a",))
        graph = make_graph(a, b)
        result_a = explain(graph, "a")
        result_b = explain(graph, "b")
        assert "a" in result_a and "critical" in result_a.lower()
        assert "b" in result_b and "critical" in result_b.lower()

    def test_non_critical_item_mentions_slack_and_bottleneck(self) -> None:
        # top → long (weight 10), top → short (weight 1).
        # 'short' has slack = 9 and bottleneck score = 0.
        top = Item(id="top", name="Top", weight=0.0)
        long_ = Item(id="long", name="Long", weight=10.0, needs=("top",))
        short = Item(id="short", name="Short", weight=1.0, needs=("top",))
        graph = make_graph(top, long_, short)
        result = explain(graph, "short")
        assert "short" in result
        # Slack should appear as a number in the string.
        assert "9.0" in result or "9" in result
        # Bottleneck score (0) should appear.
        assert "0" in result

    def test_non_critical_item_has_id_in_result(self) -> None:
        top = Item(id="alpha", name="Alpha", weight=0.0)
        long_ = Item(id="beta", name="Beta", weight=10.0, needs=("alpha",))
        short = Item(id="gamma", name="Gamma", weight=1.0, needs=("alpha",))
        graph = make_graph(top, long_, short)
        result = explain(graph, "gamma")
        assert "gamma" in result

    def test_unknown_item_raises_unknown_dependency_error(self) -> None:
        graph = make_graph(make_item("a"))
        with pytest.raises(UnknownDependencyError) as exc_info:
            explain(graph, "missing")
        assert exc_info.value.missing_id == "missing"

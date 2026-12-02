"""Tests for DOT export."""

from skeleton import Graph, Item, to_dot


def test_to_dot_is_unchanged_when_palette_is_not_passed() -> None:
    graph = Graph([
        Item(id="a", name="A", weight=1.0),
        Item(id="b", name="B", weight=1.0, needs=("a",)),
    ])

    assert to_dot(graph) == (
        "digraph {\n"
        '    "a" [label="a"];\n'
        '    "b" [label="b"];\n'
        '    "a" -> "b";\n'
        "}"
    )

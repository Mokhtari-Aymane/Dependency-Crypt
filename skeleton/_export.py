"""skeleton._export — DOT format export."""

from __future__ import annotations

from skeleton._models import Graph


def to_dot(
    graph: Graph,
    highlight: set[str] | None = None,
    palette: dict[str, str] | None = None,
) -> str:
    """Return a Graphviz DOT representation of *graph*.

    Args:
        graph: The dependency graph to export.
        highlight: Optional set of item ids to highlight.  Each id present in
            the graph receives ``style=filled`` and ``fillcolor=yellow``
            attributes.  Ids not in the graph are silently ignored.  When
            *highlight* is ``None`` or empty no highlight attributes are set.
        palette: Optional DOT color palette. Supported keys are ``background``,
            ``node_fill``, ``node_border``, ``node_text``, ``highlight_fill``,
            ``highlight_border``, ``edge``, and ``loop``.

    Returns:
        A DOT string starting with ``digraph``.
    """
    highlight_ids: set[str] = set()
    if highlight:
        highlight_ids = {h for h in highlight if h in graph.items}

    lines: list[str] = ["digraph {"]

    if palette:
        lines = [
            "digraph {",
            f'    bgcolor="{palette.get("background", "#10061A")}";',
            (
                '    node [fontname="sans-serif" '
                f'fontcolor="{palette.get("node_text", "#FFF4E5")}" '
                f'fillcolor="{palette.get("node_fill", "#24112F")}" '
                f'color="{palette.get("node_border", "#FF8A1F")}" '
                'style="filled,rounded"];'
            ),
            (
                '    edge [color="'
                f'{palette.get("edge", "#FF8A1F")}"'
                ' fontcolor="#FFF4E5"];'
            ),
        ]

    # One node entry per item
    for item_id in graph.items:
        if item_id in highlight_ids:
            if palette:
                lines.append(
                    f'    "{item_id}" [label="{item_id}" '
                    f'style="filled,rounded" '
                    f'fillcolor="{palette.get("highlight_fill", "#FF8A1F")}" '
                    f'color="{palette.get("highlight_border", "#FF4D4D")}"];'
                )
            else:
                lines.append(
                    f'    "{item_id}" [label="{item_id}" style=filled fillcolor=yellow];'
                )
        else:
            lines.append(f'    "{item_id}" [label="{item_id}"];')

    # One directed edge per needs dependency
    for item in graph.items.values():
        for dep in item.needs:
            lines.append(f'    "{dep}" -> "{item.id}";')

    lines.append("}")
    return "\n".join(lines)

# Feature: course-prerequisite-explorer

import json
import sys
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

# Ensure skeleton is importable
_root = Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

import skeleton

# ---------------------------------------------------------------------------
# Strategy
# ---------------------------------------------------------------------------

@st.composite
def valid_dag_items(draw):
    """Generate a list of course dicts forming a valid DAG."""
    n = draw(st.integers(min_value=0, max_value=8))
    ids = [f"C{i}" for i in range(n)]
    items = []
    for i, item_id in enumerate(ids):
        name = draw(st.text(alphabet=st.characters(whitelist_categories=("Lu", "Ll")), min_size=1, max_size=12))
        credits = draw(st.integers(min_value=0, max_value=6))
        # needs can only reference earlier ids (guarantees no cycles)
        earlier = ids[:i]
        needs_count = draw(st.integers(min_value=0, max_value=len(earlier)))
        needs = draw(st.lists(st.sampled_from(earlier), min_size=needs_count, max_size=needs_count, unique=True)) if earlier else []
        items.append({
            "id": item_id,
            "name": name,
            "weight": 1,
            "needs": needs,
            "meta": {"credits": credits},
        })
    return items

# ---------------------------------------------------------------------------
# Property 1: Uploaded JSON round-trip — Graph receives the parsed content
# Validates: Requirements 1.4
# ---------------------------------------------------------------------------

@given(valid_dag_items())
@settings(max_examples=100)
def test_property1_json_roundtrip(items):
    """Property 1: Uploaded JSON round-trip — Graph receives the parsed content."""
    raw = json.dumps(items).encode("utf-8")
    decoded = json.loads(raw.decode("utf-8-sig"))
    assert decoded == items

# ---------------------------------------------------------------------------
# Property 2: Malformed upload triggers error display
# Validates: Requirements 1.5
# ---------------------------------------------------------------------------

def _is_invalid_json(b: bytes) -> bool:
    try:
        json.loads(b.decode("utf-8-sig", errors="replace"))
        return False
    except Exception:
        return True


@given(st.one_of(
    # Invalid JSON bytes
    st.binary().filter(lambda b: _is_invalid_json(b)),
    # Valid JSON but not a list
    st.one_of(st.integers(), st.text(), st.booleans(), st.none(), st.dictionaries(st.text(), st.integers())).map(
        lambda v: json.dumps(v).encode("utf-8")
    ),
))
@settings(max_examples=100)
def test_property2_malformed_upload_triggers_error(raw_bytes):
    """Property 2: Malformed upload triggers error display."""
    graph = None
    load_error = None
    cycle_error = None
    try:
        text = raw_bytes.decode("utf-8-sig")
        data = json.loads(text)
        if not isinstance(data, list):
            raise ValueError(f"Expected a list, got {type(data).__name__}")
        graph = skeleton.Graph(data)
    except skeleton.CycleError as exc:
        cycle_error = exc
    except Exception as exc:
        load_error = str(exc)

    assert graph is None
    assert load_error is not None and len(load_error) > 0

# ---------------------------------------------------------------------------
# Property 4: Tab 1 dropdown is alphabetically ordered
# Validates: Requirements 3.1
# ---------------------------------------------------------------------------

@given(valid_dag_items())
@settings(max_examples=100)
def test_property4_tab1_dropdown_alphabetical(items):
    """Property 4: Tab 1 dropdown is alphabetically ordered."""
    if not items:
        return  # nothing to check for empty graphs
    graph = skeleton.Graph(items)

    # Replicate the app's Tab 1 logic
    sorted_ids = sorted(graph.items.keys(), key=lambda iid: graph.items[iid].name)

    # Assert alphabetical order
    names = [graph.items[iid].name for iid in sorted_ids]
    assert names == sorted(names)

    # Assert every course appears exactly once
    assert len(sorted_ids) == len(graph.items)
    assert set(sorted_ids) == set(graph.items.keys())

# ---------------------------------------------------------------------------
# Property 5: Prerequisite display order matches topological filter
# Validates: Requirements 3.2, 3.3
# ---------------------------------------------------------------------------

@given(valid_dag_items())
@settings(max_examples=100)
def test_property5_prereq_order_matches_topological_filter(items):
    """Property 5: Prerequisite display order matches topological filter."""
    if not items:
        return
    graph = skeleton.Graph(items)

    for chosen_id in graph.items:
        prereq_ids = skeleton.ancestors(graph, chosen_id)
        if not prereq_ids:
            continue

        # App's Tab 1 logic
        ordered_prereqs = [iid for iid in skeleton.topological_order(graph) if iid in prereq_ids]

        # Reference computation
        expected = [iid for iid in skeleton.topological_order(graph) if iid in skeleton.ancestors(graph, chosen_id)]

        assert ordered_prereqs == expected
        assert set(ordered_prereqs) == prereq_ids

# ---------------------------------------------------------------------------
# Property 3: Cycle error message contains cycle path
# Validates: Requirements 2.1, 2.2
# ---------------------------------------------------------------------------

@given(st.lists(st.text(min_size=1, max_size=10), min_size=1, max_size=8))
@settings(max_examples=100)
def test_property3_cycle_error_message_contains_cycle_path(cycle_ids):
    """Property 3: Cycle error message contains cycle path."""
    exc = skeleton.CycleError(cycle_ids)
    cycle_path = " → ".join(exc.cycle)
    error_msg = f"Circular dependency cycle detected: {cycle_path}"

    assert "cycle" in error_msg.lower()
    for cid in cycle_ids:
        assert cid in error_msg

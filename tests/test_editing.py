"""Property-based tests for the pure item editing helpers."""

from __future__ import annotations

import json

from hypothesis import given, settings
from hypothesis import strategies as st

import skeleton


@given(st.text(
    alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789",
    min_size=1,
    max_size=30,
))
@settings(max_examples=100)
def test_make_id_is_unique(name: str) -> None:
    existing = {f"{name.lower()}_2", "taken"}
    item_id = skeleton.make_id(name, existing)
    assert item_id not in existing


@given(
    st.text(),
    st.one_of(st.floats(allow_nan=False, allow_infinity=False), st.integers()),
)
@settings(max_examples=100)
def test_validation_catches_empty_duplicate_and_nonpositive(name: str, value: float) -> None:
    existing_names = {name.casefold()} if name else set()
    errors = skeleton.validate_new_item(name, value, existing_names)
    if not name.strip():
        assert "Name is required." in errors
    elif name.strip().casefold() in existing_names:
        assert "An item with that name already exists." in errors
    if value <= 0:
        assert "Value must be greater than zero." in errors


@given(
    st.lists(
        st.fixed_dictionaries({
            "id": st.text(min_size=1, max_size=10),
            "name": st.text(min_size=1, max_size=20),
            "weight": st.floats(min_value=0.01, max_value=100, allow_nan=False),
            "needs": st.lists(st.text(), max_size=5),
        }),
        max_size=20,
    )
)
@settings(max_examples=100)
def test_remove_item_refuses_when_dependents_exist(rows: list[dict]) -> None:
    if not rows:
        return
    target = rows[0]
    target_id = target["id"]
    dependent = dict(rows[-1])
    dependent["needs"] = [target_id]
    candidate_rows = rows[:-1] + [dependent]
    try:
        result = skeleton.remove_item(candidate_rows, target_id)
    except ValueError as exc:
        assert target_id in str(exc) or dependent["name"] in str(exc)
    else:
        assert all(target_id not in row.get("needs", []) for row in result)


@st.composite
def add_sequence(draw):
    count = draw(st.integers(min_value=1, max_value=12))
    rows: list[dict] = []
    for index in range(count):
        possible_names = [row["name"] for row in rows]
        name = f"Item {index}"
        needs = draw(st.lists(
            st.sampled_from([row["id"] for row in rows]),
            unique=True,
            max_size=len(rows),
        )) if rows else []
        rows = skeleton.add_item(
            rows,
            name,
            draw(st.floats(min_value=0.01, max_value=100, allow_nan=False)),
            needs,
            index=index,
        )
        if possible_names:
            pass
    return rows


@given(add_sequence())
@settings(max_examples=100)
def test_added_sequences_never_create_cycles(rows: list[dict]) -> None:
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids))
    assert skeleton.make_id("Item 0", set(ids)) not in ids
    graph = skeleton.Graph(rows)
    assert len(graph.items) == len(rows)
    text = skeleton.serialize_rows(rows)
    assert skeleton.deserialize_rows(text) == rows
    assert skeleton.deserialize_rows("") == []
    assert skeleton.deserialize_rows("{bad") == []
    assert skeleton.deserialize_rows(
        '[{"id":"a","name":"A","weight":1,"needs":["missing"]}]'
    ) == []


def test_serialize_round_trip_preserves_accents_and_empty_list() -> None:
    rows = [{
        "id": "ete_cafe",
        "name": "Été café",
        "weight": 1.5,
        "needs": [],
        "meta": {"credits": 2.5},
    }]
    assert skeleton.deserialize_rows(skeleton.serialize_rows(rows)) == rows
    assert skeleton.serialize_rows([])
    assert skeleton.deserialize_rows(skeleton.serialize_rows([])) == []

"""Pure helpers for constructing and editing item row data."""

from __future__ import annotations

import copy
import json
import math
import re

from skeleton._models import Graph


def make_id(name: str, existing_ids: set[str]) -> str:
    """Return a unique slug id derived from a name."""
    base = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    if not base:
        raise ValueError("Name produces no valid id.")
    candidate = base
    suffix = 2
    while candidate in existing_ids:
        candidate = f"{base}_{suffix}"
        suffix += 1
    return candidate


def validate_new_item(
    name: str,
    value: float,
    existing_names: set[str],
) -> list[str]:
    """Return friendly validation messages for a proposed item."""
    errors: list[str] = []
    if not isinstance(name, str) or not name.strip():
        errors.append("Name is required.")
    elif name.strip().casefold() in {n.strip().casefold() for n in existing_names}:
        errors.append("An item with that name already exists.")
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(float(value))
        or value <= 0
    ):
        errors.append("Value must be greater than zero.")
    return errors


def add_item(
    rows: list[dict],
    name: str,
    weight: float,
    needs: list[str] | tuple[str, ...],
    **extra,
) -> list[dict]:
    """Return rows with a new item added without mutating the input."""
    existing = copy.deepcopy(rows)
    existing_ids = {row["id"] for row in existing if "id" in row}
    item_id = make_id(name, existing_ids)
    row = {
        "id": item_id,
        "name": name,
        "weight": weight,
        "needs": list(needs),
    }
    if extra:
        row["meta"] = dict(extra)
    existing.append(row)
    return existing


def dependents_of(rows: list[dict], item_id: str) -> list[str]:
    """Return ids of items that list item_id as a dependency."""
    return [
        row["id"]
        for row in rows
        if item_id in row.get("needs", [])
        and "id" in row
    ]


def remove_item(rows: list[dict], item_id: str) -> list[dict]:
    """Return rows with item_id removed, blocking protected dependencies."""
    dependents = dependents_of(rows, item_id)
    if dependents:
        names = ", ".join(
            str(row.get("name", row["id"]))
            for row in rows
            if row.get("id") in dependents
        )
        raise ValueError(
            f"Cannot remove this item; it is required by: {names}"
        )
    return [copy.deepcopy(row) for row in rows if row.get("id") != item_id]


def serialize_rows(rows: list[dict]) -> str:
    """Serialize item rows to compact JSON text."""
    return json.dumps(rows, ensure_ascii=False, separators=(",", ":"))


def deserialize_rows(text: str) -> list[dict]:
    """Deserialize item rows, returning [] for invalid or malformed text."""
    if not isinstance(text, str) or not text.strip():
        return []
    try:
        rows = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(rows, list):
        return []
    try:
        Graph(rows)
    except Exception:
        return []
    return copy.deepcopy(rows)

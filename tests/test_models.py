"""Unit tests for the Item frozen dataclass (Requirements 1.1–1.5)."""

import pytest
from dataclasses import FrozenInstanceError

from skeleton._models import Item


# ---------------------------------------------------------------------------
# Valid construction
# ---------------------------------------------------------------------------

class TestItemValidConstruction:
    def test_all_fields_explicit(self):
        item = Item(id="a", name="Alpha", weight=1.5, needs=("b", "c"), meta={"k": "v"})
        assert item.id == "a"
        assert item.name == "Alpha"
        assert item.weight == 1.5
        assert item.needs == ("b", "c")
        assert item.meta == {"k": "v"}

    def test_needs_defaults_to_empty_tuple(self):
        """Requirement 1.3 — needs defaults to empty tuple."""
        item = Item(id="x", name="X", weight=0.0)
        assert item.needs == ()

    def test_meta_defaults_to_empty_dict(self):
        """Requirement 1.4 — meta defaults to empty dict."""
        item = Item(id="x", name="X", weight=0.0)
        assert item.meta == {}

    def test_weight_int_coerced_to_float(self):
        """Integer weight is accepted and coerced to float."""
        item = Item(id="x", name="X", weight=10)
        assert isinstance(item.weight, float)
        assert item.weight == 10.0

    def test_weight_zero_boundary(self):
        item = Item(id="x", name="X", weight=0.0)
        assert item.weight == 0.0

    def test_weight_max_boundary(self):
        item = Item(id="x", name="X", weight=999_999_999.99)
        assert item.weight == 999_999_999.99

    def test_id_max_length(self):
        long_id = "a" * 255
        item = Item(id=long_id, name="X", weight=1.0)
        assert item.id == long_id

    def test_name_max_length(self):
        long_name = "b" * 255
        item = Item(id="x", name=long_name, weight=1.0)
        assert item.name == long_name

    def test_needs_list_coerced_to_tuple(self):
        """needs supplied as a list is coerced to a tuple."""
        item = Item(id="x", name="X", weight=1.0, needs=["a", "b"])
        assert isinstance(item.needs, tuple)
        assert item.needs == ("a", "b")

    def test_needs_as_generator(self):
        """needs supplied as a generator is coerced to a tuple."""
        item = Item(id="x", name="X", weight=1.0, needs=(s for s in ["a"]))
        assert item.needs == ("a",)

    def test_meta_with_various_values(self):
        item = Item(id="x", name="X", weight=1.0, meta={"n": 42, "flag": True})
        assert item.meta["n"] == 42


# ---------------------------------------------------------------------------
# Immutability (Requirement 1.2)
# ---------------------------------------------------------------------------

class TestItemImmutability:
    def test_cannot_assign_id(self):
        item = Item(id="x", name="X", weight=1.0)
        with pytest.raises(FrozenInstanceError):
            item.id = "y"

    def test_cannot_assign_name(self):
        item = Item(id="x", name="X", weight=1.0)
        with pytest.raises(FrozenInstanceError):
            item.name = "Y"

    def test_cannot_assign_weight(self):
        item = Item(id="x", name="X", weight=1.0)
        with pytest.raises(FrozenInstanceError):
            item.weight = 2.0

    def test_cannot_assign_needs(self):
        item = Item(id="x", name="X", weight=1.0)
        with pytest.raises(FrozenInstanceError):
            item.needs = ("a",)

    def test_cannot_assign_meta(self):
        item = Item(id="x", name="X", weight=1.0)
        with pytest.raises(FrozenInstanceError):
            item.meta = {}

    def test_original_fields_unchanged_after_failed_assignment(self):
        item = Item(id="x", name="X", weight=1.0)
        try:
            item.id = "z"
        except FrozenInstanceError:
            pass
        assert item.id == "x"


# ---------------------------------------------------------------------------
# Validation errors (Requirement 1.5)
# ---------------------------------------------------------------------------

class TestItemIdValidation:
    def test_empty_id_raises(self):
        with pytest.raises(ValueError, match="id"):
            Item(id="", name="X", weight=1.0)

    def test_id_too_long_raises(self):
        with pytest.raises(ValueError, match="id"):
            Item(id="a" * 256, name="X", weight=1.0)

    def test_non_string_id_raises(self):
        with pytest.raises((ValueError, TypeError)):
            Item(id=123, name="X", weight=1.0)  # type: ignore[arg-type]


class TestItemNameValidation:
    def test_empty_name_raises(self):
        with pytest.raises(ValueError, match="name"):
            Item(id="x", name="", weight=1.0)

    def test_name_too_long_raises(self):
        with pytest.raises(ValueError, match="name"):
            Item(id="x", name="b" * 256, weight=1.0)


class TestItemWeightValidation:
    def test_weight_below_zero_raises(self):
        with pytest.raises(ValueError, match="weight"):
            Item(id="x", name="X", weight=-0.001)

    def test_weight_above_max_raises(self):
        with pytest.raises(ValueError, match="weight"):
            Item(id="x", name="X", weight=999_999_999.991)

    def test_bool_weight_raises(self):
        """bool is a subclass of int but should not be accepted as weight."""
        with pytest.raises(ValueError, match="weight"):
            Item(id="x", name="X", weight=True)  # type: ignore[arg-type]

    def test_string_weight_raises(self):
        with pytest.raises(ValueError, match="weight"):
            Item(id="x", name="X", weight="1.0")  # type: ignore[arg-type]


class TestItemNeedsValidation:
    def test_non_iterable_needs_raises(self):
        with pytest.raises(ValueError, match="needs"):
            Item(id="x", name="X", weight=1.0, needs=42)  # type: ignore[arg-type]

    def test_needs_with_non_string_element_raises(self):
        with pytest.raises(ValueError, match="needs"):
            Item(id="x", name="X", weight=1.0, needs=(1, 2))  # type: ignore[arg-type]

    def test_needs_with_mixed_types_raises(self):
        with pytest.raises(ValueError, match="needs"):
            Item(id="x", name="X", weight=1.0, needs=("a", 2))  # type: ignore[arg-type]


class TestItemMetaValidation:
    def test_non_dict_meta_raises(self):
        with pytest.raises(ValueError, match="meta"):
            Item(id="x", name="X", weight=1.0, meta=[("k", "v")])  # type: ignore[arg-type]

    def test_list_meta_raises(self):
        with pytest.raises(ValueError, match="meta"):
            Item(id="x", name="X", weight=1.0, meta=["a", "b"])  # type: ignore[arg-type]

    def test_string_meta_raises(self):
        with pytest.raises(ValueError, match="meta"):
            Item(id="x", name="X", weight=1.0, meta="not a dict")  # type: ignore[arg-type]


# ===========================================================================
# Graph tests (Requirements 2.1–2.6, 3.1, 4.1, 4.3, 5.1, 5.4)
# ===========================================================================

import json
import tempfile
import os
from types import MappingProxyType

from skeleton._models import Graph, DuplicateIdError, UnknownDependencyError, CycleError


def _item(id_, name=None, weight=1.0, needs=()):
    """Helper to construct an Item concisely."""
    return Item(id=id_, name=name or id_, weight=weight, needs=needs)


# ---------------------------------------------------------------------------
# Graph construction from Item objects (Requirement 2.1)
# ---------------------------------------------------------------------------

class TestGraphConstructionFromItems:
    def test_empty_graph(self):
        g = Graph([])
        assert len(g.items) == 0

    def test_single_item(self):
        item = _item("a")
        g = Graph([item])
        assert "a" in g.items
        assert g.items["a"] is item

    def test_multiple_items_all_stored(self):
        items = [_item("a"), _item("b"), _item("c")]
        g = Graph(items)
        assert set(g.items.keys()) == {"a", "b", "c"}
        assert len(g.items) == 3

    def test_items_indexed_by_id(self):
        a = _item("a")
        b = _item("b", needs=("a",))
        g = Graph([a, b])
        assert g.items["a"] is a
        assert g.items["b"] is b

    def test_item_with_dependency(self):
        a = _item("a")
        b = _item("b", needs=("a",))
        g = Graph([a, b])
        assert g.items["b"].needs == ("a",)


# ---------------------------------------------------------------------------
# Graph construction from dicts (Requirements 2.2, 2.3)
# ---------------------------------------------------------------------------

class TestGraphConstructionFromDicts:
    def test_single_dict(self):
        g = Graph([{"id": "a", "name": "Alpha", "weight": 1.0}])
        assert "a" in g.items
        assert g.items["a"].name == "Alpha"

    def test_multiple_dicts(self):
        dicts = [
            {"id": "a", "name": "A", "weight": 0.0},
            {"id": "b", "name": "B", "weight": 2.0, "needs": ["a"]},
        ]
        g = Graph(dicts)
        assert len(g.items) == 2
        assert g.items["b"].needs == ("a",)

    def test_dict_missing_required_field_raises(self):
        """Missing 'weight' in a dict must raise ValueError (Req 2.3)."""
        with pytest.raises((ValueError, TypeError)):
            Graph([{"id": "x", "name": "X"}])  # missing weight

    def test_dict_wrong_type_for_field_raises(self):
        """weight='bad' must raise ValueError (Req 2.3)."""
        with pytest.raises(ValueError):
            Graph([{"id": "x", "name": "X", "weight": "bad"}])

    def test_mixed_items_and_dicts(self):
        """Graph accepts a mix of Item objects and dicts."""
        item_a = _item("a")
        g = Graph([item_a, {"id": "b", "name": "B", "weight": 1.0, "needs": ["a"]}])
        assert set(g.items.keys()) == {"a", "b"}

    def test_unsupported_type_raises(self):
        with pytest.raises((ValueError, TypeError)):
            Graph(["not_an_item_or_dict"])  # type: ignore[list-item]


# ---------------------------------------------------------------------------
# Graph.from_json (Requirements 2.4, 2.5)
# ---------------------------------------------------------------------------

class TestGraphFromJson:
    def _json_string(self, items_data):
        return json.dumps(items_data)

    def test_from_json_string_single_item(self):
        s = self._json_string([{"id": "a", "name": "A", "weight": 1.0}])
        g = Graph.from_json(s)
        assert "a" in g.items

    def test_from_json_string_multiple_items(self):
        s = self._json_string([
            {"id": "a", "name": "A", "weight": 1.0},
            {"id": "b", "name": "B", "weight": 2.0, "needs": ["a"]},
        ])
        g = Graph.from_json(s)
        assert len(g.items) == 2

    def test_from_json_temp_file(self):
        data = [{"id": "x", "name": "X", "weight": 5.0}]
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(data, f)
            fname = f.name
        try:
            g = Graph.from_json(fname)
            assert "x" in g.items
            assert g.items["x"].weight == 5.0
        finally:
            os.unlink(fname)

    def test_from_json_path_object(self):
        data = [{"id": "p", "name": "P", "weight": 3.0}]
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(data, f)
            fname = f.name
        try:
            from pathlib import Path
            g = Graph.from_json(Path(fname))
            assert "p" in g.items
        finally:
            os.unlink(fname)

    def test_from_json_malformed_string_raises(self):
        """Malformed JSON string must raise ValueError (Req 2.5)."""
        with pytest.raises(ValueError):
            Graph.from_json("{not valid json}")

    def test_from_json_missing_file_raises(self):
        """Path to a non-existent file must raise ValueError (Req 2.5)."""
        with pytest.raises(ValueError):
            Graph.from_json("/no/such/file/ever_exists_12345.json")

    def test_from_json_file_with_bad_json_raises(self):
        """File whose content is not valid JSON must raise ValueError (Req 2.5)."""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            f.write("not json at all }{")
            fname = f.name
        try:
            with pytest.raises(ValueError):
                Graph.from_json(fname)
        finally:
            os.unlink(fname)

    def test_from_json_item_count_matches(self):
        """Item count after from_json equals JSON object count (Req 2.4)."""
        data = [
            {"id": "i1", "name": "I1", "weight": 1.0},
            {"id": "i2", "name": "I2", "weight": 2.0},
            {"id": "i3", "name": "I3", "weight": 3.0},
        ]
        g = Graph.from_json(json.dumps(data))
        assert len(g.items) == 3


# ---------------------------------------------------------------------------
# Read-only .items mapping (Requirement 2.6)
# ---------------------------------------------------------------------------

class TestGraphItemsReadOnly:
    def test_items_property_returns_mapping(self):
        g = Graph([_item("a")])
        assert isinstance(g.items, MappingProxyType)

    def test_assignment_raises_type_error(self):
        """Direct key assignment on .items must raise TypeError (Req 2.6)."""
        g = Graph([_item("a")])
        new_item = _item("b")
        with pytest.raises(TypeError):
            g.items["b"] = new_item  # type: ignore[index]

    def test_deletion_raises_type_error(self):
        g = Graph([_item("a")])
        with pytest.raises(TypeError):
            del g.items["a"]  # type: ignore[attr-defined]

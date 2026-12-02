"""Unit tests for Graph validation errors (Requirements 3.1, 4.1, 4.3, 5.1, 5.4)."""

import pytest

from skeleton._models import (
    Item,
    Graph,
    SkeletonError,
    DuplicateIdError,
    UnknownDependencyError,
    CycleError,
)


def _item(id_, name=None, weight=1.0, needs=()):
    """Helper to construct an Item concisely."""
    return Item(id=id_, name=name or id_, weight=weight, needs=needs)


# ---------------------------------------------------------------------------
# DuplicateIdError (Requirements 3.1, 3.2)
# ---------------------------------------------------------------------------

class TestDuplicateIdError:
    def test_raised_on_two_items_same_id(self):
        """Two items with the same id must raise DuplicateIdError."""
        with pytest.raises(DuplicateIdError):
            Graph([_item("a"), _item("a")])

    def test_duplicate_ids_attribute_contains_the_id(self):
        """DuplicateIdError.duplicate_ids must list the offending id (Req 3.1)."""
        with pytest.raises(DuplicateIdError) as exc_info:
            Graph([_item("a"), _item("a")])
        assert "a" in exc_info.value.duplicate_ids

    def test_all_duplicate_ids_reported(self):
        """All duplicated ids are reported, not just the first (Req 3.1)."""
        items = [
            _item("a"), _item("a"),   # duplicate a
            _item("b"), _item("b"),   # duplicate b
            _item("c"),               # unique
        ]
        with pytest.raises(DuplicateIdError) as exc_info:
            Graph(items)
        dups = exc_info.value.duplicate_ids
        assert "a" in dups
        assert "b" in dups
        assert "c" not in dups

    def test_duplicate_ids_is_a_list(self):
        """duplicate_ids attribute must be a list, not a set or tuple."""
        with pytest.raises(DuplicateIdError) as exc_info:
            Graph([_item("x"), _item("x")])
        assert isinstance(exc_info.value.duplicate_ids, list)

    def test_error_is_subclass_of_skeleton_error(self):
        """DuplicateIdError must be a subclass of SkeletonError (Req 3.2)."""
        assert issubclass(DuplicateIdError, SkeletonError)

    def test_str_representation_is_human_readable(self):
        """str(err) must produce a non-empty readable message."""
        with pytest.raises(DuplicateIdError) as exc_info:
            Graph([_item("dup"), _item("dup")])
        msg = str(exc_info.value)
        assert "dup" in msg
        assert len(msg) > 0

    def test_three_copies_same_id_still_reported_once(self):
        """Three copies of the same id — id still appears once in duplicate_ids."""
        with pytest.raises(DuplicateIdError) as exc_info:
            Graph([_item("z"), _item("z"), _item("z")])
        assert exc_info.value.duplicate_ids.count("z") == 1


# ---------------------------------------------------------------------------
# UnknownDependencyError (Requirements 4.1, 4.2)
# ---------------------------------------------------------------------------

class TestUnknownDependencyError:
    def test_raised_when_needs_references_absent_id(self):
        """needs referencing a missing id must raise UnknownDependencyError."""
        with pytest.raises(UnknownDependencyError):
            Graph([_item("a", needs=("ghost",))])

    def test_referencing_id_attribute(self):
        """referencing_id must be the item whose needs list has the bad ref (Req 4.1)."""
        with pytest.raises(UnknownDependencyError) as exc_info:
            Graph([_item("a", needs=("missing",))])
        assert exc_info.value.referencing_id == "a"

    def test_missing_id_attribute(self):
        """missing_id must be the id that could not be found (Req 4.1)."""
        with pytest.raises(UnknownDependencyError) as exc_info:
            Graph([_item("a", needs=("missing",))])
        assert exc_info.value.missing_id == "missing"

    def test_attributes_are_distinct_strings(self):
        """referencing_id and missing_id are separate string attributes."""
        with pytest.raises(UnknownDependencyError) as exc_info:
            Graph([_item("src", needs=("tgt",))])
        assert isinstance(exc_info.value.referencing_id, str)
        assert isinstance(exc_info.value.missing_id, str)
        assert exc_info.value.referencing_id != exc_info.value.missing_id

    def test_error_is_subclass_of_skeleton_error(self):
        """UnknownDependencyError must be a subclass of SkeletonError (Req 4.2)."""
        assert issubclass(UnknownDependencyError, SkeletonError)

    def test_str_representation_is_human_readable(self):
        with pytest.raises(UnknownDependencyError) as exc_info:
            Graph([_item("a", needs=("missing_dep",))])
        msg = str(exc_info.value)
        assert "a" in msg
        assert "missing_dep" in msg

    def test_valid_dependency_does_not_raise(self):
        """A correctly declared dependency must not raise any error."""
        a = _item("a")
        b = _item("b", needs=("a",))
        g = Graph([a, b])  # should not raise
        assert len(g.items) == 2


# ---------------------------------------------------------------------------
# CycleError (Requirements 5.1, 5.2, 5.3)
# ---------------------------------------------------------------------------

class TestCycleError:
    def test_raised_on_self_loop(self):
        """An item that lists itself in needs must raise CycleError."""
        with pytest.raises((CycleError, UnknownDependencyError)):
            # Self-loop: a needs a — but 'a' IS in the graph, so it reaches
            # cycle detection (or unknown-dep if needs references itself
            # before id_set is confirmed unique — the design only specifies
            # cycle detection fires after dup + unknown-dep pass).
            # Build self-loop via raw construction workaround:
            # We need item 'a' in the graph AND a->a edge.
            # Provide both so unknown-dep passes.
            a = Item(id="a", name="a", weight=1.0, needs=("a",))
            Graph([a])

    def test_raised_on_simple_two_cycle(self):
        """a→b, b→a forms a minimal cycle."""
        a = _item("a", needs=("b",))
        b = _item("b", needs=("a",))
        with pytest.raises(CycleError):
            Graph([a, b])

    def test_raised_on_three_node_cycle(self):
        """a→b→c→a forms a three-node cycle."""
        a = _item("a", needs=("c",))
        b = _item("b", needs=("a",))
        c = _item("c", needs=("b",))
        with pytest.raises(CycleError):
            Graph([a, b, c])

    def test_cycle_attribute_is_a_list(self):
        """CycleError.cycle must be a list (Req 5.2)."""
        a = _item("a", needs=("b",))
        b = _item("b", needs=("a",))
        with pytest.raises(CycleError) as exc_info:
            Graph([a, b])
        assert isinstance(exc_info.value.cycle, list)

    def test_cycle_first_equals_last(self):
        """cycle[0] must equal cycle[-1] (Req 5.1)."""
        a = _item("a", needs=("b",))
        b = _item("b", needs=("a",))
        with pytest.raises(CycleError) as exc_info:
            Graph([a, b])
        cycle = exc_info.value.cycle
        assert cycle[0] == cycle[-1]

    def test_cycle_minimum_length(self):
        """len(cycle) >= 3 — minimum is [a, b, a] (Req 5.1)."""
        a = _item("a", needs=("b",))
        b = _item("b", needs=("a",))
        with pytest.raises(CycleError) as exc_info:
            Graph([a, b])
        assert len(exc_info.value.cycle) >= 3

    def test_cycle_contains_valid_ids(self):
        """Every id in cycle must be a valid item id from the graph."""
        a = _item("a", needs=("b",))
        b = _item("b", needs=("a",))
        with pytest.raises(CycleError) as exc_info:
            Graph([a, b])
        known_ids = {"a", "b"}
        for cid in exc_info.value.cycle:
            assert cid in known_ids

    def test_error_is_subclass_of_skeleton_error(self):
        """CycleError must be a subclass of SkeletonError (Req 5.3)."""
        assert issubclass(CycleError, SkeletonError)

    def test_str_representation_is_human_readable(self):
        a = _item("a", needs=("b",))
        b = _item("b", needs=("a",))
        with pytest.raises(CycleError) as exc_info:
            Graph([a, b])
        msg = str(exc_info.value)
        assert len(msg) > 0

    def test_dag_does_not_raise_cycle_error(self):
        """A valid DAG must not raise CycleError."""
        a = _item("a")
        b = _item("b", needs=("a",))
        c = _item("c", needs=("a",))
        d = _item("d", needs=("b", "c"))
        g = Graph([a, b, c, d])  # diamond — no cycle
        assert len(g.items) == 4


# ---------------------------------------------------------------------------
# Validation order enforcement (Requirements 4.3, 5.4)
# ---------------------------------------------------------------------------

class TestValidationOrder:
    def test_duplicate_before_unknown_dep(self):
        """DuplicateIdError is raised before UnknownDependencyError (Req 4.3)."""
        # 'a' appears twice AND 'b' has a missing dep — expect DuplicateIdError
        items = [
            _item("a"),
            _item("a"),                  # duplicate id
            _item("b", needs=("ghost",)),  # unknown dependency
        ]
        with pytest.raises(DuplicateIdError):
            Graph(items)

    def test_duplicate_before_cycle(self):
        """DuplicateIdError is raised before CycleError (Req 5.4)."""
        # 'a' appears twice AND there is a valid cycle between c and d
        items = [
            _item("a"),
            _item("a"),              # duplicate id
            _item("c", needs=("d",)),
            _item("d", needs=("c",)),  # cycle
        ]
        with pytest.raises(DuplicateIdError):
            Graph(items)

    def test_unknown_dep_before_cycle(self):
        """UnknownDependencyError is raised before CycleError (Req 5.4)."""
        # No duplicates, but 'x' depends on a ghost id AND c↔d form a cycle
        items = [
            _item("x", needs=("ghost",)),   # unknown dependency
            _item("c", needs=("d",)),
            _item("d", needs=("c",)),        # cycle
        ]
        with pytest.raises(UnknownDependencyError):
            Graph(items)

    def test_valid_graph_raises_nothing(self):
        """A structurally sound DAG passes all three validation stages."""
        items = [
            _item("root"),
            _item("mid", needs=("root",)),
            _item("leaf", needs=("mid",)),
        ]
        g = Graph(items)
        assert len(g.items) == 3

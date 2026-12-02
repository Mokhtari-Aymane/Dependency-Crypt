"""skeleton._models — data types and error hierarchy."""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType


# ---------------------------------------------------------------------------
# Item dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Item:
    """A single node in a dependency graph."""

    id: str
    name: str
    weight: float
    needs: tuple[str, ...] = field(default_factory=tuple)
    meta: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        # id
        if not isinstance(self.id, str) or not self.id:
            raise ValueError("field 'id': must be a non-empty string")
        if len(self.id) > 255:
            raise ValueError("field 'id': must be 255 characters or fewer")

        # name
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("field 'name': must be a non-empty string")
        if len(self.name) > 255:
            raise ValueError("field 'name': must be 255 characters or fewer")

        # weight — accept int or float, then coerce to float
        if not isinstance(self.weight, (int, float)) or isinstance(self.weight, bool):
            raise ValueError("field 'weight': must be a numeric value")
        if not (0.0 <= self.weight <= 999_999_999.99):
            raise ValueError(
                "field 'weight': must be in the range [0.0, 999999999.99]"
            )
        # Coerce int → float via object.__setattr__ (frozen dataclass workaround)
        object.__setattr__(self, "weight", float(self.weight))

        # needs — coerce to tuple of strings
        try:
            coerced_needs = tuple(self.needs)
        except TypeError:
            raise ValueError("field 'needs': must be iterable")
        for item in coerced_needs:
            if not isinstance(item, str):
                raise ValueError("field 'needs': all elements must be strings")
        object.__setattr__(self, "needs", coerced_needs)

        # meta
        if not isinstance(self.meta, dict):
            raise ValueError("field 'meta': must be a dict")


# ---------------------------------------------------------------------------
# Error hierarchy
# ---------------------------------------------------------------------------

class SkeletonError(Exception):
    """Base class for all skeleton library errors."""


class DuplicateIdError(SkeletonError):
    """Raised when two or more items share the same id.

    Attributes:
        duplicate_ids: list of every id that appears more than once.
    """

    def __init__(self, duplicate_ids: list[str]) -> None:
        self.duplicate_ids: list[str] = duplicate_ids
        super().__init__(
            f"Duplicate item ids detected: {duplicate_ids}"
        )


class UnknownDependencyError(SkeletonError):
    """Raised when an item's needs reference an id not present in the graph.

    Attributes:
        referencing_id: id of the item whose needs list contains the bad ref.
        missing_id: the id that could not be found.
    """

    def __init__(self, referencing_id: str, missing_id: str) -> None:
        self.referencing_id: str = referencing_id
        self.missing_id: str = missing_id
        super().__init__(
            f"Item '{referencing_id}' depends on unknown id '{missing_id}'"
        )


class CycleError(SkeletonError):
    """Raised when the dependency graph contains a cycle.

    Attributes:
        cycle: list of item ids forming the cycle; first and last element are
               the same and len(cycle) >= 3.
    """

    def __init__(self, cycle: list[str]) -> None:
        self.cycle: list[str] = cycle
        super().__init__(
            f"Cycle detected: {' -> '.join(cycle)}"
        )


class PlanError(SkeletonError):
    """Raised by plan() for capacity or cost violations."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


# ---------------------------------------------------------------------------
# Report dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Report:
    """Result of a CPM schedule analysis on a Graph.

    All timing dictionaries map item id → float value.
    """

    earliest_start: dict[str, float]
    earliest_finish: dict[str, float]
    latest_start: dict[str, float]
    latest_finish: dict[str, float]
    slack: dict[str, float]
    critical: list[str]
    total_duration: float
    bottlenecks: list[str]


# ---------------------------------------------------------------------------
# Graph class
# ---------------------------------------------------------------------------


class Graph:
    """A validated directed acyclic graph of Items.

    Construction runs three validation passes in fixed order:
    1. Duplicate-id check  → DuplicateIdError
    2. Unknown-dependency  → UnknownDependencyError (first violation)
    3. Cycle detection     → CycleError (iterative DFS, three-colour)
    """

    def __init__(self, items: Iterable["Item | dict"]) -> None:
        # --- Convert dicts to Items ---
        raw: list[Item] = []
        for entry in items:
            if isinstance(entry, dict):
                raw.append(Item(**entry))   # ValueError propagates on bad dict
            elif isinstance(entry, Item):
                raw.append(entry)
            else:
                raise ValueError(
                    f"Expected Item or dict, got {type(entry).__name__}"
                )

        # --- Stage 1: duplicate-id check ---
        seen: dict[str, int] = {}
        for item in raw:
            seen[item.id] = seen.get(item.id, 0) + 1
        duplicates = [id_ for id_, count in seen.items() if count > 1]
        if duplicates:
            raise DuplicateIdError(sorted(duplicates))

        id_set: set[str] = set(seen)

        # --- Stage 2: unknown-dependency check ---
        for item in raw:
            for dep in item.needs:
                if dep not in id_set:
                    raise UnknownDependencyError(item.id, dep)

        # --- Stage 3: cycle detection (iterative DFS, three-colour) ---
        WHITE, GREY, BLACK = 0, 1, 2
        colour: dict[str, int] = {item.id: WHITE for item in raw}
        parent: dict[str, str | None] = {item.id: None for item in raw}
        adj: dict[str, list[str]] = {item.id: list(item.needs) for item in raw}

        for start in (item.id for item in raw):
            if colour[start] != WHITE:
                continue
            # Iterative DFS: stack holds (node, iterator-over-neighbours)
            stack: list[tuple[str, Iterator[str]]] = [
                (start, iter(adj[start]))
            ]
            colour[start] = GREY
            while stack:
                node, neighbours = stack[-1]
                try:
                    neighbour = next(neighbours)
                    if colour[neighbour] == GREY:
                        # Back-edge found → reconstruct cycle
                        cycle: list[str] = [neighbour]
                        cur = node
                        while cur != neighbour:
                            cycle.append(cur)
                            cur = parent[cur]  # type: ignore[assignment]
                        cycle.append(neighbour)
                        cycle.reverse()
                        raise CycleError(cycle)
                    if colour[neighbour] == WHITE:
                        colour[neighbour] = GREY
                        parent[neighbour] = node
                        stack.append((neighbour, iter(adj[neighbour])))
                except StopIteration:
                    colour[node] = BLACK
                    stack.pop()

        self._items: MappingProxyType[str, Item] = MappingProxyType(
            {item.id: item for item in raw}
        )

    @property
    def items(self) -> Mapping[str, "Item"]:
        """Read-only mapping from item id to Item.

        Assignment raises TypeError (MappingProxyType).
        """
        return self._items

    @classmethod
    def from_json(cls, source: "str | Path") -> "Graph":
        """Construct a Graph from a JSON string or a path to a JSON file.

        Detection: if *source* is a str, try json.loads first; if it parses
        successfully the argument is treated as a JSON string.  If json.loads
        raises JSONDecodeError, the string is treated as a file path.
        Path objects are always treated as file paths.

        Raises ValueError for malformed JSON, missing files, or file content
        that is not valid JSON — before attempting graph construction.
        """
        raw_str: str

        if isinstance(source, Path):
            # Always a file path
            path = source
            try:
                raw_str = path.read_text(encoding="utf-8")
            except FileNotFoundError:
                raise ValueError(f"File not found: {source}")
            except OSError as exc:
                raise ValueError(f"Cannot read file '{source}': {exc}") from exc
            try:
                data = json.loads(raw_str)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"File '{source}' does not contain valid JSON: {exc}"
                ) from exc
        else:
            # str: try json.loads to detect a JSON string vs a file path
            source_str: str = source
            try:
                data = json.loads(source_str)
                # Parsed successfully → treat as a JSON string literal
            except json.JSONDecodeError:
                # Not valid JSON → treat as a file path
                path = Path(source_str)
                try:
                    raw_str = path.read_text(encoding="utf-8")
                except FileNotFoundError:
                    raise ValueError(f"File not found: '{source_str}'")
                except OSError as exc:
                    raise ValueError(
                        f"Cannot read file '{source_str}': {exc}"
                    ) from exc
                try:
                    data = json.loads(raw_str)
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"File '{source_str}' does not contain valid JSON: {exc}"
                    ) from exc

        if not isinstance(data, list):
            raise ValueError(
                "JSON must contain a list of item objects at the root level"
            )

        return cls(data)

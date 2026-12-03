"""Area inputs that keep one stored value in sq ft.

The stored value (e.g. ``state["size_sqft"]``) is only written by
``commit_display``, which runs when the user edits a field. Switching units
only re-renders the stored value in the other unit, so toggling back and
forth can never change it.
"""

from __future__ import annotations

import math
from collections.abc import MutableMapping
from dataclasses import dataclass
from typing import Any

from src.model import sqft_to_sqm, sqm_to_sqft


@dataclass(frozen=True)
class AreaField:
    min_sqft: int
    max_sqft: int
    step_sqft: int
    step_sqm: int

    def bounds(self, metric: bool) -> tuple[int, int, int]:
        """(min, max, step) in the display unit; m² bounds stay inside the sq ft range."""
        if not metric:
            return self.min_sqft, self.max_sqft, self.step_sqft
        return (
            math.ceil(sqft_to_sqm(self.min_sqft)),
            math.floor(sqft_to_sqm(self.max_sqft)),
            self.step_sqm,
        )

    def to_display(self, sqft: float, metric: bool) -> int:
        lo, hi, _ = self.bounds(metric)
        value = sqft_to_sqm(sqft) if metric else sqft
        return max(lo, min(hi, round(value)))

    def from_display(self, value: float, metric: bool) -> int:
        sqft = sqm_to_sqft(value) if metric else value
        return max(self.min_sqft, min(self.max_sqft, round(sqft)))


SIZE_FIELD = AreaField(300, 15000, 50, 5)
LOT_FIELD = AreaField(500, 200000, 100, 10)


def widget_key(state_key: str, metric: bool) -> str:
    return f"{state_key}__{'sqm' if metric else 'sqft'}"


def sync_display(
    state: MutableMapping[Any, Any],
    state_key: str,
    field: AreaField,
    metric: bool,
    override_sqft: float | None = None,
) -> None:
    """Set the active widget's value from the stored sq ft value. Never writes state_key."""
    sqft = override_sqft if override_sqft is not None else state[state_key]
    state[widget_key(state_key, metric)] = field.to_display(sqft, metric)


def commit_display(
    state: MutableMapping[Any, Any], state_key: str, field: AreaField, metric: bool
) -> None:
    """on_change callback: write the user's edit back to the stored sq ft value."""
    state[state_key] = field.from_display(state[widget_key(state_key, metric)], metric)

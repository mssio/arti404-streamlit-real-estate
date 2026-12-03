import pytest

from src.units import LOT_FIELD, SIZE_FIELD, commit_display, sync_display


def test_toggle_round_trip_never_changes_stored_values():
    state = {"size_sqft": 2150, "lot_sqft": 5400}
    for metric in [True, False, True, False]:
        sync_display(state, "size_sqft", SIZE_FIELD, metric)
        sync_display(state, "lot_sqft", LOT_FIELD, metric)
    assert state["size_sqft"] == 2150 and state["lot_sqft"] == 5400
    assert state["size_sqft__sqft"] == 2150 and state["lot_sqft__sqft"] == 5400
    assert state["size_sqft__sqm"] == 200 and state["lot_sqft__sqm"] == 502


@pytest.mark.parametrize("sqft", range(300, 15001, 50))
def test_round_trip_sweep_size(sqft):
    state = {"size_sqft": sqft}
    sync_display(state, "size_sqft", SIZE_FIELD, True)
    sync_display(state, "size_sqft", SIZE_FIELD, False)
    assert state["size_sqft"] == sqft == state["size_sqft__sqft"]


def test_sqm_edit_writes_back_sqft():
    state = {"size_sqft": 2150, "size_sqft__sqm": 300}
    commit_display(state, "size_sqft", SIZE_FIELD, True)
    assert state["size_sqft"] == 3229


def test_bounds_in_both_units():
    assert SIZE_FIELD.bounds(False) == (300, 15000, 50)
    assert SIZE_FIELD.bounds(True) == (28, 1393, 5)
    assert LOT_FIELD.bounds(False) == (500, 200000, 100)
    assert LOT_FIELD.bounds(True) == (47, 18580, 10)


def test_commit_display_at_sqm_bounds_stays_in_sqft_bounds():
    for value in SIZE_FIELD.bounds(True)[:2]:
        state = {"size_sqft__sqm": value}
        commit_display(state, "size_sqft", SIZE_FIELD, True)
        assert 300 <= state["size_sqft"] <= 15000


def test_override_displays_value_without_storing():
    state = {"lot_sqft": 5400}
    sync_display(state, "lot_sqft", LOT_FIELD, False, override_sqft=5005)
    assert state["lot_sqft__sqft"] == 5005 and state["lot_sqft"] == 5400

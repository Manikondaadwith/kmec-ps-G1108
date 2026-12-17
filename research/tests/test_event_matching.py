"""Regression checks for the historical maximum-cardinality event matcher."""
from research.postprocessing import match_events


def test_empty_inputs():
    assert match_events([], [(0, 10)]) == []
    assert match_events([(0, 10)], []) == []


def test_boundary_and_collar():
    assert match_events([(0, 5)], [(5, 10)], 0) == [(0, 0)]
    assert match_events([(0, 5)], [(35, 40)], 30) == [(0, 0)]
    assert match_events([(0, 5)], [(35.01, 40)], 30) == []


def test_one_to_one():
    assert len(match_events([(0, 5), (6, 10)], [(3, 8)], 0)) == 1


def test_augmenting_path_recovers_maximum_cardinality():
    # First alarm can match either reference; second can match only the first.
    assert set(match_events([(0, 10), (0, 2)], [(0, 1), (9, 10)], 0)) == {(0, 1), (1, 0)}

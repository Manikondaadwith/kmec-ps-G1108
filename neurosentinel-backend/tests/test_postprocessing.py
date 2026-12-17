import numpy as np
from app.pipeline.postprocessing import refine_scores, generate_events, THRESHOLD


def test_constant_recording_has_no_alarms():
    starts = np.arange(200)
    scores = refine_scores(np.full(200, .2), starts)
    assert np.allclose(scores, 0)
    assert generate_events(starts, scores) == []


def test_merge_before_duration_filter_and_four_second_windows():
    starts = np.array([0, 1, 2, 10, 11, 12])
    scores = np.full(len(starts), THRESHOLD + 1)
    assert generate_events(starts, scores) == [(0., 16.)]


def test_short_isolated_window_is_not_an_event():
    assert generate_events(np.array([0]), np.array([THRESHOLD + 1])) == []


def test_short_record_and_noncontiguous_starts():
    scores = refine_scores(np.array([.1, .9, .2]), np.array([0, 1, 10]))
    assert scores.shape == (3,)
    assert np.isfinite(scores).all()

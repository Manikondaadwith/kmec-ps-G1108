"""Offline W19 score refinement for NeuroSentinel AI.

Scores are not calibrated probabilities. The input contains one probability
and one start time per scorable four-second window.
"""
import numpy as np
from scipy.ndimage import uniform_filter1d

SMOOTH_WINDOWS = 19
PROMINENCE_WINDOWS = 151
PROMINENCE_CAP = 2.0
SCALE_FLOOR = 0.45
THRESHOLD = 5.900037386
MERGE_GAP_SECONDS = 5.0
MIN_DURATION_SECONDS = 15.0
WINDOW_SECONDS = 4.0


def refine_scores(probabilities, starts):
    p = np.asarray(probabilities, dtype=np.float64)
    w = np.asarray(starts, dtype=np.float64)
    if p.ndim != 1 or w.shape != p.shape or not np.isfinite(p).all() or not np.isfinite(w).all():
        raise ValueError("Expected aligned finite probability and window-start vectors")
    if len(p) == 0:
        return p.copy()
    if np.any(np.diff(w) <= 0):
        raise ValueError("Window starts must be strictly increasing")
    p = np.clip(p, 1e-6, 1 - 1e-6)
    x = uniform_filter1d(np.log(p / (1 - p)), SMOOTH_WINDOWS, mode="nearest")
    q25, q50, q75 = np.percentile(x, [25, 50, 75])
    x = (x - q50) / max((q75 - q25) / 1.349, SCALE_FLOOR)
    bg = np.empty_like(x)
    for ix in np.split(np.arange(len(x)), np.flatnonzero(np.diff(w) > 1.0) + 1):
        if len(ix):
            bg[ix] = uniform_filter1d(np.minimum(x[ix], PROMINENCE_CAP), PROMINENCE_WINDOWS, mode="nearest")
    return .5 * x + .5 * (x - bg)


def generate_events(starts, scores, threshold=THRESHOLD):
    starts = np.asarray(starts, dtype=np.float64)
    scores = np.asarray(scores, dtype=np.float64)
    if starts.shape != scores.shape:
        raise ValueError("Starts and scores must align")
    merged = []
    for start in starts[scores >= threshold]:
        a, b = float(start), float(start + WINDOW_SECONDS)
        if merged and a <= merged[-1][1] + MERGE_GAP_SECONDS:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return [(a, b) for a, b in merged if b - a >= MIN_DURATION_SECONDS]

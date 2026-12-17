"""CPU integration checks for the research model and upload inference."""
import numpy as np
import pytest
import torch

from app.pipeline.config import N_CHANNELS, WINDOW_SAMPLES, SEIZURE_STRIDE_SAMPLES
from app.pipeline.inference import analyze_preprocessed_windows, infer_from_data_chunked
from app.pipeline.model import build_model, parameter_count, verify_checkpoint
from app.pipeline.preprocessing import extract_windows_vectorised, scorable_window_mask
from app.pipeline.postprocessing import refine_scores, generate_events, THRESHOLD


class ConstantModel(torch.nn.Module):
    def forward(self, x):
        return torch.zeros((len(x), 2), device=x.device)


def test_checkpoint_architecture_and_wrong_checksum(tmp_path):
    torch.set_num_threads(1)
    model = build_model().eval()
    assert parameter_count(model) == 409154
    with torch.inference_mode():
        assert model(torch.zeros((1, 22, 1024))).shape == (1, 2)
    bad = tmp_path / "bad.pt"
    bad.write_bytes(b"not the checkpoint")
    with pytest.raises(ValueError, match="checksum"):
        verify_checkpoint(bad)


def test_chunked_and_full_paths_agree():
    assert N_CHANNELS == 22
    assert WINDOW_SAMPLES == 1024
    assert SEIZURE_STRIDE_SAMPLES == 256
    data = np.zeros((22, 1024 + 20 * 256), dtype=np.float32)
    windows = extract_windows_vectorised(data, WINDOW_SAMPLES, SEIZURE_STRIDE_SAMPLES)
    channels = np.ones(22, dtype=bool)
    mask = np.ones(len(windows), dtype=bool)
    mask[2:5] = False
    meta = {"duration_sec": 24., "scorable_window_mask": mask.tolist()}
    model = ConstantModel()
    device = torch.device("cpu")
    full = analyze_preprocessed_windows(model, windows, channels, meta, device=device)
    chunk = infer_from_data_chunked(model, data, channels, meta, device=device, max_windows_per_chunk=7)
    assert full["status"] == chunk["status"] == "ok"
    assert full["events"] == chunk["events"] == []
    np.testing.assert_array_equal(full["raw_probabilities"], chunk["raw_probabilities"])
    assert full["post_process_config"]["scorable_windows"] == 18
    assert full["post_process_config"]["score_threshold"] == THRESHOLD
    assert full["post_process_config"]["score_kind"] == "refined_logit_score"
    meta["scorable_window_mask"] = [False] * len(windows)
    assert analyze_preprocessed_windows(model, windows, channels, meta, device=device)["status"] == "no_windows"


def test_quality_mask_preserves_window_grid():
    data = np.zeros((22, 1024 + 40 * 256), dtype=np.float32)
    data[:10, 20 * 256] = 21
    mask = scorable_window_mask(data, np.ones(22, dtype=bool), 10)
    assert len(mask) == 41
    assert not mask[0] and not mask[-1] and not mask[20]
    assert mask[5]


def test_refined_score_is_not_probability():
    starts = np.arange(200)
    probabilities = np.full(200, .001)
    probabilities[80:110] = .999
    scores = refine_scores(probabilities, starts)
    assert scores.max() > 1
    assert generate_events(starts, scores)

# NeuroSentinel AI — research implementation

Model: **NeuroSentinel V4 Multi-Representation EEG Fusion Network** (409,154 trainable parameters).

| File | Purpose |
| --- | --- |
| preprocessing.ipynb | Quality-aware dataset builder, batch runner, integrity audit and scorable-window indexes |
| model.py | Fusion-network architecture |
| training_config.json | Recorded subsequent-stage optimization configuration |
| initialization_config.json | Recorded initialization-stage configuration |
| training_reproduction.ipynb | Full-network reproduction using the saved initialization and archived training-only hard-negative pools |
| evaluation.ipynb | Frozen prediction replay, metrics and post-processing ablations |
| evaluation_figures.ipynb | Original selected-cohort evaluation figure code |
| postprocessing.py | Score refinement and reconstructed event scorer |
| architecture_ablation.ipynb | Resumable six-epoch architecture comparisons |

Run preprocessing only when the audited mapping, quality, split and annotation sidecars are available. Training and evaluation require the frozen indexes, checkpoint, prediction archives and training-only hard-negative pools. Original storage filenames are preserved for compatibility. These data artifacts are not bundled.

The reported checkpoint was obtained using two training stages. The initialization and subsequent optimization configurations are preserved. The exact executed training source has not been recovered; the recorded November 1 artifacts were named `NeuroSentinel_V4_8to1_IOFIX_Training_Cell_v3.py` and `NeuroSentinel_V4_8to1_IOFIX_Resume_After_Disk_Check.py`. The reproduction notebook uses archived hard-negative pools and block-mixed batches and must not be treated as the original dynamic-mining implementation or an independently reproduced result. The architecture comparisons use six epochs with validation at epochs 3 and 6; initialization differs by architecture.

## Evaluation

Training: CHB01–16. Validation: CHB17–20. CHB21 shares a biological participant with CHB01 and is excluded from biologically disjoint evaluation. The reported CHB22–23 subset was selected after reviewing test results; CHB24 had annotation/quality concerns and poor detection performance. The complete biologically disjoint evaluation is retained below.

| Cohort | Events detected | Event sensitivity |
| --- | ---: | ---: |
| CHB22–23 | 10/10 | 100.00% |
| CHB22–24 | 15/26 | 57.69% |
| Siena external evaluation | 8/47 | 17.02% |

The Siena result is a zero-shot evaluation and does not establish generalization. Quality screening in the CHB experiment protected annotated seizure intervals. The event scorer is a reconstructed one-to-one matcher with a 30-second tolerance; exact overlap gives identical complete-pipeline counts on the selected subset. The original scorer implementation has not been independently confirmed. Centred smoothing is offline, not real-time detection.

The repository backend implements the same W19 score transform and event rule and pins the reference checkpoint. Its live-upload quality screen is label-independent rather than the frozen annotation-aware research preprocessing. The hosted service has not yet been migrated or validated.

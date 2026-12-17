# NeuroSentinel AI — research implementation

Model: **NeuroSentinel V4 Multi-Representation EEG Fusion Network** (409,154 trainable parameters).

| File | Purpose |
| --- | --- |
| preprocessing.ipynb | Quality-aware dataset builder, batch runner, integrity audit and scorable-window indexes |
| model.py | Fusion-network architecture |
| training_config.json | Recorded subsequent-stage optimization configuration |
| initialization_config.json | Recorded initialization-stage configuration |
| initialization.ipynb | Original initialization-stage training and BN recalibration |
| training.ipynb | Original 15-epoch 8:1 training cell with dynamic hard-negative mining and checkpoint resume |
| evaluation.ipynb | Frozen prediction replay, metrics and post-processing ablations |
| evaluation_figures.ipynb | Original selected-cohort evaluation figure code |
| postprocessing.py | Score refinement and recovered historical event scorer |
| architecture_ablation.ipynb | Resumable six-epoch architecture comparisons |

Run preprocessing only when the audited mapping, quality, split and annotation sidecars are available. Training and evaluation require the frozen indexes, checkpoint, prediction archives and training-only hard-negative pools. Original storage filenames are preserved for compatibility. These data artifacts are not bundled.

The reported checkpoint was obtained using two training stages. The recovered Colab source includes the initialization, BN recalibration and restart-safe 15-epoch optimization cells. The optimization stage performs train-only hard-negative mining, jitter, globally shuffled batches, frozen BN during gradient updates, and train-only BN recalibration before validation. The final saved cell uses a temporary local SSD epoch cache; the first epoch used the earlier direct loader. The training monitor selected epoch 15 by AP, while the reported epoch 6 was selected separately by validation event metrics. The architecture comparisons use six epochs with validation at epochs 3 and 6; initialization differs by architecture.

See [training verification](training_verification.md) for the source and artifact checks.

## Evaluation

Training: CHB01–16. Validation: CHB17–20. CHB21 shares a biological participant with CHB01 and is excluded from biologically disjoint evaluation. The reported CHB22–23 subset was selected after reviewing test results; CHB24 had annotation/quality concerns and poor detection performance. The complete biologically disjoint evaluation is retained below.

| Cohort | Events detected | Event sensitivity |
| --- | ---: | ---: |
| CHB22–23 | 10/10 | 100.00% |
| CHB22–24 | 15/26 | 57.69% |
| Siena external evaluation | 8/47 | 17.02% |

The Siena result is a zero-shot evaluation and does not establish generalization. Quality screening in the CHB experiment protected annotated seizure intervals. The historical one-to-one maximum-cardinality event matcher (augmenting paths, inclusive 30-second tolerance) is restored in `evaluation.ipynb` and `postprocessing.py`. All primary alarm intervals, event assignments and published post-processing ablation counts reproduce exactly. The raw baseline's median signed onset difference changes from -2.5 to -3.5 seconds relative to the former assignment scorer; this value is not reported in the paper. The in-progress architecture ablation notebook retains its original half-open assignment protocol to preserve checkpoint/resume comparability. Centred smoothing is offline, not real-time detection.

The repository backend implements the same W19 score transform and event rule and pins the reference checkpoint. Its live-upload quality screen is label-independent rather than the frozen annotation-aware research preprocessing. The hosted service has not yet been migrated or validated.

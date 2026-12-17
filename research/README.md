# NeuroSentinel AI — research implementation

Model: NeuroSentinel V4 Multi-Representation EEG Fusion Network.

| File | Purpose |
| --- | --- |
| preprocessing.ipynb | Recovered quality-aware HDF5 dataset builder |
| model.py | Exact model architecture extracted from the tested comparison notebook |
| initial_training.ipynb | Recovered initial-stage training recipe (not verified as the exact executed run) |
| training_config.json | Recorded optimization configuration |
| evaluation.ipynb | Frozen prediction replay, metric checks and post-processing ablations |
| postprocessing.py | Standalone score refinement and reconstructed event scorer |
| architecture_ablation.ipynb | Resumable six-epoch architecture comparisons |

The preprocessing builder requires its audited mapping, quality, split and annotation sidecars. The evaluation and architecture notebooks require the original frozen indexes, prediction archives, checkpoints and training-only hard-negative pools. Set the path overrides or recreate the expected data layout. These private artifacts are not bundled. Original artifact filenames are preserved for compatibility; V4 is the model name, not the dataset-storage revision.

The saved checkpoint and recorded configuration establish a two-stage training procedure. The exact original subsequent-stage source has not been recovered; the comparison notebook reuses the archived hard-negative pools and is not an exact retraining of the reference. Six-epoch comparisons use validation at epochs 3 and 6, and initialization differs by model. Pending comparisons are not reported as completed.

## Evaluation scope

Training: CHB01–16. Validation: CHB17–20. CHB21 shares a biological participant with CHB01 and is excluded from biologically disjoint evaluation. CHB22–23 is an exploratory two-subject subset selected after evaluation. The broader CHB22–24 cohort is reported separately.

| Cohort | Events detected | Event sensitivity |
| --- | ---: | ---: |
| CHB22–23 | 10/10 | 100.00% |
| CHB22–24 | 15/26 | 57.69% |
| Siena external evaluation | 8/47 | 17.02% |

The Siena result is the corrected retrospective zero-shot evaluation, not evidence of generalization. Quality screening in the CHB experiment protected annotated seizure intervals. The event scorer is a reconstructed one-to-one matcher with a 30-second tolerance; exact overlap gives identical complete-pipeline counts on the selected subset. The original scorer implementation has not been independently confirmed. Centred score smoothing is offline, not real-time detection.

The research and deployed application pipelines are separate until the service has been migrated and validated with the intended checkpoint.

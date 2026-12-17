# NeuroSentinel AI — training source verification

The original Colab source for the completed 15-epoch optimization was recovered from the saved notebook. The last restart-safe training cell has retained output confirming epochs 13–15 completed, resuming epoch 12. Its common class/function definitions are AST-identical to those in the earlier restart-safe cell; the later cell adds local epoch materialization and CUDA prefetching. The saved history records this optimized input pipeline from epoch 2 onwards. The notebook in this repository preserves the source with outputs removed.

The following checks were executed on CPU against saved experiment artifacts:

- All recovered training and initialization cells compile.
- The recorded configuration SHA-256 equals the hash stored in the epoch-6 checkpoint.
- The epoch-6 checkpoint and epoch-19 BN initialization match their recorded SHA-256 hashes.
- Original model definitions strictly load the epoch-6 state dict and have 409,154 parameters.
- Original focal loss, forward/backward, AdamW update and frozen BN running-stat checks pass.
- The original sampler, run against the frozen training index and saved hard-negative pools, returns 83,097 distinct rows (9,233 positives and 73,864 negatives) per epoch; hard/random counts and final learning rates agree with the saved training history for all 15 epochs.
- The deterministic BN sample reproduces all 16,000 saved row IDs exactly.
- The saved epoch-6 validation probabilities reproduce AP 0.3324826906 and ROC-AUC 0.9628659412.

Epoch 6 sampled 10,265 hard negatives and 63,599 random negatives; the 20% target is subject to the pool draw limit, so actual hard-negative proportions are lower. The training loop's best-model monitor selected epoch 15 by AP; the manuscript's epoch 6 was selected separately using validation event metrics.

These checks establish source and artifact consistency. A fresh 15-epoch GPU retraining was not performed; the historical revision bytes for intermediate epochs were unavailable, so exact numerical retraining equivalence is not claimed.

Source hashes and checkpoint identities are recorded in [artifacts.json](artifacts.json).

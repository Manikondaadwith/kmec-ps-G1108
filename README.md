# NeuroSentinel AI

NeuroSentinel AI is a research prototype for detecting seizure events in scalp EEG recordings and generating structured reports. Its model is the **NeuroSentinel V4 Multi-Representation EEG Fusion Network**.

[Web application](https://neuro-sentinel-ai-6vfv.vercel.app)

## Method

The model uses four-second, 22-channel EEG windows at 256 Hz, with a one-second stride. Three branches process raw EEG, time-frequency spectrograms and frequency-band power, respectively. Their features are fused for binary classification. The model contains 409,154 trainable parameters.

Window probabilities are converted to logits and refined using a centred 19-window moving average, recording-wise robust scaling and local prominence. The score threshold is selected using validation data. Predicted events are merged across gaps of up to five seconds and filtered using a minimum duration of 15 seconds.

## Research results

The following values describe the epoch-6 research checkpoint on the CHB22–CHB23 exploratory subset of CHB-MIT, not the deployed application.

| Metric | Value |
| --- | ---: |
| Macro F1 | 0.8525 |
| ROC-AUC | 0.9984 |
| Average precision | 0.7206 |
| Window sensitivity | 83.28% |
| Specificity | 99.83% |
| Detected events | 10/10 |
| False alarms per recording hour | 0.156 |
| Event F1 | 0.6897 |

The subset contains two subjects. It was selected after exploratory evaluation; the broader biologically disjoint cohort had 15/26 detections. The retrospective preprocessing policy uses annotated seizure intervals for quality masking. These results do not establish clinical validity or generalization to new populations. See [evaluation details](research/README.md).

## Repository

- `research/`: preprocessing, model, training recipe, evaluation and architecture comparisons.
- `neurosentinel/`: Next.js web application.
- `neurosentinel-backend/`: FastAPI service, including reporting and integration code.
- `app/`: root service entry point retained for deployment compatibility.
- `docs/`: setup and database documentation.
- `assets/`: project artwork.

The repository backend now implements the offline W19 score refinement and pins the research checkpoint by SHA-256. Hosted inference is not yet migrated or validated. Upload preprocessing uses a label-independent quality screen rather than the frozen annotation-aware CHB-MIT audit sidecars; research metrics are not deployment performance.

## Getting started

For the research notebooks, follow [research/README.md](research/README.md). The application requires a configured Supabase project and server-side environment variables. See [backend setup](neurosentinel-backend/README.md) and [frontend setup](neurosentinel/README.md).

For research use only. The software is not a clinically validated diagnostic device.

## License

[MIT](LICENSE)

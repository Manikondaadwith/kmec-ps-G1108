# NeuroSentinel AI — backend

FastAPI service for EEG file analysis, report storage, report downloads and notifications. This service is retained for deployment compatibility; the research implementation is documented in [research/README.md](../research/README.md). The source implements W19 score refinement and requires the SHA-256-pinned epoch-6 checkpoint. Hosted deployment is a separate step. Set `MODEL_PATH` to the original `epoch_006_checkpoint.pt` for local inference, or provide that artifact in the configured `ml-models` storage bucket. An incompatible checkpoint fails verification.

## Local setup

Use Python 3.11 and install the dependencies from requirements.txt. Set SUPABASE_URL, SUPABASE_SERVICE_KEY and INTERNAL_API_SECRET in a local .env file. Optional SCOUT and email configuration is defined in app/config.py. Never commit credentials.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 7860
```

Run `pytest tests/ -v` after configuring the required local dependencies. Docker deployment uses port 7860. The service is a research prototype, not a validated diagnostic device.

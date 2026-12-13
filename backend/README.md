# RUL prediction for turbofan engines (C-MAPSS FD001-FD004)

LightGBM + 1D-CNN + LSTM quantile ensemble with split-conformal bands, a removal-policy simulator,
ClickHouse fleet store, FastAPI (REST + SSE), a LangGraph/Ollama assistant with a faithfulness guard,
and a React dashboard (../frontend).

## Run order (Windows, uv)
    uv sync --extra dev
    uv run python -m rul.data.validate
    uv run python -m rul.data.sensors --subset all
    uv run python -m rul.training.train --subset all
    uv run python -m db.clickhouse.migrate
    uv run python -m db.load_cmapss
    uv run python -m db.fleet
    uv run python -m rag.synthetic_sops
    uv run python -m rag.ingest
    uv run uvicorn api.main:app --port 8000     # ONE worker
    uv run pytest -q

## Honest limits
- SOPs and costs are synthetic and labelled. Sensor data and RUL are never simulated.
- Policy simulation uses 15 held-out engines: direction, not magnitude.
- Re-running a replay duplicates alerts rows (predictions dedupe). Use POST /replay/reset.
- The guard checks numbers exist in the evidence, not that a comparison is fair.

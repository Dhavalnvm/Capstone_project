.PHONY: test api train replay ingest
test:
	uv run pytest -q
api:
	uv run uvicorn api.main:app --port 8000
train:
	uv run python -m rul.training.train --subset all
ingest:
	uv run python -m rag.synthetic_sops && uv run python -m rag.ingest
replay:
	uv run python -m live.replay --subset FD001 --start 150 --end 160 --speed 50 --write

# Fleet RUL: predicting when a turbofan engine needs to come off the wing

A full-stack system that predicts the **remaining useful life (RUL)** of aircraft turbofan engines, says how
uncertain that prediction is, and turns it into maintenance decisions. It is built on NASA's C-MAPSS
run-to-failure data, with a live fleet dashboard and an assistant that answers questions from real tools and
cited documents.

![Fleet dashboard](backend/docs/images/dashboard-fleet.png)

## The problem

An airline's maintenance team has two bad options. Pull engines on a fixed schedule and throw away usable life,
or push them further and risk an unscheduled failure, which costs far more than a planned removal. This project
replaces the fixed schedule with a risk-based one: remove an engine when its *pessimistic* remaining life drops
below a threshold, not when the calendar says so.

## What it does

- **Predicts RUL with an honest band.** Each engine gets a p10 / p50 / p90 estimate in flight cycles. The band is
  calibrated on held-out engines, and test coverage on FD001 is 0.84 against an 80% target.
- **Raises alerts from the pessimistic value.** Critical at p10 <= 15 cycles, warning <= 30, watch <= 60.
- **Streams a live fleet.** A replay engine plays the test fleet back one flight cycle at a time. Predictions
  land in ClickHouse and reach the browser over server-sent events.
- **Prices the decision.** A policy simulator compares fixed schedules, a p10-threshold rule and an oracle across
  cost ratios.
- **Answers questions without making things up.** The assistant calls five typed tools and cites documents. It
  never computes an RUL itself, and a guard checks that every number and citation exists in the evidence.

## How it works

![Architecture](backend/docs/images/architecture.png)

| Stage | What happens |
|---|---|
| Data | C-MAPSS FD001 to FD004: simulated engines run to failure, 21 sensors, 1 to 6 operating conditions |
| Preprocessing | Per-condition z-scoring, data-driven sensor selection, 30-cycle windows, RUL capped at 125, split by engine |
| Models | LightGBM, 1D-CNN and LSTM, each with a non-crossing 10/50/90 quantile head, then ensembled |
| Health layer | IsolationForest + autoencoder trained on each engine's healthy early life, giving a 0 to 1 score |
| Uncertainty | Split-conformal calibration of the 10/90 band on held-out engines |
| Serving | FastAPI (REST + SSE) over ClickHouse, with an in-process asyncio replay instead of Kafka |
| Assistant | LangGraph + Ollama (Qwen), Chroma with bge-m3 embeddings, a rule router and a faithfulness guard |
| Dashboard | React + TypeScript (Vite): fleet, engine detail, policy simulator, models, chat |

## Results (FD001, official last-window test protocol)

| Model | RMSE | NASA score |
|---|---|---|
| LightGBM | **13.88** | **297** |
| 1D-CNN | 16.65 | 466 |
| LSTM | 16.07 | 496 |
| Ensemble (+ conformal band) | 15.74 | 444 |

LightGBM on window summary features beats the deep models on this subset. The ensemble is kept for its
calibrated bands. Only FD001 is trained so far.

## A look around

| Policy simulator | Assistant, verified answer |
|---|---|
| ![Policy](backend/docs/images/policy-simulator.png) | ![Assistant](backend/docs/images/assistant-verified.png) |

## Repository layout

```
Dhaval/
  backend/    Python 3.12 (uv): training, ClickHouse, replay, RAG, agent, FastAPI, tests
  frontend/   React + TypeScript (Vite): the dashboard
  CMAPSSData/ the original NASA files (copied into backend/data/raw)
```

Each part has its own README with setup, commands and troubleshooting:

- [`backend/README.md`](backend/README.md)
- [`frontend/README.md`](frontend/README.md)

## Quick start

You need Python 3.12 with [uv](https://docs.astral.sh/uv/), Node.js, a running ClickHouse, and Ollama with
`bge-m3` and `qwen2.5:7b` pulled. Full steps are in the backend README.

```powershell
# terminal 1: API
cd backend
uv sync --extra dev
uv run python -m rul.data.validate
uv run python -m rul.training.train --subset FD001
uv run python -m db.clickhouse.migrate
uv run python -m db.load_cmapss
uv run python -m db.fleet
uv run python -m rag.synthetic_sops
uv run python -m rag.ingest
uv run uvicorn api.main:app --port 8000

# terminal 2: dashboard
cd frontend
Copy-Item .env.example .env
npm install
npm run dev          # http://localhost:5173, then press Start in the replay bar
```

## Honest limits

- **One subset trained.** FD002 to FD004, the harder multi-condition ones, are supported but not yet run.
- **The policy comparison is thin.** It uses 15 held-out engines, and the best setting per policy is chosen on
  the same engines. Treat it as direction, not size. Out-of-fold predictions on all 100 training engines would
  firm it up.
- **Follow-up questions are weak.** A vague follow-up has no tool evidence, and the assistant can improvise. The
  guard flags it, but the answer should be refused or rewritten into a standalone question instead.
- **Synthetic documents.** The SOPs and all cost figures are synthetic assumptions and are labelled as such.
  Sensor data and RUL are real C-MAPSS and are never simulated.
- **Local demo.** One worker, a stub API key, and a single allowed CORS origin. It is not a hardened service.

## Tests

49 backend tests, plus evaluation sets for retrieval (20 questions) and agent routing (30 prompts). Last results:
routing 30/30, retrieval 20/20. Details are in the backend README.

## Data and references

- NASA C-MAPSS turbofan engine degradation simulation data.
- A. Saxena, K. Goebel, D. Simon, N. Eklund, *Damage Propagation Modeling for Aircraft Engine Run-to-Failure
  Simulation*, International Conference on Prognostics and Health Management, 2008.

# Fleet RUL: remaining useful life for turbofan engines (backend)

Predicts how many flight cycles each engine has left, with an honest uncertainty band, and turns that into
removal decisions. It is built on NASA's C-MAPSS run-to-failure data (FD001 to FD004). A FastAPI service
exposes the predictions, a replay engine streams a live fleet, and a grounded assistant answers questions
from tools and cited documents. The React dashboard lives in [`../frontend`](../frontend/README.md).

![Fleet view](docs/images/dashboard-fleet.png)

## What it does

| Question | Answer from this project |
|---|---|
| How long does engine 81 have left? | p10 / p50 / p90 RUL in cycles, from a LightGBM + 1D-CNN + LSTM quantile ensemble. |
| How sure are we? | Split-conformal 80% band, calibrated on held-out engines. Test coverage on FD001 is 0.84 (target 0.80). |
| When should it come off the wing? | Alert levels driven by the **p10** (pessimistic) RUL: critical <= 15, warning <= 30, watch <= 60 cycles. |
| Is that better than a fixed schedule? | A policy simulator compares fixed schedules, a p10 threshold and an oracle across cost ratios. |
| Can I just ask? | An assistant that calls five typed tools and cites documents. It never computes an RUL itself. |

## Results so far

Only **FD001 has been trained**. FD002 to FD004 are supported by the code but not run yet. Test scores use the
official protocol (last window of each test engine against `RUL_FD001.txt`), RUL capped at 125.

| Model | RMSE | NASA score |
|---|---|---|
| LightGBM | **13.88** | **297** |
| 1D-CNN | 16.65 | 466 |
| LSTM | 16.07 | 496 |
| Ensemble (+ conformal band) | 15.74 | 444 |

![Models tab](docs/images/models.png)

Be aware of what this says. LightGBM on window summary features beats the deep models on FD001, and the
ensemble is kept for its quantile bands rather than its point accuracy. Removing the health channel from the
networks improved the ensemble in one experiment (15.19 RMSE, NASA 318). CNN results varied between identical
runs (16.6 to 17.5), so differences of a point or less between runs are noise.

## Architecture

![Architecture](docs/images/architecture.png)

1. **Training (offline).** Per-operating-condition z-scoring (KMeans on the three settings), data-driven sensor
   selection, 30-cycle windows that never cross an engine boundary, split by engine (70/15/15 train, val, calib).
   Three models share a non-crossing 10/50/90 quantile head. An IsolationForest + autoencoder trained on each
   engine's healthy first 25% provides a 0 to 1 health score as an extra input channel.
2. **Live replay.** An in-process asyncio controller replays the test fleet, one tick per flight cycle. The
   scorer emits predictions and alert events, the bus feeds the dashboard over SSE, and a batched sink writes to
   ClickHouse. No Kafka: one process, one worker.
3. **Store.** ClickHouse holds the static C-MAPSS tables plus derived tables (predictions, alerts, the
   `fleet_latest` aggregate, model registry, policy runs). Predictions are idempotent (ReplacingMergeTree).
4. **API.** FastAPI serves REST and two SSE streams (`/stream` for the fleet, `/chat` for the assistant).
5. **Assistant.** LangGraph over Ollama. Retrieval uses bge-m3 embeddings in Chroma.

### The assistant

![Agent graph](docs/images/agent-graph.png)

A rule router picks tools for common questions, and an LLM planner handles the rest. The five tools are fixed and
typed (no free-form SQL): `get_engine_rul`, `fleet_summary`, `explain_engine`, `simulate_policy`, `search_docs`.
The faithfulness guard then checks that every number in the answer, and every `[S#]` citation, exists in the
evidence. It flags and does not rewrite. It checks that figures are present, not that a comparison is fair.

### The policy simulator

Replays held-out run-to-failure engines under three policies and prices them: an unscheduled failure costs
`ratio` times a planned removal, plus a penalty for life thrown away. It runs on **15 held-out training
engines** because test engines are truncated before failure.

![Policy simulator](docs/images/policy-simulator.png)

## Setup

Developed on Windows with PowerShell. Needs:

- Python 3.12 and [uv](https://docs.astral.sh/uv/)
- ClickHouse (a local server; mine runs in WSL, no Docker)
- [Ollama](https://ollama.com) with `ollama pull bge-m3` and `ollama pull qwen2.5:7b`
  (a 7B model fits in 6 GB of VRAM; a 9B model spills to CPU and is slow)
- The 13 C-MAPSS files from NASA's prognostics repository, copied into `data/raw/`

Create `.env` in this folder (never commit it):

```
CLICKHOUSE_HOST=localhost
CLICKHOUSE_PORT=8123
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=<your password>
CLICKHOUSE_DATABASE=cmapss
OLLAMA_EMBED_MODEL=bge-m3:567m
OLLAMA_CHAT_MODEL=qwen2.5:7b
# optional: API_KEY=<secret>   CORS_ORIGINS=http://localhost:5173
```

### Run order

```powershell
uv sync --extra dev
uv run python -m rul.data.validate                  # checks engine counts and cycle integrity
uv run python -m rul.data.sensors --subset all      # writes configs/sensors/FD00X.yaml
uv run python -m rul.training.train --subset FD001  # or --subset all; add --quick for a smoke run
uv run python -m rul.evaluation.report              # test metrics for the active models

uv run python -m db.clickhouse.migrate              # create tables
uv run python -m db.load_cmapss                     # load the static data
uv run python -m db.fleet                           # register the active models

uv run python -m rag.synthetic_sops                 # writes the synthetic SOPs and model cards
uv run python -m rag.ingest                         # embeds the corpus into Chroma

uv run uvicorn api.main:app --port 8000             # ONE worker: the live bus is in-process
```

Then open http://localhost:8000/docs, or start the [frontend](../frontend/README.md).

## Configuration (`configs/`)

| File | Controls |
|---|---|
| `data.yaml` | RUL cap (125), window (30), seed, split fractions, KMeans clusters, expected engine counts |
| `train_cnn.yaml`, `train_lstm.yaml` | channels / hidden size, lr, batch, epochs, patience, seeds |
| `anomaly.yaml` | healthy fraction (0.25), IsolationForest and autoencoder settings |
| `alerts.yaml` | critical 15, warning 30, watch 60, health_watch 0.7 |
| `policy.yaml` | fixed schedules, p10 margins, oracle margin, cost ratios, reference schedule (120) |
| `agent.yaml` | chat and embedding models, context size, retrieval k, `min_score` cutoff |

## API

| Method and path | Purpose |
|---|---|
| `GET /health` | ClickHouse, Ollama, trained subsets, replay status |
| `GET /fleet?subset=` | Latest p10/p50/p90, health and alert per engine |
| `GET /engines/{id}` | Prediction history and sensor series for one engine |
| `GET /alerts` | Recent alert events |
| `POST /policy/simulate` | Policy comparison and cost sweep |
| `GET /models` | Model registry (falls back to saved metrics files if the DB is down) |
| `POST /replay/start,pause,resume,speed,stop,reset` and `GET /replay/status` | Control the live replay |
| `GET /stream` | SSE: `status`, `tick`, `alert` |
| `POST /chat` | SSE: `stage`, `plan`, `tool_start`, `tool_result`, `token`, `final`, `done` |
| `POST /score/batch` | Score the whole test fleet at once |

## Tests and evaluation

```powershell
uv run pytest -q                                      # 49 tests (4 need ClickHouse and skip without it)
uv run python tests/eval/run_eval.py agent            # routing, no LLM needed
uv run python tests/eval/run_eval.py agent --full     # full graph, checks answers are verified
uv run python tests/eval/run_eval.py retrieval        # needs Ollama and the Chroma index
```

Last results: routing 30/30, retrieval 20/20. A full-graph run before the guard fix showed 4 of 5 answers verified;
the fifth was a false positive on "10th percentile". The guard now ignores ordinals. Re-run `--full` to confirm.
The retrieval cutoff (`min_score: 0.48`) was tuned partly on these questions, so treat 20/20 as "no known
regression", not as accuracy.

## Known limitations

- **One subset trained.** FD002 to FD004 are untested, and they are the harder ones (six operating conditions).
- **The policy evidence is thin.** 15 engines, and the best parameter per policy is picked on the same engines
  it is scored on. On this sample a fixed 140-cycle schedule had zero failures, so the cost curves are flat
  across cost ratios. FD001 has engines that fail near 128 cycles, so that safety is probably an artifact of
  the sample. Out-of-fold predictions on all 100 training engines would settle it.
- **Follow-up questions are weak.** The assistant does not rewrite a vague follow-up ("How will we fix it") into
  a standalone question. With no tool evidence it improvised from the chat history, and the guard flagged the
  result (see the frontend README). Query rewriting, or refusing to answer without evidence, is the fix.
- **SOPs and costs are synthetic** and labelled as such. Sensor data and RUL are never simulated.
- **Re-running a replay duplicates `alerts` rows** (predictions de-duplicate). Use `POST /replay/reset` first.
- **Training is not bit-reproducible for the CNN.** Seed handling is in place, but results still vary.
- The API key check is a stub, and CORS allows one origin. This is a local demo, not a hardened service.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| `FileNotFoundError: train_FD001.txt` | `data/raw/` is empty. Copy the C-MAPSS files in. |
| ClickHouse "authentication failed" | `.env` is missing or not loaded. Check the file exists in `backend/`, not only `.env.example`. |
| `Attribute "app" not found in module "api.main"` | `main.py` or another API file is an empty placeholder. Find them with `Get-ChildItem -Recurse src -Filter *.py \| ? Length -eq 0`. |
| Chat is very slow | The model does not fit in VRAM. Check `ollama ps` shows 100% GPU, or use a smaller model. |
| Dashboard fleet is empty | Nothing has been replayed yet. Press Start in the replay bar. |

## Data and references

- NASA C-MAPSS turbofan degradation simulation data (FD001 to FD004).
- A. Saxena, K. Goebel, D. Simon, N. Eklund, *Damage Propagation Modeling for Aircraft Engine Run-to-Failure
  Simulation*, PHM 2008. It is ingested into the assistant's document index.

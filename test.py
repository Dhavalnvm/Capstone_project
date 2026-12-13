
from pathlib import Path

root = Path("backend")

structure = """
pyproject.toml
.env.example
.gitignore
Makefile
Dockerfile

configs/data.yaml
configs/sensors/FD001.yaml
configs/sensors/FD002.yaml
configs/sensors/FD003.yaml
configs/sensors/FD004.yaml
configs/train_cnn.yaml
configs/train_lstm.yaml
configs/anomaly.yaml
configs/alerts.yaml
configs/policy.yaml
configs/agent.yaml

data/raw/.gitkeep
data/processed/.gitkeep
artifacts/.gitkeep

notebooks/01_eda.ipynb
notebooks/02_sensor_selection.ipynb
notebooks/03_conditions_kmeans.ipynb
notebooks/04_results_ablations.ipynb

src/rul/__init__.py
src/rul/data/__init__.py
src/rul/data/schema.py
src/rul/data/loader.py
src/rul/data/validate.py
src/rul/data/target.py
src/rul/data/conditions.py
src/rul/data/sensors.py
src/rul/data/windows.py
src/rul/data/splits.py

src/rul/models/__init__.py
src/rul/models/baseline_lgbm.py
src/rul/models/cnn1d.py
src/rul/models/lstm.py
src/rul/models/anomaly.py
src/rul/models/ensemble.py

src/rul/training/__init__.py
src/rul/training/losses.py
src/rul/training/train.py
src/rul/training/retrain.py

src/rul/evaluation/__init__.py
src/rul/evaluation/metrics.py
src/rul/evaluation/conformal.py
src/rul/evaluation/last_window.py
src/rul/evaluation/report.py

src/rul/policy/__init__.py
src/rul/policy/simulator.py
src/rul/policy/costs.py

src/rul/registry/__init__.py
src/rul/registry/mlflow_utils.py

src/rul/inference/__init__.py
src/rul/inference/buffer.py
src/rul/inference/scorer.py

src/db/__init__.py
src/db/load_cmapss.py
src/db/clickhouse/client.py
src/db/clickhouse/migrate.py
src/db/clickhouse/queries.py

src/db/clickhouse/schema/.gitkeep

src/live/__init__.py
src/live/replay.py
src/live/bus.py
src/live/sink.py

src/agent/__init__.py
src/agent/graph.py
src/agent/router.py
src/agent/tools.py
src/agent/schemas.py
src/agent/prompts.py
src/agent/llm.py

src/rag/__init__.py
src/rag/ingest.py
src/rag/retriever.py
src/rag/corpus/nasa/.gitkeep
src/rag/corpus/model_cards/.gitkeep
src/rag/corpus/sops_synthetic/.gitkeep

src/api/__init__.py
src/api/main.py
src/api/deps.py
src/api/schemas.py
src/api/routes/__init__.py
src/api/routes/fleet.py
src/api/routes/engines.py
src/api/routes/policy.py
src/api/routes/chat.py
src/api/routes/models.py
src/api/routes/replay.py
src/api/routes/stream.py

tests/test_validate.py
tests/test_target.py
tests/test_windows.py
tests/test_leakage.py
tests/test_metrics.py
tests/test_clickhouse_queries.py
tests/test_agent_tools.py
tests/eval/retrieval_questions.yaml
tests/eval/agent_prompts.yaml
"""

created = 0
skipped = 0

for item in structure.strip().splitlines():
    item = item.strip()

    if not item:
        continue

    path = root / item

    if path.suffix:
        path.parent.mkdir(parents=True, exist_ok=True)

        if not path.exists():
            path.touch()
            created += 1
        else:
            skipped += 1
    else:
        path.mkdir(parents=True, exist_ok=True)

print("Project structure created successfully!")
print(f"Root directory: {root.resolve()}")
print(f"Files created: {created}")
print(f"Existing files skipped: {skipped}")

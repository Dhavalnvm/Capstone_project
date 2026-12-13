# Fleet RUL dashboard (frontend)

React + TypeScript (Vite) dashboard for the turbofan RUL backend in [`../backend`](../backend/README.md).
It shows a live fleet table, per-engine predictions with an 80% band, a removal-policy simulator, the model
scores, and a chat assistant. It only talks to the API, so the backend must be running.

![Fleet view with the live replay](docs/images/dashboard-live-replay.png)

## Quick start

```powershell
cd frontend
Copy-Item .env.example .env       # API address, defaults to http://localhost:8000
npm install
npm run dev                       # http://localhost:5173
```

Start the backend first (`uv run uvicorn api.main:app --port 8000` in `backend/`), then press **Start** in the
replay bar. The fleet table is empty until a replay has written predictions.

| Script | Does |
|---|---|
| `npm run dev` | Dev server with hot reload on port 5173 |
| `npm run build` | Type check (`tsc`) then production build into `dist/` |
| `npm run preview` | Serves the production build locally |

Environment variables (`.env`): `VITE_API_URL` (default `http://localhost:8000`) and an optional `VITE_API_KEY`,
sent as `?api_key=` so the SSE stream can use it too. The backend allows the origin `http://localhost:5173`.
For another origin, set `CORS_ORIGINS` there.

## What each screen shows

### Header and replay bar
The pills show whether the live stream is connected and whether ClickHouse and Ollama are up. The replay bar
starts, pauses, resumes, stops and speeds up the simulated fleet. One tick is one flight cycle for every engine.
**Reset data** clears predictions and alerts in ClickHouse after a confirmation.

### Fleet tab
![Fleet and engine detail](docs/images/dashboard-fleet.png)

The table is sorted by pessimistic remaining life. `p10`, `p50` and `p90` are the 10th, 50th and 90th percentile
RUL in cycles. The alert comes from **p10**: critical at 15 cycles or less, warning at 30, watch at 60. Health is
a 0 to 1 anomaly score (1 looks least like a healthy engine). Chips filter by level.

Click an engine for its detail. The line is p50 and the shaded area is the 80% band. In the example, engine 81
at cycle 213 has p50 7.0 and a band of 2.0 to 14.5, and the held-out ground truth of 8 falls inside it. The
ground truth is shown for you to compare and is never given to the model. A sensor chart sits below.

### Policy tab
![Policy simulator](docs/images/policy-simulator.png)

Enter a cost ratio (how many times worse an unscheduled failure is than a planned removal) and run. The table
compares fixed schedules, the p10 threshold at several margins, and an oracle. The chart shows each policy's
lowest cost across ratios. This runs on 15 held-out engines, with the best setting chosen on the same engines,
so read the gaps as direction, not size. The curves are flat because no policy failed at its best setting on
this sample.

### Models tab
![Models](docs/images/models.png)

Test-set RMSE and NASA score for each model, plus the conformal coverage for the ensemble. Source shows whether
the numbers came from ClickHouse or from the saved metrics files.

### Assistant tab
![Verified answer](docs/images/assistant-verified.png)

Each answer lists the tools that ran and a verification line. Green means every figure and citation was found in
the evidence. Sources appear below the answer as `[S1]`. SOP documents are synthetic examples and are labelled.

![Unverified answer](docs/images/assistant-unverified.png)

This is the guard doing its job on a weak question. "How will we fix it" had no engine or topic, so no tool ran.
The model improvised from the earlier turn and added a claim ("inspected and potentially repaired") that is not in
the document. The guard flagged the figures and a citation that no longer existed. Ask self-contained questions
for now, such as "What is the procedure for a critical alert?". Handling follow-ups properly is on the backend's
list of improvements.

## How it works

```
src/
  main.tsx, App.tsx            page shell, tabs, subset picker, refresh logic
  api.ts                       typed fetch wrappers and the POST + SSE chat reader
  hooks.ts                     useLiveStream: EventSource on /stream
  types.ts                     mirror of backend/src/api/schemas.py
  components/
    ReplayBar.tsx              replay controls
    FleetPanel.tsx             sortable alert table with level filters
    EnginePanel.tsx            p10/p50/p90 chart and sensor chart (Recharts)
    AlertsPanel.tsx            recent alert events
    PolicyPanel.tsx            cost-ratio form, results table, sweep chart
    ModelsPanel.tsx            model scores
    ChatPanel.tsx              streaming chat with verification and citations
    LevelBadge.tsx             text-labelled alert badge
  styles.css                   light and dark themes
```

- **Live updates.** The stream's `tick` and `alert` events are only used as a signal. The app refetches `/fleet`,
  `/alerts` and the open engine at most about once a second. This keeps it independent of the event payload shape.
- **Chat.** `EventSource` cannot send a POST, so `api.ts` reads the `/chat` response stream by hand and parses the
  SSE frames. The final event replaces the streamed text with the full answer, verification flag and citations.
- **Types.** `types.ts` is written by hand. To generate it from the running API instead:
  `npx openapi-typescript http://localhost:8000/openapi.json -o src/api-types.ts`.
- **Accessibility.** Alert levels have a text label as well as a colour. Table rows are focusable and open with
  Enter. Charts carry an aria-label. Both light and dark themes follow the system setting.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "stream offline" pill | The API is not running, or `VITE_API_URL` is wrong. The browser reconnects by itself. |
| Red "Backend problem" banner | Open the API's `/docs` and try `/health`. Usually ClickHouse is down or `.env` is missing. |
| Fleet says "No predictions yet" | Press Start in the replay bar. |
| CORS error in the console | The page origin is not in the backend's `CORS_ORIGINS`. |
| Subset dropdown shows only FD001 | Only trained subsets are listed. Train the others in the backend. |
| Chat shows a "Could not reach the assistant" message | Ollama is not running, or the chat model is not pulled. |

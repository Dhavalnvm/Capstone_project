// Hand-written mirror of backend/src/api/schemas.py.
// To generate them instead: npx openapi-typescript http://localhost:8000/openapi.json -o src/api-types.ts
export type Level = "ok" | "watch" | "warning" | "critical";

export interface FleetRow { engine_id: number; cycle: number; rul_p10: number; rul_p50: number; rul_p90: number; health_score: number; alert_level: Level }
export interface FleetResponse { subset: string; model_version: string; n_engines: number; alert_counts: Record<string, number>; engines: FleetRow[] }
export interface AlertRow { subset: string; unit_id: number; cycle: number; level: Level; reason: string; rul_p10: number; created_at: string }
export interface HistoryPoint { cycle: number; rul_p10: number; rul_p50: number; rul_p90: number; health_score: number; alert_level: Level }
export interface SensorSeries { name: string; values: number[] }
export interface EngineResponse { subset: string; engine_id: number; model_version: string; last_cycle: number | null; true_rul_after_last_observed_cycle: number | null; history: HistoryPoint[]; sensor_cycles: number[]; sensors: SensorSeries[] }
export interface PolicyRow { policy: string; param: number; n_failures: number; mean_wasted_cycles: number; cost: number; unscheduled_avoided: number; life_recovered_cycles: number }
export interface SweepRow { policy: string; param: number; cost_ratio: number; total_cost: number }
export interface PolicyResponse { subset: string; cost_ratio: number; n_held_out_engines: number; reference: string; rows: PolicyRow[]; sweep: SweepRow[]; saved: boolean; caveat: string }
export interface ModelRow { model_version: string; model_type: string; subset: string; rul_cap: number; window_len: number; rmse: number; nasa_score: number; coverage_80: number; mlflow_run_id: string; is_active: number; created_at?: string | null }
export interface ModelsResponse { source: string; active: Record<string, string>; models: ModelRow[] }
export interface ReplayStatus { type: string; state: string; subset: string | null; tick: number; max_tick: number; end_cycle: number; speed: number; model_version: string | null; n_engines: number }
export interface Health { status: string; clickhouse: boolean; ollama: boolean; subsets_with_models: string[]; replay: ReplayStatus }

export interface ChatCitation { tag: string; citation: string; is_synthetic?: boolean }
export interface ChatMessage { role: "user" | "assistant"; content: string; verified?: boolean; note?: string; citations?: ChatCitation[]; tools?: string[] }

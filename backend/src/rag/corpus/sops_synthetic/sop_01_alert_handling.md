> SYNTHETIC EXAMPLE: written for this demo project. Not a real airline, MRO or OEM procedure.

# SOP-01 Alert handling (synthetic)
Alerts are driven by the lower-quantile (p10) predicted remaining useful life (RUL), in flight cycles.

| Level | Trigger | Action |
|---|---|---|
| watch | p10 RUL <= 60 cycles, or health score >= 0.7 | Add to weekly review. No change to the plan. |
| warning | p10 RUL <= 30 cycles | Reliability engineer reviews the engine within one shift and drafts a removal window. |
| critical | p10 RUL <= 15 cycles | Notify planning immediately and schedule removal at the next maintenance opportunity. |

An alert is raised only when an engine's level rises, not on every cycle. A health score at or above 0.7 alone raises at most a watch.

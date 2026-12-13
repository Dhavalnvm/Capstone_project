> SYNTHETIC EXAMPLE: written for this demo project. Not a real airline, MRO or OEM procedure.

# SOP-04 Reading prediction intervals (synthetic)
Each prediction has p10, p50 and p90 RUL. The p10 to p90 band is a 80% interval, calibrated with split conformal prediction on engines held out from training.
A wide band means high uncertainty: act on p10. Early in an engine's life the model reports a capped RUL of about 125 cycles, so a prediction near 125 means "healthy, no sign of wear yet", not a precise forecast.
Predictions use a window of the last 30 cycles. Engines with fewer cycles are padded by repeating their first reading, so very early predictions are less reliable.

# Test results (tag: main)

| Subset | Model | RMSE (raw truth) | NASA score | RMSE (capped truth) |
|---|---|---|---|---|
| FD001 | lgbm | 13.88 | 297 | 12.68 |
| FD001 | cnn | 16.65 | 466 | 15.24 |
| FD001 | lstm | 16.07 | 496 | 15.05 |
| FD001 | ensemble | 15.74 | 444 | 14.56 |

| Subset | Raw band coverage | Conformal coverage | Nominal | Mean width |
|---|---|---|---|---|
| FD001 | 0.84 | 0.84 | 0.80 | 35.1 |
# Model card FD001
Trained on 70 engines, with 15 validation and 15 calibration engines held out. RUL cap 125, window 30 cycles, 13 sensors, health channel on.

Official test set (last window of each test engine):

| Model | RMSE vs raw truth | NASA score | RMSE vs capped truth |
|---|---|---|---|
| lgbm | 13.88 | 297 | 12.68 |
| cnn | 16.65 | 466 | 15.24 |
| lstm | 16.07 | 496 | 15.05 |
| ensemble | 15.74 | 444 | 14.56 |

Conformal 10/90 band: coverage 0.84 against nominal 0.80, mean width 35.1 cycles.
Lower NASA score is better, and late predictions are penalised more than early ones. These figures come from a single split and a single test set.

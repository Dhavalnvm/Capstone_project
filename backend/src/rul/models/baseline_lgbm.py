import lightgbm as lgb


def fit_lgbm(X, y, Xv, yv, seed: int = 0) -> lgb.LGBMRegressor:
    model = lgb.LGBMRegressor(
        n_estimators=1000, learning_rate=0.05, num_leaves=31, subsample=0.8, subsample_freq=1,
        colsample_bytree=0.8, random_state=seed, n_jobs=-1, verbose=-1)
    model.fit(X, y, eval_set=[(Xv, yv)], eval_metric="rmse",
              callbacks=[lgb.early_stopping(50, verbose=False)])
    return model
"""Operating-condition normalisation: KMeans on the 3 settings, z-score each sensor within its cluster.
Fit on training engines only. k=1 reduces to a plain global z-score (FD001, FD003)."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from rul.data.schema import OP_COLS, SENSOR_COLS


@dataclass
class ConditionNormalizer:
    n_clusters: int = 1
    seed: int = 42
    sensor_cols: list[str] = field(default_factory=lambda: list(SENSOR_COLS))
    op_scaler: StandardScaler | None = None
    kmeans: KMeans | None = None
    mean_: np.ndarray | None = None      # (k, n_sensors)
    std_: np.ndarray | None = None

    def _labels(self, df: pd.DataFrame) -> np.ndarray:
        if self.n_clusters <= 1 or self.kmeans is None:
            return np.zeros(len(df), dtype=int)
        return self.kmeans.predict(self.op_scaler.transform(df[OP_COLS].to_numpy(np.float64)))

    def fit(self, df: pd.DataFrame) -> "ConditionNormalizer":
        if self.n_clusters > 1:
            self.op_scaler = StandardScaler().fit(df[OP_COLS].to_numpy(np.float64))
            self.kmeans = KMeans(self.n_clusters, n_init=10, random_state=self.seed).fit(
                self.op_scaler.transform(df[OP_COLS].to_numpy(np.float64)))
        labels = self._labels(df)
        X = df[self.sensor_cols].to_numpy(np.float64)
        k = max(1, self.n_clusters)
        self.mean_ = np.zeros((k, X.shape[1]))
        self.std_ = np.ones((k, X.shape[1]))
        for c in range(k):
            m = labels == c
            if m.any():
                self.mean_[c] = X[m].mean(0)
                s = X[m].std(0)
                s[s < 1e-8] = 1.0                      # constant sensors become 0, not NaN
                self.std_[c] = s
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        labels = self._labels(df)
        X = df[self.sensor_cols].to_numpy(np.float64)
        out = df.copy()
        out[self.sensor_cols] = ((X - self.mean_[labels]) / self.std_[labels]).astype(np.float32)
        return out

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(df).transform(df)
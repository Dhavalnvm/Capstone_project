"""Health layer: IsolationForest + autoencoder trained on the healthy early cycles of training engines.
The averaged, healthy-referenced score (0 healthy .. 1 degraded) becomes an extra input channel."""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import IsolationForest
from torch import nn

from rul.data.schema import CYCLE, UNIT


class _AE(nn.Module):
    def __init__(self, n_in: int, hidden):
        super().__init__()
        h1, h2 = hidden
        self.enc = nn.Sequential(nn.Linear(n_in, h1), nn.ReLU(), nn.Linear(h1, h2), nn.ReLU())
        self.dec = nn.Sequential(nn.Linear(h2, h1), nn.ReLU(), nn.Linear(h1, n_in))

    def forward(self, x):
        return self.dec(self.enc(x))


class HealthScorer:
    def __init__(self, cols: list[str], cfg: dict, seed: int = 0):
        self.cols, self.cfg, self.seed = list(cols), cfg, seed
        self.iforest = None
        self.ae_state = None
        self.ref: dict[str, tuple[float, float]] = {}
        self._ae_mod = None

    def __getstate__(self):
        d = dict(self.__dict__)
        d["_ae_mod"] = None
        return d

    def _ae(self) -> _AE:
        if self._ae_mod is None:
            m = _AE(len(self.cols), self.cfg["autoencoder"]["hidden"])
            m.load_state_dict(self.ae_state)
            self._ae_mod = m.eval()
        return self._ae_mod

    def _raw(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        raw_if = -self.iforest.score_samples(X)
        with torch.no_grad():
            xt = torch.from_numpy(X)
            raw_ae = ((self._ae()(xt) - xt) ** 2).mean(1).numpy()
        return raw_if, raw_ae

    def fit(self, df_norm: pd.DataFrame) -> "HealthScorer":
        life = df_norm.groupby(UNIT)[CYCLE].transform("max")
        healthy = df_norm[CYCLE] <= self.cfg["healthy_frac"] * life
        Xh = df_norm.loc[healthy, self.cols].to_numpy(np.float32)
        ic = self.cfg["iforest"]
        self.iforest = IsolationForest(n_estimators=ic["n_estimators"], contamination=ic["contamination"],
                                       random_state=self.seed, n_jobs=-1).fit(Xh)
        ac = self.cfg["autoencoder"]
        torch.manual_seed(self.seed)
        ae = _AE(len(self.cols), ac["hidden"])
        opt = torch.optim.Adam(ae.parameters(), lr=ac["lr"])
        xt = torch.from_numpy(Xh)
        for _ in range(ac["epochs"]):
            perm = torch.randperm(len(xt))
            for i in range(0, len(xt), ac["batch_size"]):
                xb = xt[perm[i:i + ac["batch_size"]]]
                opt.zero_grad()
                loss = ((ae(xb) - xb) ** 2).mean()
                loss.backward()
                opt.step()
        self.ae_state = {k: v.detach().cpu().clone() for k, v in ae.state_dict().items()}
        self._ae_mod = None
        raw_if, raw_ae = self._raw(Xh)
        self.ref = {"if": (float(np.median(raw_if)), float(np.percentile(raw_if, 99))),
                    "ae": (float(np.median(raw_ae)), float(np.percentile(raw_ae, 99)))}
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        raw_if, raw_ae = self._raw(np.ascontiguousarray(X, dtype=np.float32))
        parts = []
        for raw, key in ((raw_if, "if"), (raw_ae, "ae")):
            med, p99 = self.ref[key]
            parts.append(np.clip((raw - med) / (p99 - med + 1e-9), 0.0, 3.0) / 3.0)
        return ((parts[0] + parts[1]) / 2.0).astype(np.float32)
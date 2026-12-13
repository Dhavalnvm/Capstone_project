"""Train and run the quantile nets. Targets are scaled by y_scale (the RUL cap) during training."""
from __future__ import annotations

import copy

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from rul.models.cnn1d import CNN1D
from rul.models.lstm import LSTMNet
from rul.training.losses import pinball_loss


def set_seed(seed: int) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def get_device() -> torch.device:
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def build_model(kind: str, n_features: int, cfg: dict) -> nn.Module:
    if kind == "cnn":
        return CNN1D(n_features, tuple(cfg["channels"]), cfg["kernel"], cfg["dropout"])
    if kind == "lstm":
        return LSTMNet(n_features, cfg["hidden"], cfg["layers"], cfg["dropout"])
    raise ValueError(f"unknown model kind {kind!r}")


def fit(kind, cfg, Xtr, ytr, Xva, yva, y_scale: float, seed: int, device=None,
        epochs: int | None = None, verbose: bool = False, val_mask=None) -> nn.Module:
    """val_mask: boolean mask over the validation windows. Early stopping then looks only at those
    windows (we pass the degrading region, where true RUL is below the cap)."""
    device = device or get_device()
    set_seed(seed)
    model = build_model(kind, Xtr.shape[2], cfg).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    loader = DataLoader(
        TensorDataset(torch.from_numpy(Xtr), torch.from_numpy((ytr / y_scale).astype(np.float32))),
        batch_size=cfg["batch_size"], shuffle=True)

    Xva_, yva_ = (Xva, yva) if val_mask is None else (Xva[val_mask], yva[val_mask])
    xv = torch.from_numpy(Xva_).to(device)
    yv = torch.from_numpy((yva_ / y_scale).astype(np.float32)).to(device)

    best, best_state, bad = np.inf, None, 0
    for ep in range(epochs or cfg["epochs"]):
        model.train()
        for xb, yb in loader:
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad()
            loss = pinball_loss(model(xb), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        model.eval()
        with torch.no_grad():
            val = float(pinball_loss(model(xv), yv))
        if verbose:
            print(f"  [{kind} seed={seed}] epoch {ep + 1} val_pinball={val:.5f}")
        if val < best - 1e-6:
            best, best_state, bad = val, copy.deepcopy(model.state_dict()), 0
        else:
            bad += 1
            if bad >= cfg["patience"]:
                break
    model.load_state_dict(best_state)
    return model.cpu().eval()


@torch.no_grad()
def predict(model: nn.Module, X: np.ndarray, y_scale: float, device="cpu", batch: int = 4096) -> np.ndarray:
    model = model.to(device).eval()
    out = [model(torch.from_numpy(X[i:i + batch]).to(device)).cpu().numpy()
           for i in range(0, len(X), batch)]
    return np.concatenate(out) * y_scale
"""Quantile head with non-crossing outputs: q10 <= q50 <= q90 by construction."""
import torch
import torch.nn.functional as F
from torch import nn

QUANTILES = (0.1, 0.5, 0.9)


class QuantileHead(nn.Module):
    def __init__(self, in_dim: int, hidden: int = 64, dropout: float = 0.2):
        super().__init__()
        self.body = nn.Sequential(nn.Linear(in_dim, hidden), nn.ReLU(), nn.Dropout(dropout))
        self.out = nn.Linear(hidden, 3)

    def forward(self, h: torch.Tensor) -> torch.Tensor:
        o = self.out(self.body(h))
        base, lo, hi = o[:, 0], F.softplus(o[:, 1]), F.softplus(o[:, 2])
        return torch.stack([base - lo, base, base + hi], dim=1)
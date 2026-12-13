import torch
from torch import nn

from rul.models.heads import QuantileHead


class CNN1D(nn.Module):
    """Input (B, W, F). Conv blocks over the time axis, then mean-pool + last-step features."""

    def __init__(self, n_features: int, channels=(32, 64, 64), kernel: int = 5, dropout: float = 0.2):
        super().__init__()
        layers, c_in = [], n_features
        for c in channels:
            layers += [nn.Conv1d(c_in, c, kernel, padding=kernel // 2), nn.BatchNorm1d(c), nn.ReLU()]
            c_in = c
        self.conv = nn.Sequential(*layers)
        self.head = QuantileHead(c_in * 2, 64, dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.conv(x.transpose(1, 2))                       # (B, C, W)
        return self.head(torch.cat([h.mean(2), h[:, :, -1]], dim=1))
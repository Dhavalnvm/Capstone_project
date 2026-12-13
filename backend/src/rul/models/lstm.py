import torch
from torch import nn

from rul.models.heads import QuantileHead


class LSTMNet(nn.Module):
    """Input (B, W, F). Last hidden state feeds the quantile head."""

    def __init__(self, n_features: int, hidden: int = 64, layers: int = 2, dropout: float = 0.2):
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, layers, batch_first=True,
                            dropout=dropout if layers > 1 else 0.0)
        self.head = QuantileHead(hidden, 64, dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.lstm(x)
        return self.head(out[:, -1])
import torch

from rul.models.heads import QUANTILES


def pinball_loss(pred: torch.Tensor, y: torch.Tensor, quantiles=QUANTILES) -> torch.Tensor:
    q = pred.new_tensor(quantiles)
    err = y.unsqueeze(1) - pred
    return torch.maximum(q * err, (q - 1) * err).mean()
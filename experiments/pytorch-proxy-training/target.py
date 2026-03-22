"""PyTorch training candidate for the EvoX proxy-training demo."""

from __future__ import annotations

import torch
from torch import nn


def training_config() -> dict[str, object]:
    """Return the editable training recipe for this candidate."""
    return {
        "hidden_dims": [72, 36],
        "activation": "gelu",
        "dropout": 0.12,
        "use_batch_norm": True,
        "batch_size": 64,
        "epochs": 24,
        "learning_rate": 0.006,
        "weight_decay": 0.0008,
        "optimizer": "adamw",
        "scheduler": "cosine",
        "label_smoothing": 0.04,
        "feature_noise_std": 0.03,
        "gradient_clip_norm": 1.0,
    }


def _activation(name: str) -> nn.Module:
    if name == "relu":
        return nn.ReLU()
    if name == "tanh":
        return nn.Tanh()
    return nn.GELU()


class SpiralClassifier(nn.Module):
    def __init__(self, input_dim: int, num_classes: int, config: dict[str, object]) -> None:
        super().__init__()
        hidden_dims = [int(width) for width in config.get("hidden_dims", [64, 32])]
        dropout = float(config.get("dropout", 0.0))
        use_batch_norm = bool(config.get("use_batch_norm", False))

        layers: list[nn.Module] = []
        previous_dim = input_dim
        for width in hidden_dims:
            layers.append(nn.Linear(previous_dim, width))
            if use_batch_norm:
                layers.append(nn.BatchNorm1d(width))
            layers.append(_activation(str(config.get("activation", "gelu"))))
            if dropout > 0.0:
                layers.append(nn.Dropout(dropout))
            previous_dim = width

        self.backbone = nn.Sequential(*layers)
        self.head = nn.Linear(previous_dim, num_classes)

    def forward(self, features: torch.Tensor) -> torch.Tensor:
        representation = self.backbone(features)
        return self.head(representation)


def build_model(input_dim: int, num_classes: int, config: dict[str, object]) -> nn.Module:
    """Construct the candidate model for the benchmark."""
    return SpiralClassifier(input_dim=input_dim, num_classes=num_classes, config=config)


def augment_batch(
    features: torch.Tensor,
    generator: torch.Generator,
    config: dict[str, object],
) -> torch.Tensor:
    """Apply lightweight feature noise as a proxy augmentation."""
    noise_std = float(config.get("feature_noise_std", 0.0))
    if noise_std <= 0.0:
        return features
    noise = torch.randn(
        features.shape,
        generator=generator,
        dtype=features.dtype,
        device=features.device,
    )
    return features + noise * noise_std

"""Aggregate multi-seed PyTorch benchmark for the EvoX proxy-training demo."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import time
from pathlib import Path
from statistics import fmean, pstdev
from typing import Callable

import torch
from torch import nn
from torch.nn import functional as F


torch.set_num_threads(1)

INPUT_DIM = 10
NUM_CLASSES = 3
TRAIN_SAMPLES_PER_CLASS = 240
VAL_SAMPLES_PER_CLASS = 120
DEFAULT_CONFIG: dict[str, object] = {
    "batch_size": 64,
    "epochs": 24,
    "learning_rate": 0.006,
    "weight_decay": 0.0008,
    "optimizer": "adamw",
    "scheduler": "cosine",
    "label_smoothing": 0.04,
    "gradient_clip_norm": 1.0,
    "feature_noise_std": 0.03,
}
REPEAT_CONFIGS = (
    {"repeat_id": "repeat-01", "data_seed": 17, "train_seed": 101, "train_shift": 0.08, "val_shift": 0.70, "nuisance_scale": 1.55},
    {"repeat_id": "repeat-02", "data_seed": 29, "train_seed": 211, "train_shift": 0.10, "val_shift": 0.78, "nuisance_scale": 1.65},
    {"repeat_id": "repeat-03", "data_seed": 43, "train_seed": 307, "train_shift": -0.08, "val_shift": 0.66, "nuisance_scale": 1.50},
)
ALLOWED_OPTIMIZERS = {"adamw", "sgd"}
ALLOWED_SCHEDULERS = {"none", "cosine"}


def _failure_result(message: str, runtime_ms: float, config: dict[str, object] | None = None) -> dict[str, object]:
    return {
        "aggregate_score": 0.0,
        "candidate_config": config or {},
        "objective_metrics": {
            "mean_val_macro_f1": 0.0,
            "val_macro_f1_std": 0.0,
            "mean_generalization_gap": 1.0,
            "reliability": 0.0,
            "stability_score": 0.0,
            "generalization_score": 0.0,
        },
        "runtime_ms": round(runtime_ms, 3),
        "repeat_breakdown": [],
        "error": message,
    }


def _resolve_hidden_dims(raw_value: object) -> list[int]:
    if not isinstance(raw_value, list):
        return [72, 36]
    hidden_dims: list[int] = []
    for width in raw_value[:4]:
        try:
            hidden_dims.append(max(8, min(256, int(width))))
        except (TypeError, ValueError):
            continue
    return hidden_dims or [72, 36]


def sanitize_config(raw_config: dict[str, object]) -> dict[str, object]:
    config = dict(DEFAULT_CONFIG)
    config.update(raw_config)
    config["hidden_dims"] = _resolve_hidden_dims(config.get("hidden_dims"))
    config["batch_size"] = max(16, min(256, int(config.get("batch_size", DEFAULT_CONFIG["batch_size"]))))
    config["epochs"] = max(6, min(48, int(config.get("epochs", DEFAULT_CONFIG["epochs"]))))
    config["learning_rate"] = float(max(1e-4, min(5e-2, float(config.get("learning_rate", DEFAULT_CONFIG["learning_rate"])))))
    config["weight_decay"] = float(max(0.0, min(0.1, float(config.get("weight_decay", DEFAULT_CONFIG["weight_decay"])))))
    config["label_smoothing"] = float(max(0.0, min(0.2, float(config.get("label_smoothing", DEFAULT_CONFIG["label_smoothing"])))))
    config["gradient_clip_norm"] = float(max(0.0, min(10.0, float(config.get("gradient_clip_norm", DEFAULT_CONFIG["gradient_clip_norm"])))))
    config["feature_noise_std"] = float(max(0.0, min(0.25, float(config.get("feature_noise_std", DEFAULT_CONFIG["feature_noise_std"])))))
    config["optimizer"] = str(config.get("optimizer", DEFAULT_CONFIG["optimizer"])).lower()
    if config["optimizer"] not in ALLOWED_OPTIMIZERS:
        config["optimizer"] = DEFAULT_CONFIG["optimizer"]
    config["scheduler"] = str(config.get("scheduler", DEFAULT_CONFIG["scheduler"])).lower()
    if config["scheduler"] not in ALLOWED_SCHEDULERS:
        config["scheduler"] = DEFAULT_CONFIG["scheduler"]
    config["use_batch_norm"] = bool(config.get("use_batch_norm", False))
    config["dropout"] = float(max(0.0, min(0.6, float(config.get("dropout", 0.0)))))
    config["activation"] = str(config.get("activation", "gelu")).lower()
    return config


def load_candidate(module_path: Path) -> tuple[dict[str, object], Callable[[int, int, dict[str, object]], nn.Module], Callable[[torch.Tensor, torch.Generator, dict[str, object]], torch.Tensor] | None]:
    spec = importlib.util.spec_from_file_location("pytorch_training_candidate", module_path)
    if spec is None or spec.loader is None:
        raise ValueError(f"unable to load candidate from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    config_factory = getattr(module, "training_config", None)
    build_model = getattr(module, "build_model", None)
    augment_batch = getattr(module, "augment_batch", None)

    if config_factory is None:
        raise AttributeError("candidate module must define training_config")
    if build_model is None:
        raise AttributeError("candidate module must define build_model")

    raw_config = config_factory()
    if not isinstance(raw_config, dict):
        raise TypeError("training_config must return a dict")

    return sanitize_config(raw_config), build_model, augment_batch


def _sample_noise(shape: tuple[int, ...], generator: torch.Generator, scale: float) -> torch.Tensor:
    return torch.randn(shape, generator=generator, dtype=torch.float32) * scale


def make_spiral_dataset(seed: int, samples_per_class: int, shift: float, nuisance_scale: float) -> tuple[torch.Tensor, torch.Tensor]:
    generator = torch.Generator().manual_seed(seed)
    features_per_class: list[torch.Tensor] = []
    labels_per_class: list[torch.Tensor] = []

    for class_index in range(NUM_CLASSES):
        theta = torch.linspace(0.25, 3.75, samples_per_class, dtype=torch.float32)
        theta = theta + _sample_noise((samples_per_class,), generator, 0.18)
        radius = 0.55 + 0.70 * theta + _sample_noise((samples_per_class,), generator, 0.10)
        phase = (2.0 * math.pi * class_index / NUM_CLASSES) + shift * (class_index - 1)

        x = radius * torch.cos(theta + phase)
        y = radius * torch.sin(theta + phase)

        warped_x = x + 0.20 * torch.sin(1.6 * y) + _sample_noise((samples_per_class,), generator, 0.06)
        warped_y = y + 0.15 * torch.cos(1.3 * x) + _sample_noise((samples_per_class,), generator, 0.06)

        nuisance = torch.stack(
            (
                warped_x * warped_y,
                warped_x.square() - warped_y.square(),
                torch.sin(1.8 * warped_x),
                torch.cos(1.4 * warped_y),
                0.65 * warped_x + 0.35 * warped_y + shift,
                torch.tanh(warped_x - warped_y),
                _sample_noise((samples_per_class,), generator, 0.35),
                _sample_noise((samples_per_class,), generator, 0.25) + 0.40 * warped_x,
            ),
            dim=1,
        ) * nuisance_scale

        base = torch.stack((warped_x, warped_y), dim=1)
        features = torch.cat((base, nuisance), dim=1)
        labels = torch.full((samples_per_class,), class_index, dtype=torch.long)

        features_per_class.append(features)
        labels_per_class.append(labels)

    all_features = torch.cat(features_per_class, dim=0)
    all_labels = torch.cat(labels_per_class, dim=0)
    permutation = torch.randperm(all_features.size(0), generator=generator)
    return all_features[permutation], all_labels[permutation]


def standardize(train_features: torch.Tensor, other_features: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    mean = train_features.mean(dim=0, keepdim=True)
    std = train_features.std(dim=0, keepdim=True, unbiased=False).clamp_min(1e-5)
    return (train_features - mean) / std, (other_features - mean) / std


def macro_f1(predictions: torch.Tensor, labels: torch.Tensor) -> float:
    scores: list[float] = []
    for class_index in range(NUM_CLASSES):
        predicted_positive = predictions == class_index
        actual_positive = labels == class_index
        true_positive = int((predicted_positive & actual_positive).sum().item())
        false_positive = int((predicted_positive & ~actual_positive).sum().item())
        false_negative = int((~predicted_positive & actual_positive).sum().item())
        precision = true_positive / (true_positive + false_positive) if (true_positive + false_positive) else 0.0
        recall = true_positive / (true_positive + false_negative) if (true_positive + false_negative) else 0.0
        if precision + recall == 0.0:
            scores.append(0.0)
        else:
            scores.append((2.0 * precision * recall) / (precision + recall))
    return float(sum(scores) / len(scores))


def accuracy(predictions: torch.Tensor, labels: torch.Tensor) -> float:
    return float((predictions == labels).float().mean().item())


def evaluate_split(model: nn.Module, features: torch.Tensor, labels: torch.Tensor) -> dict[str, float]:
    model.eval()
    with torch.no_grad():
        logits = model(features)
        predictions = logits.argmax(dim=1)
        loss = F.cross_entropy(logits, labels).item()
    return {
        "loss": float(loss),
        "macro_f1": macro_f1(predictions, labels),
        "accuracy": accuracy(predictions, labels),
    }


def build_optimizer(model: nn.Module, config: dict[str, object]) -> torch.optim.Optimizer:
    optimizer_name = str(config["optimizer"])
    learning_rate = float(config["learning_rate"])
    weight_decay = float(config["weight_decay"])
    if optimizer_name == "sgd":
        return torch.optim.SGD(model.parameters(), lr=learning_rate, momentum=0.9, weight_decay=weight_decay)
    return torch.optim.AdamW(model.parameters(), lr=learning_rate, weight_decay=weight_decay)


def build_scheduler(optimizer: torch.optim.Optimizer, config: dict[str, object]) -> torch.optim.lr_scheduler.LRScheduler | None:
    scheduler_name = str(config["scheduler"])
    epochs = int(config["epochs"])
    if scheduler_name == "cosine":
        return torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(epochs, 1))
    return None


def default_augment(features: torch.Tensor, generator: torch.Generator, config: dict[str, object]) -> torch.Tensor:
    noise_std = float(config.get("feature_noise_std", 0.0))
    if noise_std <= 0.0:
        return features
    noise = torch.randn(features.shape, generator=generator, dtype=features.dtype, device=features.device)
    return features + noise * noise_std


def train_repeat(
    config: dict[str, object],
    build_model: Callable[[int, int, dict[str, object]], nn.Module],
    augment_batch: Callable[[torch.Tensor, torch.Generator, dict[str, object]], torch.Tensor] | None,
    repeat_config: dict[str, object],
) -> dict[str, object]:
    repeat_start = time.perf_counter()
    data_seed = int(repeat_config["data_seed"])
    train_seed = int(repeat_config["train_seed"])
    train_shift = float(repeat_config["train_shift"])
    val_shift = float(repeat_config["val_shift"])
    nuisance_scale = float(repeat_config["nuisance_scale"])

    torch.manual_seed(train_seed)
    model = build_model(INPUT_DIM, NUM_CLASSES, config)
    if not isinstance(model, nn.Module):
        raise TypeError("build_model must return a torch.nn.Module")

    train_features, train_labels = make_spiral_dataset(
        seed=data_seed,
        samples_per_class=TRAIN_SAMPLES_PER_CLASS,
        shift=train_shift,
        nuisance_scale=nuisance_scale,
    )
    val_features, val_labels = make_spiral_dataset(
        seed=data_seed + 1000,
        samples_per_class=VAL_SAMPLES_PER_CLASS,
        shift=val_shift,
        nuisance_scale=nuisance_scale + 0.05,
    )
    train_features, val_features = standardize(train_features, val_features)

    optimizer = build_optimizer(model, config)
    scheduler = build_scheduler(optimizer, config)
    loss_function = nn.CrossEntropyLoss(label_smoothing=float(config["label_smoothing"]))
    batch_size = int(config["batch_size"])
    epochs = int(config["epochs"])
    clip_norm = float(config["gradient_clip_norm"])
    batch_generator = torch.Generator().manual_seed(train_seed + 900)
    augmenter = augment_batch or default_augment

    best_snapshot: dict[str, float] | None = None
    best_epoch = 0

    for epoch_index in range(1, epochs + 1):
        model.train()
        ordering = torch.randperm(train_features.size(0), generator=batch_generator)
        for batch_start in range(0, train_features.size(0), batch_size):
            batch_indices = ordering[batch_start : batch_start + batch_size]
            features = train_features[batch_indices]
            labels = train_labels[batch_indices]
            augmented_features = augmenter(features, batch_generator, config)
            if augmented_features.shape != features.shape:
                raise ValueError("augment_batch must preserve the feature shape")

            optimizer.zero_grad(set_to_none=True)
            logits = model(augmented_features)
            loss = loss_function(logits, labels)
            if not torch.isfinite(loss):
                raise ValueError("training produced a non-finite loss")
            loss.backward()
            if clip_norm > 0.0:
                nn.utils.clip_grad_norm_(model.parameters(), clip_norm)
            optimizer.step()

        if scheduler is not None:
            scheduler.step()

        train_metrics = evaluate_split(model, train_features, train_labels)
        val_metrics = evaluate_split(model, val_features, val_labels)
        if best_snapshot is None or val_metrics["macro_f1"] > best_snapshot["best_val_macro_f1"]:
            best_snapshot = {
                "best_val_macro_f1": val_metrics["macro_f1"],
                "best_val_accuracy": val_metrics["accuracy"],
                "train_macro_f1_at_best": train_metrics["macro_f1"],
                "train_accuracy_at_best": train_metrics["accuracy"],
                "train_loss_at_best": train_metrics["loss"],
                "val_loss_at_best": val_metrics["loss"],
            }
            best_epoch = epoch_index

    if best_snapshot is None:
        raise RuntimeError("training finished without producing validation metrics")

    generalization_gap = max(0.0, best_snapshot["train_macro_f1_at_best"] - best_snapshot["best_val_macro_f1"])
    repeat_runtime_ms = (time.perf_counter() - repeat_start) * 1000.0

    return {
        "repeat_id": repeat_config["repeat_id"],
        "status": "ok",
        "data_seed": data_seed,
        "train_seed": train_seed,
        "best_epoch": best_epoch,
        "best_val_macro_f1": round(best_snapshot["best_val_macro_f1"], 6),
        "best_val_accuracy": round(best_snapshot["best_val_accuracy"], 6),
        "train_macro_f1_at_best": round(best_snapshot["train_macro_f1_at_best"], 6),
        "train_accuracy_at_best": round(best_snapshot["train_accuracy_at_best"], 6),
        "train_loss_at_best": round(best_snapshot["train_loss_at_best"], 6),
        "val_loss_at_best": round(best_snapshot["val_loss_at_best"], 6),
        "generalization_gap": round(generalization_gap, 6),
        "runtime_ms": round(repeat_runtime_ms, 3),
    }


def aggregate_results(repeat_results: list[dict[str, object]], config: dict[str, object], runtime_ms: float) -> dict[str, object]:
    successful = [result for result in repeat_results if result["status"] == "ok"]
    if successful:
        mean_val_macro_f1 = fmean(float(result["best_val_macro_f1"]) for result in successful)
        val_macro_f1_std = pstdev(float(result["best_val_macro_f1"]) for result in successful) if len(successful) > 1 else 0.0
        mean_generalization_gap = fmean(float(result["generalization_gap"]) for result in successful)
    else:
        mean_val_macro_f1 = 0.0
        val_macro_f1_std = 0.0
        mean_generalization_gap = 1.0

    reliability = len(successful) / len(repeat_results) if repeat_results else 0.0
    stability_score = max(0.0, 1.0 - (val_macro_f1_std / 0.08))
    generalization_score = max(0.0, 1.0 - (mean_generalization_gap / 0.30))
    aggregate_score = round(
        0.65 * mean_val_macro_f1
        + 0.20 * stability_score
        + 0.10 * generalization_score
        + 0.05 * reliability,
        6,
    )

    return {
        "aggregate_score": aggregate_score,
        "candidate_config": config,
        "objective_metrics": {
            "mean_val_macro_f1": round(mean_val_macro_f1, 6),
            "val_macro_f1_std": round(val_macro_f1_std, 6),
            "mean_generalization_gap": round(mean_generalization_gap, 6),
            "reliability": round(reliability, 6),
            "stability_score": round(stability_score, 6),
            "generalization_score": round(generalization_score, 6),
        },
        "runtime_ms": round(runtime_ms, 3),
        "repeat_breakdown": repeat_results,
    }


def evaluate_candidate(module_path: Path) -> dict[str, object]:
    start = time.perf_counter()
    try:
        config, build_model, augment_batch = load_candidate(module_path)
    except Exception as exc:
        runtime_ms = (time.perf_counter() - start) * 1000.0
        return _failure_result(str(exc), runtime_ms)

    repeat_results: list[dict[str, object]] = []
    for repeat_config in REPEAT_CONFIGS:
        try:
            repeat_results.append(train_repeat(config, build_model, augment_batch, dict(repeat_config)))
        except Exception as exc:
            repeat_results.append(
                {
                    "repeat_id": repeat_config["repeat_id"],
                    "status": "failed",
                    "data_seed": repeat_config["data_seed"],
                    "train_seed": repeat_config["train_seed"],
                    "best_epoch": 0,
                    "best_val_macro_f1": 0.0,
                    "best_val_accuracy": 0.0,
                    "train_macro_f1_at_best": 0.0,
                    "train_accuracy_at_best": 0.0,
                    "train_loss_at_best": 0.0,
                    "val_loss_at_best": 0.0,
                    "generalization_gap": 1.0,
                    "runtime_ms": 0.0,
                    "error": str(exc),
                }
            )

    runtime_ms = (time.perf_counter() - start) * 1000.0
    return aggregate_results(repeat_results, config, runtime_ms)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module_path", type=Path, help="Path to a candidate module that defines training_config and build_model")
    args = parser.parse_args()
    result = evaluate_candidate(args.module_path.resolve())
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

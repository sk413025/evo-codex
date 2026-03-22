"""Deterministic benchmark for the EvoX signal-processing demo."""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import time
from pathlib import Path
from typing import Callable

import numpy as np


SERIES_LENGTH = 512
SCENARIOS = (
    {"seed": 7, "noise_scale": 0.28, "spike_scale": 0.65},
    {"seed": 19, "noise_scale": 0.34, "spike_scale": 0.55},
    {"seed": 41, "noise_scale": 0.31, "spike_scale": 0.75},
    {"seed": 73, "noise_scale": 0.26, "spike_scale": 0.60},
)


def _piecewise_reference(length: int) -> np.ndarray:
    x = np.linspace(0.0, 1.0, length)
    base = np.empty(length, dtype=float)

    segments = (
        x < 0.22,
        (x >= 0.22) & (x < 0.46),
        (x >= 0.46) & (x < 0.71),
        x >= 0.71,
    )

    base[segments[0]] = 0.35 + 1.25 * x[segments[0]]
    base[segments[1]] = 0.62 - 0.95 * (x[segments[1]] - 0.22)
    base[segments[2]] = 0.40 + 1.60 * (x[segments[2]] - 0.46)
    base[segments[3]] = 0.80 - 1.10 * (x[segments[3]] - 0.71)

    seasonal = 0.07 * np.sin(2.0 * math.pi * 5 * x)
    step = np.where(x > 0.58, 0.12, 0.0)
    return base + seasonal + step


def generate_scenario(seed: int, noise_scale: float, spike_scale: float) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    clean = _piecewise_reference(SERIES_LENGTH)
    noise = rng.normal(0.0, noise_scale, SERIES_LENGTH)
    spikes = np.zeros(SERIES_LENGTH, dtype=float)
    spike_positions = rng.choice(SERIES_LENGTH, size=8, replace=False)
    spikes[spike_positions] = rng.normal(0.0, spike_scale, size=8)
    observed = clean + noise + spikes
    return observed, clean


def load_candidate(module_path: Path) -> Callable[[np.ndarray], np.ndarray]:
    spec = importlib.util.spec_from_file_location("signal_candidate", module_path)
    if spec is None or spec.loader is None:
        raise ValueError(f"unable to load candidate from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    candidate = getattr(module, "filter_signal", None)
    if candidate is None:
        raise AttributeError("candidate module must define filter_signal")
    return candidate


def _moving_average(values: np.ndarray, width: int) -> np.ndarray:
    kernel = np.ones(width, dtype=float) / float(width)
    padded = np.pad(values, (width // 2, width - 1 - width // 2), mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def fidelity_score(filtered: np.ndarray, clean: np.ndarray) -> float:
    mse = float(np.mean((filtered - clean) ** 2))
    return 1.0 / (1.0 + 6.0 * mse)


def smoothness_score(filtered: np.ndarray, observed: np.ndarray, clean: np.ndarray) -> float:
    observed_residual = observed - clean
    filtered_residual = filtered - clean
    observed_energy = float(np.mean(np.diff(observed_residual) ** 2))
    filtered_energy = float(np.mean(np.diff(filtered_residual) ** 2))
    reduction = observed_energy - filtered_energy
    scale = max(observed_energy, 1e-8)
    value = 0.5 + 0.5 * np.clip(reduction / scale, -1.0, 1.0)
    return float(np.clip(value, 0.0, 1.0))


def lag_score(filtered: np.ndarray, clean: np.ndarray, max_lag: int = 15) -> float:
    centered_filtered = filtered - np.mean(filtered)
    centered_clean = clean - np.mean(clean)
    best_lag = 0
    best_corr = -np.inf
    for lag in range(-max_lag, max_lag + 1):
        if lag < 0:
            left = centered_filtered[-lag:]
            right = centered_clean[: len(left)]
        elif lag > 0:
            left = centered_filtered[:-lag]
            right = centered_clean[lag:]
        else:
            left = centered_filtered
            right = centered_clean
        if len(left) < 8:
            continue
        corr = float(np.dot(left, right))
        if corr > best_corr:
            best_corr = corr
            best_lag = abs(lag)
    return float(max(0.0, 1.0 - best_lag / max_lag))


def false_trend_change_score(filtered: np.ndarray, clean: np.ndarray) -> float:
    filtered_slope = np.sign(np.diff(_moving_average(filtered, 7)))
    clean_slope = np.sign(np.diff(_moving_average(clean, 7)))
    filtered_turns = int(np.count_nonzero(np.diff(filtered_slope) != 0))
    clean_turns = int(np.count_nonzero(np.diff(clean_slope) != 0))
    excess_turns = max(0, filtered_turns - clean_turns)
    return float(max(0.0, 1.0 - excess_turns / max(clean_turns + 6, 12)))


def evaluate_candidate(module_path: Path) -> dict[str, object]:
    candidate = load_candidate(module_path)

    start = time.perf_counter()
    scenario_results = []
    metric_totals = {
        "fidelity": 0.0,
        "smoothness": 0.0,
        "lag": 0.0,
        "false_trend_changes": 0.0,
    }

    for scenario in SCENARIOS:
        observed, clean = generate_scenario(**scenario)
        filtered = np.asarray(candidate(observed), dtype=float)
        if filtered.shape != clean.shape:
            raise ValueError("candidate must return an array with the same shape as the input signal")

        metrics = {
            "fidelity": fidelity_score(filtered, clean),
            "smoothness": smoothness_score(filtered, observed, clean),
            "lag": lag_score(filtered, clean),
            "false_trend_changes": false_trend_change_score(filtered, clean),
        }

        for key, value in metrics.items():
            metric_totals[key] += value

        scenario_results.append(
            {
                "seed": scenario["seed"],
                "metrics": {key: round(value, 6) for key, value in metrics.items()},
            }
        )

    runtime_ms = (time.perf_counter() - start) * 1000.0
    count = float(len(SCENARIOS))
    objective_metrics = {key: round(value / count, 6) for key, value in metric_totals.items()}

    combined_score = round(
        0.35 * objective_metrics["fidelity"]
        + 0.25 * objective_metrics["smoothness"]
        + 0.20 * objective_metrics["lag"]
        + 0.20 * objective_metrics["false_trend_changes"],
        6,
    )

    return {
        "combined_score": combined_score,
        "objective_metrics": objective_metrics,
        "runtime_ms": round(runtime_ms, 3),
        "scenario_breakdown": scenario_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module_path", type=Path, help="Path to a candidate module that defines filter_signal")
    args = parser.parse_args()
    result = evaluate_candidate(args.module_path.resolve())
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

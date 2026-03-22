"""Load generic archived EvoX runs and render signal-processing figures."""

from __future__ import annotations

import argparse
import json
import math
import tomllib
from pathlib import Path

import matplotlib.pyplot as plt


OBJECTIVE_ORDER = (
    "fidelity",
    "smoothness",
    "lag",
    "false_trend_changes",
)


def load_state(path: Path) -> dict[str, object]:
    with path.open("rb") as handle:
        return tomllib.load(handle)


def load_events(path: Path) -> list[dict[str, object]]:
    events = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            events.append(json.loads(line))
    return events


def split_events(events: list[dict[str, object]]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    attempts = [event for event in events if event["event_type"] == "attempt"]
    shifts = [event for event in events if event["event_type"] == "strategy_shift"]
    return attempts, shifts


def summarize_run(
    state: dict[str, object],
    attempts: list[dict[str, object]],
    shifts: list[dict[str, object]],
    baseline_attempts: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    best_attempt = max(attempts, key=lambda event: event["primary_metric_value"])
    final_attempt = attempts[-1]
    baseline = float(state.get("baseline_primary_metric", 0.0) or 0.0)
    strategy_gains: dict[str, float] = {}
    for event in attempts:
        label = str(event["strategy_label"])
        gain = float(event["delta_from_best_before"])
        strategy_gains[label] = strategy_gains.get(label, 0.0) + max(0.0, gain)

    summary = {
        "run_id": state["run_id"],
        "task_id": state["task_id"],
        "primary_metric_name": state["primary_metric_name"],
        "attempts": len(attempts),
        "strategy_shifts": len(shifts),
        "baseline_primary_metric": baseline,
        "final_best_primary_metric": round(float(best_attempt["primary_metric_value"]), 6),
        "final_iteration": final_attempt["attempt_index"],
        "best_iteration": best_attempt["attempt_index"],
        "gain_vs_baseline": round(float(best_attempt["primary_metric_value"]) - baseline, 6),
        "per_strategy_gain": {key: round(value, 6) for key, value in strategy_gains.items()},
    }
    if baseline_attempts:
        baseline_best = max(float(event["primary_metric_value"]) for event in baseline_attempts)
        summary["gain_vs_static_baseline_run"] = round(float(best_attempt["primary_metric_value"]) - baseline_best, 6)
    return summary


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def plot_best_so_far(
    attempts: list[dict[str, object]],
    shifts: list[dict[str, object]],
    output_path: Path,
    baseline_attempts: list[dict[str, object]] | None = None,
) -> None:
    iterations = [event["attempt_index"] for event in attempts]
    best_scores = [event["best_primary_metric_after"] for event in attempts]
    scores = [event["primary_metric_value"] for event in attempts]

    plt.figure(figsize=(11, 4.5))
    plt.plot(iterations, scores, color="#A5B4FC", linewidth=1.3, alpha=0.8, label="per-attempt score")
    plt.plot(iterations, best_scores, color="#1D4ED8", linewidth=2.3, label="best so far")
    if baseline_attempts:
        baseline_iterations = [event["attempt_index"] for event in baseline_attempts]
        baseline_best = [event["best_primary_metric_after"] for event in baseline_attempts]
        plt.plot(
            baseline_iterations,
            baseline_best,
            color="#6B7280",
            linewidth=2.0,
            linestyle="--",
            label="static baseline best so far",
        )
    for shift in shifts:
        x = shift["window_end_iteration"]
        label = shift["to_strategy_label"]
        plt.axvline(x, color="#EF4444", linestyle="--", linewidth=1.0, alpha=0.8)
        plt.text(x + 0.5, max(best_scores) - 0.01, label, rotation=90, fontsize=8, color="#991B1B")
    plt.xlabel("Attempt")
    plt.ylabel(str(attempts[0]["primary_metric_name"]))
    plt.title("EvoX Signal Processing Trajectory")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()


def plot_objective_metrics(attempts: list[dict[str, object]], output_path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.5), sharex=True)
    iterations = [event["attempt_index"] for event in attempts]
    axes_flat = axes.flatten()

    for axis, metric_name in zip(axes_flat, OBJECTIVE_ORDER):
        values = [event["metrics"][metric_name] for event in attempts]
        best_values = []
        running = -math.inf
        for value in values:
            running = max(running, value)
            best_values.append(running)
        axis.plot(iterations, values, color="#93C5FD", linewidth=1.1, alpha=0.9)
        axis.plot(iterations, best_values, color="#2563EB", linewidth=2.0)
        axis.set_title(metric_name.replace("_", " "))
        axis.set_ylim(0.0, 1.0)
    fig.supxlabel("Attempt")
    fig.supylabel("Metric Score")
    fig.suptitle("Objective Metrics Over Time")
    fig.tight_layout()
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def plot_window_improvements(attempts: list[dict[str, object]], state: dict[str, object], output_path: Path) -> None:
    window_size = int(state["window_size"])
    threshold = float(state["stagnation_threshold"])
    windows = []
    improvements = []

    for start in range(0, len(attempts), window_size):
        chunk = attempts[start : start + window_size]
        if not chunk:
            continue
        before = float(chunk[0]["best_primary_metric_after"]) - float(chunk[0]["delta_from_best_before"])
        after = float(chunk[-1]["best_primary_metric_after"])
        windows.append(len(windows) + 1)
        improvements.append(after - before)

    plt.figure(figsize=(10.5, 4.5))
    colors = ["#16A34A" if value >= threshold else "#F59E0B" for value in improvements]
    plt.bar(windows, improvements, color=colors)
    plt.axhline(threshold, color="#DC2626", linestyle="--", linewidth=1.1, label="stagnation threshold")
    plt.xlabel("Window")
    plt.ylabel("Best-score improvement")
    plt.title("Window Improvements and Stagnation Threshold")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()


def plot_strategy_timeline(attempts: list[dict[str, object]], output_path: Path) -> None:
    labels = []
    starts = []
    widths = []
    current_label = None
    current_start = 1

    for event in attempts:
        label = str(event["strategy_label"])
        if current_label is None:
            current_label = label
            current_start = int(event["attempt_index"])
            continue
        if label != current_label:
            labels.append(current_label)
            starts.append(current_start)
            widths.append(int(event["attempt_index"]) - current_start)
            current_label = label
            current_start = int(event["attempt_index"])

    if current_label is not None:
        labels.append(current_label)
        starts.append(current_start)
        widths.append(int(attempts[-1]["attempt_index"]) + 1 - current_start)

    plt.figure(figsize=(11, 2.8))
    y = [1] * len(labels)
    colors = ["#2563EB", "#14B8A6", "#A855F7", "#F97316", "#16A34A"]
    plt.barh(y, widths, left=starts, color=colors[: len(labels)], height=0.5)
    for start, width, label in zip(starts, widths, labels):
        plt.text(start + width / 2.0, 1, label, ha="center", va="center", color="white", fontsize=8)
    plt.yticks([])
    plt.xlabel("Attempt")
    plt.title("Strategy Timeline")
    plt.tight_layout()
    plt.savefig(output_path, dpi=180)
    plt.close()


def generate_report(run_dir: Path, baseline_run_dir: Path | None = None) -> dict[str, object]:
    state = load_state(run_dir / "state.toml")
    events = load_events(run_dir / "events.jsonl")
    attempts, shifts = split_events(events)
    baseline_attempts = None
    if baseline_run_dir is not None:
        baseline_events = load_events(baseline_run_dir / "events.jsonl")
        baseline_attempts, _ = split_events(baseline_events)
    figures_dir = run_dir / "figures"
    ensure_dir(figures_dir)

    plot_best_so_far(attempts, shifts, figures_dir / "best-so-far.png", baseline_attempts)
    plot_objective_metrics(attempts, figures_dir / "objective-metrics.png")
    plot_window_improvements(attempts, state, figures_dir / "window-improvements.png")
    plot_strategy_timeline(attempts, figures_dir / "strategy-timeline.png")

    summary = summarize_run(state, attempts, shifts, baseline_attempts)
    with (run_dir / "benchmark-summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, sort_keys=True)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path, help="Path to an archived run directory")
    parser.add_argument(
        "--baseline-run-dir",
        type=Path,
        default=None,
        help="Optional path to a static baseline archived run directory",
    )
    args = parser.parse_args()
    baseline_run_dir = args.baseline_run_dir.resolve() if args.baseline_run_dir else None
    summary = generate_report(args.run_dir.resolve(), baseline_run_dir)
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

"""Signal filter candidate for the EvoX signal-processing demo."""

from __future__ import annotations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def _odd_window(size: int, desired: int) -> int:
    width = min(size, desired)
    if width % 2 == 0:
        width -= 1
    return max(width, 1)


def _moving_average(values: np.ndarray, width: int) -> np.ndarray:
    if width <= 1:
        return values.copy()
    kernel = np.ones(width, dtype=float) / float(width)
    padded = np.pad(values, (width // 2, width - 1 - width // 2), mode="edge")
    return np.convolve(padded, kernel, mode="valid")


def _median_filter(values: np.ndarray, width: int) -> np.ndarray:
    if width <= 1:
        return values.copy()
    padded = np.pad(values, (width // 2, width - 1 - width // 2), mode="edge")
    windows = sliding_window_view(padded, width)
    return np.median(windows, axis=-1)


def filter_signal(signal: np.ndarray) -> np.ndarray:
    """Remove spikes first, then apply strong zero-phase smoothing."""
    values = np.asarray(signal, dtype=float)
    if values.ndim != 1:
        raise ValueError("signal must be one-dimensional")
    if values.size == 0:
        return values.copy()

    spike_window = _odd_window(values.size, 3)
    smooth_window = _odd_window(values.size, 41)

    filtered = _median_filter(values, spike_window)
    filtered = _moving_average(filtered, smooth_window)
    filtered = _moving_average(filtered, smooth_window)
    return filtered

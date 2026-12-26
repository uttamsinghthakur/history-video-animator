"""Smooth easing curves and interpolation helpers for motion graphics."""

from __future__ import annotations

import math


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def segment_progress(t: float, start: float, end: float) -> float:
    if end <= start:
        return 1.0 if t >= start else 0.0
    return clamp((t - start) / (end - start), 0.0, 1.0)


def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp(t)
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_quart(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 4


def ease_out_back(t: float, overshoot: float = 1.35) -> float:
    t = clamp(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + overshoot * (t - 1.0) ** 2


def pulse(t: float, freq: float = 2.0) -> float:
    return 0.5 + 0.5 * math.sin(2.0 * math.pi * freq * t)

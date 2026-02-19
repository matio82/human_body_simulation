"""
cellular/utils.py - Utility Functions & Validators
====================================================
"""

from __future__ import annotations
from typing import Any
import math


def clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    """Clamp a value between minimum and maximum."""
    return max(minimum, min(maximum, value))


def lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation between a and b by factor t."""
    return a + (b - a) * clamp(t)


def inverse_lerp(a: float, b: float, value: float) -> float:
    """Inverse linear interpolation: returns t such that lerp(a, b, t) = value."""
    if abs(b - a) < 1e-10:
        return 0.0
    return clamp((value - a) / (b - a))


def smooth_step(edge0: float, edge1: float, x: float) -> float:
    """Hermite smooth step interpolation."""
    t = clamp((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def exponential_decay(
    current: float,
    target: float,
    rate: float,
    dt: float,
) -> float:
    """
    Exponential approach toward a target value.
    
    new_value = target + (current - target) * exp(-rate * dt)
    """
    return target + (current - target) * math.exp(-rate * dt)


def validate_positive(value: float, name: str) -> float:
    """Validate that a value is positive."""
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


def validate_non_negative(value: float, name: str) -> float:
    """Validate that a value is non-negative."""
    if value < 0:
        raise ValueError(f"{name} must be non-negative, got {value}")
    return value


def validate_fraction(value: float, name: str) -> float:
    """Validate that a value is in [0, 1]."""
    if not (0.0 <= value <= 1.0):
        raise ValueError(f"{name} must be in [0, 1], got {value}")
    return value


def validate_range(
    value: float, name: str, low: float, high: float
) -> float:
    """Validate that a value is within a range."""
    if not (low <= value <= high):
        raise ValueError(f"{name} must be in [{low}, {high}], got {value}")
    return value


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a fraction as percentage string."""
    return f"{value * 100:.{decimals}f}%"


def format_time(seconds: float) -> str:
    """Format seconds into human-readable time string."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        mins = int(seconds // 60)
        secs = seconds % 60
        return f"{mins}m {secs:.0f}s"
    else:
        hours = int(seconds // 3600)
        mins = int((seconds % 3600) // 60)
        return f"{hours}h {mins}m"

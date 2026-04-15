"""MORO - Utility Helpers"""

import math
import time
from functools import wraps
from typing import Any, Callable


def timed(fn: Callable) -> Callable:
    """Decorator to log execution time."""
    @wraps(fn)
    def wrapper(*args, **kwargs) -> Any:
        t0 = time.perf_counter()
        result = fn(*args, **kwargs)
        elapsed = (time.perf_counter() - t0) * 1000
        from loguru import logger
        logger.debug("{} completed in {:.1f}ms", fn.__name__, elapsed)
        return result
    return wrapper


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t, 0, 1)

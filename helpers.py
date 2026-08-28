"""
Shared Utilities
================
Common helpers reused across all API demos.
"""

import time
import functools
from typing import Callable, Any


def timer(fn: Callable) -> Callable:
    """Decorator that prints how long a function took."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs) -> Any:
        start  = time.perf_counter()
        result = fn(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"⏱  {fn.__name__} took {elapsed:.3f}s")
        return result
    return wrapper


def retry(max_attempts: int = 3, delay: float = 1.0, backoff: float = 2.0):
    """
    Decorator for retrying API calls on transient failures.
    Implements exponential backoff — standard practice for API clients.

    Usage:
        @retry(max_attempts=3, delay=0.5)
        def call_api(): ...
    """
    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs) -> Any:
            current_delay = delay
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts:
                        raise
                    print(f"  ⟳ Attempt {attempt} failed: {e}. Retrying in {current_delay:.1f}s...")
                    time.sleep(current_delay)
                    current_delay *= backoff
        return wrapper
    return decorator


def print_section(title: str, width: int = 50):
    """Pretty section header for demo output."""
    print(f"\n{'─' * width}")
    print(f"  {title}")
    print(f"{'─' * width}")


def truncate(text: str, max_len: int = 80) -> str:
    """Truncate a string for display."""
    return (text[:max_len] + "...") if len(text) > max_len else text


def estimate_openai_cost(prompt_tokens: int, completion_tokens: int,
                         model: str = "gpt-4o-mini") -> float:
    """
    Rough cost estimate based on OpenAI pricing (verify current prices at openai.com/pricing).
    Prices in USD per 1M tokens.
    """
    pricing = {
        "gpt-4o":         {"input": 2.50,  "output": 10.00},
        "gpt-4o-mini":    {"input": 0.15,  "output": 0.60},
        "o1":             {"input": 15.00, "output": 60.00},
        "o3-mini":        {"input": 1.10,  "output": 4.40},
    }
    if model not in pricing:
        return -1
    p = pricing[model]
    cost = (prompt_tokens * p["input"] + completion_tokens * p["output"]) / 1_000_000
    return cost


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Cosine similarity between two vectors. Used for embedding comparisons."""
    import math
    dot   = sum(a * b for a, b in zip(vec_a, vec_b))
    mag_a = math.sqrt(sum(a ** 2 for a in vec_a))
    mag_b = math.sqrt(sum(b ** 2 for b in vec_b))
    return dot / (mag_a * mag_b + 1e-9)


def rate_limit_sleep(requests_per_minute: int):
    """Sleep enough to stay under a rate limit. Simple fixed-rate approach."""
    seconds_per_request = 60 / requests_per_minute
    time.sleep(seconds_per_request)

"""Robust execution loop for Anicca agents.

This module provides a `run_with_retries` helper that executes a callable
repeatedly until it succeeds or a configurable maximum number of consecutive
failures is reached.  It is intended to replace ad‑hoc `while True:` loops
that swallow exceptions and immediately retry, which can cause rapid,
unbounded failure cycles (the root cause of issue #765).

Typical usage:

```python
from runtime.loop import run_with_retries

async def main_loop():
    async def step():
        # perform one iteration of the agent's work
        ...

    await run_with_retries(step, max_consecutive_failures=5, backoff=1.0)
```

The helper:
* Counts consecutive failures and aborts after `max_consecutive_failures`.
* Applies exponential back‑off (starting at `backoff` seconds) between retries.
* Logs each failure via the standard `logging` module.
* Propagates the last exception after aborting, allowing callers to handle it.

This centralises retry logic, making the agent's decision loop resilient
to transient errors (network glitches, temporary unavailability of external
services, etc.) while preventing endless rapid retries that waste compute
and trigger the “model‑flagged: Repeated failed actions” alerts.
"""

import asyncio
import logging
from typing import Awaitable, Callable, TypeVar

T = TypeVar("T")

log = logging.getLogger(__name__)

async def run_with_retries(
    fn: Callable[[], Awaitable[T]],
    *,
    max_consecutive_failures: int = 5,
    backoff: float = 1.0,
) -> T:
    """Execute ``fn`` repeatedly until it succeeds or fails too many times.

    Args:
        fn: An async callable representing a single iteration of the agent's
            work.  It should raise an exception on failure.
        max_consecutive_failures: Maximum number of failures to tolerate before
            giving up.  The count resets to zero after a successful call.
        backoff: Initial back‑off delay in seconds.  After each failure the
            delay is doubled (exponential back‑off).

    Returns:
        The result of the successful ``fn`` call.

    Raises:
        Exception: The last exception raised by ``fn`` after the retry limit is
            exceeded.
    """
    consecutive_failures = 0
    delay = backoff

    while True:
        try:
            result = await fn()
            # Reset failure counter on success.
            consecutive_failures = 0
            delay = backoff
            return result
        except Exception as exc:
            consecutive_failures += 1
            log.warning(
                "Iteration failed (%d/%d): %s",
                consecutive_failures,
                max_consecutive_failures,
                exc,
                exc_info=True,
            )
            if consecutive_failures >= max_consecutive_failures:
                log.error(
                    "Maximum consecutive failures reached (%d). Aborting loop.",
                    max_consecutive_failures,
                )
                raise
            # Exponential back‑off before the next retry.
            await asyncio.sleep(delay)
            delay *= 2
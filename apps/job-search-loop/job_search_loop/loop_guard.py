"""Loop guard utilities for the job search loop.

Provides a simple check to determine whether the runtime loop should pause
execution of non‑essential skills when the liquid balance falls below the
configured compute buffer threshold.
"""

from __future__ import annotations

from typing import Tuple

# Import ledger utilities; if unavailable (e.g., during isolated testing),
# provide safe defaults.
try:
    from .ledger import get_liquid_balance, COMPUTE_BUFFER
except Exception:  # pragma: no cover
    # Default safe values for environments where the ledger module is missing.
    def get_liquid_balance() -> float:  # type: ignore
        return 0.0

    COMPUTE_BUFFER: float = 5.0  # default compute buffer


def should_pause(balance: float, buffer: float = COMPUTE_BUFFER) -> bool:
    """Return ``True`` if the liquid ``balance`` is below the ``buffer``.

    Args:
        balance: Current liquid balance.
        buffer: Minimum required balance before non‑essential skills may run.

    Returns:
        ``True`` when ``balance`` < ``buffer``; otherwise ``False``.
    """
    return balance < buffer


def check_and_pause() -> Tuple[bool, float]:
    """Convenience helper that fetches the current balance and decides.

    Returns:
        A tuple ``(should_pause, balance)`` where ``should_pause`` follows the
        logic of :func:`should_pause`.
    """
    balance = get_liquid_balance()
    return should_pause(balance), balance
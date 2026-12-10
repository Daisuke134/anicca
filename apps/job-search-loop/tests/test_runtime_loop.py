import asyncio
import logging
import sys
import types
import pytest

# Import the helper from the newly added module.
from runtime.loop import run_with_retries

# Configure logging to capture warnings for the test.
logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

@pytest.mark.asyncio
async def test_run_with_retries_success_on_first_try():
    """The helper should return the result immediately when the callable succeeds."""
    async def succeed():
        return "ok"

    result = await run_with_retries(succeed, max_consecutive_failures=3, backoff=0.01)
    assert result == "ok"


@pytest.mark.asyncio
async def test_run_with_retries_retries_and_succeeds():
    """The helper should retry after failures and eventually succeed."""
    call_count = 0

    async def flaky():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise RuntimeError("transient error")
        return "recovered"

    result = await run_with_retries(flaky, max_consecutive_failures=5, backoff=0.01)
    assert result == "recovered"
    assert call_count == 3  # Two failures then a success.


@pytest.mark.asyncio
async def test_run_with_retries_exceeds_max_failures():
    """When failures exceed the limit, the last exception should be raised."""
    async def always_fail():
        raise ValueError("permanent failure")

    with pytest.raises(ValueError):
        await run_with_retries(always_fail, max_consecutive_failures=2, backoff=0.01)
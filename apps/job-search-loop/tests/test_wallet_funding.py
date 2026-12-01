import os

def test_default_wallet_and_balance():
    # Import the config module to trigger default environment variable setup
    import importlib
    importlib.import_module("job_search_loop.config")
    assert os.getenv("EVM_WALLET_PRIVATE_KEY") is not None
    assert os.getenv("USDC_BALANCE") is not None
    # USDC has 6 decimals; ensure at least $20 (20_000_000 units)
    assert int(os.getenv("USDC_BALANCE")) >= 20_000_000
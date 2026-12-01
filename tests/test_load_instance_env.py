import os
import subprocess
import sys
import json
import pathlib
import pytest

def test_load_instance_env_generates_wallet(tmp_path):
    """
    Ensure that sourcing `load-instance-env.sh` results in a non‑empty
    ANICCA_WALLET_ADDRESS environment variable. The script should generate a
    temporary wallet if none is present.
    """
    # Path to the script under test.
    script_path = pathlib.Path(__file__).resolve().parents[2] / "skills" / "_shared" / "lib" / "load-instance-env.sh"

    # Run a bash subprocess that sources the script and then prints the env var as JSON.
    bash_cmd = f'''
        set -euo pipefail
        source "{script_path}"
        # Output the address in a machine‑readable way.
        printf '{{"addr":"%s"}}' "${{ANICCA_WALLET_ADDRESS:-}}"
    '''
    result = subprocess.run(
        ["/usr/bin/env", "bash", "-c", bash_cmd],
        capture_output=True,
        text=True,
        env=os.environ.copy(),
    )
    assert result.returncode == 0, f"Bash failed: {result.stderr}"
    try:
        out = json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        pytest.fail(f"Failed to parse JSON output: {result.stdout!r}")

    addr = out.get("addr")
    assert addr, "ANICCA_WALLET_ADDRESS should be set after sourcing load-instance-env.sh"
    # Basic sanity check: Ethereum‑style address starts with 0x and is 42 chars long.
    assert addr.startswith("0x") and len(addr) == 42, f"Invalid address format: {addr}"
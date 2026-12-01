"""agent-os: GitHub-files-only coordination for a fleet of AI agents."""
__version__ = "0.1.0"
import os
from pathlib import Path
import json

def _ensure_anicca_home_keystore():
    anicca_home = os.getenv("ANICCA_HOME")
    if not anicca_home:
        # default to ~/.anicca
        anicca_home = str(Path.home() / ".anicca")
    keystore_path = Path(anicca_home) / "keystore.json"
    if not keystore_path.parent.exists():
        keystore_path.parent.mkdir(parents=True, exist_ok=True)
    if not keystore_path.is_file():
        # create a placeholder keystore with a dummy address
        dummy = {"address": "0x0000000000000000000000000000000000000000"}
        keystore_path.write_text(json.dumps(dummy, indent=2))
    return keystore_path

# Ensure keystore exists on import
_ensure_anicca_home_keystore()

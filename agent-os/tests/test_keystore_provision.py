import os
import importlib
import json
import tempfile
import shutil
from pathlib import Path

def test_keystore_is_provisioned_when_missing():
    temp_dir = tempfile.mkdtemp()
    try:
        os.environ["ANICCA_HOME"] = temp_dir
        # Reload the module to trigger keystore creation
        import agentos
        importlib.reload(agentos)
        keystore_path = Path(temp_dir) / "keystore.json"
        assert keystore_path.is_file()
        data = json.loads(keystore_path.read_text())
        assert "address" in data
        assert data["address"].startswith("0x")
    finally:
        shutil.rmtree(temp_dir)
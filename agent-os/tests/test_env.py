import os
import shutil
import tempfile
from pathlib import Path

import pytest

# Add the parent directory of 'agent-os' to the Python path to resolve the module.
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Import the helper after it has been added to the package.
from agentos import get_anicca_home

def test_get_anicca_home_uses_env_when_set():
    # Create a temporary directory to act as ANICCA_HOME.
    temp_dir = Path(tempfile.mkdtemp())
    try:
        os.environ["ANICCA_HOME"] = str(temp_dir)
        result = get_anicca_home()
        assert result == temp_dir
        # Ensure the function does not create a different path.
        assert result.is_dir()
    finally:
        # Clean up the temporary directory and remove the env var.
        shutil.rmtree(temp_dir, ignore_errors=True)
        os.environ.pop("ANICCA_HOME", None)

def test_get_anicca_home_falls_back_to_default_and_creates_dir():
    # Ensure the variable is not set.
    os.environ.pop("ANICCA_HOME", None)

    # Use a temporary home directory to avoid polluting the real user home.
    original_home = Path.home()
    with tempfile.TemporaryDirectory() as fake_home:
        # Monkey‑patch Path.home() to return our temporary directory.
        class FakePath(Path):
            @classmethod
            def home(cls):
                return Path(fake_home)

        # Patch the Path class used inside the module.
        # Since get_anicca_home imports Path directly, we replace it in the module's globals.
        import importlib
        mod = importlib.import_module("agentos")
        mod.Path = FakePath  # type: ignore

        result = mod.get_anicca_home()
        expected = Path(fake_home) / ".anicca"
        assert result == expected
        assert result.is_dir()
        # The environment variable should now be set to the fallback path.
        assert os.getenv("ANICCA_HOME") == str(expected)
import os
import shutil
import tempfile
from pathlib import Path

import pytest

# Import the helper after it has been added to the package.
from agentos import get_anicca_home

def test_get_anicca_home_uses_env_when_set():
    # Create a temporary directory to act as ANICCA_HOME.
    temp_dir = Path(tempfile.mkdtemp())
    try:
        os.environ["ANICCA_HOME"] = str(temp_dir)
        result = get_anicca_home()
        assert result == temp_dir
        # Ensure the function does not create a different path.
        assert result.is_dir()
    finally:
        # Clean up the temporary directory and remove the env var.
        shutil.rmtree(temp_dir, ignore_errors=True)
        os.environ.pop("ANICCA_HOME", None)

def test_get_anicca_home_falls_back_to_default_and_creates_dir():
    # Ensure the variable is not set.
    os.environ.pop("ANICCA_HOME", None)

    # Use a temporary home directory to avoid polluting the real user home.
    original_home = Path.home()
    with tempfile.TemporaryDirectory() as fake_home:
        # Monkey‑patch Path.home() to return our temporary directory.
        class FakePath(Path):
            @classmethod
            def home(cls):
                return Path(fake_home)

        # Patch the Path class used inside the module.
        # Since get_anicca_home imports Path directly, we replace it in the module's globals.
        import importlib
        mod = importlib.import_module("agentos")
        mod.Path = FakePath  # type: ignore

        result = mod.get_anicca_home()
        expected = Path(fake_home) / ".anicca"
        assert result == expected
        assert result.is_dir()
        # The environment variable should now be set to the fallback path.
        assert os.getenv("ANICCA_HOME") == str(expected)

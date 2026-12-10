"""agent-os: GitHub-files-only coordination for a fleet of AI agents."""
__version__ = "0.1.0"

import os
from pathlib import Path

def get_anicca_home() -> Path:
    """Return the ANICCA_HOME directory.

    If the ``ANICCA_HOME`` environment variable is not set, this function
    falls back to ``~/.anicca`` (creating it if necessary) and also sets the
    environment variable so downstream code that reads ``os.getenv("ANICCA_HOME")``
    will see a consistent value.

    Returns:
        pathlib.Path: Absolute path to the ANICCA home directory.
    """
    env_home = os.getenv("ANICCA_HOME")
    if env_home:
        home_path = Path(env_home).expanduser()
    else:
        # Default to a hidden directory in the user's home.
        home_path = Path.home() / ".anicca"
        # Export the fallback so any later ``os.getenv`` calls see it.
        os.environ["ANICCA_HOME"] = str(home_path)

    # Ensure the directory exists for callers that expect to read/write files.
    home_path.mkdir(parents=True, exist_ok=True)
    return home_path

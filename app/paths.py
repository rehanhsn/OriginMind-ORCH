"""Separate installed resources from writable state and local configuration."""
import os
from pathlib import Path


PACKAGE = Path(__file__).resolve().parent
CHECKOUT = __package__ == "app"
EXAMPLES = (PACKAGE.parent if CHECKOUT else PACKAGE) / "examples"
MANIFEST_ROOT = PACKAGE.parent if CHECKOUT else Path.cwd()


def data_directory():
    override = os.getenv("ORIGINMIND_HOME")
    if override:
        return Path(override).expanduser().resolve()
    return (PACKAGE.parent if CHECKOUT else Path.home()) / ".originmind"


DATA_DIR = data_directory()
# Never read a key from an arbitrary directory that the user is inspecting.
ENV_FILE = (PACKAGE.parent if CHECKOUT else DATA_DIR) / ".env.local"

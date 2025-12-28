"""Basic Borg command checks and utilities."""

import subprocess
import shutil
from typing import Optional

from ..utils.logging import print_error, print_info


def check_borg_installed() -> bool:
    """Check if borg command exists in PATH.
    
    Returns:
        True if borg is installed, False otherwise.
    """
    return shutil.which("borg") is not None


def check_borg_version() -> Optional[str]:
    """Get borg version string.
    
    Returns:
        Version string or None if borg is not installed.
    """
    if not check_borg_installed():
        return None
    
    try:
        result = subprocess.run(
            ["borg", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


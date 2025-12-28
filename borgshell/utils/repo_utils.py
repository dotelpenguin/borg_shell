"""Repository utility functions."""

import re
from pathlib import Path
from typing import Optional, Dict, Tuple
import shutil

from ..utils.formatting import format_size


def parse_ssh_url(url: str) -> Dict:
    """Parse SSH URL into components (user, host, port, path).
    
    Args:
        url: SSH URL string (e.g., "ssh://user@host:port/path").
    
    Returns:
        Dictionary with 'user', 'host', 'port', 'path' keys.
    """
    result = {
        "user": None,
        "host": None,
        "port": None,
        "path": None
    }
    
    # Match SSH URL pattern: ssh://[user@]host[:port]/path
    pattern = r'ssh://(?:([^@]+)@)?([^:/]+)(?::(\d+))?(?:/(.+))?'
    match = re.match(pattern, url)
    
    if match:
        result["user"] = match.group(1)
        result["host"] = match.group(2)
        result["port"] = int(match.group(3)) if match.group(3) else None
        result["path"] = match.group(4) or ""
    
    return result


def build_borg_repo_url(
    target: str, 
    repo_name: str, 
    port: Optional[int] = None
) -> str:
    """Build full borg repository URL.
    
    Args:
        target: Target path or SSH host.
        repo_name: Repository name.
        port: Optional SSH port.
    
    Returns:
        Full borg repository URL with trailing slash.
    """
    # Normalize target to have trailing slash
    target_normalized = target.rstrip("/")
    
    # Check if target is already a full URL
    if target.startswith("ssh://") or target.startswith("file://"):
        # Remove trailing slash from target, append repo with trailing slash
        return f"{target_normalized}/{repo_name}/"
    
    # Check if target looks like SSH (contains @ or :port)
    if "@" in target or (port and port != 22):
        # SSH URL
        if port and port != 22:
            if "@" in target:
                # user@host format
                return f"ssh://{target_normalized}:{port}/{repo_name}/"
            else:
                return f"ssh://{target_normalized}:{port}/{repo_name}/"
        else:
            if "@" in target:
                return f"ssh://{target_normalized}/{repo_name}/"
            else:
                return f"ssh://{target_normalized}/{repo_name}/"
    
    # Local path
    target_path = Path(target_normalized)
    if target_path.is_absolute():
        return str(target_path / repo_name) + "/"
    else:
        return f"{target_normalized}/{repo_name}/"


def sanitize_filename(name: str) -> str:
    """Sanitize a filename by removing/replacing invalid characters.
    
    Replaces slashes, spaces, and other invalid characters with hyphens.
    Keeps only alphanumeric characters, hyphens, and underscores.
    
    Args:
        name: Input string to sanitize (e.g., host_id).
    
    Returns:
        Sanitized string safe for use as a filename.
    """
    # Replace invalid characters with hyphens
    # Invalid chars: slashes, spaces, and anything not alphanumeric, hyphen, or underscore
    sanitized = re.sub(r'[^a-zA-Z0-9_-]', '-', name)
    # Remove multiple consecutive hyphens
    sanitized = re.sub(r'-+', '-', sanitized)
    # Remove leading/trailing hyphens and underscores
    sanitized = sanitized.strip('-').strip('_')
    # Ensure it's not empty
    if not sanitized:
        sanitized = "archive"
    return sanitized


def validate_archive_name(name: str) -> Tuple[bool, str]:
    """Validate an archive name.
    
    Args:
        name: Archive name to validate.
    
    Returns:
        Tuple of (is_valid, error_message).
        If valid, error_message is empty string.
    """
    if not name:
        return (False, "Archive name cannot be empty")
    
    if len(name) > 100:
        return (False, "Archive name must be 100 characters or less")
    
    if len(name) < 1:
        return (False, "Archive name must be at least 1 character")
    
    # Check for reserved names
    reserved_names = [".", "..", "CON", "PRN", "AUX", "NUL"] + \
                    [f"COM{i}" for i in range(1, 10)] + \
                    [f"LPT{i}" for i in range(1, 10)]
    if name.upper() in [r.upper() for r in reserved_names]:
        return (False, f"Archive name '{name}' is a reserved name")
    
    # Check for valid characters only: alphanumeric, hyphens, underscores
    if not re.match(r'^[a-zA-Z0-9_-]+$', name):
        return (False, "Archive name can only contain alphanumeric characters, hyphens (-), and underscores (_)")
    
    # Check for leading/trailing spaces (shouldn't happen but just in case)
    if name != name.strip():
        return (False, "Archive name cannot have leading or trailing spaces")
    
    return (True, "")


def get_free_space(path: Path) -> Dict:
    """Get free space information for local path.
    
    Args:
        path: Path to check (can be file or directory).
    
    Returns:
        Dictionary with 'total', 'used', 'free', 'percent' keys.
    """
    try:
        stat = shutil.disk_usage(path)
        total = stat.total
        used = stat.used
        free = stat.free
        percent = (used / total * 100) if total > 0 else 0
        
        return {
            "total": total,
            "used": used,
            "free": free,
            "percent": percent,
            "total_formatted": format_size(total),
            "used_formatted": format_size(used),
            "free_formatted": format_size(free),
        }
    except (OSError, PermissionError):
        return {
            "total": None,
            "used": None,
            "free": None,
            "percent": None,
            "total_formatted": "N/A",
            "used_formatted": "N/A",
            "free_formatted": "N/A",
        }


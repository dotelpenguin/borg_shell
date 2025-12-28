"""Formatting utilities for BorgShell."""

from typing import Optional


def format_size(bytes_value: int) -> str:
    """Format bytes into human-readable size string.
    
    Args:
        bytes_value: Size in bytes.
    
    Returns:
        Formatted size string (e.g., "1.5 GB", "500 MB").
    """
    if bytes_value is None or bytes_value < 0:
        return "0 B"
    
    for unit in ['B', 'KB', 'MB', 'GB', 'TB', 'PB']:
        if bytes_value < 1024.0:
            if unit == 'B':
                return f"{int(bytes_value)} {unit}"
            else:
                return f"{bytes_value:.2f} {unit}"
        bytes_value /= 1024.0
    
    return f"{bytes_value:.2f} PB"


def format_datetime(dt, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime object to string.
    
    Args:
        dt: Datetime object or None.
        format_str: Format string.
    
    Returns:
        Formatted datetime string or "Never" if None.
    """
    if dt is None:
        return "Never"
    
    try:
        return dt.strftime(format_str)
    except (AttributeError, ValueError):
        return "Invalid"


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable string.
    
    Args:
        seconds: Duration in seconds.
    
    Returns:
        Formatted duration string (e.g., "2h 30m", "45s").
    """
    if seconds is None or seconds < 0:
        return "0s"
    
    if seconds < 60:
        return f"{int(seconds)}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{minutes}m {secs}s"
    elif seconds < 86400:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"
    else:
        days = int(seconds // 86400)
        hours = int((seconds % 86400) // 3600)
        return f"{days}d {hours}h"


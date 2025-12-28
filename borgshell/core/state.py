"""State management for backup tracking."""

import json
from pathlib import Path
from typing import Optional, Dict
from datetime import datetime

from ..utils.logging import print_error


def get_state_file_path() -> Path:
    """Get path to backup state file.
    
    Returns:
        Path to state file in ~/.config/borgshell/
    """
    state_dir = Path.home() / ".config" / "borgshell"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / "backup_state.json"


def update_backup_state(
    state_file: Optional[Path], 
    archive_name: str, 
    status: str
) -> bool:
    """Update backup state tracking file.
    
    Args:
        state_file: Optional path to state file. Uses default if None.
        archive_name: Name of the archive.
        status: Status string (e.g., "completed", "failed", "in_progress").
    
    Returns:
        True if successful, False otherwise.
    """
    if state_file is None:
        state_file = get_state_file_path()
    
    try:
        # Load existing state
        state = get_backup_state(state_file)
        
        # Update state
        if "backups" not in state:
            state["backups"] = {}
        
        state["backups"][archive_name] = {
            "status": status,
            "last_updated": datetime.now().isoformat(),
            "timestamp": datetime.now().timestamp()
        }
        
        # Save state
        state_file.parent.mkdir(parents=True, exist_ok=True)
        with open(state_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        
        return True
    except Exception as e:
        print_error(f"Error updating backup state: {e}")
        return False


def get_backup_state(state_file: Optional[Path] = None) -> Dict:
    """Read backup state information.
    
    Args:
        state_file: Optional path to state file. Uses default if None.
    
    Returns:
        Dictionary with backup state information.
    """
    if state_file is None:
        state_file = get_state_file_path()
    
    if not state_file.exists():
        return {}
    
    try:
        with open(state_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print_error(f"Error reading backup state: {e}")
        return {}


def check_last_backup(
    state_file: Optional[Path] = None, 
    archive_name: Optional[str] = None
) -> tuple[bool, Optional[datetime]]:
    """Get last backup timestamp.
    
    Args:
        state_file: Optional path to state file. Uses default if None.
        archive_name: Optional archive name to check. If None, gets most recent.
    
    Returns:
        Tuple of (found, datetime). Returns (False, None) if no backup found.
    """
    state = get_backup_state(state_file)
    
    if not state or "backups" not in state:
        return (False, None)
    
    backups = state.get("backups", {})
    
    if archive_name and archive_name in backups:
        backup_info = backups[archive_name]
        timestamp_str = backup_info.get("last_updated") or backup_info.get("timestamp")
        if timestamp_str:
            try:
                # Try ISO format first
                if isinstance(timestamp_str, str):
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                else:
                    # Assume it's a timestamp
                    dt = datetime.fromtimestamp(float(timestamp_str))
                return (True, dt)
            except (ValueError, TypeError):
                pass
    
    # Find most recent backup
    most_recent = None
    most_recent_time = None
    
    for name, backup_info in backups.items():
        if archive_name and name != archive_name:
            continue
        
        timestamp_str = backup_info.get("last_updated") or backup_info.get("timestamp")
        if timestamp_str:
            try:
                if isinstance(timestamp_str, str):
                    dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                else:
                    dt = datetime.fromtimestamp(float(timestamp_str))
                
                if most_recent_time is None or dt > most_recent_time:
                    most_recent_time = dt
                    most_recent = dt
            except (ValueError, TypeError):
                continue
    
    if most_recent:
        return (True, most_recent)
    
    return (False, None)


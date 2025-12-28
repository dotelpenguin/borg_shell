"""Configuration loading and saving for BorgShell."""

import json
import os
from pathlib import Path
from typing import Dict, Optional

from ..utils.logging import print_error, print_warn, print_info

# Global variable to store custom main config path
_custom_main_config_path: Optional[str] = None


def set_main_config_path(config_path: Optional[str]) -> None:
    """Set the path to the main config file.
    
    Args:
        config_path: Path to main config file, or None to use default.
    """
    global _custom_main_config_path
    _custom_main_config_path = config_path


def get_main_config_path() -> Optional[str]:
    """Get the custom main config path if set.
    
    Returns:
        Path to main config file or None if using default.
    """
    return _custom_main_config_path


def get_config_path() -> Path:
    """Get default config directory path (~/.config/borgshell).
    
    Returns:
        Path to config directory.
    """
    home = Path.home()
    config_dir = home / ".config" / "borgshell"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def get_default_config() -> Dict:
    """Get default config from example file.
    
    Returns:
        Default config dictionary from config.example.json.
    """
    # Try to find config.example.json in the package directory
    # First, try relative to this file
    package_dir = Path(__file__).parent.parent.parent
    example_config = package_dir / "config.example.json"
    
    # If not found, try in current working directory
    if not example_config.exists():
        example_config = Path("config.example.json")
    
    if example_config.exists():
        try:
            with open(example_config, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # Replace hardcoded paths with ~ for portability
                if "BORGSHELL_DEFAULT_KEY_PATH" in config:
                    key_path = config["BORGSHELL_DEFAULT_KEY_PATH"]
                    if key_path.startswith("/home/user"):
                        config["BORGSHELL_DEFAULT_KEY_PATH"] = "~/.config/borg"
                # Ensure BORGSHELL_VERSION is set
                if "BORGSHELL_VERSION" not in config:
                    config["BORGSHELL_VERSION"] = "2.0.0"
                return config
        except (json.JSONDecodeError, IOError) as e:
            print_warn(f"Could not load example config from {example_config}: {e}")
    
    # Return minimal default config if example file not found
    return {
        "BORGSHELL_VERSION": "2.0.0",
        "BORGSHELL_ARCHIVES": "~/.config/borgshell/archives/",
        "BORGSHELL_DEFAULT_PORT": 22,
        "BORGSHELL_DEFAULT_KEY_PATH": "~/.config/borg",
        "BORGSHELL_DEFAULT_RETENTION": {
            "keep_last": 5,
            "keep_daily": 7,
            "keep_weekly": 4,
            "keep_monthly": 6,
            "keep_yearly": 2
        },
        "BORGSHELL_DEFAULT_COMPRESSION": {
            "algorithm": "zstd",
            "level": 6
        },
        "BORGSHELL_DEFAULT_CHUNKER_PARAMS": {
            "min_chunk_size": 4194304,
            "max_chunk_size": 4194304,
            "hash_mask_bits": 21,
            "hash_window_size": 4095
        },
        "BORGSHELL_DEFAULT_OPTIONS": {
            "checkpoint_interval": 1800,
            "lock_wait": 10,
            "remote_path": None,
            "umask": "0077",
            "one_file_system": False,
            "numeric_ids": False,
            "atime": False,
            "ctime": False,
            "exclude_caches": True,
            "exclude_if_present": ".nobackup",
            "keep_exclude_tags": False,
            "noatime": True,
            "nobsdflags": False,
            "noflags": False,
            "read_special": False,
            "show_rc": True,
            "stats": True,
            "verbose": False,
            "warning": True,
            "error": True,
            "info": True,
            "debug": False,
            "debug_topics": None
        },
        "BORGSHELL_DEFAULT_PRUNE_OPTIONS": {
            "dry_run": False,
            "list": False,
            "save_space": False,
            "stats": True
        },
        "BORGSHELL_DEFAULT_CHECK_OPTIONS": {
            "verify_data": False,
            "repair": False,
            "save_space": False,
            "last": 1
        }
    }


def get_default_archive_config() -> Dict:
    """Get default archive config from example file.
    
    Returns:
        Default archive config dictionary from archive_config.example.json.
    """
    # Try to find archive_config.example.json in the package directory
    # First, try relative to this file
    package_dir = Path(__file__).parent.parent.parent
    example_config = package_dir / "archive_config.example.json"
    
    # If not found, try in current working directory
    if not example_config.exists():
        example_config = Path("archive_config.example.json")
    
    if example_config.exists():
        try:
            with open(example_config, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # Replace hardcoded paths with ~ for portability
                if "BORGARCHIVE_KEY_PATH" in config:
                    key_path = config["BORGARCHIVE_KEY_PATH"]
                    if key_path.startswith("/home/user"):
                        config["BORGARCHIVE_KEY_PATH"] = "~/.config/borg"
                # Ensure BORGSHELL_VERSION is set
                if "BORGSHELL_VERSION" not in config:
                    config["BORGSHELL_VERSION"] = "2.0.0"
                return config
        except (json.JSONDecodeError, IOError) as e:
            print_warn(f"Could not load example archive config from {example_config}: {e}")
    
    # Return minimal default archive config if example file not found
    return {
        "BORGSHELL_VERSION": "2.0.0",
        "BORGARCHIVE_NAME": "new-archive",
        "BORGARCHIVE_DESCRIPTION": "New archive configuration",
        "BORGARCHIVE_TARGET": "",
        "BORGARCHIVE_PASSPHRASE": "",
        "BORGARCHIVE_REPO": "",
        "BORGARCHIVE_KEY_PATH": "~/.config/borg",
        "BORGARCHIVE_FILES": {
            "INCLUDE": [],
            "EXCLUDE": []
        },
        "BORGARCHIVE_RETENTION": {
            "keep_last": 5,
            "keep_daily": 7,
            "keep_weekly": 4,
            "keep_monthly": 6,
            "keep_yearly": 2
        },
        "BORGARCHIVE_COMPRESSION": {
            "algorithm": "zstd",
            "level": 6
        },
        "BORGARCHIVE_CHUNKER_PARAMS": {
            "min_chunk_size": 4194304,
            "max_chunk_size": 4194304,
            "hash_mask_bits": 21,
            "hash_window_size": 4095
        },
        "BORGARCHIVE_OPTIONS": {
            "checkpoint_interval": 1800,
            "lock_wait": 10,
            "remote_path": None,
            "umask": "0077",
            "one_file_system": False,
            "numeric_ids": False,
            "atime": False,
            "ctime": False,
            "exclude_caches": True,
            "exclude_if_present": ".nobackup",
            "keep_exclude_tags": False,
            "noatime": True,
            "nobsdflags": False,
            "noflags": False,
            "read_special": False,
            "show_rc": True,
            "stats": True,
            "verbose": False,
            "warning": True,
            "error": True,
            "info": True,
            "debug": False,
            "debug_topics": None
        },
        "BORGARCHIVE_PRUNE_OPTIONS": {
            "dry_run": False,
            "list": False,
            "save_space": False,
            "stats": True
        },
        "BORGARCHIVE_CHECK_OPTIONS": {
            "verify_data": False,
            "repair": False,
            "save_space": False,
            "last": 1
        }
    }


def get_archives_path() -> Path:
    """Get archives directory path from config or default.
    
    Returns:
        Path to archives directory.
    """
    config = load_config()
    archives_path = config.get("BORGSHELL_ARCHIVES", "~/.config/borgshell/archives/")
    archives_path = os.path.expanduser(archives_path)
    archives_dir = Path(archives_path)
    archives_dir.mkdir(parents=True, exist_ok=True)
    return archives_dir


def get_loaded_config_path() -> Optional[Path]:
    """Get the path of the config file that was last loaded.
    
    Returns:
        Path to the config file that was loaded, or None if default was used.
    """
    if _custom_main_config_path:
        return Path(_custom_main_config_path)
    return get_config_path() / "config.json"


def load_config(config_path: Optional[str] = None, create_default: bool = False) -> Dict:
    """Load JSON config file and return as dictionary.
    
    This function is used for loading the main app config file (--config option).
    For archive configs, use load_archive_config() instead.
    
    Args:
        config_path: Optional path to config file. If None, uses custom main config
                    path if set, otherwise uses default ~/.config/borgshell/config.json.
        create_default: If True, create default main app config file if it doesn't exist.
                       Only applies to the main app config, not archive configs.
    
    Returns:
        Config dictionary. Returns default config if file doesn't exist and create_default is True.
    """
    if config_path is None:
        # Check if custom main config path is set
        if _custom_main_config_path:
            config_path = Path(_custom_main_config_path)
        else:
            config_path = get_config_path() / "config.json"
    else:
        config_path = Path(config_path)
    
    if not config_path.exists():
        # Create default main app config if requested
        # Only create for the main config file, not for archive configs
        if create_default:
            # Check if this is a main config path (either default or custom main config)
            is_main_config = (
                config_path == get_config_path() / "config.json" or
                (_custom_main_config_path and config_path == Path(_custom_main_config_path))
            )
            
            if is_main_config:
                default_config = get_default_config()
                if save_config(default_config, str(config_path)):
                    print_info(f"Created default main config file at {config_path}")
                    return default_config
                else:
                    print_warn(f"Failed to create default config file, returning empty dict")
                    return {}
        return {}
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
            
            # Validate version for main config files
            # Check if this is a main config path (either default or custom main config)
            is_main_config = (
                config_path == get_config_path() / "config.json" or
                (_custom_main_config_path and config_path == Path(_custom_main_config_path))
            )
            
            if is_main_config:
                version = config.get("BORGSHELL_VERSION")
                if not version:
                    print_warn(f"Main config file {config_path} is missing BORGSHELL_VERSION. Adding default version.")
                    config["BORGSHELL_VERSION"] = "2.0.0"
                    # Save updated config
                    save_config(config, str(config_path))
                elif _compare_versions(version, "2.00") < 0:
                    print_error(f"Main config file {config_path} has version {version}, but requires at least 2.00")
                    print_warn("Config file may be incompatible. Please update your config file.")
                    return {}
            
            return config
    except json.JSONDecodeError as e:
        print_error(f"Invalid JSON in config file {config_path}: {e}")
        return {}
    except Exception as e:
        print_error(f"Error loading config file {config_path}: {e}")
        return {}


def save_config(config: Dict, config_path: Optional[str] = None) -> bool:
    """Save config dictionary to JSON file.
    
    Args:
        config: Config dictionary to save.
        config_path: Optional path to config file. If None, uses default.
    
    Returns:
        True if successful, False otherwise.
    """
    if config_path is None:
        config_path = get_config_path() / "config.json"
    else:
        config_path = Path(config_path)
    
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print_error(f"Error saving config file {config_path}: {e}")
        return False


def load_archive_config(config_path: Optional[str] = None) -> Optional[Dict]:
    """Load archive config file.
    
    Priority:
    1. CLI argument (config_path parameter)
    2. Environment variable BORG_ARCHIVE
    3. Default archive config if available
    
    Args:
        config_path: Optional path to archive config file.
    
    Returns:
        Archive config dictionary or None if not found.
    """
    # Priority 1: CLI argument
    if config_path:
        path = Path(config_path)
        if path.exists():
            return load_config(str(path))
        else:
            print_warn(f"Archive config file not found: {config_path}")
            return None
    
    # Priority 2: Environment variable
    env_config = os.environ.get("BORG_ARCHIVE")
    if env_config:
        path = Path(env_config)
        if path.exists():
            return load_config(str(path))
        else:
            print_warn(f"Archive config from BORG_ARCHIVE not found: {env_config}")
    
    return None


def get_archive_config_path(archive_name: str) -> Path:
    """Get the path to an archive config file.
    
    Args:
        archive_name: Name of the archive (without .json extension).
    
    Returns:
        Path to the archive config file.
    """
    archives_dir = get_archives_path()
    return archives_dir / f"{archive_name}.json"


def save_archive_config(config: Dict, config_path: Optional[str] = None) -> bool:
    """Save archive config dictionary to JSON file.
    
    Args:
        config: Archive config dictionary to save.
        config_path: Optional path to config file. If None, generates path from archive name.
    
    Returns:
        True if successful, False otherwise.
    """
    if config_path is None:
        # Generate path from archive name
        archive_name = config.get("BORGARCHIVE_NAME", "unknown")
        config_path = get_archive_config_path(archive_name)
    else:
        config_path = Path(config_path)
    
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print_error(f"Error saving archive config file {config_path}: {e}")
        return False


def _compare_versions(version1: str, version2: str) -> int:
    """Compare two version strings.
    
    Args:
        version1: First version string (e.g., "2.0.0")
        version2: Second version string (e.g., "2.00")
    
    Returns:
        -1 if version1 < version2, 0 if equal, 1 if version1 > version2
    """
    def normalize_version(v: str) -> tuple:
        # Remove non-numeric characters except dots and hyphens
        parts = []
        for part in v.replace('-', '.').split('.'):
            # Extract numeric part
            num_str = ''.join(filter(str.isdigit, part))
            parts.append(int(num_str) if num_str else 0)
        # Pad to at least 3 parts for comparison
        while len(parts) < 3:
            parts.append(0)
        return tuple(parts[:3])
    
    v1_norm = normalize_version(version1)
    v2_norm = normalize_version(version2)
    
    if v1_norm < v2_norm:
        return -1
    elif v1_norm > v2_norm:
        return 1
    else:
        return 0


def list_config_files(config_dir: Optional[Path] = None) -> list[Dict]:
    """List all valid JSON config files with name/description.
    
    Only includes files that:
    - Are valid JSON
    - Have BORGSHELL_VERSION key
    - Have BORGSHELL_VERSION >= "2.00"
    
    Args:
        config_dir: Optional directory to search. Defaults to archives directory.
    
    Returns:
        List of dicts with 'path', 'name', 'description', and 'config' keys.
        Sorted alphabetically by name.
    """
    if config_dir is None:
        config_dir = get_archives_path()
    
    config_files = []
    
    if not config_dir.exists():
        return config_files
    
    for json_file in config_dir.glob("*.json"):
        try:
            config = load_config(str(json_file))
            
            # Check if config has BORGSHELL_VERSION
            version = config.get('BORGSHELL_VERSION')
            if not version:
                # Skip files without version (not valid archive configs)
                continue
            
            # Check if version is at least 2.00
            if _compare_versions(version, "2.00") < 0:
                # Version too old, skip
                continue
            
            config_files.append({
                'path': str(json_file),
                'name': config.get('BORGARCHIVE_NAME', json_file.stem),
                'description': config.get('BORGARCHIVE_DESCRIPTION', ''),
                'config': config  # Include full config for details display
            })
        except Exception:
            # Skip invalid JSON files
            continue
    
    # Sort alphabetically by name
    config_files.sort(key=lambda x: x['name'].lower())
    
    return config_files


def get_setting_keys(config: Dict, exclude_keys: Optional[list] = None) -> list[str]:
    """Get list of top-level setting keys from a config dictionary.
    
    This is a reusable utility function that can be used for both main config
    and archive config files, or any future JSON editing needs.
    
    Args:
        config: Configuration dictionary to extract keys from.
        exclude_keys: Optional list of keys to exclude (e.g., ["BORGSHELL_VERSION"]).
    
    Returns:
        Sorted list of setting keys (excluding specified keys).
    """
    if exclude_keys is None:
        exclude_keys = ["BORGSHELL_VERSION"]
    
    keys = []
    for key in sorted(config.keys()):
        if key not in exclude_keys:
            keys.append(key)
    return keys


"""Descriptions for configuration keys.

These descriptions are used for display in the UI but are never saved to JSON files.
"""

# Descriptions for main application config keys (BORGSHELL_*)
MAIN_CONFIG_DESCRIPTIONS = {
    "BORGSHELL_VERSION": "BorgShell configuration file version. Automatically managed.",
    "BORGSHELL_ARCHIVES": "Directory path where archive configuration files are stored.",
    "BORGSHELL_DEFAULT_PORT": "Default SSH port for remote Borg repositories (default: 22).",
    "BORGSHELL_DEFAULT_KEY_PATH": "Default path where Borg encryption keys are stored.",
    "BORGSHELL_DEFAULT_RETENTION": {
        "keep_last": "Keep the last N archives (most recent backups).",
        "keep_daily": "Keep daily archives for the last N days.",
        "keep_weekly": "Keep weekly archives for the last N weeks.",
        "keep_monthly": "Keep monthly archives for the last N months.",
        "keep_yearly": "Keep yearly archives for the last N years."
    },
    "BORGSHELL_DEFAULT_COMPRESSION": {
        "algorithm": "Compression algorithm: none, lz4, zstd, zlib, lzma (default: zstd).",
        "level": "Compression level (0-9 for zstd/zlib, 0-6 for lzma, ignored for lz4/none)."
    },
    "BORGSHELL_DEFAULT_CHUNKER_PARAMS": {
        "min_chunk_size": "Minimum chunk size in bytes (default: 4194304 = 4MB).",
        "max_chunk_size": "Maximum chunk size in bytes (default: 4194304 = 4MB).",
        "hash_mask_bits": "Number of bits used for hash mask (default: 21).",
        "hash_window_size": "Hash window size in bytes (default: 4095)."
    },
    "BORGSHELL_DEFAULT_OPTIONS": {
        "checkpoint_interval": "Create checkpoint every N seconds during backup (default: 1800).",
        "lock_wait": "Wait up to N seconds to acquire repository lock (default: 10).",
        "remote_path": "Path to borg executable on remote host (None = auto-detect).",
        "umask": "Set umask for file permissions (default: 0077).",
        "one_file_system": "Stay in the same file system (don't cross mount points).",
        "numeric_ids": "Store numeric user/group IDs instead of names.",
        "atime": "Store access time (atime) metadata.",
        "ctime": "Store change time (ctime) metadata.",
        "exclude_caches": "Exclude directories containing CACHEDIR.TAG files.",
        "exclude_if_present": "Exclude directories containing this file (default: .nobackup).",
        "keep_exclude_tags": "Keep exclude tags in backup.",
        "noatime": "Do not store access time (atime) metadata.",
        "nobsdflags": "Do not read/store BSD flags.",
        "noflags": "Do not read/store file flags.",
        "read_special": "Read and back up special files (block/char devices, FIFOs, sockets).",
        "show_rc": "Show return code in log messages.",
        "stats": "Print statistics at end of backup.",
        "verbose": "Enable verbose output.",
        "warning": "Enable warning messages.",
        "error": "Enable error messages.",
        "info": "Enable info messages.",
        "debug": "Enable debug messages.",
        "debug_topics": "Enable specific debug topics (comma-separated, None = all)."
    },
    "BORGSHELL_DEFAULT_PRUNE_OPTIONS": {
        "dry_run": "Show what would be deleted without actually deleting.",
        "list": "List archives that would be deleted.",
        "save_space": "Use slower but space-saving method for deleting archives.",
        "stats": "Print statistics after pruning."
    },
    "BORGSHELL_DEFAULT_CHECK_OPTIONS": {
        "verify_data": "Perform cryptographic data integrity verification (slower).",
        "repair": "Attempt to repair repository if corruption is detected.",
        "save_space": "Use slower but space-saving method for checking.",
        "last": "Check only the last N archives (default: 1, 0 = all)."
    }
}

# Descriptions for archive config keys (BORGARCHIVE_*)
ARCHIVE_CONFIG_DESCRIPTIONS = {
    "BORGSHELL_VERSION": "BorgShell configuration file version. Automatically managed.",
    "BORGARCHIVE_NAME": "Unique name for this archive configuration.",
    "BORGARCHIVE_DESCRIPTION": "Human-readable description of this archive's purpose.",
    "BORGARCHIVE_TARGET": "SSH target for remote repository (user@host:path or local path).",
    "BORGARCHIVE_PASSPHRASE": "Encryption passphrase for this repository (keep secure!).",
    "BORGARCHIVE_REPO": "Repository name/path on the target (relative to target path).",
    "BORGARCHIVE_KEY_PATH": "Path where the encryption key for this repository is stored.",
    "BORGARCHIVE_FILES": {
        "INCLUDE": "List of paths to include in backup (directories or files).",
        "EXCLUDE": "List of patterns to exclude from backup (glob patterns)."
    },
    "BORGARCHIVE_RETENTION": {
        "keep_last": "Keep the last N archives (most recent backups).",
        "keep_daily": "Keep daily archives for the last N days.",
        "keep_weekly": "Keep weekly archives for the last N weeks.",
        "keep_monthly": "Keep monthly archives for the last N months.",
        "keep_yearly": "Keep yearly archives for the last N years."
    },
    "BORGARCHIVE_COMPRESSION": {
        "algorithm": "Compression algorithm: none, lz4, zstd, zlib, lzma (default: zstd).",
        "level": "Compression level (0-9 for zstd/zlib, 0-6 for lzma, ignored for lz4/none)."
    },
    "BORGARCHIVE_CHUNKER_PARAMS": {
        "min_chunk_size": "Minimum chunk size in bytes (default: 4194304 = 4MB).",
        "max_chunk_size": "Maximum chunk size in bytes (default: 4194304 = 4MB).",
        "hash_mask_bits": "Number of bits used for hash mask (default: 21).",
        "hash_window_size": "Hash window size in bytes (default: 4095)."
    },
    "BORGARCHIVE_OPTIONS": {
        "checkpoint_interval": "Create checkpoint every N seconds during backup (default: 1800).",
        "lock_wait": "Wait up to N seconds to acquire repository lock (default: 10).",
        "remote_path": "Path to borg executable on remote host (None = auto-detect).",
        "umask": "Set umask for file permissions (default: 0077).",
        "one_file_system": "Stay in the same file system (don't cross mount points).",
        "numeric_ids": "Store numeric user/group IDs instead of names.",
        "atime": "Store access time (atime) metadata.",
        "ctime": "Store change time (ctime) metadata.",
        "exclude_caches": "Exclude directories containing CACHEDIR.TAG files.",
        "exclude_if_present": "Exclude directories containing this file (default: .nobackup).",
        "keep_exclude_tags": "Keep exclude tags in backup.",
        "noatime": "Do not store access time (atime) metadata.",
        "nobsdflags": "Do not read/store BSD flags.",
        "noflags": "Do not read/store file flags.",
        "read_special": "Read and back up special files (block/char devices, FIFOs, sockets).",
        "show_rc": "Show return code in log messages.",
        "stats": "Print statistics at end of backup.",
        "verbose": "Enable verbose output.",
        "warning": "Enable warning messages.",
        "error": "Enable error messages.",
        "info": "Enable info messages.",
        "debug": "Enable debug messages.",
        "debug_topics": "Enable specific debug topics (comma-separated, None = all)."
    },
    "BORGARCHIVE_PRUNE_OPTIONS": {
        "dry_run": "Show what would be deleted without actually deleting.",
        "list": "List archives that would be deleted.",
        "save_space": "Use slower but space-saving method for deleting archives.",
        "stats": "Print statistics after pruning."
    },
    "BORGARCHIVE_CHECK_OPTIONS": {
        "verify_data": "Perform cryptographic data integrity verification (slower).",
        "repair": "Attempt to repair repository if corruption is detected.",
        "save_space": "Use slower but space-saving method for checking.",
        "last": "Check only the last N archives (default: 1, 0 = all)."
    }
}


def get_main_config_description(key: str, sub_key: str = None) -> str:
    """Get description for a main config key.
    
    Args:
        key: Top-level config key (e.g., "BORGSHELL_ARCHIVES").
        sub_key: Optional sub-key for dictionary values (e.g., "keep_last").
    
    Returns:
        Description string, or empty string if not found.
    """
    if key not in MAIN_CONFIG_DESCRIPTIONS:
        return ""
    
    desc = MAIN_CONFIG_DESCRIPTIONS[key]
    
    # If it's a dict and sub_key is provided, get the sub-key description
    if isinstance(desc, dict) and sub_key:
        return desc.get(sub_key, "")
    
    # If it's a dict but no sub_key, return empty (shouldn't happen)
    if isinstance(desc, dict):
        return ""
    
    return desc


def get_archive_config_description(key: str, sub_key: str = None) -> str:
    """Get description for an archive config key.
    
    Args:
        key: Top-level config key (e.g., "BORGARCHIVE_NAME").
        sub_key: Optional sub-key for dictionary values (e.g., "keep_last").
    
    Returns:
        Description string, or empty string if not found.
    """
    if key not in ARCHIVE_CONFIG_DESCRIPTIONS:
        return ""
    
    desc = ARCHIVE_CONFIG_DESCRIPTIONS[key]
    
    # If it's a dict and sub_key is provided, get the sub-key description
    if isinstance(desc, dict) and sub_key:
        return desc.get(sub_key, "")
    
    # If it's a dict but no sub_key, return empty (shouldn't happen)
    if isinstance(desc, dict):
        return ""
    
    return desc


"""Configuration validation for BorgShell."""

from typing import Dict, List, Tuple


def validate_config(config: Dict) -> Tuple[bool, List[str]]:
    """Validate config structure and return (is_valid, errors).
    
    Args:
        config: Config dictionary to validate.
    
    Returns:
        Tuple of (is_valid, list_of_errors).
    """
    errors = []
    
    # Check for required archive config keys
    required_keys = [
        'BORGARCHIVE_NAME',
        'BORGARCHIVE_DESCRIPTION',
        'BORGARCHIVE_TARGET',
        'BORGARCHIVE_REPO',
    ]
    
    for key in required_keys:
        if key not in config:
            errors.append(f"Missing required key: {key}")
    
    # Validate BORGARCHIVE_TARGET format
    if 'BORGARCHIVE_TARGET' in config:
        target = config['BORGARCHIVE_TARGET']
        if not isinstance(target, str):
            errors.append("BORGARCHIVE_TARGET must be a string")
        elif not target:
            errors.append("BORGARCHIVE_TARGET cannot be empty")
    
    # Validate BORGARCHIVE_REPO format
    if 'BORGARCHIVE_REPO' in config:
        repo = config['BORGARCHIVE_REPO']
        if not isinstance(repo, str):
            errors.append("BORGARCHIVE_REPO must be a string")
        elif not repo:
            errors.append("BORGARCHIVE_REPO cannot be empty")
    
    # Validate retention if present
    if 'BORGARCHIVE_RETENTION' in config:
        retention = config['BORGARCHIVE_RETENTION']
        if not isinstance(retention, dict):
            errors.append("BORGARCHIVE_RETENTION must be a dictionary")
        else:
            valid_keys = ['keep_last', 'keep_daily', 'keep_weekly', 'keep_monthly', 'keep_yearly']
            for key in retention:
                if key not in valid_keys:
                    errors.append(f"Invalid retention key: {key}")
                elif not isinstance(retention[key], int) or retention[key] < 0:
                    errors.append(f"Retention {key} must be a non-negative integer")
    
    is_valid = len(errors) == 0
    return (is_valid, errors)


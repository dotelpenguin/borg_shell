"""Generate unique machine identifier for Borg archives."""

import hashlib
import socket
import platform
from pathlib import Path
from typing import Optional

# Cache the host ID to avoid repeated computation
_host_id_cache: Optional[str] = None


def _get_machine_id() -> Optional[str]:
    """Get machine ID from system files.
    
    Returns:
        Machine ID string or None if not available.
    """
    # Try /etc/machine-id first (Linux standard)
    machine_id_path = Path("/etc/machine-id")
    if machine_id_path.exists():
        try:
            machine_id = machine_id_path.read_text().strip()
            if machine_id:
                return machine_id
        except (IOError, OSError):
            pass
    
    # Try /var/lib/dbus/machine-id (older Linux systems)
    dbus_machine_id_path = Path("/var/lib/dbus/machine-id")
    if dbus_machine_id_path.exists():
        try:
            machine_id = dbus_machine_id_path.read_text().strip()
            if machine_id:
                return machine_id
        except (IOError, OSError):
            pass
    
    # WSL: Try /proc/sys/kernel/random/boot_id
    boot_id_path = Path("/proc/sys/kernel/random/boot_id")
    if boot_id_path.exists():
        try:
            boot_id = boot_id_path.read_text().strip()
            if boot_id:
                return boot_id
        except (IOError, OSError):
            pass
    
    return None


def _get_mac_address_hash() -> Optional[str]:
    """Get hash of first available MAC address.
    
    Returns:
        MD5 hash of MAC address or None if not available.
    """
    try:
        import uuid
        mac = uuid.getnode()
        # Check if MAC is valid (not random/all-ones)
        if mac and mac != 0xFFFFFFFFFFFF:
            mac_str = ':'.join(['{:02x}'.format((mac >> elements) & 0xff) 
                               for elements in range(0, 2*6, 2)][::-1])
            return hashlib.md5(mac_str.encode()).hexdigest()
    except Exception:
        pass
    
    return None


def get_host_id() -> str:
    """Generate unique host identifier in format: {hostname}-{hash}.
    
    Pattern matches original bash script: "penguin-b0abca65d2495015e303a74b5eb933ab"
    
    Returns:
        Host identifier string in format hostname-hash.
    """
    global _host_id_cache
    
    # Return cached value if available
    if _host_id_cache is not None:
        return _host_id_cache
    
    # Get hostname
    try:
        hostname = socket.gethostname()
    except Exception:
        hostname = "unknown"
    
    # Get unique machine identifier
    machine_id = _get_machine_id()
    
    if machine_id is None:
        # Fallback to MAC address hash
        machine_id = _get_mac_address_hash()
    
    if machine_id is None:
        # Last resort: use hostname + platform info
        machine_id = f"{hostname}-{platform.system()}-{platform.machine()}"
    
    # Generate MD5 hash (32 hex characters)
    hash_value = hashlib.md5(machine_id.encode()).hexdigest()
    
    # Combine hostname and hash
    host_id = f"{hostname}-{hash_value}"
    
    # Cache the result
    _host_id_cache = host_id
    
    return host_id


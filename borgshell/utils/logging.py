"""Colored logging utilities matching original bash script."""

import sys
from typing import Optional

# ANSI color codes matching original bash script
BLACK = '\033[38;5;0m'
RED = '\033[38;5;1m'
GREEN = '\033[38;5;2m'
YELLOW = '\033[38;5;3m'
BLUE = '\033[38;5;4m'
MAGENTA = '\033[38;5;5m'
CYAN = '\033[38;5;6m'
WHITE = '\033[38;5;7m'
RESET = '\033[0m'


def _is_terminal() -> bool:
    """Check if output is going to a terminal."""
    return hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()


def _enable_windows_colors():
    """Enable ANSI color support on Windows."""
    if sys.platform == 'win32':
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)
        except Exception:
            pass


def print_info(message: str):
    """Print info message with green INFO tag.
    
    Args:
        message: Message to print.
    """
    if _is_terminal():
        _enable_windows_colors()
        print(f"{WHITE}[{GREEN}INFO{WHITE}] {message}{RESET}")
    else:
        print(f"[INFO] {message}")


def print_warn(message: str):
    """Print warning message with yellow WARN tag.
    
    Args:
        message: Message to print.
    """
    if _is_terminal():
        _enable_windows_colors()
        print(f"{WHITE}[{YELLOW}WARN{WHITE}] {message}{RESET}")
    else:
        print(f"[WARN] {message}")


def print_error(message: str):
    """Print error message with red ERROR tag.
    
    Args:
        message: Message to print.
    """
    if _is_terminal():
        _enable_windows_colors()
        print(f"{WHITE}[{RED}ERROR{WHITE}] {message}{RESET}", file=sys.stderr)
    else:
        print(f"[ERROR] {message}", file=sys.stderr)


def print_success(message: str):
    """Print success message with green SUCCESS tag.
    
    Args:
        message: Message to print.
    """
    if _is_terminal():
        _enable_windows_colors()
        print(f"{WHITE}[{GREEN}SUCCESS{WHITE}] {message}{RESET}")
    else:
        print(f"[SUCCESS] {message}")


def write_debug_log(log_path: Optional[str], message: str):
    """Write debug message to log file.
    
    Args:
        log_path: Path to log file, or None to skip logging.
        message: Message to write.
    """
    if log_path:
        try:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            with open(log_path, 'a') as f:
                f.write(f"[{timestamp}] {message}\n")
        except Exception:
            # Silently fail if we can't write to log
            pass


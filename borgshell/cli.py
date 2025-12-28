"""CLI argument parsing for BorgShell."""

import argparse
import sys
from pathlib import Path
from typing import Optional

from . import __version__


def parse_args(args: Optional[list] = None) -> argparse.Namespace:
    """Parse command-line arguments.
    
    Args:
        args: Optional list of arguments. If None, uses sys.argv.
    
    Returns:
        Parsed arguments namespace.
    """
    parser = argparse.ArgumentParser(
        description="BorgShell - Interactive Borg backup wrapper",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        '--config',
        type=str,
        help='Path to BorgShell main config file (default: ~/.config/borgshell/config.json)'
    )
    
    parser.add_argument(
        '--archive',
        type=str,
        help='Path to archive-specific config file (JSON)'
    )
    
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug mode (logs to ~/.config/borgshell/debug_*.log)'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version=f'BorgShell {__version__}'
    )
    
    if args is None:
        args = sys.argv[1:]
    
    return parser.parse_args(args)


"""Main entry point for BorgShell."""

import sys
import platform
from typing import Optional

from .cli import parse_args
from .config.loader import load_archive_config, load_config, set_main_config_path, get_config_path
from .core.borg import check_borg_installed
from .utils.logging import print_error, print_info, print_warn
from .ui.textual_app import BorgShellApp


def main():
    """Main entry point that detects platform, parses args, and launches appropriate UI."""
    # Parse command-line arguments
    args = parse_args()
    
    # Check if borg is installed
    if not check_borg_installed():
        print_error("Borg is not installed or not in PATH")
        print_info("Please install borgbackup to use BorgShell")
        sys.exit(1)
    
    # Load main config (always try to load, create default if needed)
    if args.config:
        # Set the custom main config path so other functions use it
        set_main_config_path(args.config)
        main_config = load_config(args.config, create_default=True)
        if main_config:
            print_info(f"Loaded main config from: {args.config}")
        else:
            print_warn(f"Failed to load main config from: {args.config}")
            # Continue with default config
            set_main_config_path(None)
    else:
        # Load default main config, create if it doesn't exist
        main_config = load_config(create_default=True)
        if main_config:
            print_info(f"Loaded main config from: {get_config_path() / 'config.json'}")
    
    # Load archive config based on priority:
    # 1. CLI argument --archive
    # 2. Environment variable BORG_ARCHIVE
    # 3. Default (None)
    archive_config: Optional[dict] = None
    
    if args.archive:
        archive_config = load_archive_config(args.archive)
        if archive_config:
            print_info(f"Loaded archive config from: {args.archive}")
        else:
            print_warn(f"Failed to load archive config from: {args.archive}")
    else:
        archive_config = load_archive_config()
        if archive_config:
            print_info("Loaded archive config from BORG_ARCHIVE environment variable")
    
    # Launch Textual TUI with debug mode if enabled
    launch_tui(archive_config, debug=args.debug)


def launch_tui(archive_config: Optional[dict] = None, debug: bool = False):
    """Launch Textual TUI application.
    
    Args:
        archive_config: Optional archive config to load.
        debug: If True, enable debug mode for borg commands.
    """
    try:
        app = BorgShellApp(archive_config, debug=debug)
        app.run()
    except KeyboardInterrupt:
        print_info("\nExiting...")
        sys.exit(0)
    except Exception as e:
        print_error(f"Failed to launch TUI: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

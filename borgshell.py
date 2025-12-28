#!/usr/bin/env python3
"""Launch script for BorgShell - can be executed directly from project root."""

import sys
from pathlib import Path

# Add the project root to the path so we can import borgshell
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import and run main
from borgshell.__main__ import main

if __name__ == "__main__":
    main()


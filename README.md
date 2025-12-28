# BorgShell

A Python wrapper for Borg backup with an interactive UI.

## Features

- Interactive Textual TUI (Terminal User Interface)
- Unique machine identifier generation
- Archive configuration management
- Archive details viewer with formatted JSON output from `borg info`
- Cross-platform support (Linux, WSL, ChromeOS, Windows, macOS)

## Requirements

- Python 3.11 or higher
- Borg backup installed and in PATH

## Installation

```bash
pip install -r requirements.txt
```

Or install in development mode:

```bash
pip install -e .
```

## Usage

### Interactive UI (Default)

```bash
python -m borgshell
```

Or after installation:

```bash
borgshell
```

### Command Line Options

```bash
borgshell --config /path/to/archive.json  # Load specific archive config
borgshell --version                        # Show version
borgshell --help                           # Show help
```

### Environment Variables

- `BORG_ARCHIVE`: Path to archive configuration file (JSON)

## Configuration

Configuration files are stored in `~/.config/borgshell/`:

- `config.json`: Main configuration file
- `archives/`: Directory for archive-specific configurations

See `config.example.json` and `target_config.example.json` for example configurations.

## Archive Details

The Archive Details screen provides comprehensive information about your Borg repository:

- **Left Panel**: Lists all archives in the repository with aggregate statistics
- **Right Panel**: Displays formatted JSON output from `borg info` command
  - Shows repository information when first entering the screen
  - Shows archive-specific details when selecting an archive (Enter key)
  - JSON is formatted with indentation for easy reading

## Create New Archive

The Create New Archive workflow guides you through setting up a new Borg backup archive:

1. **Repository Type**: Choose between Local or Remote repository
2. **Archive Name**: Enter a name (pre-filled with sanitized machine host ID, editable)
3. **Description**: Provide a description for the archive
4. **Passphrase**: Set and confirm the repository passphrase
5. **Repository Name**: Enter repository name (defaults to archive name)
6. **Target Path**: Specify the backup target path (validated for local/remote)
7. **Configuration**: Archive config file is created and opened in the editor
8. **Repository Initialization**: Option to initialize the Borg repository with verification

The workflow uses a step-by-step approach with one question per screen, ensuring a clear and focused user experience.

## Project Structure

```
borgshell/
├── __init__.py
├── __main__.py          # Entry point
├── cli.py                # CLI argument parsing
├── config/               # Configuration management
├── core/                 # Core functionality (host ID, borg checks)
├── ui/                   # User interface (TUI and GUI)
└── utils/                # Utility functions
```

## License

GPL-3.0


## Borg Shell
### High Level
* Reference material folder has previous shell scripts we are starting to reimagine
* Shell wrapper for borg backup
* Needs to run on all forms of linux, ChromeOS, Linux generic, WSL, etc. 
* Loads interactive UI if no CLI switches added
* Config file will be in ~/.config/borgshell/config.json
    * config.example.json
* Archive config file can be loaded by CLI switch.
* Archive config file can be configured by existace of ENV Variable BORG_ARCHIVE=/path/file.json


### Interactive UI (Work in progress)
* [x] CURSES UI Layout 90's style blue and white ANSI/ASCII windows (Textual TUI)
    * [x] Top header 6 Lines 100% Width
        * [x] Displays BorgShell Title, Version, Date/Time, Detected Host ID
        * [x] Loaded active archive config name/description
        * [x] Last backup time
        * [x] Repository ID and last modified time
    * [x] Bottom Footer 3 lines Has description of currently highlighted option
    * [x] Middle 2 Window Split
        * [x] Left 40% Menu Items/File Browser
        * [x] Right 60% Description, info, Contents, etc
* [x] Main menu
    * [x] Load Archive Config (renamed from "Load Config File")
    * [ ] Configure Current Archive (renamed from "Config / New Archive") - UI implementation pending
    * [x] Archive Details - Shows details for currently configured archive
    * [ ] Run Backup - UI action pending
    * [ ] Run Verify - UI action pending
    * [ ] Run Cleanup/Maint - UI action pending
    * [ ] Run Restore - UI action pending
    * [x] Exit - Quit functionality implemented
* [x] Load Archive Config
    * [x] List all JSON files in the BORGSHELL_ARCHIVES path
    * [x] Display name and description in info on right side
    * [x] Selecting will load Archive into UI as active file
    * [x] "Create New Archive" option at top of list
    * [x] "Discovered Archives" separator line
    * [x] Version validation (BORGSHELL_VERSION >= 2.0.0)
    * [x] Alphabetical sorting
* [x] Create New Archive
    * [x] Repository type selection screen (Local/Remote)
    * [x] Archive name input with pre-filled sanitized host ID and validation
    * [x] Description input screen
    * [x] Passphrase input with confirmation
    * [x] Repository name input (defaults to archive name)
    * [x] Target path input (validates local/remote paths)
    * [x] Creates default config file and opens in archive editor
    * [x] Repository initialization dialog with verification
    * [x] Background thread execution for non-blocking UI
* [ ] Save Archive Config
    * [ ] Save current config to JSON - UI implementation pending
* [ ] Configure Current Archive
    * [ ] UI config for all settings in Archive config file - Implementation pending
* [x] Archive Details - Loads and shows all details for currently configured archive
    * [x] Left panel: Selectable archive list with aggregate statistics
    * [x] Right panel: Formatted JSON output from `borg info` command
    * [x] Shows repository JSON when first entering the screen
    * [x] Shows archive-specific JSON when pressing Enter on an archive
    * [x] Highlighting archives doesn't trigger loading (only Enter key does)
    * [x] Refresh functionality (R key) to reload archive information
* [ ] Run Backup
    * [ ] Run the backup for currently configured archive - Implementation pending
* [ ] Run Verify
    * [ ] Run borg backup checks and verification for currently configured archive - Implementation pending
* [ ] Run Cleanup/Maint
    * [ ] Run borg tools to cleanup, compact, purge and adjust retentions for configured archive - Implementation pending
* [ ] Run Restore
    * [ ] Opens Archive restore options - Implementation pending
    * [ ] File list, or interactive mounts - Implementation pending
* [x] Exit
    * [x] Quit - Implemented


## Python functions to make

### Configuration Management
- [x] `load_config(config_path: str) -> dict` - Load JSON config file and return as dictionary
- [x] `save_config(config: dict, config_path: str) -> bool` - Save config dictionary to JSON file
- [ ] `validate_config(config: dict) -> tuple[bool, list[str]]` - Validate config structure and return (is_valid, errors)
- [x] `get_config_path() -> Path` - Get default config directory path (~/.config/borgshell)
- [x] `list_config_files(config_dir: Path) -> list[dict]` - List all JSON config files with name/description
- [ ] `get_default_config() -> dict` - Return default config template with all required keys
- [ ] `merge_configs(base: dict, override: dict) -> dict` - Merge two config dictionaries

### Environment & Validation
- [x] `check_borg_installed() -> bool` - Check if borg command exists in PATH
- [x] `check_borg_version() -> str` - Get borg version string
- [ ] `validate_repo_path(repo_path: str) -> bool` - Validate borg repository path/URL format
- [x] `check_repo_exists(repo_path: str, passphrase: str) -> bool` - Check if borg repo exists and is accessible
- [ ] `validate_source_files(source_list: list[str]) -> tuple[bool, list[str]]` - Check if all source files/dirs exist, return (all_exist, missing_files)
- [ ] `check_passphrase_set(passphrase: str) -> bool` - Validate passphrase is set (not empty/None)
- [x] `get_host_id() -> str` - Generate unique host identifier
- [ ] `get_archive_name(name_template: str = None) -> str` - Generate archive name (default: timestamp format)

### File Management
- [ ] `load_source_list(source_file: Path) -> list[str]` - Load backup source list from file
- [ ] `save_source_list(source_list: list[str], source_file: Path) -> bool` - Save backup source list to file
- [ ] `load_exclude_list(exclude_file: Path) -> list[str]` - Load exclude patterns from file
- [ ] `save_exclude_list(exclude_list: list[str], exclude_file: Path) -> bool` - Save exclude patterns to file
- [ ] `build_exclude_args(exclude_list: list[str]) -> list[str]` - Build borg exclude command arguments
- [ ] `build_include_args(include_list: list[str]) -> list[str]` - Build borg include command arguments

### Borg Repository Operations
- [x] `borg_init(repo_path: str, passphrase: str, encryption: str = "repokey") -> tuple[bool, str]` - Initialize borg repository
- [ ] `borg_create(repo_path: str, archive_name: str, sources: list[str], excludes: list[str], options: dict) -> tuple[int, str, str]` - Create backup archive, return (exit_code, stdout, stderr)
- [x] `borg_list(repo_path: str, passphrase: str, json_format: bool = False) -> tuple[bool, str]` - List archives, return (success, output)
- [x] `borg_info(repo_path: str, passphrase: str, archive_name: str = None, json_format: bool = False) -> tuple[bool, dict]` - Get repo/archive info, return (success, info_dict)
    * [x] Supports debug logging
    * [x] Returns formatted JSON for repository and archive-specific queries
- [ ] `borg_check(repo_path: str, passphrase: str, verify_data: bool = False, repair: bool = False) -> tuple[int, str, str]` - Check repository integrity
- [ ] `borg_prune(repo_path: str, passphrase: str, retention: dict, dry_run: bool = False) -> tuple[int, str, str]` - Prune old archives based on retention policy
- [ ] `borg_compact(repo_path: str, passphrase: str) -> tuple[int, str, str]` - Compact repository to reclaim space
- [ ] `borg_mount(repo_path: str, archive_name: str, mount_point: Path, passphrase: str) -> tuple[bool, str]` - Mount archive as filesystem
- [ ] `borg_umount(mount_point: Path) -> tuple[bool, str]` - Unmount borg filesystem
- [ ] `borg_diff(repo_path: str, archive1: str, archive2: str, passphrase: str) -> tuple[bool, str]` - Show differences between archives
- [ ] `borg_extract(repo_path: str, archive_name: str, destination: Path, paths: list[str], passphrase: str) -> tuple[int, str, str]` - Extract files from archive

### Remote Operations
- [ ] `check_remote_space(host: str, port: int, path: str = "/") -> tuple[bool, dict]` - Check free space on remote host via SSH
- [ ] `parse_df_output(df_output: str) -> dict` - Parse df command output into structured data
- [ ] `test_ssh_connection(host: str, port: int) -> bool` - Test SSH connectivity to remote host
- [ ] `get_remote_borg_path(host: str, port: int) -> str` - Get remote borg binary path

### Key Management
- [ ] `export_borg_key(repo_path: str, key_path: Path, passphrase: str) -> tuple[bool, str]` - Export borg key to file
- [ ] `backup_key_to_remote(key_path: Path, host: str, port: int, remote_path: str) -> tuple[bool, str]` - Copy key file to remote server
- [ ] `check_key_exists(key_path: Path) -> bool` - Check if key file exists
- [ ] `generate_source_script(config: dict, script_path: Path, redact_passphrase: bool = True) -> bool` - Generate shell script with borg environment variables

### Package Backup Integration (from packageBackups.py) These should be plugins.
- [ ] `check_package_manager(package_manager: str) -> tuple[bool, str]` - Check if package manager exists, return (exists, version)
- [ ] `get_installed_packages(package_manager: str) -> list[str]` - Get list of installed packages for given manager
- [ ] `export_packages(package_manager: str, packages: list[str], output_dir: Path) -> Path` - Export package list to timestamped file
- [ ] `cleanup_old_exports(package_manager: str, output_dir: Path, keep_count: int = 5) -> int` - Remove old package export files
- [ ] `get_backup_dir() -> Path` - Get package backup directory path
- [ ] `check_all_package_managers() -> dict` - Check all supported package managers and return status dict
- [ ] `run_package_backups(output_dir: Path) -> dict` - Run package backups for all detected managers, return results

### Logging & Output
- [x] `print_info(message: str)` - Print colored info message
- [x] `print_warn(message: str)` - Print colored warning message
- [x] `print_error(message: str)` - Print colored error message
- [x] `print_success(message: str)` - Print colored success message
- [ ] `format_borg_output(output: str, json_mode: bool = False) -> str` - Format borg command output for display
- [x] `parse_borg_json(json_str: str) -> dict` - Parse borg JSON output into dictionary

### State Management
- [x] `update_backup_state(state_file: Path, archive_name: str, status: str) -> bool` - Update backup state tracking file
- [x] `get_backup_state(state_file: Path) -> dict` - Read backup state information
- [x] `check_last_backup(state_file: Path) -> tuple[bool, datetime]` - Get last backup timestamp

### Utility Functions
- [x] `parse_ssh_url(url: str) -> dict` - Parse SSH URL into components (user, host, port, path)
- [x] `build_borg_repo_url(archive_config: str, repo_name: str, port: int = None) -> str` - Build full borg repository URL
- [x] `get_free_space(path: Path) -> dict` - Get free space information for local path
- [x] `format_size(bytes: int) -> str` - Format bytes into human-readable size string
- [x] `sanitize_filename(name: str) -> str` - Sanitize string for use as filename (alphanumeric, hyphens, underscores)
- [x] `validate_archive_name(name: str) -> tuple[bool, str]` - Validate archive name against filename rules
- [ ] `calculate_retention_args(retention: dict) -> list[str]` - Build borg prune retention arguments from config
- [ ] `build_compression_args(compression: dict) -> list[str]` - Build borg compression arguments from config
- [ ] `build_chunker_args(chunker_params: dict) -> list[str]` - Build borg chunker arguments from config
- [x] `execute_borg_command(cmd: list[str], passphrase: str = None, capture_output: bool = True) -> tuple[int, str, str]` - Generic borg command executor with passphrase handling

### Interactive UI Support
- [ ] `format_archive_list(archives: list[dict]) -> str` - Format archive list for display in UI
- [ ] `format_repo_info(info: dict) -> str` - Format repository info for display
- [x] `get_archive_summary(repo_path: str, archive_name: str, passphrase: str) -> dict` - Get summary statistics for archive
- [ ] `validate_mount_point(mount_point: Path) -> tuple[bool, str]` - Check if mount point is valid and available


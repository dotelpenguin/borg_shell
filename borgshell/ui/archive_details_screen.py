"""Archive details screen showing comprehensive borg repository information."""

from datetime import datetime
from typing import Optional
import threading

try:
    from dateutil.parser import parse as parse_date
except ImportError:
    # Fallback if dateutil not available
    def parse_date(date_string):
        """Fallback date parser."""
        try:
            # Try ISO format: YYYY-MM-DDTHH:MM:SS
            return datetime.strptime(date_string.split('.')[0], "%Y-%m-%dT%H:%M:%S")
        except (ValueError, AttributeError):
            raise ValueError(f"Unable to parse date: {date_string}")

from textual.app import ComposeResult
from textual.screen import Screen
from textual.containers import Horizontal, Vertical
from textual.widgets import Static
from textual.binding import Binding

from .. import __version__
from ..core.host_id import get_host_id
from ..core.borg import check_borg_version
from ..core.repo_info import borg_info, borg_list
from ..utils.repo_utils import build_borg_repo_url
from ..utils.formatting import format_size
from .textual_app import InfoPanel


class ArchiveDetailsScreen(Screen):
    """Screen for displaying detailed archive and repository information."""
    
    CSS = """
    Screen {
        background: $surface;
    }
    
    .header {
        background: #0a4a7a;
        color: #ffffff;
        text-style: bold;
        height: 6;
        padding: 0 1;
        border: solid #6699cc;
        width: 100%;
    }
    
    .footer {
        background: #0a4a7a;
        color: #ffffff;
        height: 3;
        padding: 0 1;
        border: solid #6699cc;
        width: 100%;
    }
    
    .details-left-panel {
        width: 40%;
        border: solid $primary;
        background: $panel;
    }
    
    .details-right-panel {
        width: 60%;
        border: solid $primary;
        background: $panel;
        padding: 1;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Close", priority=True),
        Binding("q", "cancel", "Close", priority=True),
        Binding("r", "refresh", "Refresh", priority=True),
    ]
    
    def __init__(self, archive_config: dict, debug: bool = False):
        """Initialize the archive details screen.
        
        Args:
            archive_config: Archive configuration dictionary.
            debug: If True, enable debug output for borg commands.
        """
        super().__init__()  # Don't pass debug to Screen.__init__()
        self.archive_config = archive_config
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.repo_info = None
        self.archives_list = None
        self.loading = False
        self.debug = debug
        self.debug_log_path = None
        self.selected_archive = None  # Currently selected archive from left panel
        self.loading_archive_info = False  # Flag to track if we're loading archive info
        self._archives_data = {}  # Map menu item text to archive data
        self._pending_archive_info = None  # Pending archive info to display
        self._pending_archive_name = None  # Pending archive name
        self._pending_error_msg = None  # Pending error message
        
        if self.debug:
            # Set up debug log file
            from pathlib import Path
            from datetime import datetime
            
            log_dir = Path.home() / ".config" / "borgshell"
            log_dir.mkdir(parents=True, exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.debug_log_path = str(log_dir / f"debug_{timestamp}.log")
            
            # Write initial log entry
            try:
                with open(self.debug_log_path, 'w') as f:
                    f.write(f"BorgShell Debug Log - {datetime.now().isoformat()}\n")
                    f.write(f"{'=' * 70}\n\n")
                    f.write(f"Archive Config: {archive_config.get('BORGARCHIVE_NAME', 'Unknown')}\n")
                    f.write(f"Repository: {archive_config.get('BORGARCHIVE_REPO', 'Unknown')}\n")
                    f.write(f"Target: {archive_config.get('BORGARCHIVE_TARGET', 'Unknown')}\n\n")
                    f.write("Debug log initialized successfully.\n")
                    f.write(f"Log file: {self.debug_log_path}\n\n")
                    f.write(f"{'=' * 70}\n\n")
                from ..utils.logging import print_info
                print_info(f"[DEBUG] Debug log created: {self.debug_log_path}")
            except Exception as e:
                from ..utils.logging import print_error
                print_error(f"[DEBUG] Failed to create debug log: {e}")
                self.debug_log_path = None
    
    def compose(self) -> ComposeResult:
        """Create the archive details UI."""
        # Header
        archive_name = self.archive_config.get("BORGARCHIVE_NAME", "Unknown")
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nArchive Details: {archive_name}\n"
        yield Static(header_text, id="details-header", classes="header")
        
        # Main content - split into left and right panels
        with Horizontal():
            with Vertical(classes="details-left-panel"):
                # Left panel: Selectable archive list and statistics
                from .textual_app import MenuList
                # Create MenuList and store reference for event handling
                menu_list = MenuList([], id="archive-list-menu")
                yield menu_list
                yield InfoPanel(id="archive-stats-panel")
            with Vertical(classes="details-right-panel"):
                # Right panel: Detailed information
                yield InfoPanel(id="archive-details-panel")
        
        # Footer
        yield Static("Arrow keys: Navigate | Enter: Select | R: Refresh | Esc/Q: Close", id="details-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        # Update UI immediately to show loading state
        self.update_list_panel("Loading archives...\n\nThis may take a minute.\n\nPlease wait...")
        self.update_stats_panel("Loading archive statistics...")
        self.update_details_panel("Loading archive details...\n\nPlease wait...")
        # Notify user immediately
        self.notify("Loading archive details... This may take a minute.", severity="information")
        # Refresh the screen to show loading messages
        self.refresh()
        # Then start loading in background (using a timer to allow UI to render first)
        self.set_timer(0.1, self.load_archive_details)
        # Update header every minute
        self.set_interval(60, self.update_header)
        # Set up menu selection handler - focus the menu
        try:
            from .textual_app import MenuList
            list_menu = self.query_one("#archive-list-menu", MenuList)
            list_menu.focus()
        except Exception:
            pass
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#details-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            archive_name = self.archive_config.get("BORGARCHIVE_NAME", "Unknown")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Archive Details: {archive_name}\n"
            
            # Build repo path for display
            target = self.archive_config.get("BORGARCHIVE_TARGET", "")
            repo = self.archive_config.get("BORGARCHIVE_REPO", "")
            if target and repo:
                repo_path = build_borg_repo_url(target, repo)
                header_text += f"Repository: {repo_path}\n"
            
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def load_archive_details(self):
        """Load archive details from borg repository."""
        self.loading = True
        # UI should already be updated in on_mount, but ensure it's visible
        self.update_list_panel("Loading archives...\n\nThis may take a minute.\n\nPlease wait...")
        self.update_details_panel("Loading archive details...\n\nPlease wait...")
        self.refresh()  # Force screen refresh
        
        # Build repository path
        target = self.archive_config.get("BORGARCHIVE_TARGET", "")
        repo = self.archive_config.get("BORGARCHIVE_REPO", "")
        passphrase = self.archive_config.get("BORGARCHIVE_PASSPHRASE", "")
        
        if not target or not repo:
            error_msg = "Error: BORGARCHIVE_TARGET or BORGARCHIVE_REPO not set in config"
            self.update_list_panel(error_msg)
            self.update_details_panel(error_msg)
            self.notify("Archive config missing required fields", severity="error")
            self.loading = False
            return
        
        repo_path = build_borg_repo_url(target, repo)
        
        if self.debug:
            from ..utils.logging import print_info, write_debug_log
            print_info(f"[DEBUG] Repository path: {repo_path}")
            write_debug_log(self.debug_log_path, f"Repository path: {repo_path}")
            passphrase_msg = f"Passphrase set: {'Yes' if passphrase else 'No'}"
            print_info(f"[DEBUG] {passphrase_msg}")
            write_debug_log(self.debug_log_path, passphrase_msg)
            if self.debug_log_path:
                print_info(f"[DEBUG] Debug log file: {self.debug_log_path}")
                print_info(f"[DEBUG] Writing all borg command output to: {self.debug_log_path}")
            else:
                print_info(f"[DEBUG] WARNING: Debug log path not set!")
        
        # Load repository info in JSON format
        success, repo_info = borg_info(repo_path, passphrase, json_format=True, debug=self.debug, debug_log_path=self.debug_log_path)
        
        if not success:
            error_msg = f"Error: Failed to get repository info\n\nRepository: {repo_path}\n\nPlease check:\n- Repository path is correct\n- Passphrase is correct\n- Repository is accessible"
            self.update_list_panel(error_msg)
            self.update_details_panel(error_msg)
            self.notify("Failed to load repository information", severity="error")
            self.loading = False
            return
        
        self.repo_info = repo_info
        
        # Load archives list from borg list (for left panel)
        success, archives_output = borg_list(repo_path, passphrase, json_format=True, debug=self.debug, debug_log_path=self.debug_log_path)
        
        if success and archives_output:
            # borg list --json outputs a single JSON object with an "archives" array
            try:
                import json
                # Parse the entire output as a single JSON object
                parsed_output = json.loads(archives_output.strip())
                # Extract the archives array
                if isinstance(parsed_output, dict) and "archives" in parsed_output:
                    self.archives_list = {"archives": parsed_output["archives"]}
                else:
                    self.archives_list = {"archives": []}
            except (json.JSONDecodeError, Exception) as e:
                # If parsing fails, log error and set empty list
                if self.debug and self.debug_log_path:
                    from ..utils.logging import write_debug_log
                    write_debug_log(self.debug_log_path, f"Failed to parse borg list JSON output\nError: {e}\n")
                    write_debug_log(self.debug_log_path, f"Output (first 500 chars): {archives_output[:500]}\n")
                self.archives_list = {"archives": []}
        else:
            self.archives_list = {"archives": []}
        
        # Debug: Log what we got
        if self.debug and self.debug_log_path:
            from ..utils.logging import write_debug_log
            write_debug_log(self.debug_log_path, f"\nParsed {len(self.archives_list.get('archives', []))} archives\n")
            for i, arch in enumerate(self.archives_list.get("archives", [])[:3]):  # First 3
                write_debug_log(self.debug_log_path, f"Archive {i}: {arch}\n")
                write_debug_log(self.debug_log_path, f"  Keys: {list(arch.keys())}\n")
                write_debug_log(self.debug_log_path, f"  Name: {arch.get('name', 'NOT FOUND')}\n")
        
        # Note: borg_info() also contains archives with stats, but we use
        # borg_list() for the left panel list, and borg_info() for detailed stats in right panel
        
        self.loading = False
        self.notify("Archive details loaded successfully", severity="success")
        self.update_list_panel()
        self.update_stats_panel()  # Update archive statistics in left panel
        self.update_details_panel()
    
    def update_stats_panel(self, error_message: Optional[str] = None):
        """Update the archive statistics panel in the left window."""
        try:
            stats_panel = self.query_one("#archive-stats-panel", InfoPanel)
            
            if error_message:
                stats_panel.update_content(error_message)
                stats_panel.refresh()
                return
            
            if self.loading or not self.repo_info:
                stats_panel.update_content("Loading archive statistics...")
                stats_panel.refresh()
                return
            
            # Get archive statistics from borg_info
            content = "Archive Statistics\n"
            content += "=" * 50 + "\n\n"
            
            if "archives" in self.repo_info and self.repo_info["archives"]:
                archives = self.repo_info["archives"]
                content += f"Total Archives: {len(archives)}\n\n"
                
                # Calculate totals
                total_files = 0
                total_original = 0
                total_compressed = 0
                total_deduplicated = 0
                
                for archive in archives:
                    stats = archive.get("stats", {})
                    if "nfiles" in stats:
                        total_files += stats["nfiles"]
                    if "original_size" in stats:
                        total_original += stats["original_size"]
                    if "compressed_size" in stats:
                        total_compressed += stats["compressed_size"]
                    if "deduplicated_size" in stats:
                        total_deduplicated += stats["deduplicated_size"]
                
                content += "Repository Totals:\n"
                content += "-" * 50 + "\n"
                content += f"Total Files: {total_files:,}\n"
                if total_original:
                    content += f"Original Size: {format_size(total_original)}\n"
                if total_compressed:
                    content += f"Compressed Size: {format_size(total_compressed)}\n"
                if total_deduplicated:
                    content += f"Deduplicated Size: {format_size(total_deduplicated)}\n"
                
                # Calculate compression ratio
                if total_original and total_compressed:
                    ratio = (1 - (total_compressed / total_original)) * 100
                    content += f"Compression: {ratio:.1f}%\n"
            else:
                content += "No archive statistics available\n"
            
            stats_panel.update_content(content)
            stats_panel.refresh()
        except Exception as e:
            import traceback
            from ..utils.logging import print_error
            print_error(f"Error updating stats panel: {e}\n{traceback.format_exc()}")
    
    def update_list_panel(self, error_message: Optional[str] = None):
        """Update the left panel with selectable archive list."""
        try:
            from .textual_app import MenuList
            list_menu = self.query_one("#archive-list-menu", MenuList)
            
            if error_message:
                list_menu.set_items([error_message])
                return
            
            if self.loading:
                list_menu.set_items(["Loading archives...", "This may take a minute.", "Please wait..."])
                return
            
            if self.archives_list and "archives" in self.archives_list:
                archives = self.archives_list["archives"]
                
                if archives:
                    # Sort archives by start time (newest first)
                    def get_sort_time(arch):
                        """Get time for sorting - prefer 'start', fallback to 'time'."""
                        start = arch.get("start")
                        if start:
                            try:
                                if isinstance(start, str):
                                    return parse_date(start).timestamp()
                                elif isinstance(start, (int, float)):
                                    return start
                            except (ValueError, TypeError):
                                pass
                        # Fallback to "time" key
                        time = arch.get("time")
                        if time:
                            if isinstance(time, str):
                                try:
                                    return parse_date(time).timestamp()
                                except (ValueError, TypeError):
                                    return 0
                            elif isinstance(time, (int, float)):
                                return time
                        return 0
                    
                    sorted_archives = sorted(
                        archives,
                        key=get_sort_time,
                        reverse=True
                    )
                    
                    # Create menu items with archive name and date
                    menu_items = []
                    for archive in sorted_archives:
                        # Extract name - try "name" key first (as user specified)
                        name = archive.get("name")
                        if not name:
                            # Fallback to "archive" key if "name" doesn't exist
                            name = archive.get("archive", "Unknown")
                        
                        # Get start time from "start" key (ISO format string)
                        start_time_str = ""
                        start_time = archive.get("start")
                        if start_time:
                            try:
                                # Parse ISO format datetime string (e.g., "2024-12-27T13:25:56.000000")
                                if isinstance(start_time, str):
                                    # Try parsing ISO format
                                    archive_time = parse_date(start_time)
                                    start_time_str = archive_time.strftime("%Y-%m-%d %H:%M")
                                elif isinstance(start_time, (int, float)):
                                    # Unix timestamp
                                    archive_time = datetime.fromtimestamp(start_time)
                                    start_time_str = archive_time.strftime("%Y-%m-%d %H:%M")
                            except (ValueError, TypeError):
                                # Fallback: try "time" key if "start" parsing fails
                                time = archive.get("time")
                                if time:
                                    try:
                                        if isinstance(time, str):
                                            archive_time = parse_date(time)
                                            start_time_str = archive_time.strftime("%Y-%m-%d %H:%M")
                                        elif isinstance(time, (int, float)):
                                            archive_time = datetime.fromtimestamp(time)
                                            start_time_str = archive_time.strftime("%Y-%m-%d %H:%M")
                                    except (ValueError, TypeError):
                                        pass
                        
                        # Format: "ArchiveName - YYYY-MM-DD HH:MM"
                        if start_time_str:
                            menu_items.append(f"{name} - {start_time_str}")
                        else:
                            menu_items.append(name)
                    
                    # Debug: Log what we're setting
                    if self.debug and self.debug_log_path:
                        from ..utils.logging import write_debug_log
                        write_debug_log(self.debug_log_path, f"\nupdate_list_panel: Created {len(menu_items)} menu items\n")
                        for item in menu_items[:5]:  # First 5
                            write_debug_log(self.debug_log_path, f"  Menu item: {item}\n")
                    
                    list_menu.set_items(menu_items)
                    # Store full archive data for later retrieval
                    self._archives_data = {menu_items[i]: sorted_archives[i] for i in range(len(menu_items))}
                    
                    # Debug: Log the mapping
                    if self.debug and self.debug_log_path:
                        from ..utils.logging import write_debug_log
                        write_debug_log(self.debug_log_path, f"Menu items after set_items: {len(list_menu.items)} items\n")
                        write_debug_log(self.debug_log_path, f"Menu widget children: {len(list(list_menu.children))}\n")
                        write_debug_log(self.debug_log_path, f"_archives_data mapping created with {len(self._archives_data)} entries\n")
                        # Log first few keys for debugging
                        for i, key in enumerate(list(self._archives_data.keys())[:3]):
                            archive = self._archives_data[key]
                            write_debug_log(self.debug_log_path, f"  Mapping[{i}]: '{key}' -> archive '{archive.get('name', 'Unknown')}'\n")
                else:
                    list_menu.set_items(["No archives found"])
            else:
                list_menu.set_items(["Archives: Loading..."])
        except Exception as e:
            import traceback
            from ..utils.logging import print_error
            print_error(f"Error updating list panel: {e}\n{traceback.format_exc()}")
    
    def update_details_panel(self, error_message: Optional[str] = None):
        """Update the right details panel with comprehensive repository information."""
        try:
            details_panel = self.query_one("#archive-details-panel", InfoPanel)
            
            if error_message:
                details_panel.update_content(error_message)
                details_panel.refresh()
                return
            
            if self.loading:
                details_panel.update_content("Loading repository details...\n\nPlease wait...")
                details_panel.refresh()
                return
            
            # If a specific archive is selected, show its details
            if self.selected_archive:
                archive_name = self.selected_archive.get("name") or self.selected_archive.get("archive")
                if archive_name and not self.loading_archive_info:
                    # Build repository path
                    target = self.archive_config.get("BORGARCHIVE_TARGET", "")
                    repo = self.archive_config.get("BORGARCHIVE_REPO", "")
                    passphrase = self.archive_config.get("BORGARCHIVE_PASSPHRASE", "")
                    
                    if target and repo:
                        repo_path = build_borg_repo_url(target, repo)
                        # Show loading message immediately
                        loading_msg = f"Loading Archive Details\n"
                        loading_msg += "=" * 60 + "\n\n"
                        loading_msg += f"Archive: {archive_name}\n"
                        loading_msg += f"Repository: {repo_path}\n\n"
                        loading_msg += "⏳ Fetching detailed information...\n"
                        loading_msg += "   This may take a minute.\n\n"
                        loading_msg += "Please wait..."
                        details_panel.update_content(loading_msg)
                        details_panel.refresh()
                        
                        # Run borg info in background thread to avoid blocking UI
                        self.loading_archive_info = True
                        thread = threading.Thread(
                            target=self._load_archive_info_background,
                            args=(repo_path, passphrase, archive_name),
                            daemon=True
                        )
                        thread.start()
                        return
            
            # No archive selected, show formatted JSON output from borg info
            if not self.repo_info:
                details_panel.update_content("No repository information available")
                details_panel.refresh()
                return
            
            # Format and display the JSON output from borg info with better formatting
            import json
            try:
                # Use better JSON formatting with proper indentation and structure
                formatted_json = json.dumps(
                    self.repo_info, 
                    indent=2, 
                    sort_keys=True,  # Sort keys for better readability
                    ensure_ascii=False  # Allow unicode characters
                )
                content = "Borg Repository Info\n"
                content += "=" * 60 + "\n\n"
                content += "JSON Output:\n"
                content += "-" * 60 + "\n\n"
                content += formatted_json
            except (TypeError, ValueError) as e:
                # Fallback if JSON serialization fails
                content = "Borg Repository Info\n"
                content += "=" * 60 + "\n\n"
                content += f"⚠️  Error formatting JSON: {e}\n\n"
                content += "Raw data:\n"
                content += "-" * 60 + "\n"
                content += str(self.repo_info)
            
            details_panel.update_content(content)
            details_panel.refresh()
        except Exception as e:
            import traceback
            from ..utils.logging import print_error
            print_error(f"Error updating details panel: {e}\n{traceback.format_exc()}")
            details_panel.update_content(f"Error displaying details: {e}")
            details_panel.refresh()
    
    def _load_archive_info_background(self, repo_path: str, passphrase: str, archive_name: str):
        """Load archive info in background thread."""
        try:
            # Log the command that will be executed (repo::archive format)
            if self.debug:
                from ..utils.logging import print_info, write_debug_log
                command_str = f"borg info --json {repo_path}::{archive_name}"
                print_info(f"[DEBUG] Executing: {command_str}")
                if self.debug_log_path:
                    write_debug_log(self.debug_log_path, f"Executing borg info for archive: {command_str}\n")
            
            # Call borg info for this specific archive (uses repo::archive format)
            success, archive_info = borg_info(
                repo_path, 
                passphrase, 
                archive_name=archive_name,
                json_format=True, 
                debug=self.debug, 
                debug_log_path=self.debug_log_path
            )
            
            # Update UI on main thread using set_timer with small delay
            if success and archive_info:
                # Store data for display
                self._pending_archive_info = archive_info
                self._pending_archive_name = archive_name
                self.set_timer(0.1, self._display_pending_archive_info)
            else:
                error_msg = f"❌ Failed to load details for archive: {archive_name}\n\n"
                error_msg += "Please check:\n"
                error_msg += "  • Archive name is correct\n"
                error_msg += "  • Repository is accessible\n"
                error_msg += "  • Passphrase is correct\n"
                error_msg += "  • Network connection (for remote repos)"
                self._pending_error_msg = error_msg
                self.set_timer(0.1, self._display_pending_error)
        except Exception as e:
            import traceback
            from ..utils.logging import print_error
            print_error(f"Error loading archive info: {e}\n{traceback.format_exc()}")
            self._pending_error_msg = f"Error loading archive info: {e}"
            self.set_timer(0.1, self._display_pending_error)
        finally:
            self.loading_archive_info = False
    
    def _display_pending_archive_info(self):
        """Display pending archive info (called from timer on UI thread)."""
        if self._pending_archive_info and self._pending_archive_name:
            self._display_archive_info(self._pending_archive_info, self._pending_archive_name)
            self._pending_archive_info = None
            self._pending_archive_name = None
    
    def _display_pending_error(self):
        """Display pending error message (called from timer on UI thread)."""
        if self._pending_error_msg:
            self._display_archive_error(self._pending_error_msg)
            self._pending_error_msg = None
    
    def _display_archive_info(self, archive_info: dict, archive_name: str):
        """Display formatted archive info on UI thread."""
        try:
            details_panel = self.query_one("#archive-details-panel", InfoPanel)
            content = self._format_archive_info(archive_info, archive_name)
            details_panel.update_content(content)
            details_panel.refresh()
        except Exception as e:
            import traceback
            from ..utils.logging import print_error
            print_error(f"Error displaying archive info: {e}\n{traceback.format_exc()}")
    
    def _display_archive_error(self, error_msg: str):
        """Display error message on UI thread."""
        try:
            details_panel = self.query_one("#archive-details-panel", InfoPanel)
            details_panel.update_content(error_msg)
            details_panel.refresh()
        except Exception:
            pass
    
    def _format_archive_info(self, archive_info: dict, archive_name: str) -> str:
        """Format archive info JSON into human-readable text."""
        content = f"Archive Details: {archive_name}\n"
        content += "=" * 60 + "\n\n"
        
        # Format key information in a readable way
        if "archive" in archive_info:
            arch = archive_info["archive"]
            if isinstance(arch, dict):
                content += "Archive Information:\n"
                content += "-" * 60 + "\n"
                if "id" in arch:
                    content += f"ID: {arch['id']}\n"
                if "name" in arch:
                    content += f"Name: {arch['name']}\n"
                if "start" in arch:
                    content += f"Start Time: {arch['start']}\n"
                if "time" in arch:
                    content += f"End Time: {arch['time']}\n"
                if "duration" in arch:
                    content += f"Duration: {arch['duration']} seconds\n"
                content += "\n"
        
        if "cache" in archive_info:
            cache = archive_info["cache"]
            if isinstance(cache, dict):
                content += "Cache Information:\n"
                content += "-" * 60 + "\n"
                if "stats" in cache:
                    stats = cache["stats"]
                    if isinstance(stats, dict):
                        if "total_chunks" in stats:
                            content += f"Total Chunks: {stats['total_chunks']:,}\n"
                        if "total_csize" in stats:
                            content += f"Total Compressed Size: {format_size(stats['total_csize'])}\n"
                        if "total_size" in stats:
                            content += f"Total Size: {format_size(stats['total_size'])}\n"
                        if "total_unique_chunks" in stats:
                            content += f"Unique Chunks: {stats['total_unique_chunks']:,}\n"
                content += "\n"
        
        if "archives" in archive_info:
            archives = archive_info["archives"]
            if isinstance(archives, list) and len(archives) > 0:
                content += f"Archives in Repository: {len(archives)}\n"
                content += "-" * 60 + "\n\n"
        
        if "repository" in archive_info:
            repo = archive_info["repository"]
            if isinstance(repo, dict):
                content += "Repository Information:\n"
                content += "-" * 60 + "\n"
                if "id" in repo:
                    content += f"Repository ID: {repo['id']}\n"
                if "last_modified" in repo:
                    content += f"Last Modified: {repo['last_modified']}\n"
                if "location" in repo:
                    content += f"Location: {repo['location']}\n"
                content += "\n"
        
        # Add full JSON at the end for reference
        import json
        try:
            formatted_json = json.dumps(archive_info, indent=2, sort_keys=True, ensure_ascii=False)
            content += "Full JSON Output:\n"
            content += "-" * 60 + "\n"
            content += formatted_json
        except (TypeError, ValueError):
            content += "Full Data:\n"
            content += "-" * 60 + "\n"
            content += str(archive_info)
        
        return content
    
    def on_menu_list_selection_changed(self, event) -> None:
        """Handle selection change in archive list - update right panel on highlight."""
        from ..utils.logging import print_info
        try:
            # Get the selected item label from the event
            selected_item = event.label
            if self.debug:
                print_info(f"[DEBUG] Selection changed to: {selected_item}")
                if self.debug_log_path:
                    from ..utils.logging import write_debug_log
                    write_debug_log(self.debug_log_path, f"Selection changed to: {selected_item}\n")
            
            # Get archive data from our mapping
            if hasattr(self, '_archives_data') and self._archives_data:
                if self.debug:
                    print_info(f"[DEBUG] _archives_data has {len(self._archives_data)} entries")
                    print_info(f"[DEBUG] Looking for: {selected_item}")
                    print_info(f"[DEBUG] Available keys: {list(self._archives_data.keys())[:3]}")
                
                if selected_item in self._archives_data:
                    self.selected_archive = self._archives_data[selected_item]
                    if self.debug:
                        print_info(f"[DEBUG] Found archive: {self.selected_archive.get('name', 'Unknown')}")
                    # Don't update panel on highlight - only update when Enter is pressed
                else:
                    if self.debug:
                        print_info(f"[DEBUG] Selected item '{selected_item}' not found in _archives_data")
            else:
                if self.debug:
                    print_info(f"[DEBUG] _archives_data is empty or doesn't exist")
        except Exception as e:
            # Log error for debugging
            import traceback
            from ..utils.logging import print_error
            print_error(f"Error in on_menu_list_selection_changed: {e}")
            if self.debug and self.debug_log_path:
                from ..utils.logging import write_debug_log
                write_debug_log(self.debug_log_path, f"Error in on_menu_list_selection_changed: {e}\n{traceback.format_exc()}\n")
    
    def on_menu_list_menu_selected(self, event) -> None:
        """Handle archive selection from menu (Enter key) - show detailed info."""
        from ..utils.logging import print_info
        try:
            # Get the selected item label from the event
            selected_item = event.label
            if self.debug:
                print_info(f"[DEBUG] Menu selected: {selected_item}")
                if self.debug_log_path:
                    from ..utils.logging import write_debug_log
                    write_debug_log(self.debug_log_path, f"Menu selected: {selected_item}\n")
            
            # Get archive data from our mapping
            if hasattr(self, '_archives_data') and self._archives_data:
                if self.debug:
                    print_info(f"[DEBUG] _archives_data has {len(self._archives_data)} entries")
                    print_info(f"[DEBUG] Looking for: {selected_item}")
                
                if selected_item in self._archives_data:
                    self.selected_archive = self._archives_data[selected_item]
                    # Notify user
                    archive_name = self.selected_archive.get("name", self.selected_archive.get("archive", "Unknown"))
                    self.notify(f"Showing details for: {archive_name}", severity="information")
                    if self.debug:
                        print_info(f"[DEBUG] Found archive: {archive_name}, updating details panel")
                    # Update right panel with selected archive details
                    self.update_details_panel()
                else:
                    if self.debug:
                        print_info(f"[DEBUG] Selected item '{selected_item}' not found in _archives_data")
                    self.notify(f"Archive '{selected_item}' not found", severity="warning")
            else:
                if self.debug:
                    print_info(f"[DEBUG] _archives_data is empty or doesn't exist")
                self.notify("No archive data available", severity="warning")
        except Exception as e:
            # Log error for debugging
            import traceback
            from ..utils.logging import print_error
            print_error(f"Error in on_menu_list_menu_selected: {e}\n{traceback.format_exc()}")
            if self.debug and self.debug_log_path:
                from ..utils.logging import write_debug_log
                write_debug_log(self.debug_log_path, f"Error in on_menu_list_menu_selected: {e}\n{traceback.format_exc()}\n")
    
    def action_refresh(self):
        """Refresh archive details."""
        self.notify("Refreshing archive details... This may take a minute.", severity="information")
        self.load_archive_details()
    
    def action_cancel(self):
        """Close the details screen."""
        self.dismiss(False)


"""Textual TUI application for BorgShell."""

from datetime import datetime
from typing import Optional

from textual.app import App, ComposeResult
from textual.screen import Screen
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Static, Label, Input
from rich.text import Text
from textual.binding import Binding
from textual.widget import Widget
from textual.message import Message
from textual.events import Key

from .. import __version__
from ..core.host_id import get_host_id
from ..core.borg import check_borg_version
from ..core.repo_info import get_archive_summary, borg_info
from ..core.state import check_last_backup
from ..config.loader import load_archive_config, list_config_files, load_config, save_config, get_config_path
from ..config.descriptions import get_main_config_description, get_archive_config_description
from ..utils.logging import print_info, print_error
from ..utils.formatting import format_datetime


class InfoPanel(Static):
    """Info display panel for right side."""
    
    def update_content(self, content: str):
        """Update panel content."""
        self.update(content)


class MenuItem(Static):
    """A single menu item that can be selected."""
    
    def __init__(self, label: str, disabled: bool = False, *args, **kwargs):
        super().__init__(label, *args, **kwargs)
        self.label = label
        self.disabled = disabled
        if disabled:
            self.add_class("disabled")
    
    def on_click(self):
        """Handle click on menu item."""
        if not self.disabled:
            self.post_message(self.MenuSelected(self.label))
    
    class MenuSelected(Message):
        """Message sent when menu item is selected."""
        def __init__(self, label: str):
            super().__init__()
            self.label = label


class MenuList(Widget):
    """A selectable menu list widget."""
    
    BINDINGS = [
        Binding("up", "cursor_up", "Move Up", show=False),
        Binding("down", "cursor_down", "Move Down", show=False),
        Binding("arrow_up", "cursor_up", "Move Up", show=False),
        Binding("arrow_down", "cursor_down", "Move Down", show=False),
        Binding("enter", "select", "Select", show=False),
        Binding("k", "cursor_up", "Move Up", show=False),
        Binding("j", "cursor_down", "Move Down", show=False),
    ]
    
    def __init__(self, items: list[str], separator_index: Optional[int] = None, disabled_items: Optional[list[str]] = None, *args, **kwargs):
        # Extract separator_index from kwargs if passed as keyword
        if 'separator_index' in kwargs:
            separator_index = kwargs.pop('separator_index')
        if 'disabled_items' in kwargs:
            disabled_items = kwargs.pop('disabled_items')
        super().__init__(*args, **kwargs)
        self.items = items
        self.selected_index = 0
        self.menu_items: list[MenuItem] = []
        self.separator_index = separator_index
        self.disabled_items = disabled_items or []
    
    def set_items(self, items: list[str]):
        """Update the menu items and recompose."""
        self.items = items
        # Clear existing menu items and separators
        for child in list(self.children):
            child.remove()
        self.menu_items = []
        
        # Recreate menu items
        for i, item in enumerate(self.items):
            is_disabled = item in self.disabled_items
            menu_item = MenuItem(item, disabled=is_disabled, classes="menu-item")
            menu_item.can_focus = False
            self.menu_items.append(menu_item)
            self.mount(menu_item)
            
            # Add separator after specified index
            if self.separator_index is not None and i == self.separator_index - 1:
                from rich.text import Text
                separator_text = Text("Discovered Archives", style="bold")
                separator = Static(separator_text, classes="separator")
                self.mount(separator)
        
        # Reset selection and update display
        if self.menu_items:
            self.selected_index = 0
            # Ensure we select an enabled item
            if self.menu_items and self.menu_items[0].disabled:
                for i, item in enumerate(self.menu_items):
                    if not item.disabled:
                        self.selected_index = i
                        break
            self._update_selection()
        
        # Force a refresh to ensure items are visible
        self.refresh()
        # Also try calling query to ensure widgets are mounted
        try:
            self.query(".menu-item")
        except Exception:
            pass
    
    def compose(self) -> ComposeResult:
        """Create menu items."""
        for i, item in enumerate(self.items):
            is_disabled = item in self.disabled_items
            menu_item = MenuItem(item, disabled=is_disabled, classes="menu-item")
            menu_item.can_focus = False
            self.menu_items.append(menu_item)
            yield menu_item
            
            # Add separator after specified index
            if self.separator_index is not None and i == self.separator_index - 1:
                # Use a visible separator line with text
                separator_text = Text("Discovered Archives", style="bold")
                separator = Static(separator_text, classes="separator")
                yield separator
    
    def on_mount(self) -> None:
        """Called when widget is mounted."""
        self.can_focus = True
        # Ensure we start on an enabled item
        if self.menu_items:
            # If current selection is disabled, find first enabled item
            if self.selected_index < len(self.menu_items) and self.menu_items[self.selected_index].disabled:
                for i in range(len(self.menu_items)):
                    if not self.menu_items[i].disabled:
                        self.selected_index = i
                        break
        self._update_selection()
    
    def on_key(self, event: Key) -> None:
        """Handle key events."""
        key = event.key
        if key in ("up", "arrow_up", "k"):
            self.action_cursor_up()
            event.prevent_default()
            event.stop()
        elif key in ("down", "arrow_down", "j"):
            self.action_cursor_down()
            event.prevent_default()
            event.stop()
        elif key == "enter":
            self.action_select()
            event.prevent_default()
            event.stop()
    
    def _update_selection(self):
        """Update visual selection."""
        for i, item in enumerate(self.menu_items):
            if i == self.selected_index:
                item.add_class("selected")
            else:
                item.remove_class("selected")
        # Scroll selected item into view if needed
        if self.menu_items and 0 <= self.selected_index < len(self.menu_items):
            self.menu_items[self.selected_index].scroll_visible()
    
    def action_cursor_up(self):
        """Move selection up, skipping disabled items."""
        if self.selected_index > 0:
            self.selected_index -= 1
            # Skip disabled items going up
            while self.selected_index >= 0 and self.menu_items and self.menu_items[self.selected_index].disabled:
                if self.selected_index > 0:
                    self.selected_index -= 1
                else:
                    # Can't go further up, find first enabled item from top
                    for i in range(len(self.menu_items)):
                        if not self.menu_items[i].disabled:
                            self.selected_index = i
                            break
                    break
            self._update_selection()
            self._notify_selection_change()
    
    def action_cursor_down(self):
        """Move selection down, skipping disabled items."""
        if self.selected_index < len(self.items) - 1:
            self.selected_index += 1
            # Skip disabled items going down
            while self.selected_index < len(self.menu_items) and self.menu_items[self.selected_index].disabled:
                if self.selected_index < len(self.items) - 1:
                    self.selected_index += 1
                else:
                    # Can't go further down, find last enabled item from bottom
                    for i in range(len(self.menu_items) - 1, -1, -1):
                        if not self.menu_items[i].disabled:
                            self.selected_index = i
                            break
                    break
            self._update_selection()
            self._notify_selection_change()
    
    def action_select(self):
        """Select current item."""
        if 0 <= self.selected_index < len(self.items):
            item = self.items[self.selected_index]
            self.post_message(self.MenuSelected(item))
    
    def _notify_selection_change(self):
        """Notify parent of selection change."""
        if 0 <= self.selected_index < len(self.items):
            item = self.items[self.selected_index]
            self.post_message(self.SelectionChanged(item))
    
    class MenuSelected(Message):
        """Message sent when menu item is selected."""
        def __init__(self, label: str):
            super().__init__()
            self.label = label
    
    class SelectionChanged(Message):
        """Message sent when selection changes."""
        def __init__(self, label: str):
            super().__init__()
            self.label = label


class ConfigFileBrowser(Screen):
    """Screen for browsing and selecting archive config files."""
    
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
    
    .file-list-panel {
        width: 40%;
        border: solid $primary;
        background: $panel;
    }
    
    .separator {
        height: 1;
        border-top: solid $primary;
        margin: 1 0;
        padding: 0 1;
        background: $panel;
        width: 100%;
        min-height: 1;
        text-align: left;
        color: $primary;
        text-style: bold;
        content-align: left middle;
    }
    
    Static.separator {
        height: auto;
        min-height: 1;
    }
    
    .file-list-panel .menu-item {
        padding: 0 1;
        margin: 0;
        height: 1;
    }
    
    .file-details-panel {
        width: 60%;
        border: solid $primary;
        background: $panel;
        padding: 1;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
    ]
    
    def __init__(self, parent_app: Optional['BorgShellApp'] = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.parent_app = parent_app
        self.configs = list_config_files()
        self.selected_config = None
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
    
    def compose(self) -> ComposeResult:
        """Create the file browser UI."""
        # Header
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nSelect Archive Config\n"
        yield Static(header_text, id="browser-header", classes="header")
        
        # Main content
        with Horizontal():
            with Vertical(classes="file-list-panel"):
                # Create menu items: "Create New Archive" first, then config files
                menu_items = ["Create New Archive"]
                menu_items.extend([config['name'] for config in self.configs])
                yield MenuList(menu_items, id="config-file-list", separator_index=1)
            with Vertical(classes="file-details-panel"):
                yield InfoPanel(id="config-details-panel")
        
        # Footer
        yield Static("Use arrow keys to navigate, Enter to select, Esc to cancel", id="browser-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        menu_list = self.query_one("#config-file-list", MenuList)
        menu_list.focus()
        self.update_header()
        self.update_details()
        self.update_footer()
        # Update header every minute to refresh time
        self.set_interval(60, self.update_header)
        
        # Show message if no configs found
        if not self.configs:
            self.notify("No valid archive configurations found. Use 'Create New Archive' to create one.", severity="information")
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#browser-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += "Select Archive Config\n"
            
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def on_menu_list_selection_changed(self, event: MenuList.SelectionChanged) -> None:
        """Handle selection change in file list."""
        self.update_details()
        self.update_footer()
    
    def on_menu_list_menu_selected(self, event: MenuList.MenuSelected) -> None:
        """Handle file selection."""
        selected_name = event.label
        
        if selected_name == "Create New Archive":
            # Start the create new archive flow
            from .create_archive_screen import (
                CreateArchiveScreen, ArchiveNameInputScreen,
                ArchiveDescriptionInputScreen, ArchivePassphraseInputScreen,
                ArchiveRepoNameInputScreen, ArchiveTargetInputScreen
            )
            from ..config.loader import get_default_archive_config, save_archive_config, get_archive_config_path, load_archive_config
            from .archive_config_screen import ArchiveConfigScreen
            
            def on_repo_type_selected(repo_type: Optional[str]):
                """Handle repository type selection."""
                if repo_type is None:
                    # User cancelled
                    return
                
                # Show archive name input screen
                name_screen = ArchiveNameInputScreen(repo_type=repo_type)
                
                def on_archive_name_entered(archive_name: Optional[str]):
                    """Handle archive name entry."""
                    if archive_name is None:
                        # User cancelled
                        return
                    
                    # Show description input screen
                    desc_screen = ArchiveDescriptionInputScreen(archive_name=archive_name)
                    
                    def on_description_entered(description: Optional[str]):
                        """Handle description entry."""
                        if description is None:
                            # User cancelled
                            return
                        
                        # Show passphrase input screen
                        passphrase_screen = ArchivePassphraseInputScreen(archive_name=archive_name)
                        
                        def on_passphrase_entered(passphrase: Optional[str]):
                            """Handle passphrase entry."""
                            if passphrase is None:
                                # User cancelled
                                return
                            
                            # Show repository name input screen
                            repo_name_screen = ArchiveRepoNameInputScreen(archive_name=archive_name)
                            
                            def on_repo_name_entered(repo_name: Optional[str]):
                                """Handle repository name entry."""
                                if repo_name is None:
                                    # User cancelled
                                    return
                                
                                # Show target path input screen
                                target_screen = ArchiveTargetInputScreen(repo_type=repo_type, archive_name=archive_name)
                                
                                def on_target_entered(target: Optional[str]):
                                    """Handle target path entry."""
                                    if target is None:
                                        # User cancelled
                                        return
                                    
                                    # Create default config
                                    config = get_default_archive_config()
                                    config["BORGARCHIVE_NAME"] = archive_name
                                    config["BORGARCHIVE_DESCRIPTION"] = description
                                    config["BORGARCHIVE_PASSPHRASE"] = passphrase
                                    config["BORGARCHIVE_TARGET"] = target
                                    config["BORGARCHIVE_REPO"] = repo_name
                                    
                                    # Save config file
                                    config_path = get_archive_config_path(archive_name)
                                    if save_archive_config(config, config_path):
                                        self.notify(f"Archive config '{archive_name}' created successfully", severity="success")
                                        # Load the config and open archive config screen for editing
                                        loaded_config = load_archive_config(str(config_path))
                                        if loaded_config:
                                            # Open archive config screen for editing
                                            archive_screen = ArchiveConfigScreen(loaded_config)
                                            
                                            def on_config_saved(saved_config: Optional[dict]):
                                                """Handle config save result."""
                                                if saved_config:
                                                    # Update parent app's archive config if it exists
                                                    if self.parent_app:
                                                        self.parent_app.archive_config = saved_config
                                                        self.parent_app.update_header()
                                                        self.parent_app.update_info_panel()
                                                        self.parent_app._update_menu_disabled_state()
                                                        self.parent_app.notify("Archive configuration saved", severity="success")
                                            
                                            # Push archive config screen
                                            self.app.push_screen(archive_screen, callback=on_config_saved)
                                            # Dismiss the browser after a short delay to avoid async issues
                                            def dismiss_browser():
                                                self.dismiss(None)
                                            self.set_timer(0.1, dismiss_browser)
                                        else:
                                            self.notify("Failed to load created archive config", severity="error")
                                    else:
                                        self.notify(f"Failed to create archive config '{archive_name}'", severity="error")
                                
                                self.app.push_screen(target_screen, callback=on_target_entered)
                            
                            self.app.push_screen(repo_name_screen, callback=on_repo_name_entered)
                        
                        self.app.push_screen(passphrase_screen, callback=on_passphrase_entered)
                    
                    self.app.push_screen(desc_screen, callback=on_description_entered)
                
                self.app.push_screen(name_screen, callback=on_archive_name_entered)
            
            # Show repository type selection screen
            repo_type_screen = CreateArchiveScreen()
            self.app.push_screen(repo_type_screen, callback=on_repo_type_selected)
        else:
            # Find the selected config
            for config in self.configs:
                if config['name'] == selected_name:
                    self.dismiss(config['path'])
                    break
    
    def update_details(self):
        """Update details panel with selected config info."""
        details_panel = self.query_one("#config-details-panel", InfoPanel)
        menu_list = self.query_one("#config-file-list", MenuList)
        
        if menu_list.selected_index == 0:
            # "Create New Archive" selected
            content = "Create New Archive\n"
            content += "=" * 50 + "\n\n"
            content += "Create a new archive configuration.\n\n"
            content += "This feature will be implemented in a future version."
        elif 0 < menu_list.selected_index <= len(self.configs):
            # Config file selected
            config = self.configs[menu_list.selected_index - 1]
            config_data = config.get('config', {})
            
            content = f"Archive: {config['name']}\n"
            content += "=" * 50 + "\n\n"
            content += f"Description: {config.get('description', 'N/A')}\n"
            content += f"Path: {config['path']}\n"
            content += f"Version: {config_data.get('BORGSHELL_VERSION', 'N/A')}\n\n"
            
            # Target and repository
            content += "Repository:\n"
            content += f"  Target: {config_data.get('BORGARCHIVE_TARGET', 'N/A')}\n"
            content += f"  Repo: {config_data.get('BORGARCHIVE_REPO', 'N/A')}\n\n"
            
            # File counts
            files_config = config_data.get('BORGARCHIVE_FILES', {})
            include_list = files_config.get('INCLUDE', [])
            exclude_list = files_config.get('EXCLUDE', [])
            content += "Files:\n"
            content += f"  Included: {len(include_list)} path(s)\n"
            content += f"  Excluded: {len(exclude_list)} pattern(s)\n\n"
            
            # Retention settings
            retention = config_data.get('BORGARCHIVE_RETENTION', {})
            if retention:
                content += "Retention Policy:\n"
                if 'keep_last' in retention:
                    content += f"  Keep Last: {retention['keep_last']}\n"
                if 'keep_daily' in retention:
                    content += f"  Keep Daily: {retention['keep_daily']}\n"
                if 'keep_weekly' in retention:
                    content += f"  Keep Weekly: {retention['keep_weekly']}\n"
                if 'keep_monthly' in retention:
                    content += f"  Keep Monthly: {retention['keep_monthly']}\n"
                if 'keep_yearly' in retention:
                    content += f"  Keep Yearly: {retention['keep_yearly']}\n"
        else:
            content = "No selection"
        
        details_panel.update_content(content)
    
    def update_footer(self):
        """Update footer with current selection description."""
        try:
            footer = self.query_one("#browser-footer", Static)
            menu_list = self.query_one("#config-file-list", MenuList)
            
            if menu_list.selected_index == 0:
                footer_text = "Create a new archive configuration"
            elif 0 < menu_list.selected_index <= len(self.configs):
                config = self.configs[menu_list.selected_index - 1]
                footer_text = f"Load: {config.get('description', config['name'])}"
            else:
                footer_text = "Use arrow keys to navigate, Enter to select, Esc to cancel"
            
            footer.update(footer_text, layout=True)
            footer.refresh()
        except Exception:
            pass
    
    def action_cancel(self):
        """Cancel file selection."""
        self.dismiss(None)


class SettingsScreen(Screen):
    """Screen for editing BorgShell main config settings."""
    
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
    
    .settings-menu-panel {
        width: 40%;
        border: solid $primary;
        background: $panel;
    }
    
    .settings-details-panel {
        width: 60%;
        border: solid $primary;
        background: $panel;
        padding: 1;
    }
    
    .settings-menu-panel .menu-item {
        padding: 0 1;
        margin: 0;
        height: 1;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
    ]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        from ..config.loader import load_config, get_loaded_config_path
        self.config = load_config()
        # Use the actual path that was loaded (respects --config argument)
        self.config_path = get_loaded_config_path()
        self.original_config = self.config.copy()  # Track original for change detection
        self.setting_keys = self._get_setting_keys()
        self.current_setting = None
        self.input_widgets = {}  # Store input widgets by key path
        self.has_unsaved_changes = False  # Track if changes have been made
        self.showing_exit_confirmation = False  # Track if showing exit confirmation
    
    def _get_setting_keys(self) -> list[str]:
        """Get list of top-level setting keys."""
        from ..config.loader import get_setting_keys
        return get_setting_keys(self.config, exclude_keys=["BORGSHELL_VERSION"])
    
    def compose(self) -> ComposeResult:
        """Create the settings UI."""
        # Header - will be updated in on_mount with full path
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nSettings\n"
        yield Static(header_text, id="settings-header", classes="header")
        
        # Main content
        with Horizontal():
            with Vertical(classes="settings-menu-panel"):
                # Menu list - will be updated based on state
                yield MenuList([], id="settings-menu-list")
            with Vertical(classes="settings-details-panel"):
                yield InfoPanel(id="settings-details-panel")
        
        # Footer
        yield Static("Use arrow keys to navigate, Enter to edit, Esc to cancel", id="settings-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        self._update_menu_list()  # Initialize menu list
        menu_list = self.query_one("#settings-menu-list", MenuList)
        menu_list.focus()
        self.update_details()  # Show initial details
        # Update header every minute
        self.set_interval(60, self.update_header)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#settings-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Settings - Config: {self.config_path}\n"
            
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def on_menu_list_selection_changed(self, event: MenuList.SelectionChanged) -> None:
        """Handle menu selection change."""
        self.update_details()
        self.update_footer()
    
    def _update_menu_list(self):
        """Update the menu list based on current state."""
        menu_list = self.query_one("#settings-menu-list", MenuList)
        
        if self.showing_exit_confirmation:
            # Show exit confirmation options
            confirmation_items = [
                "⚠️  Unsaved Changes!",
                "Save & Exit",
                "Discard & Exit",
                "Cancel (Stay in Settings)"
            ]
            menu_list.items = confirmation_items
            menu_list.selected_index = 1  # Start on "Save & Exit"
        else:
            # Show normal settings menu
            menu_items = self.setting_keys + ["Save All Settings"]
            menu_list.items = menu_items
            menu_list.selected_index = 0
        
        # Rebuild menu items
        menu_list.menu_items.clear()
        for widget in menu_list.query(".menu-item"):
            widget.remove()
        
        # Rebuild the menu
        for i, item in enumerate(menu_list.items):
            menu_item = MenuItem(item, classes="menu-item")
            menu_item.can_focus = False
            menu_list.menu_items.append(menu_item)
            menu_list.mount(menu_item)
        
        menu_list._update_selection()
    
    def on_menu_list_menu_selected(self, event: MenuList.MenuSelected) -> None:
        """Handle menu item selection - edit the selected setting or save."""
        selected_key = event.label
        
        if self.showing_exit_confirmation:
            # Handle exit confirmation options
            if selected_key == "Save & Exit":
                if self.action_save():
                    # Save was successful, exit
                    self.dismiss(False)
            elif selected_key == "Discard & Exit":
                # Discard changes and exit
                self.dismiss(False)
            elif selected_key == "Cancel (Stay in Settings)":
                # Cancel exit, return to normal menu
                self.showing_exit_confirmation = False
                self._update_menu_list()
                self.update_details()
                self.update_footer()
        else:
            # Normal menu handling
            if selected_key == "Save All Settings":
                self.action_save()
            else:
                self._edit_setting(selected_key)
    
    def update_details(self):
        """Update details panel with selected setting info."""
        try:
            details_panel = self.query_one("#settings-details-panel", InfoPanel)
            menu_list = self.query_one("#settings-menu-list", MenuList)
            
            if self.showing_exit_confirmation:
                # Show exit confirmation details
                confirmation_items = [
                    "⚠️  Unsaved Changes!",
                    "Save & Exit",
                    "Discard & Exit",
                    "Cancel (Stay in Settings)"
                ]
                
                if 0 <= menu_list.selected_index < len(confirmation_items):
                    selected_key = confirmation_items[menu_list.selected_index]
                    
                    if selected_key == "⚠️  Unsaved Changes!":
                        content = "⚠️  Unsaved Changes!\n"
                        content += "=" * 50 + "\n\n"
                        content += "You have made changes to your settings\n"
                        content += "that have not been saved.\n\n"
                        content += "Choose an option:\n"
                        content += "  • Save & Exit - Save changes and exit\n"
                        content += "  • Discard & Exit - Discard changes and exit\n"
                        content += "  • Cancel - Stay in settings menu\n"
                    elif selected_key == "Save & Exit":
                        content = "Save & Exit\n"
                        content += "=" * 50 + "\n\n"
                        content += "This will save all your changes to:\n"
                        content += f"{self.config_path}\n\n"
                        content += "Then exit the settings menu."
                    elif selected_key == "Discard & Exit":
                        content = "Discard & Exit\n"
                        content += "=" * 50 + "\n\n"
                        content += "⚠️  WARNING: This will discard all\n"
                        content += "unsaved changes!\n\n"
                        content += "All modifications will be lost."
                    elif selected_key == "Cancel (Stay in Settings)":
                        content = "Cancel\n"
                        content += "=" * 50 + "\n\n"
                        content += "Return to the settings menu.\n"
                        content += "Your unsaved changes will remain.\n\n"
                        content += "You can save them later using\n"
                        content += "\"Save All Settings\"."
                    
                    details_panel.update_content(content)
                    return
            
            # Normal menu details
            menu_items = self.setting_keys + ["Save All Settings"]
            
            if 0 <= menu_list.selected_index < len(menu_items):
                selected_key = menu_items[menu_list.selected_index]
                
                if selected_key == "Save All Settings":
                    content = "Save All Settings\n"
                    content += "=" * 50 + "\n\n"
                    if self.has_unsaved_changes:
                        content += "You have unsaved changes.\n\n"
                        content += "Press Enter to save all settings to:\n"
                        content += f"{self.config_path}\n"
                    else:
                        content += "No changes to save.\n"
                    details_panel.update_content(content)
                    return
                
                value = self.config.get(selected_key)
                
                # Get description for this key
                description = get_main_config_description(selected_key)
                
                content = f"Setting: {selected_key}\n"
                content += "=" * 50 + "\n\n"
                
                if description:
                    content += f"Description: {description}\n\n"
                
                if isinstance(value, dict):
                    content += "Sub-items:\n"
                    for sub_key, sub_value in sorted(value.items()):
                        sub_desc = get_main_config_description(selected_key, sub_key)
                        if sub_desc:
                            content += f"  {sub_key}: {sub_value}\n"
                            content += f"    → {sub_desc}\n"
                        else:
                            content += f"  {sub_key}: {sub_value}\n"
                    content += "\nPress Enter to edit sub-items"
                elif isinstance(value, (list, tuple)):
                    content += f"Value: {value}\n"
                    content += f"Type: List with {len(value)} items\n"
                    content += "\nPress Enter to edit"
                else:
                    content += f"Value: {value}\n"
                    content += f"Type: {type(value).__name__}\n"
                    content += "\nPress Enter to edit"
            else:
                content = "No setting selected"
            
            details_panel.update_content(content)
        except Exception as e:
            # Silently fail if widgets aren't ready yet
            pass
    
    def update_footer(self):
        """Update footer with current selection description."""
        try:
            footer = self.query_one("#settings-footer", Static)
            menu_list = self.query_one("#settings-menu-list", MenuList)
            
            if self.showing_exit_confirmation:
                confirmation_items = [
                    "⚠️  Unsaved Changes!",
                    "Save & Exit",
                    "Discard & Exit",
                    "Cancel (Stay in Settings)"
                ]
                
                if 0 <= menu_list.selected_index < len(confirmation_items):
                    selected_key = confirmation_items[menu_list.selected_index]
                    if selected_key == "Save & Exit":
                        footer_text = "Save all changes and exit settings (Press Enter)"
                    elif selected_key == "Discard & Exit":
                        footer_text = "Discard all changes and exit settings (Press Enter)"
                    elif selected_key == "Cancel (Stay in Settings)":
                        footer_text = "Return to settings menu (Press Enter)"
                    else:
                        footer_text = "Select an option to proceed"
                else:
                    footer_text = "Use arrow keys to navigate, Enter to select"
            else:
                menu_items = self.setting_keys + ["Save All Settings"]
                
                if 0 <= menu_list.selected_index < len(menu_items):
                    selected_key = menu_items[menu_list.selected_index]
                    
                    if selected_key == "Save All Settings":
                        if self.has_unsaved_changes:
                            footer_text = "Save all settings to config file (Press Enter)"
                        else:
                            footer_text = "No changes to save"
                    elif isinstance(self.config.get(selected_key), dict):
                        footer_text = f"Edit {selected_key} sub-items (Press Enter)"
                    else:
                        footer_text = f"Edit {selected_key} (Press Enter)"
                else:
                    footer_text = "Use arrow keys to navigate, Enter to edit, Esc to cancel"
                
                if self.has_unsaved_changes and menu_items[menu_list.selected_index] != "Save All Settings":
                    footer_text += " | UNSAVED CHANGES"
            
            footer.update(footer_text, layout=True)
            footer.refresh()
        except Exception:
            pass
    
    def _edit_setting(self, key: str):
        """Edit a setting - show sub-menu for dicts, input for simple values."""
        try:
            value = self.config.get(key)
            
            if isinstance(value, dict):
                # Show sub-menu for dictionary settings
                self._edit_dict_setting(key, value)
            else:
                # Edit simple value
                self._edit_simple_setting(key, value)
        except Exception as e:
            self.notify(f"Error opening editor for {key}: {e}", severity="error")
            import traceback
            print(f"Traceback in _edit_setting: {traceback.format_exc()}")
    
    def _edit_simple_setting(self, key: str, current_value):
        """Edit a simple (non-dict) setting."""
        try:
            # Create a sub-screen for editing simple values
            sub_screen = SimpleSettingEditor(key, current_value, self.config)
            
            def on_simple_setting_saved(updated_value):
                """Handle simple setting save."""
                try:
                    if updated_value is not None:
                        # Try to preserve original type
                        if isinstance(current_value, int):
                            try:
                                self.config[key] = int(updated_value) if isinstance(updated_value, str) else updated_value
                            except (ValueError, TypeError):
                                self.notify(f"Invalid integer value for {key}", severity="error")
                                return
                        elif isinstance(current_value, bool):
                            if isinstance(updated_value, str):
                                self.config[key] = updated_value.lower() in ('true', '1', 'yes', 'on')
                            else:
                                self.config[key] = bool(updated_value)
                        else:
                            self.config[key] = updated_value
                        
                        self.has_unsaved_changes = True
                        self.update_details()
                        self.notify(f"Updated {key} (not saved yet)", severity="success")
                except Exception as e:
                    self.notify(f"Error updating {key}: {e}", severity="error")
            
            self.app.push_screen(sub_screen, callback=on_simple_setting_saved)
        except Exception as e:
            try:
                self.notify(f"Error opening editor for {key}: {e}", severity="error")
            except Exception:
                # If notify fails, just print
                import traceback
                print(f"Traceback in _edit_simple_setting: {traceback.format_exc()}")
    
    def _edit_dict_setting(self, key: str, value: dict):
        """Edit a dictionary setting with sub-items."""
        try:
            # Create a sub-screen for editing dict values
            sub_screen = DictSettingEditor(key, value, self.config)
            
            def on_sub_setting_saved(updated_value: Optional[dict]):
                """Handle sub-setting save."""
                try:
                    if updated_value is not None:
                        self.config[key] = updated_value
                        self.has_unsaved_changes = True
                        self.update_details()
                        self.notify(f"Updated {key} (not saved yet)", severity="success")
                except Exception as e:
                    self.notify(f"Error updating {key}: {e}", severity="error")
            
            self.app.push_screen(sub_screen, callback=on_sub_setting_saved)
        except Exception as e:
            try:
                self.notify(f"Error opening editor for {key}: {e}", severity="error")
            except Exception:
                # If notify fails, just print
                import traceback
                print(f"Traceback in _edit_dict_setting: {traceback.format_exc()}")
    
    def action_save(self):
        """Save all settings to config file."""
        try:
            from ..config.loader import save_config
            
            # Collect values from any input widgets
            # (For now, config is updated in-place when sub-settings are edited)
            
            # Ensure config_path is set
            if self.config_path is None:
                from ..config.loader import get_loaded_config_path
                self.config_path = get_loaded_config_path()
            
            # Save config to the same file that was loaded
            if save_config(self.config, str(self.config_path)):
                self.has_unsaved_changes = False
                self.original_config = self.config.copy()
                self.notify(f"Settings saved successfully to {self.config_path}", severity="success")
                self.update_details()  # Update to show "no changes" message
                self.update_footer()  # Update footer to remove unsaved indicator
                return True  # Return True to indicate save was successful
            else:
                self.notify(f"Failed to save settings to {self.config_path}", severity="error")
                return False  # Return False to indicate save failed
        except Exception as e:
            import traceback
            self.notify(f"Error saving settings: {e}", severity="error")
            print_error(f"Traceback: {traceback.format_exc()}")
            return False
    
    def action_cancel(self):
        """Cancel settings changes - show confirmation in menu if unsaved changes exist."""
        if self.has_unsaved_changes:
            # Show exit confirmation in left menu panel
            if not self.showing_exit_confirmation:
                self.showing_exit_confirmation = True
                self._update_menu_list()
                self.update_details()
                self.update_footer()
                # Focus the menu list
                menu_list = self.query_one("#settings-menu-list", MenuList)
                menu_list.focus()
            else:
                # Already showing confirmation, cancel it and return to normal menu
                self.showing_exit_confirmation = False
                self._update_menu_list()
                self.update_details()
                self.update_footer()
        else:
            # No unsaved changes, exit normally
            self.dismiss(False)


class DictSettingEditor(Screen):
    """Screen for editing dictionary setting sub-items."""
    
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
    
    .editor-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 1;
    }
    
    .setting-row {
        height: auto;
        min-height: 1;
        margin: 1 0;
    }
    
    .setting-label {
        width: 30%;
        padding: 0 1;
    }
    
    .setting-input {
        width: 40%;
        max-width: 40%;
    }
    
    Button {
        margin: 1;
        min-width: 10;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel (Discard Changes)", priority=True),
        Binding("enter", "save", "Save Changes", priority=True),
    ]
    
    def __init__(self, setting_key: str, setting_value: dict, parent_config: dict, is_archive_config: bool = False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setting_key = setting_key
        self.setting_value = setting_value.copy()  # Work with a copy
        self.parent_config = parent_config
        self.is_archive_config = is_archive_config
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
    
    def compose(self) -> ComposeResult:
        """Create the editor UI."""
        # Header
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nEdit: {self.setting_key}\n"
        yield Static(header_text, id="editor-header", classes="header")
        
        # Editor content
        with Vertical(classes="editor-panel"):
            yield Static(f"Editing: {self.setting_key}", classes="setting-label")
            yield Static("=" * 50)
            
            # Get description for this setting
            if self.is_archive_config:
                from ..config.descriptions import get_archive_config_description
                main_desc = get_archive_config_description(self.setting_key)
            else:
                from ..config.descriptions import get_main_config_description
                main_desc = get_main_config_description(self.setting_key)
            if main_desc:
                yield Static(f"Description: {main_desc}", classes="setting-label")
                yield Static("")
            
            # Create input for each sub-item
            for sub_key in sorted(self.setting_value.keys()):
                sub_value = self.setting_value[sub_key]
                if self.is_archive_config:
                    from ..config.descriptions import get_archive_config_description
                    sub_desc = get_archive_config_description(self.setting_key, sub_key)
                else:
                    from ..config.descriptions import get_main_config_description
                    sub_desc = get_main_config_description(self.setting_key, sub_key)
                with Horizontal(classes="setting-row"):
                    yield Static(f"{sub_key}:", classes="setting-label")
                    yield Input(
                        value=str(sub_value),
                        id=f"input-{sub_key}",
                        classes="setting-input"
                    )
                    if sub_desc:
                        yield Static(f"→ {sub_desc}", classes="setting-label")
            
            yield Static("")
            yield Static("Press 'Enter' to save, 'Esc' to cancel", classes="setting-label")
        
        # Footer
        yield Static("Press 'Enter' to save changes, 'Esc' to cancel (discard changes)", id="editor-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        # Focus first input
        try:
            first_input = self.query_one("Input", Input)
            first_input.focus()
        except Exception:
            pass
    
    def update_header(self):
        """Update header."""
        try:
            header = self.query_one("#editor-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Edit: {self.setting_key}\n"
            
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def action_save(self):
        """Save edited values."""
        try:
            # Collect values from inputs
            for sub_key in self.setting_value.keys():
                try:
                    input_widget = self.query_one(f"#input-{sub_key}", Input)
                    value_str = input_widget.value
                    
                    # Try to convert to original type
                    original_value = self.setting_value[sub_key]
                    if isinstance(original_value, bool):
                        self.setting_value[sub_key] = value_str.lower() in ('true', '1', 'yes', 'on')
                    elif isinstance(original_value, int):
                        try:
                            self.setting_value[sub_key] = int(value_str)
                        except ValueError:
                            self.notify(f"Invalid integer for {sub_key}", severity="error")
                            return
                    elif original_value is None:
                        self.setting_value[sub_key] = None if value_str.lower() in ('null', 'none', '') else value_str
                    else:
                        self.setting_value[sub_key] = value_str
                except Exception as e:
                    self.notify(f"Error reading input for {sub_key}: {e}", severity="error")
                    return
            
            # Return updated value
            self.dismiss(self.setting_value)
        except Exception as e:
            self.notify(f"Error saving: {e}", severity="error")
    
    
    def action_cancel(self):
        """Cancel editing - discard changes."""
        self.dismiss(None)


class SimpleSettingEditor(Screen):
    """Screen for editing simple (non-dict) setting values."""
    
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
    
    .editor-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 1;
    }
    
    .setting-row {
        height: auto;
        min-height: 1;
        margin: 1 0;
    }
    
    .setting-label {
        width: 30%;
        padding: 0 1;
    }
    
    .setting-input {
        width: 40%;
        max-width: 40%;
    }
    
    Button {
        margin: 1;
        min-width: 10;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel (Discard Changes)", priority=True),
        Binding("enter", "save", "Save Changes", priority=True),
    ]
    
    def __init__(self, setting_key: str, setting_value, parent_config: dict, is_archive_config: bool = False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setting_key = setting_key
        self.setting_value = setting_value
        self.parent_config = parent_config
        self.is_archive_config = is_archive_config
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
    
    def compose(self) -> ComposeResult:
        """Create the editor UI."""
        # Header
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nEdit: {self.setting_key}\n"
        yield Static(header_text, id="editor-header", classes="header")
        
        # Editor content
        with Vertical(classes="editor-panel"):
            yield Static(f"Editing: {self.setting_key}", classes="setting-label")
            yield Static("=" * 50)
            
            # Get description for this setting
            if self.is_archive_config:
                from ..config.descriptions import get_archive_config_description
                description = get_archive_config_description(self.setting_key)
            else:
                from ..config.descriptions import get_main_config_description
                description = get_main_config_description(self.setting_key)
            if description:
                yield Static(f"Description: {description}", classes="setting-label")
                yield Static("")
            
            with Horizontal(classes="setting-row"):
                yield Static(f"Value ({type(self.setting_value).__name__}):", classes="setting-label")
                yield Input(
                    value=str(self.setting_value),
                    id="setting-value",
                    classes="setting-input"
                )
            
            yield Static("")
            yield Static("Press 'Enter' to save, 'Esc' to cancel", classes="setting-label")
        
        # Footer
        yield Static("Press 'Enter' to save changes, 'Esc' to cancel (discard changes)", id="editor-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        # Focus input
        try:
            input_widget = self.query_one("#setting-value", Input)
            input_widget.focus()
        except Exception:
            pass
    
    def update_header(self):
        """Update header."""
        try:
            header = self.query_one("#editor-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Edit: {self.setting_key}\n"
            
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def action_save(self):
        """Save edited value and return to settings menu."""
        try:
            input_widget = self.query_one("#setting-value", Input)
            value_str = input_widget.value
            
            # Convert to original type
            if isinstance(self.setting_value, bool):
                new_value = value_str.lower() in ('true', '1', 'yes', 'on')
            elif isinstance(self.setting_value, int):
                try:
                    new_value = int(value_str)
                except ValueError:
                    self.notify(f"Invalid integer value", severity="error")
                    return
            elif self.setting_value is None:
                new_value = None if value_str.lower() in ('null', 'none', '') else value_str
            else:
                new_value = value_str
            
            # Return updated value
            self.dismiss(new_value)
        except Exception as e:
            self.notify(f"Error saving: {e}", severity="error")
    
    def action_cancel(self):
        """Cancel editing - discard changes."""
        self.dismiss(None)


class BorgShellApp(App):
    """Main BorgShell TUI application."""
    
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
    
    .menu-panel {
        width: 40%;
        border: solid $primary;
        background: $panel;
    }
    
    .info-panel {
        width: 60%;
        border: solid $primary;
        background: $panel;
    }
    
    MenuList {
        background: $panel;
        width: 100%;
    }
    
    .menu-item {
        padding: 0 1;
        margin: 0;
        width: 100%;
        height: 1;
    }
    
    .menu-item.selected {
        background: $primary;
        color: $text;
        text-style: bold;
    }
    
    .menu-item.disabled {
        color: $text-muted;
        text-style: italic;
        opacity: 0.5;
    }
    
    .menu-item.disabled.selected {
        background: $surface;
        color: $text-muted;
        opacity: 0.6;
    }
    
    Button {
        width: 100%;
        margin: 1;
    }
    """
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("escape", "quit", "Quit"),
        Binding("up", "menu_up", "Menu Up", show=False),
        Binding("down", "menu_down", "Menu Down", show=False),
        Binding("arrow_up", "menu_up", "Menu Up", show=False),
        Binding("arrow_down", "menu_down", "Menu Down", show=False),
        Binding("k", "menu_up", "Menu Up", show=False),
        Binding("j", "menu_down", "Menu Down", show=False),
        Binding("enter", "menu_select", "Menu Select", show=False),
    ]
    
    @property
    def debug(self):
        """Override Textual's read-only debug property to return our _borg_debug."""
        return getattr(self, '_borg_debug', False)
    
    @debug.setter
    def debug(self, value: bool):
        """Allow setting debug (stores in _borg_debug to avoid conflicts)."""
        self._borg_debug = value
    
    def __init__(self, archive_config: Optional[dict] = None, debug: bool = False):
        """Initialize the application.
        
        Args:
            archive_config: Optional archive config to load.
            debug: If True, enable debug mode for borg commands.
        """
        # Don't pass debug to super().__init__() - Textual App has its own debug property
        super().__init__()
        self.archive_config = archive_config
        self._borg_debug = debug  # Use _borg_debug to avoid conflict with Textual's debug property
        # Store the original debug value from Textual (it's read-only, so we can't change it)
        # But we can override the property if needed
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.last_backup_time = None
        self.repo_status = None
        self.menu_items = [
            "Load Archive Config",
            "Configure Current Archive",
            "Archive Details",
            "Run Backup",
            "Run Verify",
            "Run Cleanup/Maint",
            "Run Restore",
            "Settings",
            "Exit"
        ]
        self.menu_descriptions = {
            "Load Archive Config": "Select archive configuration from available configs",
            "Configure Current Archive": "Configure settings for the current archive",
            "Archive Details": "View details of currently configured archive",
            "Run Backup": "Execute backup for currently configured archive",
            "Run Verify": "Run borg backup checks and verification",
            "Run Cleanup/Maint": "Run borg tools to cleanup, compact, and prune",
            "Run Restore": "Open archive restore options",
            "Settings": "Configure BorgShell application settings",
            "Exit": "Quit BorgShell"
        }
        self.current_selection = 0
    
    def compose(self) -> ComposeResult:
        """Create child widgets for the app."""
        # Use Static widget for header - initialize with basic info
        initial_header = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nActive: None\n"
        yield Static(initial_header, id="header-widget", classes="header")
        with Horizontal():
            with Vertical(classes="menu-panel"):
                # Create menu using MenuList widget
                # Disable items that require an archive config if none is loaded
                disabled_items = self._get_disabled_menu_items()
                yield MenuList(
                    self.menu_items,
                    id="menu-list",
                    disabled_items=disabled_items
                )
            with Vertical(classes="info-panel"):
                yield InfoPanel(id="info-panel")
        yield Static("Ready", id="footer-widget", classes="footer")
    
    def on_mount(self) -> None:
        """Called when app starts."""
        # Update UI immediately
        self.update_header()
        self.update_info_panel()
        self.update_footer()
        # Focus the menu list after UI is initialized
        self.set_timer(0.2, self._focus_menu)
        # Update header every minute to refresh time
        self.set_interval(60, self.update_header)
    
    def _initialize_ui(self):
        """Initialize UI components."""
        self.update_header()
        self.update_info_panel()
        self.update_footer()
        # Load repository info if archive config is available
        if self.archive_config:
            self.load_repo_info()
    
    def _get_disabled_menu_items(self) -> list[str]:
        """Get list of menu items that should be disabled."""
        disabled = []
        if not self.archive_config:
            # Disable items that require an archive config
            disabled = [
                "Configure Current Archive",
                "Archive Details",
                "Run Backup",
                "Run Verify",
                "Run Cleanup/Maint",
                "Run Restore"
            ]
        return disabled
    
    def _update_menu_disabled_state(self):
        """Update disabled state of menu items based on archive config."""
        menu_list = self.query_one("#menu-list", MenuList)
        disabled_items = self._get_disabled_menu_items()
        menu_list.disabled_items = disabled_items
        
        # Update each menu item's disabled state
        for menu_item in menu_list.menu_items:
            if menu_item.label in disabled_items:
                menu_item.disabled = True
                menu_item.add_class("disabled")
            else:
                menu_item.disabled = False
                menu_item.remove_class("disabled")
        
        # If current selection is disabled, move to first enabled item
        if menu_list.menu_items and 0 <= menu_list.selected_index < len(menu_list.menu_items):
            if menu_list.menu_items[menu_list.selected_index].disabled:
                # Find first enabled item
                for i, item in enumerate(menu_list.menu_items):
                    if not item.disabled:
                        menu_list.selected_index = i
                        menu_list._update_selection()
                        break
    
    def _ensure_enabled_selection(self):
        """Ensure the menu selection is on an enabled item."""
        try:
            menu_list = self.query_one("#menu-list", MenuList)
            if menu_list.menu_items and 0 <= menu_list.selected_index < len(menu_list.menu_items):
                if menu_list.menu_items[menu_list.selected_index].disabled:
                    # Find first enabled item
                    for i, item in enumerate(menu_list.menu_items):
                        if not item.disabled:
                            menu_list.selected_index = i
                            menu_list._update_selection()
                            break
        except Exception:
            pass
    
    def _focus_menu(self):
        """Focus the menu list."""
        menu_list = self.query_one("#menu-list", MenuList)
        menu_list.focus()
        # Also ensure the app can route keys to menu
        self.set_focus(menu_list)
    
    def action_menu_up(self):
        """Move menu selection up."""
        menu_list = self.query_one("#menu-list", MenuList)
        menu_list.action_cursor_up()
    
    def action_menu_down(self):
        """Move menu selection down."""
        menu_list = self.query_one("#menu-list", MenuList)
        menu_list.action_cursor_down()
    
    def action_menu_select(self):
        """Select menu item."""
        menu_list = self.query_one("#menu-list", MenuList)
        menu_list.action_select()
    
    def load_repo_info(self):
        """Load repository information in background."""
        if not self.archive_config:
            return
        
        repo_path = self.archive_config.get("BORGARCHIVE_REPO")
        passphrase = self.archive_config.get("BORGARCHIVE_PASSPHRASE")
        
        if not repo_path:
            return
        
        # Get last backup time
        archive_name = self.archive_config.get("BORGARCHIVE_NAME")
        found, last_backup = check_last_backup(archive_name=archive_name)
        if found:
            self.last_backup_time = last_backup
        
        # Try to get repo info (non-blocking, may fail if repo doesn't exist)
        try:
            success, info = borg_info(repo_path, passphrase, json_format=True)
            if success and info:
                self.repo_status = info
        except Exception:
            # Silently fail - repo might not exist yet
            pass
        
        # Update header with new info
        self.update_header()
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#header-widget", Static)
        except Exception as e:
            # Widget not ready yet, skip update
            # Try again after a short delay
            self.set_timer(0.1, self.update_header)
            return
        
        # Ensure we have a valid widget
        if not header:
            return
        
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        archive_name = "None"
        archive_desc = ""
        last_backup_str = ""
        
        if self.archive_config:
            archive_name = self.archive_config.get("BORGARCHIVE_NAME", "Unknown")
            archive_desc = self.archive_config.get("BORGARCHIVE_DESCRIPTION", "")
            
            # Add last backup time if available
            if self.last_backup_time:
                last_backup_str = f" | Last Backup: {format_datetime(self.last_backup_time)}"
            else:
                # Try to get it if we haven't yet
                try:
                    found, last_backup = check_last_backup(archive_name=archive_name)
                    if found:
                        self.last_backup_time = last_backup
                        last_backup_str = f" | Last Backup: {format_datetime(last_backup)}"
                except Exception:
                    pass
        
        # Build header text (4 lines as per plan)
        header_text = f"BorgShell v{__version__}    {now}\n"
        header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
        header_text += f"Active: {archive_name}"
        if archive_desc:
            header_text += f" - {archive_desc}"
        header_text += last_backup_str + "\n"
        
        # Add repository status if available
        if self.repo_status and "repository" in self.repo_status:
            repo = self.repo_status["repository"]
            if "id" in repo:
                repo_id = repo["id"][:16] + "..." if len(repo.get("id", "")) > 16 else repo.get("id", "")
                header_text += f"Repo: {repo_id}"
                if "last_modified" in repo:
                    try:
                        mod_time = datetime.fromtimestamp(repo['last_modified'])
                        header_text += f" | Modified: {format_datetime(mod_time)}"
                    except (ValueError, TypeError, KeyError):
                        pass
        
        # Update the Static widget's content - ensure it's visible
        if header_text.strip():
            # Update with markup disabled to show plain text
            header.update(header_text, layout=True)
            # Force a refresh
            header.refresh()
    
    def update_info_panel(self):
        """Update info panel with current selection details."""
        info_panel = self.query_one("#info-panel", InfoPanel)
        
        if self.archive_config:
            content = "Archive Details\n"
            content += "=" * 50 + "\n\n"
            content += f"Name: {self.archive_config.get('BORGARCHIVE_NAME', 'N/A')}\n"
            content += f"Description: {self.archive_config.get('BORGARCHIVE_DESCRIPTION', 'N/A')}\n"
            content += f"Target: {self.archive_config.get('BORGARCHIVE_TARGET', 'N/A')}\n"
            content += f"Repository: {self.archive_config.get('BORGARCHIVE_REPO', 'N/A')}\n\n"
            
            # File counts
            files_config = self.archive_config.get('BORGARCHIVE_FILES', {})
            include_list = files_config.get('INCLUDE', [])
            exclude_list = files_config.get('EXCLUDE', [])
            content += "Files:\n"
            content += f"  Included: {len(include_list)} path(s)\n"
            content += f"  Excluded: {len(exclude_list)} pattern(s)\n\n"
            
            # Retention settings
            retention = self.archive_config.get('BORGARCHIVE_RETENTION', {})
            if retention:
                content += "Retention Policy:\n"
                if 'keep_last' in retention:
                    content += f"  Keep Last: {retention['keep_last']}\n"
                if 'keep_daily' in retention:
                    content += f"  Keep Daily: {retention['keep_daily']}\n"
                if 'keep_weekly' in retention:
                    content += f"  Keep Weekly: {retention['keep_weekly']}\n"
                if 'keep_monthly' in retention:
                    content += f"  Keep Monthly: {retention['keep_monthly']}\n"
                if 'keep_yearly' in retention:
                    content += f"  Keep Yearly: {retention['keep_yearly']}\n"
        else:
            content = "No archive configuration loaded.\n\n"
            content += "Select 'Load Archive Config' to load an archive configuration."
        
        info_panel.update_content(content)
    
    def update_footer(self):
        """Update footer with current selection description."""
        try:
            footer = self.query_one("#footer-widget", Static)
            menu_list = self.query_one("#menu-list", MenuList)
            
            if 0 <= menu_list.selected_index < len(self.menu_items):
                item = self.menu_items[menu_list.selected_index]
                description = self.menu_descriptions.get(item, "")
                footer_text = description if description else f"Selected: {item}"
            else:
                footer_text = "Use arrow keys (↑↓) or j/k to navigate, Enter to select"
            
            if footer_text.strip():
                # Update with markup disabled to show plain text
                footer.update(footer_text, layout=True)
                footer.refresh()
        except Exception:
            # Widgets not ready yet
            pass
    
    def on_menu_list_selection_changed(self, event: MenuList.SelectionChanged) -> None:
        """Handle menu selection change."""
        self.update_footer()
    
    def on_menu_list_menu_selected(self, event: MenuList.MenuSelected) -> None:
        """Handle menu item selection."""
        item_text = event.label
        
        # Handle menu actions
        if item_text == "Exit":
            self.exit()
        elif item_text == "Load Archive Config":
            self.action_load_config()
        elif item_text == "Configure Current Archive":
            self.action_config_archive()
        elif item_text == "Archive Details":
            self.action_archive_details()
        elif item_text == "Run Backup":
            self.action_run_backup()
        elif item_text == "Run Verify":
            self.action_run_verify()
        elif item_text == "Run Cleanup/Maint":
            self.action_run_cleanup()
        elif item_text == "Run Restore":
            self.action_run_restore()
        elif item_text == "Settings":
            self.action_settings()
        # Other actions will be implemented later
    
    def action_load_config(self):
        """Load archive configuration."""
        def on_config_selected(config_path: Optional[str]) -> None:
            """Handle config file selection result."""
            if config_path:
                self.archive_config = load_archive_config(config_path)
                self.last_backup_time = None
                self.repo_status = None
                self.load_repo_info()  # Load repo info for new config
                self.update_header()
                self.update_info_panel()
                self._update_menu_disabled_state()  # Re-enable menu items now that archive is loaded
                
                # Check if this is a newly created archive (by checking if it was just created)
                # If the archive config screen is being opened from create flow, it will handle that
                # For now, just load it normally
                self.notify(f"Loaded: {self.archive_config.get('BORGARCHIVE_NAME', 'Unknown')}", severity="information")
        
        # Push the config file browser screen
        browser = ConfigFileBrowser(parent_app=self)
        self.push_screen(browser, callback=on_config_selected)
    
    def action_save_config(self):
        """Save current configuration."""
        # TODO: Implement save config dialog
        self.notify("Save config - To be implemented", severity="information")
    
    def action_config_archive(self):
        """Configure archive settings."""
        if not self.archive_config:
            self.notify("No archive configuration loaded", severity="warning")
            return
        
        # Create and push archive config screen
        from .archive_config_screen import ArchiveConfigScreen
        archive_screen = ArchiveConfigScreen(self.archive_config)
        
        def on_config_saved(saved_config: Optional[dict]):
            """Handle config save result."""
            if saved_config:
                self.archive_config = saved_config
                self.update_header()
                self.update_info_panel()
                self._update_menu_disabled_state()  # Re-enable menu items if config was saved
                self.notify("Archive configuration saved", severity="success")
        
        self.push_screen(archive_screen, callback=on_config_saved)
    
    def action_archive_details(self):
        """Show archive details."""
        if not self.archive_config:
            self.notify("No archive configuration loaded", severity="warning")
            return
        
        # Create and push archive details screen
        from .archive_details_screen import ArchiveDetailsScreen
        # Use debug mode from app initialization (set via CLI --debug flag)
        details_screen = ArchiveDetailsScreen(self.archive_config, debug=self._borg_debug)
        self.push_screen(details_screen)
    
    def action_run_backup(self):
        """Run backup."""
        # TODO: Implement backup
        self.notify("Run backup - To be implemented", severity="information")
    
    def action_run_verify(self):
        """Run verification."""
        # TODO: Implement verify
        self.notify("Run verify - To be implemented", severity="information")
    
    def action_run_cleanup(self):
        """Run cleanup/maintenance."""
        # TODO: Implement cleanup
        self.notify("Run cleanup - To be implemented", severity="information")
    
    def action_run_restore(self):
        """Run restore."""
        # TODO: Implement restore
        self.notify("Run restore - To be implemented", severity="information")
    
    def action_settings(self):
        """Open settings screen."""
        def on_settings_saved(saved: bool):
            """Handle settings save result."""
            if saved:
                self.notify("Settings saved successfully", severity="success")
        
        settings = SettingsScreen()
        self.push_screen(settings, callback=on_settings_saved)
    
    def action_quit(self):
        """Quit the application."""
        self.exit()


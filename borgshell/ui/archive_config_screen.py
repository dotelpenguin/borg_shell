"""Archive configuration screen for editing archive configs."""

from datetime import datetime
from typing import Optional

from textual.app import ComposeResult
from textual.screen import Screen
from textual.containers import Horizontal, Vertical
from textual.widgets import Static
from textual.binding import Binding
from rich.text import Text

from .. import __version__
from ..core.host_id import get_host_id
from ..core.borg import check_borg_version
from ..config.loader import get_setting_keys, save_archive_config, get_archive_config_path
from ..config.descriptions import get_archive_config_description
from .textual_app import MenuList, MenuItem, InfoPanel, DictSettingEditor, SimpleSettingEditor


class ArchiveConfigScreen(Screen):
    """Screen for editing archive configuration settings."""
    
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
    
    .archive-menu-panel {
        width: 40%;
        border: solid $primary;
        background: $panel;
    }
    
    .archive-details-panel {
        width: 60%;
        border: solid $primary;
        background: $panel;
        padding: 1;
    }
    
    .archive-menu-panel .menu-item {
        padding: 0 1;
        margin: 0;
        height: 1;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
    ]
    
    def __init__(self, archive_config: dict, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.archive_config = archive_config.copy()  # Work with a copy
        self.original_config = archive_config.copy()  # Track original for change detection
        self.setting_keys = get_setting_keys(self.archive_config, exclude_keys=["BORGSHELL_VERSION"])
        self.has_unsaved_changes = False
        self.showing_exit_confirmation = False
        # Get the config file path
        archive_name = self.archive_config.get("BORGARCHIVE_NAME", "unknown")
        config_path_obj = get_archive_config_path(archive_name)
        # Convert to string for display
        self.config_path = str(config_path_obj)
    
    def compose(self) -> ComposeResult:
        """Create the archive config UI."""
        # Header
        archive_name = self.archive_config.get("BORGARCHIVE_NAME", "Unknown")
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nArchive Config: {archive_name}\n"
        yield Static(header_text, id="archive-header", classes="header")
        
        # Main content
        with Horizontal():
            with Vertical(classes="archive-menu-panel"):
                # Menu list - will be updated based on state
                yield MenuList([], id="archive-menu-list")
            with Vertical(classes="archive-details-panel"):
                yield InfoPanel(id="archive-details-panel")
        
        # Footer
        yield Static("Use arrow keys to navigate, Enter to edit, Esc to cancel", id="archive-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        self._update_menu_list()  # Initialize menu list
        menu_list = self.query_one("#archive-menu-list", MenuList)
        menu_list.focus()
        self.update_details()  # Show initial details
        # Update header every minute
        self.set_interval(60, self.update_header)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#archive-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            archive_name = self.archive_config.get("BORGARCHIVE_NAME", "Unknown")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Archive Config: {archive_name}\n"
            header_text += f"Config File: {self.config_path}\n"
            
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def _update_menu_list(self):
        """Update the menu list based on current state."""
        menu_list = self.query_one("#archive-menu-list", MenuList)
        
        if self.showing_exit_confirmation:
            # Show exit confirmation options
            confirmation_items = [
                "⚠️  Unsaved Changes!",
                "Save & Exit",
                "Discard & Exit",
                "Cancel (Stay in Config)"
            ]
            menu_list.items = confirmation_items
            menu_list.selected_index = 1  # Start on "Save & Exit"
        else:
            # Show normal settings menu with "Save Archive Config" at the end
            menu_items = self.setting_keys + ["Save Archive Config"]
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
    
    def on_menu_list_selection_changed(self, event: MenuList.SelectionChanged) -> None:
        """Handle menu selection change."""
        self.update_details()
        self.update_footer()
    
    def on_menu_list_menu_selected(self, event: MenuList.MenuSelected) -> None:
        """Handle menu item selection."""
        selected_key = event.label
        
        if self.showing_exit_confirmation:
            # Handle exit confirmation options
            if selected_key == "Save & Exit":
                if self.action_save():
                    # Save was successful, exit
                    self.dismiss(self.archive_config)
            elif selected_key == "Discard & Exit":
                # Discard changes and exit
                self.dismiss(None)
            elif selected_key == "Cancel (Stay in Config)":
                # Cancel exit, return to normal menu
                self.showing_exit_confirmation = False
                self._update_menu_list()
                self.update_details()
                self.update_footer()
        else:
            # Normal menu handling
            if selected_key == "Save Archive Config":
                self.action_save()
            else:
                # Edit the selected setting
                self._edit_setting(selected_key)
    
    def update_details(self):
        """Update details panel with selected setting info."""
        try:
            details_panel = self.query_one("#archive-details-panel", InfoPanel)
            menu_list = self.query_one("#archive-menu-list", MenuList)
            
            if self.showing_exit_confirmation:
                # Show exit confirmation details (similar to SettingsScreen)
                confirmation_items = [
                    "⚠️  Unsaved Changes!",
                    "Save & Exit",
                    "Discard & Exit",
                    "Cancel (Stay in Config)"
                ]
                
                if 0 <= menu_list.selected_index < len(confirmation_items):
                    selected_key = confirmation_items[menu_list.selected_index]
                    if selected_key == "Save & Exit":
                        content = "Save & Exit\n"
                        content += "=" * 50 + "\n\n"
                        content += "This will save all your changes to:\n"
                        content += f"{self.config_path}\n\n"
                        content += "Then exit the config menu."
                    elif selected_key == "Discard & Exit":
                        content = "Discard & Exit\n"
                        content += "=" * 50 + "\n\n"
                        content += "⚠️  WARNING: This will discard all\n"
                        content += "unsaved changes!\n\n"
                        content += "All modifications will be lost."
                    elif selected_key == "Cancel (Stay in Config)":
                        content = "Cancel\n"
                        content += "=" * 50 + "\n\n"
                        content += "Return to the config menu.\n"
                        content += "Your unsaved changes will remain.\n\n"
                        content += "You can save them later using\n"
                        content += "\"Save Archive Config\"."
                    else:
                        content = "⚠️  Unsaved Changes!\n"
                        content += "=" * 50 + "\n\n"
                        content += "You have made changes that have not been saved.\n\n"
                        content += "Choose an option to proceed."
                    
                    details_panel.update_content(content)
                    return
            
            # Normal menu details
            menu_items = self.setting_keys + ["Save Archive Config"]
            
            if 0 <= menu_list.selected_index < len(menu_items):
                selected_key = menu_items[menu_list.selected_index]
                
                if selected_key == "Save Archive Config":
                    content = "Save Archive Config\n"
                    content += "=" * 50 + "\n\n"
                    if self.has_unsaved_changes:
                        content += "You have unsaved changes.\n\n"
                        content += "Press Enter to save archive config to:\n"
                        content += f"{self.config_path}\n"
                    else:
                        content += "No changes to save.\n"
                    details_panel.update_content(content)
                    return
                
                value = self.archive_config.get(selected_key)
                description = get_archive_config_description(selected_key)
                
                content = f"Setting: {selected_key}\n"
                content += "=" * 50 + "\n\n"
                
                if description:
                    content += f"Description: {description}\n\n"
                
                if isinstance(value, dict):
                    content += "Sub-items:\n"
                    for sub_key, sub_value in sorted(value.items()):
                        sub_desc = get_archive_config_description(selected_key, sub_key)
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
        except Exception:
            pass
    
    def update_footer(self):
        """Update footer with current selection description."""
        try:
            footer = self.query_one("#archive-footer", Static)
            menu_list = self.query_one("#archive-menu-list", MenuList)
            
            if self.showing_exit_confirmation:
                confirmation_items = [
                    "⚠️  Unsaved Changes!",
                    "Save & Exit",
                    "Discard & Exit",
                    "Cancel (Stay in Config)"
                ]
                
                if 0 <= menu_list.selected_index < len(confirmation_items):
                    selected_key = confirmation_items[menu_list.selected_index]
                    if selected_key == "Save & Exit":
                        footer_text = "Save all changes and exit (Press Enter)"
                    elif selected_key == "Discard & Exit":
                        footer_text = "Discard all changes and exit (Press Enter)"
                    elif selected_key == "Cancel (Stay in Config)":
                        footer_text = "Return to config menu (Press Enter)"
                    else:
                        footer_text = "Select an option to proceed"
                else:
                    footer_text = "Use arrow keys to navigate, Enter to select"
            else:
                menu_items = self.setting_keys + ["Save Archive Config"]
                
                if 0 <= menu_list.selected_index < len(menu_items):
                    selected_key = menu_items[menu_list.selected_index]
                    
                    if selected_key == "Save Archive Config":
                        if self.has_unsaved_changes:
                            footer_text = "Save archive config to file (Press Enter)"
                        else:
                            footer_text = "No changes to save"
                    elif isinstance(self.archive_config.get(selected_key), dict):
                        footer_text = f"Edit {selected_key} sub-items (Press Enter)"
                    else:
                        footer_text = f"Edit {selected_key} (Press Enter)"
                else:
                    footer_text = "Use arrow keys to navigate, Enter to edit, Esc to cancel"
                
                if self.has_unsaved_changes and menu_items[menu_list.selected_index] != "Save Archive Config":
                    footer_text += " | UNSAVED CHANGES"
            
            footer.update(footer_text, layout=True)
            footer.refresh()
        except Exception:
            pass
    
    def action_save(self):
        """Save archive configuration to file."""
        try:
            if save_archive_config(self.archive_config, self.config_path):
                self.original_config = self.archive_config.copy()
                self.has_unsaved_changes = False
                self.notify(f"Archive config saved successfully to {self.config_path}", severity="success")
                self.update_details()
                self.update_footer()
                
                # Check if repository exists and prompt for initialization if needed
                self._check_and_prompt_repo_init()
                
                return True
            else:
                self.notify(f"Failed to save archive config to {self.config_path}", severity="error")
                return False
        except Exception as e:
            from ..utils.logging import print_error
            import traceback
            self.notify(f"Error saving archive config: {e}", severity="error")
            print_error(f"Traceback: {traceback.format_exc()}")
            return False
    
    def _check_and_prompt_repo_init(self):
        """Check if repository exists and prompt for initialization if needed."""
        try:
            from ..core.repo_info import check_repo_exists
            from ..utils.repo_utils import build_borg_repo_url
            from .create_archive_screen import InitRepositoryDialog
            
            # Get required fields
            target = self.archive_config.get("BORGARCHIVE_TARGET", "")
            repo = self.archive_config.get("BORGARCHIVE_REPO", "")
            passphrase = self.archive_config.get("BORGARCHIVE_PASSPHRASE", "")
            
            # Only check if all required fields are set
            if not target or not repo or not passphrase:
                # Required fields not set yet, skip repo check
                return
            
            # Build repository path
            repo_path = build_borg_repo_url(target, repo)
            
            # Check if repository exists
            repo_exists = check_repo_exists(repo_path, passphrase, debug=False)
            
            if not repo_exists:
                # Repository doesn't exist, prompt for initialization
                def on_init_result(initialized: Optional[bool]):
                    """Handle initialization result."""
                    if initialized:
                        self.notify("Repository initialized and verified successfully", severity="success")
                    elif initialized is False:
                        # User skipped initialization
                        pass
                    # If None, user cancelled dialog
                
                init_dialog = InitRepositoryDialog(
                    repo_path=repo_path,
                    passphrase=passphrase,
                    debug=False
                )
                self.app.push_screen(init_dialog, callback=on_init_result)
        except Exception as e:
            # Don't show error for repo check failures - just log it
            from ..utils.logging import print_error
            print_error(f"Error checking repository existence: {e}")
    
    def action_cancel(self):
        """Cancel archive config changes - show confirmation if unsaved changes exist."""
        if self.has_unsaved_changes:
            # Show exit confirmation in left menu panel
            if not self.showing_exit_confirmation:
                self.showing_exit_confirmation = True
                self._update_menu_list()
                self.update_details()
                self.update_footer()
                # Focus the menu list
                menu_list = self.query_one("#archive-menu-list", MenuList)
                menu_list.focus()
            else:
                # Already showing confirmation, cancel it and return to normal menu
                self.showing_exit_confirmation = False
                self._update_menu_list()
                self.update_details()
                self.update_footer()
        else:
            # No unsaved changes, exit normally
            self.dismiss(None)
    
    def _edit_setting(self, key: str):
        """Edit a setting - show sub-menu for dicts, input for simple values."""
        try:
            value = self.archive_config.get(key)
            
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
            # Use archive config description function
            sub_screen = SimpleSettingEditor(key, current_value, self.archive_config, is_archive_config=True)
            
            def on_simple_setting_saved(updated_value):
                """Handle simple setting save."""
                try:
                    if updated_value is not None:
                        # Try to preserve original type
                        if isinstance(current_value, int):
                            try:
                                self.archive_config[key] = int(updated_value) if isinstance(updated_value, str) else updated_value
                            except (ValueError, TypeError):
                                self.notify(f"Invalid integer value for {key}", severity="error")
                                return
                        elif isinstance(current_value, bool):
                            if isinstance(updated_value, str):
                                self.archive_config[key] = updated_value.lower() in ('true', '1', 'yes', 'on')
                            else:
                                self.archive_config[key] = bool(updated_value)
                        else:
                            self.archive_config[key] = updated_value
                        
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
            # Use archive config description function
            sub_screen = DictSettingEditor(key, value, self.archive_config, is_archive_config=True)
            
            def on_sub_setting_saved(updated_value: Optional[dict]):
                """Handle sub-setting save."""
                try:
                    if updated_value is not None:
                        self.archive_config[key] = updated_value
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


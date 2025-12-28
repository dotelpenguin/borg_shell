"""Screens for creating new archive configurations."""

from datetime import datetime
from typing import Optional
import threading

from textual.app import ComposeResult
from textual.screen import Screen
from textual.containers import Horizontal, Vertical
from textual.widgets import Static, Input, Button
from textual.binding import Binding

from .. import __version__
from ..core.host_id import get_host_id
from ..core.borg import check_borg_version
from ..core.repo_info import borg_init, borg_info, check_repo_exists
from ..utils.repo_utils import sanitize_filename, validate_archive_name, build_borg_repo_url
from .textual_app import MenuList, InfoPanel


class CreateArchiveScreen(Screen):
    """Screen for selecting repository type (Local or Remote)."""
    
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
        padding: 1;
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
        self.selected_type = None
    
    def compose(self) -> ComposeResult:
        """Create the repository type selection UI."""
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nCreate New Archive\n"
        yield Static(header_text, id="create-header", classes="header")
        
        with Horizontal():
            with Vertical(classes="menu-panel"):
                menu_items = ["Local Repository", "Remote Repository"]
                yield MenuList(menu_items, id="repo-type-menu")
            with Vertical(classes="info-panel"):
                yield InfoPanel(id="repo-type-info")
        
        yield Static("Arrow keys: Navigate | Enter: Select | Esc: Cancel", id="create-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        menu_list = self.query_one("#repo-type-menu", MenuList)
        menu_list.focus()
        self.update_info()
        self.set_interval(60, self.update_header)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#create-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += "Create New Archive\n"
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def update_info(self):
        """Update info panel with selected repository type description."""
        try:
            info_panel = self.query_one("#repo-type-info", InfoPanel)
            menu_list = self.query_one("#repo-type-menu", MenuList)
            
            menu_items = ["Local Repository", "Remote Repository"]
            if 0 <= menu_list.selected_index < len(menu_items):
                selected = menu_items[menu_list.selected_index]
                
                if selected == "Local Repository":
                    content = "Local Repository\n"
                    content += "=" * 50 + "\n\n"
                    content += "Store backups on a local filesystem.\n\n"
                    content += "Examples:\n"
                    content += "  - /mnt/external/borg/\n"
                    content += "  - /home/user/backups/\n"
                    content += "  - /media/usb/borg/\n\n"
                    content += "The repository will be created as a\n"
                    content += "directory on your local machine."
                else:  # Remote Repository
                    content = "Remote Repository\n"
                    content += "=" * 50 + "\n\n"
                    content += "Store backups on a remote server via SSH.\n\n"
                    content += "Examples:\n"
                    content += "  - user@server.example.com\n"
                    content += "  - ssh://user@host:22/path/to/repo\n\n"
                    content += "The repository will be created on the\n"
                    content += "remote server. SSH access required."
                
                info_panel.update_content(content)
        except Exception:
            pass
    
    def on_menu_list_selection_changed(self, event: MenuList.SelectionChanged) -> None:
        """Handle selection change."""
        self.update_info()
    
    def on_menu_list_menu_selected(self, event: MenuList.MenuSelected) -> None:
        """Handle repository type selection."""
        selected = event.label
        if selected == "Local Repository":
            self.dismiss("local")
        elif selected == "Remote Repository":
            self.dismiss("remote")
    
    def action_cancel(self):
        """Cancel repository type selection."""
        self.dismiss(None)


class ArchiveNameInputScreen(Screen):
    """Screen for entering archive name."""
    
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
    
    .input-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 2;
    }
    
    .error-message {
        color: $error;
        text-style: bold;
        padding: 1;
    }
    
    Input {
        width: 100%;
        margin: 1 0;
    }
    
    Button {
        margin: 1;
        width: 20;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
    ]
    
    def __init__(self, repo_type: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.repo_type = repo_type
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.default_name = sanitize_filename(self.host_id)
        self.validation_error = ""
    
    def compose(self) -> ComposeResult:
        """Create the archive name input UI."""
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nEnter Archive Name\n"
        yield Static(header_text, id="name-header", classes="header")
        
        with Vertical(classes="input-panel"):
            yield Static("Archive Name:", classes="label")
            yield Input(
                value=self.default_name,
                id="archive-name-input",
                placeholder="Enter archive name"
            )
            yield Static("", id="error-message", classes="error-message")
            yield Static("", id="help-text")
            yield Static("")
            with Horizontal():
                yield Button("Save", id="save-button", variant="primary")
                yield Button("Cancel", id="cancel-button")
        
        yield Static("Enter: Save | Esc: Cancel", id="name-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        self.update_help_text()
        input_widget = self.query_one("#archive-name-input", Input)
        input_widget.focus()
        self.set_interval(60, self.update_header)
        # Validate initial value
        self.validate_name(self.default_name)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#name-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += "Enter Archive Name\n"
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def update_help_text(self):
        """Update help text."""
        try:
            help_text = self.query_one("#help-text", Static)
            content = "Archive name requirements:\n"
            content += "  - Alphanumeric characters, hyphens (-), underscores (_)\n"
            content += "  - No slashes, spaces, or special characters\n"
            content += "  - 1-100 characters in length\n"
            content += "  - This will be the JSON config filename\n"
            help_text.update(content)
        except Exception:
            pass
    
    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes - validate in real-time."""
        if event.input.id == "archive-name-input":
            self.validate_name(event.value)
    
    def validate_name(self, name: str):
        """Validate archive name and update error message."""
        is_valid, error_msg = validate_archive_name(name)
        self.validation_error = error_msg if not is_valid else ""
        
        error_widget = self.query_one("#error-message", Static)
        if self.validation_error:
            error_widget.update(self.validation_error)
        else:
            error_widget.update("")
        
        # Enable/disable save button based on validation
        save_button = self.query_one("#save-button", Button)
        save_button.disabled = not is_valid
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save-button":
            self.action_save()
        elif event.button.id == "cancel-button":
            self.action_cancel()
    
    def action_save(self):
        """Save archive name."""
        input_widget = self.query_one("#archive-name-input", Input)
        archive_name = input_widget.value.strip()
        
        is_valid, error_msg = validate_archive_name(archive_name)
        if not is_valid:
            self.notify(f"Invalid archive name: {error_msg}", severity="error")
            return
        
        self.dismiss(archive_name)
    
    def action_cancel(self):
        """Cancel archive name input."""
        self.dismiss(None)


class ArchiveDescriptionInputScreen(Screen):
    """Screen for entering archive description."""
    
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
    
    .input-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 2;
    }
    
    .error-message {
        color: $error;
        text-style: bold;
        padding: 1;
    }
    
    Input {
        width: 100%;
        margin: 1 0;
    }
    
    Button {
        margin: 1;
        width: 20;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
        Binding("enter", "save", "Next", priority=True),
    ]
    
    def __init__(self, archive_name: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.archive_name = archive_name
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.default_description = f"Archive: {archive_name}"
    
    def compose(self) -> ComposeResult:
        """Create the description input UI."""
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nEnter Description\n"
        yield Static(header_text, id="desc-header", classes="header")
        
        with Vertical(classes="input-panel"):
            yield Static("Archive Description:", classes="label")
            yield Input(
                value=self.default_description,
                id="description-input",
                placeholder="Enter archive description"
            )
            yield Static("", id="description-error", classes="error-message")
            yield Static("")
            with Horizontal():
                yield Button("Next", id="next-button", variant="primary")
                yield Button("Cancel", id="cancel-button")
        
        yield Static("Enter: Next | Esc: Cancel", id="desc-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        input_widget = self.query_one("#description-input", Input)
        input_widget.focus()
        self.set_interval(60, self.update_header)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#desc-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Archive: {self.archive_name}\n"
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "next-button":
            self.action_save()
        elif event.button.id == "cancel-button":
            self.action_cancel()
    
    def action_save(self):
        """Save description and proceed."""
        description = self.query_one("#description-input", Input).value.strip()
        
        if not description:
            self.notify("Description cannot be empty", severity="error")
            return
        
        self.dismiss(description)
    
    def action_cancel(self):
        """Cancel description input."""
        self.dismiss(None)


class ArchivePassphraseInputScreen(Screen):
    """Screen for entering passphrase with confirmation."""
    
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
    
    .input-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 2;
    }
    
    .error-message {
        color: $error;
        text-style: bold;
        padding: 1;
    }
    
    Input {
        width: 100%;
        margin: 1 0;
    }
    
    Button {
        margin: 1;
        width: 20;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
        Binding("enter", "save", "Next", priority=True),
    ]
    
    def __init__(self, archive_name: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.archive_name = archive_name
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.validation_errors = {}
    
    def compose(self) -> ComposeResult:
        """Create the passphrase input UI."""
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nEnter Passphrase\n"
        yield Static(header_text, id="pass-header", classes="header")
        
        with Vertical(classes="input-panel"):
            yield Static("Passphrase:", classes="label")
            yield Input(
                id="passphrase-input",
                password=True,
                placeholder="Enter passphrase for repository encryption"
            )
            yield Static("", id="passphrase-error", classes="error-message")
            
            yield Static("Confirm Passphrase:", classes="label")
            yield Input(
                id="passphrase-confirm-input",
                password=True,
                placeholder="Re-enter passphrase to confirm"
            )
            yield Static("", id="passphrase-confirm-error", classes="error-message")
            
            yield Static("")
            with Horizontal():
                yield Button("Next", id="next-button", variant="primary")
                yield Button("Cancel", id="cancel-button")
        
        yield Static("Enter: Next | Esc: Cancel", id="pass-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        input_widget = self.query_one("#passphrase-input", Input)
        input_widget.focus()
        self.set_interval(60, self.update_header)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#pass-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Archive: {self.archive_name}\n"
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes - validate in real-time."""
        if event.input.id in ["passphrase-input", "passphrase-confirm-input"]:
            self.validate_field(event.input.id, event.value)
            # If passphrase or confirmation changed, also validate the other
            if event.input.id == "passphrase-input":
                try:
                    confirm_widget = self.query_one("#passphrase-confirm-input", Input)
                    self.validate_field("passphrase-confirm-input", confirm_widget.value)
                except Exception:
                    pass
            elif event.input.id == "passphrase-confirm-input":
                try:
                    passphrase_widget = self.query_one("#passphrase-input", Input)
                    self.validate_field("passphrase-input", passphrase_widget.value)
                except Exception:
                    pass
            self.validate_all()
    
    def validate_field(self, field_id: str, value: str):
        """Validate a single field."""
        error_widget_id = field_id.replace("-input", "-error")
        
        if field_id == "passphrase-input":
            if not value:
                self.validation_errors[field_id] = "Passphrase is required"
            elif len(value) < 8:
                self.validation_errors[field_id] = "Passphrase must be at least 8 characters"
            else:
                try:
                    confirm_widget = self.query_one("#passphrase-confirm-input", Input)
                    confirm_value = confirm_widget.value
                    if confirm_value and value != confirm_value:
                        self.validation_errors["passphrase-confirm-input"] = "Passphrases do not match"
                    elif confirm_value and value == confirm_value:
                        self.validation_errors.pop("passphrase-confirm-input", None)
                except Exception:
                    pass
                self.validation_errors.pop(field_id, None)
        
        elif field_id == "passphrase-confirm-input":
            if not value:
                self.validation_errors[field_id] = "Please confirm your passphrase"
            else:
                try:
                    passphrase_widget = self.query_one("#passphrase-input", Input)
                    passphrase_value = passphrase_widget.value
                    if passphrase_value and value != passphrase_value:
                        self.validation_errors[field_id] = "Passphrases do not match"
                    else:
                        self.validation_errors.pop(field_id, None)
                except Exception:
                    self.validation_errors.pop(field_id, None)
        
        # Update error display
        try:
            error_widget = self.query_one(f"#{error_widget_id}", Static)
            error_msg = self.validation_errors.get(field_id, "")
            error_widget.update(error_msg)
        except Exception:
            pass
    
    def validate_all(self):
        """Validate all fields and enable/disable next button."""
        passphrase_widget = self.query_one("#passphrase-input", Input)
        passphrase = passphrase_widget.value
        passphrase_confirm_widget = self.query_one("#passphrase-confirm-input", Input)
        passphrase_confirm = passphrase_confirm_widget.value
        
        self.validate_field("passphrase-input", passphrase)
        self.validate_field("passphrase-confirm-input", passphrase_confirm)
        
        next_button = self.query_one("#next-button", Button)
        next_button.disabled = len(self.validation_errors) > 0
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "next-button":
            self.action_save()
        elif event.button.id == "cancel-button":
            self.action_cancel()
    
    def action_save(self):
        """Save passphrase and proceed."""
        passphrase_widget = self.query_one("#passphrase-input", Input)
        passphrase = passphrase_widget.value
        
        self.validate_all()
        
        if self.validation_errors:
            error_list = "; ".join(self.validation_errors.values())
            self.notify(f"Please fix errors: {error_list}", severity="error")
            return
        
        self.dismiss(passphrase)
    
    def action_cancel(self):
        """Cancel passphrase input."""
        self.dismiss(None)


class ArchiveRepoNameInputScreen(Screen):
    """Screen for entering repository name."""
    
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
    
    .input-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 2;
    }
    
    .error-message {
        color: $error;
        text-style: bold;
        padding: 1;
    }
    
    Input {
        width: 100%;
        margin: 1 0;
    }
    
    Button {
        margin: 1;
        width: 20;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
        Binding("enter", "save", "Next", priority=True),
    ]
    
    def __init__(self, archive_name: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.archive_name = archive_name
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.default_repo_name = archive_name
    
    def compose(self) -> ComposeResult:
        """Create the repository name input UI."""
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nEnter Repository Name\n"
        yield Static(header_text, id="repo-header", classes="header")
        
        with Vertical(classes="input-panel"):
            yield Static("Repository Name:", classes="label")
            yield Input(
                value=self.default_repo_name,
                id="repo-name-input",
                placeholder="Repository name (defaults to archive name)"
            )
            yield Static("", id="repo-name-error", classes="error-message")
            yield Static("This will be the name of the repository directory.", classes="label")
            yield Static("")
            with Horizontal():
                yield Button("Next", id="next-button", variant="primary")
                yield Button("Cancel", id="cancel-button")
        
        yield Static("Enter: Next | Esc: Cancel", id="repo-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        input_widget = self.query_one("#repo-name-input", Input)
        input_widget.focus()
        self.set_interval(60, self.update_header)
        # Validate initial value
        self.validate_name(self.default_repo_name)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#repo-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Archive: {self.archive_name}\n"
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes - validate in real-time."""
        if event.input.id == "repo-name-input":
            self.validate_name(event.value)
    
    def validate_name(self, name: str):
        """Validate repository name and update error message."""
        is_valid, error_msg = validate_archive_name(name.strip())
        
        error_widget = self.query_one("#repo-name-error", Static)
        if not is_valid:
            error_widget.update(error_msg)
        else:
            error_widget.update("")
        
        # Enable/disable next button based on validation
        next_button = self.query_one("#next-button", Button)
        next_button.disabled = not is_valid
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "next-button":
            self.action_save()
        elif event.button.id == "cancel-button":
            self.action_cancel()
    
    def action_save(self):
        """Save repository name and proceed."""
        repo_name = self.query_one("#repo-name-input", Input).value.strip()
        
        is_valid, error_msg = validate_archive_name(repo_name)
        if not is_valid:
            self.notify(f"Invalid repository name: {error_msg}", severity="error")
            return
        
        self.dismiss(repo_name)
    
    def action_cancel(self):
        """Cancel repository name input."""
        self.dismiss(None)


class ArchiveTargetInputScreen(Screen):
    """Screen for entering target path (local or remote)."""
    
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
    
    .input-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 2;
    }
    
    .error-message {
        color: $error;
        text-style: bold;
        padding: 1;
    }
    
    Input {
        width: 100%;
        margin: 1 0;
    }
    
    Button {
        margin: 1;
        width: 20;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
        Binding("enter", "save", "Next", priority=True),
    ]
    
    def __init__(self, repo_type: str, archive_name: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.repo_type = repo_type  # "local" or "remote"
        self.archive_name = archive_name
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.validation_error = ""
    
    def compose(self) -> ComposeResult:
        """Create the target path input UI."""
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nEnter Target Path\n"
        yield Static(header_text, id="target-header", classes="header")
        
        with Vertical(classes="input-panel"):
            if self.repo_type == "local":
                yield Static("Target Path (Local):", classes="label")
                yield Input(
                    value="",
                    id="target-input",
                    placeholder="/mnt/external/borg/ or /home/user/backups/"
                )
                yield Static("", id="target-error", classes="error-message")
                yield Static("Enter the root directory path where the repository will be created.", classes="label")
                yield Static("Example: /mnt/external/borg/", classes="label")
            else:  # remote
                yield Static("Target Path (Remote):", classes="label")
                yield Input(
                    value="",
                    id="target-input",
                    placeholder="user@server.example.com or ssh://user@host:22/path"
                )
                yield Static("", id="target-error", classes="error-message")
                yield Static("Enter SSH host or full SSH URL for remote repository.", classes="label")
                yield Static("Example: user@server.example.com", classes="label")
            
            yield Static("")
            with Horizontal():
                yield Button("Next", id="next-button", variant="primary")
                yield Button("Cancel", id="cancel-button")
        
        yield Static("Enter: Next | Esc: Cancel", id="target-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        input_widget = self.query_one("#target-input", Input)
        input_widget.focus()
        self.set_interval(60, self.update_header)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#target-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += f"Archive: {self.archive_name}\n"
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def on_input_changed(self, event: Input.Changed) -> None:
        """Handle input changes - validate in real-time."""
        if event.input.id == "target-input":
            self.validate_target(event.value)
    
    def validate_target(self, value: str):
        """Validate target path and update error message."""
        value = value.strip()
        error_widget = self.query_one("#target-error", Static)
        
        if not value:
            self.validation_error = "Target path is required"
        elif self.repo_type == "local":
            # Validate local path
            from pathlib import Path
            try:
                path = Path(value)
                if not path.is_absolute():
                    self.validation_error = "Local path must be absolute (start with /)"
                else:
                    self.validation_error = ""
            except Exception:
                self.validation_error = "Invalid path format"
        else:  # remote
            # Validate remote path (SSH format)
            if not ("@" in value or value.startswith("ssh://")):
                if not value or " " in value:
                    self.validation_error = "Invalid SSH format. Use: user@host or ssh://user@host/path"
                else:
                    # Just a hostname, might be OK
                    self.validation_error = ""
            else:
                self.validation_error = ""
        
        error_widget.update(self.validation_error)
        
        # Enable/disable next button based on validation
        next_button = self.query_one("#next-button", Button)
        next_button.disabled = bool(self.validation_error)
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "next-button":
            self.action_save()
        elif event.button.id == "cancel-button":
            self.action_cancel()
    
    def action_save(self):
        """Save target path and proceed."""
        target = self.query_one("#target-input", Input).value.strip()
        
        self.validate_target(target)
        
        if self.validation_error:
            self.notify(f"Invalid target path: {self.validation_error}", severity="error")
            return
        
        self.dismiss(target)
    
    def action_cancel(self):
        """Cancel target path input."""
        self.dismiss(None)


class InitRepositoryDialog(Screen):
    """Dialog for initializing a borg repository."""
    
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
    
    .dialog-panel {
        width: 100%;
        border: solid $primary;
        background: $panel;
        padding: 2;
    }
    
    .info-message {
        padding: 1;
        margin: 1 0;
    }
    
    .error-message {
        color: $error;
        text-style: bold;
        padding: 1;
    }
    
    .success-message {
        color: $success;
        text-style: bold;
        padding: 1;
    }
    
    Button {
        margin: 1;
        width: 25;
    }
    """
    
    BINDINGS = [
        Binding("escape", "cancel", "Cancel", priority=True),
        Binding("q", "cancel", "Cancel", priority=True),
    ]
    
    def __init__(self, repo_path: str, passphrase: str, debug: bool = False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.repo_path = repo_path
        self.passphrase = passphrase
        self.debug = debug
        self.host_id = get_host_id()
        self.borg_version = check_borg_version() or "Unknown"
        self.initializing = False
        self.initialized = False
        self.verification_result = None
    
    def compose(self) -> ComposeResult:
        """Create the initialization dialog UI."""
        header_text = f"BorgShell v{__version__}\nDetected Host: {self.host_id}\nInitialize Repository\n"
        yield Static(header_text, id="init-header", classes="header")
        
        with Vertical(classes="dialog-panel"):
            yield Static(f"Repository Path:\n{self.repo_path}", classes="info-message")
            yield Static("", id="status-message", classes="info-message")
            yield Static("", id="error-message", classes="error-message")
            yield Static("", id="success-message", classes="success-message")
            yield Static("")
            with Horizontal():
                yield Button("Initialize Repository", id="init-button", variant="primary")
                yield Button("Skip (Initialize Later)", id="skip-button")
        
        yield Static("Enter: Initialize | Esc: Skip", id="init-footer", classes="footer")
    
    def on_mount(self) -> None:
        """Called when screen is mounted."""
        self.update_header()
        self.update_status("Repository not initialized. Click 'Initialize Repository' to create it.")
        self.set_interval(60, self.update_header)
    
    def update_header(self):
        """Update header with current information."""
        try:
            header = self.query_one("#init-header", Static)
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            header_text = f"BorgShell v{__version__}    {now}\n"
            header_text += f"Detected Host: {self.host_id} | Borg: {self.borg_version}\n"
            header_text += "Initialize Repository\n"
            header.update(header_text, layout=True)
            header.refresh()
        except Exception:
            pass
    
    def update_status(self, message: str):
        """Update status message."""
        try:
            status = self.query_one("#status-message", Static)
            status.update(message)
        except Exception:
            pass
    
    def update_error(self, message: str):
        """Update error message."""
        try:
            error = self.query_one("#error-message", Static)
            error.update(message)
        except Exception:
            pass
    
    def update_success(self, message: str):
        """Update success message."""
        try:
            success = self.query_one("#success-message", Static)
            success.update(message)
        except Exception:
            pass
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "init-button" and not self.initializing:
            self.initialize_repository()
        elif event.button.id == "skip-button":
            self.dismiss(False)
    
    def initialize_repository(self):
        """Initialize the borg repository."""
        if self.initializing:
            return
        
        self.initializing = True
        self.update_error("")
        self.update_success("")
        self.update_status("Initializing repository... Please wait.")
        
        # Disable buttons during initialization
        init_button = self.query_one("#init-button", Button)
        skip_button = self.query_one("#skip-button", Button)
        init_button.disabled = True
        skip_button.disabled = True
        
        # Run initialization in a background thread to avoid blocking UI
        thread = threading.Thread(target=self._do_initialize, daemon=True)
        thread.start()
    
    def _do_initialize(self):
        """Perform the actual initialization (called from background thread)."""
        try:
            # Initialize repository
            success, error_msg = borg_init(
                self.repo_path,
                self.passphrase,
                encryption="repokey",
                debug=self.debug
            )
            
            if not success:
                self.app.call_later(self._handle_init_failure, error_msg)
                return
            
            self.initialized = True
            self.app.call_later(self.update_status, "Repository initialized successfully. Verifying...")
            
            # Verify repository with borg info
            verify_success, repo_info = borg_info(
                self.repo_path,
                self.passphrase,
                json_format=True,
                debug=self.debug
            )
            
            if verify_success and repo_info:
                self.verification_result = repo_info
                self.app.call_later(self._handle_init_success)
            else:
                self.app.call_later(self._handle_verify_failure)
                
        except Exception as e:
            self.app.call_later(self._handle_init_error, str(e))
    
    def _handle_init_success(self):
        """Handle successful initialization."""
        self.update_success("Repository initialized and verified successfully!")
        self.update_status("Repository is ready to use.")
        self.notify("Repository initialized and verified successfully", severity="success")
        # Dismiss after a short delay to show success message
        def dismiss_after_delay():
            self.dismiss(True)
        self.set_timer(2.0, dismiss_after_delay)
    
    def _handle_init_failure(self, error_msg: str):
        """Handle initialization failure."""
        self.update_error(f"Failed to initialize repository: {error_msg}")
        self.update_status("Initialization failed.")
        # Re-enable buttons
        init_button = self.query_one("#init-button", Button)
        skip_button = self.query_one("#skip-button", Button)
        init_button.disabled = False
        skip_button.disabled = False
        self.initializing = False
    
    def _handle_verify_failure(self):
        """Handle verification failure."""
        self.update_error("Repository initialized but verification failed.")
        self.update_status("Repository may not be fully initialized.")
        # Re-enable buttons
        init_button = self.query_one("#init-button", Button)
        skip_button = self.query_one("#skip-button", Button)
        init_button.disabled = False
        skip_button.disabled = False
        self.initializing = False
    
    def _handle_init_error(self, error_msg: str):
        """Handle initialization error."""
        self.update_error(f"Error during initialization: {error_msg}")
        self.update_status("Initialization failed due to an error.")
    
    def action_cancel(self):
        """Cancel initialization dialog."""
        if not self.initializing:
            self.dismiss(False)


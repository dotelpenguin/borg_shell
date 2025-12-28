"""Cross-platform GUI for BorgShell using tkinter."""

import sys
from typing import Optional

# Try to import tkinter on any platform
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False


class BorgShellGUI:
    """Cross-platform GUI application for BorgShell using tkinter."""
    
    def __init__(self, archive_config: Optional[dict] = None):
        """Initialize the GUI application.
        
        Args:
            archive_config: Optional archive config to load.
        """
        if not TKINTER_AVAILABLE:
            raise RuntimeError("tkinter is not available on this platform")
        
        self.archive_config = archive_config
        self.root = tk.Tk()
        self.root.title("BorgShell")
        self.root.geometry("800x600")
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the user interface."""
        # Menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Load Config", command=self.load_config)
        file_menu.add_command(label="Save Config", command=self.save_config)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        
        # Actions menu
        actions_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Actions", menu=actions_menu)
        actions_menu.add_command(label="Run Backup", command=self.run_backup)
        actions_menu.add_command(label="Run Verify", command=self.run_verify)
        actions_menu.add_command(label="Run Cleanup", command=self.run_cleanup)
        actions_menu.add_command(label="Run Restore", command=self.run_restore)
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Left panel - Menu
        left_frame = ttk.LabelFrame(main_frame, text="Menu", padding="10")
        left_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        menu_buttons = [
            ("Load Config File", self.load_config),
            ("Save Config File", self.save_config),
            ("Config / New Archive", self.config_archive),
            ("Archive Details", self.show_archive_details),
            ("Run Backup", self.run_backup),
            ("Run Verify", self.run_verify),
            ("Run Cleanup/Maint", self.run_cleanup),
            ("Run Restore", self.run_restore),
        ]
        
        for i, (text, command) in enumerate(menu_buttons):
            btn = ttk.Button(left_frame, text=text, command=command)
            btn.grid(row=i, column=0, sticky=(tk.W, tk.E), pady=2)
        
        # Right panel - Info
        right_frame = ttk.LabelFrame(main_frame, text="Archive Details", padding="10")
        right_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.info_text = tk.Text(right_frame, wrap=tk.WORD, height=20, width=50)
        self.info_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        scrollbar = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=self.info_text.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.info_text.config(yscrollcommand=scrollbar.set)
        
        # Status bar
        self.status_bar = ttk.Label(main_frame, text="Ready", relief=tk.SUNKEN)
        self.status_bar.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(0, weight=1)
        
        self.update_info_display()
    
    def update_info_display(self):
        """Update the info display panel."""
        self.info_text.delete(1.0, tk.END)
        
        if self.archive_config:
            info = "Archive Details\n"
            info += "=" * 50 + "\n\n"
            info += f"Name: {self.archive_config.get('BORGARCHIVE_NAME', 'N/A')}\n"
            info += f"Description: {self.archive_config.get('BORGARCHIVE_DESCRIPTION', 'N/A')}\n"
            info += f"Target: {self.archive_config.get('BORGARCHIVE_TARGET', 'N/A')}\n"
            info += f"Repository: {self.archive_config.get('BORGARCHIVE_REPO', 'N/A')}\n"
        else:
            info = "No archive configuration loaded.\n\n"
            info += "Select 'Load Config File' to load an archive configuration."
        
        self.info_text.insert(1.0, info)
    
    def load_config(self):
        """Load archive configuration."""
        from ..config.loader import load_archive_config
        
        filename = filedialog.askopenfilename(
            title="Load Archive Config",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            self.archive_config = load_archive_config(filename)
            self.update_info_display()
            self.status_bar.config(text=f"Loaded: {filename}")
            messagebox.showinfo("Success", f"Loaded configuration: {filename}")
    
    def save_config(self):
        """Save current configuration."""
        if not self.archive_config:
            messagebox.showwarning("Warning", "No configuration to save")
            return
        
        from ..config.loader import save_config
        
        filename = filedialog.asksaveasfilename(
            title="Save Archive Config",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            if save_config(self.archive_config, filename):
                self.status_bar.config(text=f"Saved: {filename}")
                messagebox.showinfo("Success", f"Configuration saved to: {filename}")
            else:
                messagebox.showerror("Error", "Failed to save configuration")
    
    def config_archive(self):
        """Configure archive settings."""
        messagebox.showinfo("Info", "Archive configuration editor - To be implemented")
    
    def show_archive_details(self):
        """Show archive details."""
        self.update_info_display()
    
    def run_backup(self):
        """Run backup."""
        if not self.archive_config:
            messagebox.showwarning("Warning", "No archive configuration loaded")
            return
        messagebox.showinfo("Info", "Backup functionality - To be implemented")
    
    def run_verify(self):
        """Run verification."""
        if not self.archive_config:
            messagebox.showwarning("Warning", "No archive configuration loaded")
            return
        messagebox.showinfo("Info", "Verify functionality - To be implemented")
    
    def run_cleanup(self):
        """Run cleanup/maintenance."""
        if not self.archive_config:
            messagebox.showwarning("Warning", "No archive configuration loaded")
            return
        messagebox.showinfo("Info", "Cleanup functionality - To be implemented")
    
    def run_restore(self):
        """Run restore."""
        if not self.archive_config:
            messagebox.showwarning("Warning", "No archive configuration loaded")
            return
        messagebox.showinfo("Info", "Restore functionality - To be implemented")
    
    def run(self):
        """Run the GUI application."""
        self.root.mainloop()


def launch_gui(archive_config: Optional[dict] = None):
    """Launch GUI application (tkinter-based, cross-platform).
    
    Args:
        archive_config: Optional archive config to load.
    
    Raises:
        RuntimeError: If tkinter is not available on this platform.
    """
    if not TKINTER_AVAILABLE:
        raise RuntimeError(
            "GUI is not available. tkinter is required but not installed.\n"
            "On Linux, install python3-tkinter package.\n"
            "On macOS, tkinter should be included with Python."
        )
    
    app = BorgShellGUI(archive_config)
    app.run()


"""Repository information and status functions."""

import subprocess
import json
from pathlib import Path
from typing import Optional, Dict, Tuple
from datetime import datetime

from ..utils.logging import print_error, print_warn
from .borg import check_borg_installed


def execute_borg_command(
    cmd: list[str], 
    passphrase: Optional[str] = None, 
    capture_output: bool = True,
    debug: bool = False,
    debug_log_path: Optional[str] = None
) -> Tuple[int, str, str]:
    """Generic borg command executor with passphrase handling.
    
    Args:
        cmd: Borg command as list of strings.
        passphrase: Optional passphrase (sets BORG_PASSPHRASE env var).
        capture_output: Whether to capture stdout/stderr.
        debug: If True, print debug information about the command and output.
    
    Returns:
        Tuple of (exit_code, stdout, stderr).
    """
    if not check_borg_installed():
        return (1, "", "Borg is not installed")
    
    env = None
    if passphrase:
        import os
        env = os.environ.copy()
        env['BORG_PASSPHRASE'] = passphrase
    
    if debug:
        from ..utils.logging import print_info, print_error, write_debug_log
        cmd_str = ' '.join(cmd)
        print_info(f"[DEBUG] Executing command: {cmd_str}")
        write_debug_log(debug_log_path, f"Executing command: {cmd_str}")
        passphrase_msg = f"Passphrase set: {'Yes' if passphrase else 'No'}"
        print_info(f"[DEBUG] {passphrase_msg}")
        write_debug_log(debug_log_path, passphrase_msg)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=capture_output,
            text=True,
            env=env,
            timeout=300  # 5 minute timeout
        )
        stdout = result.stdout if capture_output else ""
        stderr = result.stderr if capture_output else ""
        
        if debug:
            from ..utils.logging import print_info, print_error, write_debug_log
            print_info(f"[DEBUG] Exit code: {result.returncode}")
            write_debug_log(debug_log_path, f"Exit code: {result.returncode}")
            print_info(f"[DEBUG] Stdout length: {len(stdout)} bytes")
            write_debug_log(debug_log_path, f"Stdout length: {len(stdout)} bytes")
            print_info(f"[DEBUG] Stderr length: {len(stderr)} bytes")
            write_debug_log(debug_log_path, f"Stderr length: {len(stderr)} bytes")
            if stdout:
                stdout_preview = stdout[:500]
                print_info(f"[DEBUG] Stdout (first 500 chars):\n{stdout_preview}")
                write_debug_log(debug_log_path, f"Stdout (first 500 chars):\n{stdout_preview}")
                # Also write full stdout to log
                write_debug_log(debug_log_path, f"Full stdout:\n{stdout}")
            if stderr:
                print_error(f"[DEBUG] Stderr:\n{stderr}")
                write_debug_log(debug_log_path, f"Stderr:\n{stderr}")
        
        return (result.returncode, stdout, stderr)
    except subprocess.TimeoutExpired:
        if debug:
            from ..utils.logging import print_error, write_debug_log
            print_error("[DEBUG] Command timed out")
            write_debug_log(debug_log_path, "Command timed out")
        return (1, "", "Command timed out")
    except Exception as e:
        if debug:
            from ..utils.logging import print_error, write_debug_log
            error_msg = f"Exception: {e}"
            print_error(f"[DEBUG] {error_msg}")
            write_debug_log(debug_log_path, error_msg)
        return (1, "", str(e))


def borg_info(
    repo_path: str, 
    passphrase: Optional[str] = None, 
    archive_name: Optional[str] = None, 
    json_format: bool = False,
    debug: bool = False,
    debug_log_path: Optional[str] = None
) -> Tuple[bool, Dict]:
    """Get repo/archive info, return (success, info_dict).
    
    Args:
        repo_path: Path to borg repository.
        passphrase: Optional passphrase.
        archive_name: Optional archive name to get info for.
        json_format: Whether to request JSON output.
        debug: If True, print debug information.
    
    Returns:
        Tuple of (success, info_dict). info_dict is empty if failed.
    """
    cmd = ["borg", "info"]
    
    if json_format:
        cmd.append("--json")
    
    if archive_name:
        cmd.append(f"{repo_path}::{archive_name}")
    else:
        cmd.append(repo_path)
    
    exit_code, stdout, stderr = execute_borg_command(cmd, passphrase, debug=debug, debug_log_path=debug_log_path)
    
    if exit_code != 0:
        if debug:
            from ..utils.logging import print_error, write_debug_log
            print_error(f"[DEBUG] borg_info failed with exit code {exit_code}")
            write_debug_log(debug_log_path, f"borg_info failed with exit code {exit_code}")
            print_error(f"[DEBUG] Stderr: {stderr}")
            write_debug_log(debug_log_path, f"Stderr: {stderr}")
        return (False, {})
    
    if json_format:
        try:
            parsed = json.loads(stdout)
            if debug:
                from ..utils.logging import print_info, write_debug_log
                import json as json_module
                keys = list(parsed.keys())
                print_info(f"[DEBUG] Parsed JSON keys: {keys}")
                write_debug_log(debug_log_path, f"Parsed JSON keys: {keys}")
                json_preview = json_module.dumps(parsed, indent=2)[:1000]
                print_info(f"[DEBUG] Full JSON (first 1000 chars):\n{json_preview}")
                write_debug_log(debug_log_path, f"Full JSON (first 1000 chars):\n{json_preview}")
                # Also write full JSON to log
                write_debug_log(debug_log_path, f"Full JSON:\n{json_module.dumps(parsed, indent=2)}")
            return (True, parsed)
        except json.JSONDecodeError as e:
            if debug:
                from ..utils.logging import print_error, write_debug_log
                print_error(f"[DEBUG] JSON decode error: {e}")
                write_debug_log(debug_log_path, f"JSON decode error: {e}")
                print_error(f"[DEBUG] Raw stdout:\n{stdout[:500]}")
                write_debug_log(debug_log_path, f"Raw stdout:\n{stdout}")
            return (False, {})
    else:
        # Parse text output (basic parsing)
        return (True, {"raw": stdout})


def borg_list(
    repo_path: str, 
    passphrase: Optional[str] = None, 
    json_format: bool = False,
    debug: bool = False,
    debug_log_path: Optional[str] = None
) -> Tuple[bool, str]:
    """List archives, return (success, output).
    
    Args:
        repo_path: Path to borg repository.
        passphrase: Optional passphrase.
        json_format: Whether to request JSON output.
        debug: If True, print debug information.
    
    Returns:
        Tuple of (success, output).
    """
    cmd = ["borg", "list"]
    
    if json_format:
        cmd.append("--json")
    
    cmd.append(repo_path)
    
    exit_code, stdout, stderr = execute_borg_command(cmd, passphrase, debug=debug, debug_log_path=debug_log_path)
    
    if exit_code == 0:
        if debug:
            from ..utils.logging import print_info, write_debug_log
            lines = stdout.strip().split('\n')
            print_info(f"[DEBUG] borg_list returned {len(lines)} lines")
            write_debug_log(debug_log_path, f"borg_list returned {len(lines)} lines")
            if lines:
                first_line = lines[0][:200]
                print_info(f"[DEBUG] First line: {first_line}")
                write_debug_log(debug_log_path, f"First line: {first_line}")
                if len(lines) > 1:
                    second_line = lines[1][:200]
                    print_info(f"[DEBUG] Second line: {second_line}")
                    write_debug_log(debug_log_path, f"Second line: {second_line}")
                # Write full output to log
                write_debug_log(debug_log_path, f"Full borg_list output:\n{stdout}")
        return (True, stdout)
    else:
        if debug:
            from ..utils.logging import print_error, write_debug_log
            print_error(f"[DEBUG] borg_list failed with exit code {exit_code}")
            write_debug_log(debug_log_path, f"borg_list failed with exit code {exit_code}")
            print_error(f"[DEBUG] Stderr: {stderr}")
            write_debug_log(debug_log_path, f"Stderr: {stderr}")
        return (False, stderr)


def parse_borg_json(json_str: str) -> Dict:
    """Parse borg JSON output into dictionary.
    
    Args:
        json_str: JSON string from borg command.
    
    Returns:
        Parsed dictionary or empty dict if parsing fails.
    """
    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return {}


def get_archive_summary(
    repo_path: str, 
    archive_name: Optional[str] = None, 
    passphrase: Optional[str] = None
) -> Dict:
    """Get summary statistics for archive.
    
    Args:
        repo_path: Path to borg repository.
        archive_name: Optional archive name.
        passphrase: Optional passphrase.
    
    Returns:
        Dictionary with summary information.
    """
    summary = {
        "repo_path": repo_path,
        "archive_name": archive_name,
        "exists": False,
        "last_modified": None,
        "size": None,
        "num_files": None,
        "compressed_size": None,
        "deduplicated_size": None,
    }
    
    # Get info in JSON format
    success, info = borg_info(repo_path, passphrase, archive_name, json_format=True)
    
    if success and info:
        if "archives" in info and archive_name:
            # Find the specific archive
            for archive in info.get("archives", []):
                if archive.get("name") == archive_name:
                    summary["exists"] = True
                    summary["last_modified"] = archive.get("time")
                    summary["size"] = archive.get("stats", {}).get("original_size")
                    summary["num_files"] = archive.get("stats", {}).get("nfiles")
                    summary["compressed_size"] = archive.get("stats", {}).get("compressed_size")
                    summary["deduplicated_size"] = archive.get("stats", {}).get("deduplicated_size")
                    break
        elif "repository" in info:
            # Repository-level info
            repo_info = info.get("repository", {})
            summary["exists"] = True
            summary["last_modified"] = repo_info.get("last_modified")
            summary["size"] = repo_info.get("total_size")
    
    return summary


def borg_init(
    repo_path: str,
    passphrase: str,
    encryption: str = "repokey",
    debug: bool = False,
    debug_log_path: Optional[str] = None
) -> Tuple[bool, str]:
    """Initialize a borg repository.
    
    Args:
        repo_path: Path to borg repository to initialize.
        passphrase: Passphrase for repository encryption.
        encryption: Encryption mode (default: "repokey").
        debug: If True, print debug information.
        debug_log_path: Optional path to debug log file.
    
    Returns:
        Tuple of (success, error_message).
        If successful, error_message is empty string.
    """
    if not check_borg_installed():
        return (False, "Borg is not installed")
    
    if not passphrase:
        return (False, "Passphrase is required for repository initialization")
    
    cmd = ["borg", "init", "--encryption", encryption, repo_path]
    
    exit_code, stdout, stderr = execute_borg_command(
        cmd,
        passphrase=passphrase,
        debug=debug,
        debug_log_path=debug_log_path
    )
    
    if exit_code == 0:
        if debug:
            from ..utils.logging import print_info, write_debug_log
            print_info(f"[DEBUG] borg_init succeeded for {repo_path}")
            write_debug_log(debug_log_path, f"borg_init succeeded for {repo_path}")
        return (True, "")
    else:
        error_msg = stderr if stderr else stdout if stdout else "Unknown error"
        if debug:
            from ..utils.logging import print_error, write_debug_log
            print_error(f"[DEBUG] borg_init failed with exit code {exit_code}")
            write_debug_log(debug_log_path, f"borg_init failed with exit code {exit_code}")
            print_error(f"[DEBUG] Error: {error_msg}")
            write_debug_log(debug_log_path, f"Error: {error_msg}")
        return (False, error_msg)


def check_repo_exists(
    repo_path: str,
    passphrase: Optional[str] = None,
    debug: bool = False
) -> bool:
    """Check if a borg repository exists and is accessible.
    
    Args:
        repo_path: Path to borg repository.
        passphrase: Optional passphrase.
        debug: If True, print debug information.
    
    Returns:
        True if repository exists and is accessible, False otherwise.
    """
    success, _ = borg_info(repo_path, passphrase, json_format=False, debug=debug)
    return success


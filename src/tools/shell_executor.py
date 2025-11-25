"""
Shell Executor Module

Provides cross-platform shell command execution capabilities.
Supports Linux, Mac, and Windows platforms.
"""

import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional, List, Dict, Any, Union

from .registry import tool
from .error_formatter import format_tool_error


def get_system_info() -> Dict[str, str]:
    """
    Get current system environment information.

    Returns:
        Dictionary containing system information
    """
    return {
        "os": platform.system(),  # Windows, Linux, Darwin
        "os_version": platform.version(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "shell": _get_default_shell(),
        "encoding": sys.getdefaultencoding(),
        "cwd": str(Path.cwd()),
    }


def get_system_info_prompt() -> str:
    """
    Get formatted system information for prompt injection.

    Returns:
        Formatted string with system information
    """
    info = get_system_info()
    return f"""**System Environment**:
- OS: {info['os']} ({info['platform']})
- Architecture: {info['architecture']}
- Python: {info['python_version']}
- Shell: {info['shell']}
- Working Directory: {info['cwd']}
"""


def _get_default_shell() -> str:
    """Get the default shell for the current platform."""
    system = platform.system()
    if system == "Windows":
        # Prefer PowerShell, fallback to cmd
        if os.environ.get("PSModulePath"):
            return "powershell"
        return "cmd"
    else:
        # Unix-like systems: use SHELL env or default to /bin/sh
        return os.environ.get("SHELL", "/bin/sh")


def _build_shell_command(
    command: str,
    shell_type: Optional[str] = None
) -> List[str]:
    """
    Build shell command for the current platform.

    Args:
        command: Command string to execute
        shell_type: Optional shell type override

    Returns:
        List of command arguments for subprocess
    """
    system = platform.system()
    shell = shell_type or _get_default_shell()

    if system == "Windows":
        if shell == "powershell":
            return ["powershell", "-NoProfile", "-Command", command]
        else:  # cmd
            return ["cmd", "/c", command]
    else:
        # Unix-like: bash, sh, zsh, etc.
        return [shell, "-c", command]


class ShellExecutor:
    """
    Cross-platform shell command executor.

    Provides unified interface for executing shell commands
    across different operating systems.
    """

    def __init__(
        self,
        working_dir: Optional[Path] = None,
        timeout: int = 60,
        shell_type: Optional[str] = None,
        env: Optional[Dict[str, str]] = None
    ):
        """
        Initialize shell executor.

        Args:
            working_dir: Working directory for command execution
            timeout: Default timeout in seconds
            shell_type: Shell type to use (auto-detected if None)
            env: Additional environment variables
        """
        self.working_dir = working_dir or Path.cwd()
        self.timeout = timeout
        self.shell_type = shell_type
        self.env = env
        self.system = platform.system()

    def execute(
        self,
        command: str,
        timeout: Optional[int] = None,
        working_dir: Optional[Path] = None,
        env: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Execute a shell command.

        Args:
            command: Shell command to execute
            timeout: Command timeout (overrides default)
            working_dir: Working directory (overrides default)
            env: Additional environment variables

        Returns:
            Dictionary with execution results
        """
        actual_timeout = timeout or self.timeout
        actual_cwd = working_dir or self.working_dir

        # Build environment
        actual_env = os.environ.copy()
        if self.env:
            actual_env.update(self.env)
        if env:
            actual_env.update(env)

        # Build command
        cmd_args = _build_shell_command(command, self.shell_type)

        try:
            result = subprocess.run(
                cmd_args,
                cwd=str(actual_cwd),
                capture_output=True,
                text=True,
                timeout=actual_timeout,
                encoding='utf-8',
                errors='replace',
                env=actual_env
            )

            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode,
                "command": command,
                "shell": self.shell_type or _get_default_shell()
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "stdout": "",
                "stderr": f"Command timed out after {actual_timeout} seconds",
                "exit_code": -1,
                "command": command,
                "error": "timeout"
            }

        except Exception as e:
            return {
                "success": False,
                "stdout": "",
                "stderr": str(e),
                "exit_code": -1,
                "command": command,
                "error": str(e)
            }

    def execute_python(
        self,
        code: str,
        args: Optional[List[str]] = None,
        timeout: Optional[int] = None,
        working_dir: Optional[Path] = None,
        context_vars: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute Python code string.

        Args:
            code: Python code to execute
            args: Command line arguments
            timeout: Execution timeout
            working_dir: Working directory
            context_vars: Variables to inject into the code

        Returns:
            Dictionary with execution results
        """
        actual_timeout = timeout or self.timeout
        actual_cwd = working_dir or self.working_dir

        # Inject context variables
        final_code = code
        if context_vars:
            var_assignments = []
            for key, value in context_vars.items():
                if isinstance(value, str):
                    var_assignments.append(f"{key} = {repr(value)}")
                elif isinstance(value, (int, float, bool, type(None))):
                    var_assignments.append(f"{key} = {value}")
                elif isinstance(value, (list, dict)):
                    var_assignments.append(f"{key} = {repr(value)}")
                else:
                    var_assignments.append(f"{key} = {repr(str(value))}")

            if var_assignments:
                final_code = "\n".join(var_assignments) + "\n\n" + code

        # Create temporary file
        try:
            with tempfile.NamedTemporaryFile(
                mode='w',
                suffix='.py',
                delete=False,
                encoding='utf-8'
            ) as temp_file:
                temp_file.write(final_code)
                temp_file_path = temp_file.name

            try:
                # Build command
                python_executable = sys.executable
                cmd_parts = [f'"{python_executable}"', f'"{temp_file_path}"']
                if args:
                    cmd_parts.extend([f'"{arg}"' for arg in args])

                command = " ".join(cmd_parts)

                return self.execute(
                    command=command,
                    timeout=actual_timeout,
                    working_dir=actual_cwd
                )

            finally:
                # Cleanup
                try:
                    Path(temp_file_path).unlink()
                except:
                    pass

        except Exception as e:
            return {
                "success": False,
                "stdout": "",
                "stderr": str(e),
                "exit_code": -1,
                "error": str(e)
            }

    def execute_script(
        self,
        script_path: Path,
        args: Optional[List[str]] = None,
        timeout: Optional[int] = None,
        working_dir: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Execute a script file.

        Args:
            script_path: Path to the script file
            args: Command line arguments
            timeout: Execution timeout
            working_dir: Working directory

        Returns:
            Dictionary with execution results
        """
        actual_timeout = timeout or self.timeout
        actual_cwd = working_dir or self.working_dir

        # Determine how to execute based on file extension
        suffix = script_path.suffix.lower()

        if suffix == '.py':
            # Python script
            python_executable = sys.executable
            cmd_parts = [f'"{python_executable}"', f'"{script_path}"']
        elif suffix == '.sh':
            # Bash script
            if self.system == "Windows":
                # Try to use Git Bash or WSL
                cmd_parts = ["bash", f'"{script_path}"']
            else:
                cmd_parts = ["bash", f'"{script_path}"']
        elif suffix == '.ps1':
            # PowerShell script
            cmd_parts = ["powershell", "-ExecutionPolicy", "Bypass", "-File", f'"{script_path}"']
        elif suffix == '.bat' or suffix == '.cmd':
            # Windows batch script
            cmd_parts = [f'"{script_path}"']
        else:
            # Default: try to execute directly
            cmd_parts = [f'"{script_path}"']

        if args:
            cmd_parts.extend([f'"{arg}"' for arg in args])

        command = " ".join(cmd_parts)

        return self.execute(
            command=command,
            timeout=actual_timeout,
            working_dir=actual_cwd
        )


# Global executor instance
_default_executor: Optional[ShellExecutor] = None


def get_default_executor() -> ShellExecutor:
    """Get or create the default shell executor."""
    global _default_executor
    if _default_executor is None:
        _default_executor = ShellExecutor()
    return _default_executor


@tool()
def execute_shell_command(
    command: str,
    working_dir: Optional[str] = None,
    timeout: int = 60,
    shell_type: Optional[str] = None
) -> str:
    """
    Execute a shell command with cross-platform support.

    Automatically detects and uses the appropriate shell for the current platform:
    - Windows: PowerShell or CMD
    - Linux/Mac: bash, sh, or configured shell

    Args:
        command: Shell command to execute
        working_dir: Working directory (defaults to current directory)
        timeout: Timeout in seconds (default: 60, max: 300)
        shell_type: Optional shell override ("bash", "sh", "powershell", "cmd")

    Returns:
        JSON string containing execution result with stdout, stderr, and exit code

    Examples:
        >>> execute_shell_command("echo Hello World")
        '{"success": true, "stdout": "Hello World\\n", "stderr": "", "exit_code": 0}'

        >>> execute_shell_command("ls -la", working_dir="/tmp")
        '{"success": true, "stdout": "...", "stderr": "", "exit_code": 0}'

        >>> # Windows example
        >>> execute_shell_command("dir", shell_type="cmd")
    """
    # Validate timeout
    if timeout > 300:
        return format_tool_error(
            tool_name="execute_shell_command",
            error_message="Timeout too large",
            error_details=f"Maximum timeout is 300 seconds, got {timeout}.",
            correct_example='execute_shell_command(command="echo test", timeout=60)'
        )

    # Validate command
    if not command or not command.strip():
        return format_tool_error(
            tool_name="execute_shell_command",
            error_message="Empty command",
            error_details="Command cannot be empty.",
            correct_example='execute_shell_command(command="echo Hello")'
        )

    # Prepare working directory
    work_dir = Path(working_dir) if working_dir else Path.cwd()
    if not work_dir.exists():
        return format_tool_error(
            tool_name="execute_shell_command",
            error_message=f"Working directory not found: {working_dir}",
            error_details="Please provide a valid directory path.",
            correct_example='execute_shell_command(command="echo test", working_dir=".")'
        )

    # Execute command
    executor = ShellExecutor(
        working_dir=work_dir,
        timeout=timeout,
        shell_type=shell_type
    )

    result = executor.execute(command)
    return json.dumps(result, indent=2)


@tool()
def get_system_environment() -> str:
    """
    Get current system environment information.

    Returns information about the operating system, Python version,
    default shell, and other environment details.

    Returns:
        JSON string containing system environment information

    Examples:
        >>> get_system_environment()
        '{"os": "Windows", "python_version": "3.9.0", "shell": "powershell", ...}'
    """
    return json.dumps(get_system_info(), indent=2)

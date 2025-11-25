"""
Tools Module

Contains tool registry and tool implementations.
"""

from .registry import ToolRegistry, tool, create_input_model
from .builtin import calculator, get_current_time
from .file_operations import (
    read_text_file,
    read_media_file,
    read_multiple_files,
    write_file,
    edit_file,
    create_directory,
    list_directory,
    list_directory_with_sizes,
    move_file,
    search_files,
    directory_tree,
    get_file_info,
    list_allowed_directories,
)
from .skill_operations import (
    list_skills,
    read_skill,
    list_skill_files,
    read_skill_file,
    get_skill_script_path,
    execute_skill_script,
    execute_python_code,
)
from .shell_executor import (
    execute_shell_command,
    get_system_environment,
    ShellExecutor,
    get_system_info,
    get_system_info_prompt,
)

__all__ = [
    # Registry
    "ToolRegistry",
    "tool",
    "create_input_model",
    # Builtin tools
    "calculator",
    "get_current_time",
    # File operations
    "read_text_file",
    "read_media_file",
    "read_multiple_files",
    "write_file",
    "edit_file",
    "create_directory",
    "list_directory",
    "list_directory_with_sizes",
    "move_file",
    "search_files",
    "directory_tree",
    "get_file_info",
    "list_allowed_directories",
    # Skill operations
    "list_skills",
    "read_skill",
    "list_skill_files",
    "read_skill_file",
    "get_skill_script_path",
    "execute_skill_script",
    "execute_python_code",
    # Shell executor
    "execute_shell_command",
    "get_system_environment",
    "ShellExecutor",
    "get_system_info",
    "get_system_info_prompt",
]

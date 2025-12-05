"""
Skill Fusion - ReAct Agent Framework

A ReAct (Reason + Act) Agent framework based on OpenAI API,
with Pydantic type validation and flexible tool registration support.
"""

# Agent
from .agent import ReActAgent

# Tools
from .tools import (
    # Registry
    ToolRegistry,
    tool,
    create_input_model,
    # Builtin tools
    calculator,
    get_current_time,
    # File operations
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
    # Skill operations
    list_skills,
    read_skill,
    list_skill_files,
    read_skill_file,
    get_skill_script_path,
)

# Skills
from .skills import SkillManager, Skill

# Harness (Long-running agent support)
from .harness import (
    # Feature List
    Feature,
    FeatureStep,
    FeatureCategory,
    FeatureList,
    FeatureListManager,
    # Progress Log
    SessionStatus,
    SessionActivity,
    SessionEntry,
    ProgressLog,
    ProgressLogManager,
    # Session Management
    GitManager,
    SessionManager,
    # Agents
    InitializerAgent,
    LongRunningAgent,
)

# Core
from .core import (
    # Config functions
    build_openai_client_kwargs,
    get_env_value,
    get_env_float,
    get_env_int,
    get_env_bool,
    get_default_model,
    get_default_max_iterations,
    get_default_verbose,
    # Exceptions
    ToolError,
    ToolValidationError,
    ConfigError,
)

__version__ = "0.3.0"

__all__ = [
    # Agent
    "ReActAgent",

    # Tools
    "ToolRegistry",
    "tool",
    "create_input_model",

    # Skills
    "SkillManager",
    "Skill",

    # Harness - Feature List
    "Feature",
    "FeatureStep",
    "FeatureCategory",
    "FeatureList",
    "FeatureListManager",
    
    # Harness - Progress Log
    "SessionStatus",
    "SessionActivity",
    "SessionEntry",
    "ProgressLog",
    "ProgressLogManager",
    
    # Harness - Session Management
    "GitManager",
    "SessionManager",
    
    # Harness - Agents
    "InitializerAgent",
    "LongRunningAgent",

    # Exceptions
    "ToolError",
    "ToolValidationError",
    "ConfigError",

    # Config functions
    "build_openai_client_kwargs",
    "get_env_value",
    "get_env_float",
    "get_env_int",
    "get_env_bool",
    "get_default_model",
    "get_default_max_iterations",
    "get_default_verbose",

    # Builtin tools
    "calculator",
    "get_current_time",

    # File operation tools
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

    # Skill tools
    "list_skills",
    "read_skill",
    "list_skill_files",
    "read_skill_file",
    "get_skill_script_path",
]

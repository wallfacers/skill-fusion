"""
Core Module

Contains core functionality like configuration and exceptions.
"""

from .config import (
    build_openai_client_kwargs,
    get_env_value,
    get_env_float,
    get_env_int,
    get_env_bool,
    get_default_model,
    get_default_max_iterations,
    get_default_verbose,
)
from .exceptions import ToolError, ToolValidationError, ConfigError

__all__ = [
    # Config functions
    "build_openai_client_kwargs",
    "get_env_value",
    "get_env_float",
    "get_env_int",
    "get_env_bool",
    "get_default_model",
    "get_default_max_iterations",
    "get_default_verbose",
    # Exceptions
    "ToolError",
    "ToolValidationError",
    "ConfigError",
]

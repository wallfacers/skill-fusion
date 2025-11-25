"""
Configuration Module

Handles environment variable loading and OpenAI client configuration.
"""

import os
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from .exceptions import ConfigError

# Load .env file
load_dotenv()


def get_env_value(key: str, default: Optional[str] = None) -> Optional[str]:
    """
    Get environment variable value.

    Args:
        key: Environment variable name
        default: Default value

    Returns:
        Environment variable value or default value
    """
    return os.getenv(key, default)


def get_env_float(key: str, default: Optional[float] = None) -> Optional[float]:
    """
    Get float type environment variable.

    Args:
        key: Environment variable name
        default: Default value

    Returns:
        Float value or default value
    """
    value = os.getenv(key)
    if value is None:
        return default
    try:
        return float(value)
    except (ValueError, TypeError):
        return default


def get_env_int(key: str, default: Optional[int] = None) -> Optional[int]:
    """
    Get integer type environment variable.

    Args:
        key: Environment variable name
        default: Default value

    Returns:
        Integer value or default value
    """
    value = os.getenv(key)
    if value is None:
        return default
    try:
        return int(value)
    except (ValueError, TypeError):
        return default


def get_env_bool(key: str, default: bool = False) -> bool:
    """
    Get boolean type environment variable.

    Args:
        key: Environment variable name
        default: Default value

    Returns:
        Boolean value
    """
    value = os.getenv(key, "").lower()
    if value in ("true", "1", "yes", "on"):
        return True
    elif value in ("false", "0", "no", "off"):
        return False
    return default


def build_openai_client_kwargs(
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    organization: Optional[str] = None,
    timeout: Optional[float] = None,
    max_retries: int = 2,
    default_headers: Optional[Dict[str, str]] = None,
    default_query: Optional[Dict[str, str]] = None,
    http_client: Optional[Any] = None,
    **extra_kwargs
) -> Dict[str, Any]:
    """
    Build OpenAI client parameters.

    Parameter priority: code parameters > environment variables > default values

    Args:
        api_key: API key
        base_url: API endpoint
        organization: Organization ID
        timeout: Timeout in seconds
        max_retries: Maximum number of retries
        default_headers: Default request headers
        default_query: Default query parameters
        http_client: Custom HTTP client
        **extra_kwargs: Other parameters

    Returns:
        OpenAI client parameter dictionary

    Raises:
        ConfigError: Missing required API key
    """
    # Get API key
    final_api_key = api_key or get_env_value("OPENAI_API_KEY")
    if not final_api_key:
        raise ConfigError("Must provide OpenAI API key or set OPENAI_API_KEY environment variable")

    # Build base parameters
    client_kwargs = {
        "api_key": final_api_key,
        "max_retries": max_retries,
    }

    # Handle base_url (parameter first, then environment variable)
    if base_url is not None:
        client_kwargs["base_url"] = base_url
    elif get_env_value("OPENAI_BASE_URL"):
        client_kwargs["base_url"] = get_env_value("OPENAI_BASE_URL")

    # Handle organization
    if organization is not None:
        client_kwargs["organization"] = organization
    elif get_env_value("OPENAI_ORGANIZATION"):
        client_kwargs["organization"] = get_env_value("OPENAI_ORGANIZATION")

    # Handle timeout
    if timeout is not None:
        client_kwargs["timeout"] = timeout
    else:
        env_timeout = get_env_float("OPENAI_TIMEOUT")
        if env_timeout is not None:
            client_kwargs["timeout"] = env_timeout

    # Handle other optional parameters
    if default_headers is not None:
        client_kwargs["default_headers"] = default_headers
    if default_query is not None:
        client_kwargs["default_query"] = default_query
    if http_client is not None:
        client_kwargs["http_client"] = http_client

    # Add extra parameters
    client_kwargs.update(extra_kwargs)

    return client_kwargs


def get_default_model() -> str:
    """Get default model name"""
    return get_env_value("OPENAI_MODEL", "gpt-4o-mini")


def get_default_max_iterations() -> int:
    """Get default maximum iteration count"""
    return get_env_int("MAX_ITERATIONS", 10)


def get_default_verbose() -> bool:
    """Get default verbose logging setting"""
    return get_env_bool("VERBOSE", True)


def get_user_skills_directories() -> list:
    """
    Get user-defined skills directories from environment variable.

    Environment variable format: SKILLS_DIRECTORIES=/path/to/skills1:/path/to/skills2
    (paths separated by ':' on Unix or ';' on Windows)

    Returns:
        List of Path objects for user skills directories
    """
    import os
    from pathlib import Path

    skills_dirs_str = get_env_value("SKILLS_DIRECTORIES", "")
    if not skills_dirs_str:
        return []

    # Use appropriate separator based on OS
    separator = ";" if os.name == "nt" else ":"
    paths = skills_dirs_str.split(separator)

    # Filter out empty strings and convert to Path objects
    return [Path(p.strip()) for p in paths if p.strip()]


def get_system_skills_directory() -> "Path":
    """
    Get system built-in skills directory.

    Returns:
        Path to system skills directory (default: project_root/skills)
    """
    from pathlib import Path

    skills_dir = get_env_value("SYSTEM_SKILLS_DIR")
    if skills_dir:
        return Path(skills_dir)

    # Get project root directory (relative to this config.py file)
    # config.py is at: project_root/src/core/config.py
    # So project root is: ../../ from config.py
    project_root = Path(__file__).parent.parent.parent
    return project_root / "skills"

"""
Exception Classes

Centralized management of all custom exception types.
"""


class ToolError(Exception):
    """Tool execution error"""
    pass


class ToolValidationError(ToolError):
    """Tool parameter validation error"""
    pass


class ConfigError(Exception):
    """Configuration error"""
    pass

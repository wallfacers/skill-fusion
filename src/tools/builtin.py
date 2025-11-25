"""
Built-in Tools Module

Provides basic utility tool functions using zero-config @tool() decorator.
"""

from datetime import datetime

from .registry import tool
from .error_formatter import format_tool_error


# ==================== Basic Tool Functions ====================

@tool()
def calculator(expression: str) -> str:
    """
    Calculate mathematical expressions with basic arithmetic operations.

    Args:
        expression: Mathematical expression string, e.g., "2 + 3 * 4" or "(10 + 5) / 3"

    Returns:
        Calculation result as string, or formatted error message if expression is invalid

    Examples:
        >>> calculator("2 + 3")
        '5.0'
        >>> calculator("10 * (5 + 3)")
        '80.0'
    """
    try:
        # Safely evaluate mathematical expression (basic operations only)
        result = eval(expression, {"__builtins__": {}}, {})
        return str(float(result))
    except Exception as e:
        # Business-level error: invalid expression syntax
        return format_tool_error(
            tool_name="calculator",
            error_message=f"Cannot evaluate expression: `{expression}`",
            error_details=f"Error details: {str(e)}\n\nThis tool only supports basic arithmetic operations (+, -, *, /, **, %, //) with numbers and parentheses.",
            correct_example='calculator(expression="2 + 3 * 4")  # Returns: "14.0"',
            additional_examples=[
                'calculator(expression="(10 + 5) / 3")  # Returns: "5.0"',
                'calculator(expression="2 ** 8")  # Returns: "256.0"',
                'calculator(expression="17 % 5")  # Returns: "2.0"'
            ]
        )


@tool()
def get_current_time() -> str:
    """
    Get current date and time in formatted string.

    Returns:
        Current date and time in YYYY-MM-DD HH:MM:SS format

    Example:
        >>> get_current_time()
        '2024-01-15 14:30:45'
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

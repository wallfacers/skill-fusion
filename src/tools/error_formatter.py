"""
Tool Error Formatter Module

Provides utilities to format business-level errors in markdown format with examples.
System-level errors should still be raised as exceptions.
"""

from typing import Optional, Dict, Any, List


def format_tool_error(
    tool_name: str,
    error_message: str,
    error_details: Optional[str] = None,
    correct_example: Optional[str] = None,
    additional_examples: Optional[List[str]] = None
) -> str:
    """
    Format a business-level tool error as markdown with helpful information.

    Args:
        tool_name: Name of the tool that encountered an error
        error_message: Brief description of the error
        error_details: Optional detailed explanation of what went wrong
        correct_example: Optional example of correct usage
        additional_examples: Optional list of additional correct usage examples

    Returns:
        Formatted markdown error message

    Example:
        >>> format_tool_error(
        ...     tool_name="calculator",
        ...     error_message="Invalid expression syntax",
        ...     error_details="The expression contains undefined variables or invalid operators.",
        ...     correct_example='calculator(expression="2 + 3 * 4")'
        ... )
    """
    lines = [
        f"# [ERROR] Tool Error: {tool_name}",
        "",
        f"## Error Message",
        f"{error_message}",
        ""
    ]

    if error_details:
        lines.extend([
            f"## Details",
            f"{error_details}",
            ""
        ])

    if correct_example or additional_examples:
        lines.extend([
            f"## Correct Usage Examples",
            ""
        ])

        if correct_example:
            lines.extend([
                "```python",
                correct_example,
                "```",
                ""
            ])

        if additional_examples:
            for i, example in enumerate(additional_examples, 1):
                lines.extend([
                    f"### Example {i + (1 if correct_example else 0)}",
                    "```python",
                    example,
                    "```",
                    ""
                ])

    return "\n".join(lines)


def format_validation_error(
    tool_name: str,
    parameter_name: str,
    expected_type: str,
    received_value: Any,
    correct_example: Optional[str] = None
) -> str:
    """
    Format a parameter validation error.

    Args:
        tool_name: Name of the tool
        parameter_name: Name of the invalid parameter
        expected_type: Expected parameter type/format
        received_value: The actual value received
        correct_example: Optional correct usage example

    Returns:
        Formatted markdown error message

    Example:
        >>> format_validation_error(
        ...     tool_name="read_text_file",
        ...     parameter_name="head",
        ...     expected_type="positive integer",
        ...     received_value=-5,
        ...     correct_example='read_text_file(path="file.txt", head=10)'
        ... )
    """
    lines = [
        f"# [ERROR] Parameter Validation Error: {tool_name}",
        "",
        f"## Error Message",
        f"Invalid parameter `{parameter_name}`",
        "",
        f"## Details",
        f"- **Parameter**: `{parameter_name}`",
        f"- **Expected**: {expected_type}",
        f"- **Received**: `{received_value}` (type: {type(received_value).__name__})",
        ""
    ]

    if correct_example:
        lines.extend([
            f"## Correct Usage Example",
            "```python",
            correct_example,
            "```",
            ""
        ])

    return "\n".join(lines)


def format_not_found_error(
    tool_name: str,
    resource_type: str,
    resource_identifier: str,
    suggestions: Optional[List[str]] = None,
    correct_example: Optional[str] = None
) -> str:
    """
    Format a "not found" error for resources.

    Args:
        tool_name: Name of the tool
        resource_type: Type of resource (e.g., "file", "directory", "text pattern")
        resource_identifier: The identifier that was not found
        suggestions: Optional list of suggestions to resolve the issue
        correct_example: Optional correct usage example

    Returns:
        Formatted markdown error message

    Example:
        >>> format_not_found_error(
        ...     tool_name="edit_file",
        ...     resource_type="text pattern",
        ...     resource_identifier="DEBUG = False",
        ...     suggestions=["Verify the exact text exists in the file", "Check for extra whitespace"],
        ...     correct_example='edit_file(path="config.py", edits=[{"oldText": "DEBUG = True", "newText": "DEBUG = False"}])'
        ... )
    """
    lines = [
        f"# [ERROR] Not Found Error: {tool_name}",
        "",
        f"## Error Message",
        f"{resource_type.capitalize()} not found: `{resource_identifier}`",
        ""
    ]

    if suggestions:
        lines.extend([
            f"## Suggestions",
            ""
        ])
        for suggestion in suggestions:
            lines.append(f"- {suggestion}")
        lines.append("")

    if correct_example:
        lines.extend([
            f"## Correct Usage Example",
            "```python",
            correct_example,
            "```",
            ""
        ])

    return "\n".join(lines)


def format_conflict_error(
    tool_name: str,
    conflict_description: str,
    conflicting_parameters: Dict[str, Any],
    resolution: str,
    correct_example: Optional[str] = None
) -> str:
    """
    Format a parameter conflict error.

    Args:
        tool_name: Name of the tool
        conflict_description: Description of the conflict
        conflicting_parameters: Dictionary of conflicting parameter names and values
        resolution: How to resolve the conflict
        correct_example: Optional correct usage example

    Returns:
        Formatted markdown error message

    Example:
        >>> format_conflict_error(
        ...     tool_name="read_text_file",
        ...     conflict_description="Cannot specify both head and tail parameters",
        ...     conflicting_parameters={"head": 10, "tail": 20},
        ...     resolution="Choose either head OR tail, not both",
        ...     correct_example='read_text_file(path="file.txt", head=10)'
        ... )
    """
    lines = [
        f"# [ERROR] Parameter Conflict Error: {tool_name}",
        "",
        f"## Error Message",
        f"{conflict_description}",
        "",
        f"## Conflicting Parameters",
        ""
    ]

    for param_name, param_value in conflicting_parameters.items():
        lines.append(f"- `{param_name}` = `{param_value}`")

    lines.extend([
        "",
        f"## Resolution",
        f"{resolution}",
        ""
    ])

    if correct_example:
        lines.extend([
            f"## Correct Usage Example",
            "```python",
            correct_example,
            "```",
            ""
        ])

    return "\n".join(lines)

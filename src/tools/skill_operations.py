"""
Skill Tools Module

Provides tools for interacting with agent skills.
"""

import json
from pathlib import Path
from typing import Optional, List, Dict, Any

from .registry import tool
from .error_formatter import format_not_found_error, format_tool_error
from .shell_executor import ShellExecutor, get_default_executor
from ..skills.manager import SkillManager


# Global skill manager instance (will be set by ReActAgent)
_skill_manager: Optional[SkillManager] = None


def set_skill_manager(manager: SkillManager) -> None:
    """
    Set the global skill manager instance.

    Args:
        manager: SkillManager instance
    """
    global _skill_manager
    _skill_manager = manager


@tool()
def list_skills() -> str:
    """
    List all available skills with their names and descriptions.

    Returns:
        JSON string containing list of skills with metadata

    Examples:
        >>> list_skills()
        '[{"name": "pdf", "description": "PDF manipulation and form filling"}, ...]'
    """
    if _skill_manager is None:
        return json.dumps({"error": "Skill manager not initialized"})

    skills = _skill_manager.list_skills()
    return json.dumps(skills, indent=2)


@tool()
def read_skill(skill_name: str) -> str:
    """
    Read the full content of a skill's SKILL.md file.

    Use this when you need to understand the detailed instructions for a skill.

    Args:
        skill_name: Name of the skill to read

    Returns:
        Full content of the skill's SKILL.md file

    Raises:
        ValueError: If skill manager not initialized (system-level error)

    Examples:
        >>> read_skill("pdf")
        '---\\nname: pdf\\ndescription: PDF manipulation\\n---\\n\\n# PDF Skill\\n...'
    """
    # System-level error
    if _skill_manager is None:
        raise ValueError("Skill manager not initialized")

    skill = _skill_manager.get_skill(skill_name)

    # Business-level error
    if skill is None:
        # Get list of available skills for suggestions
        available_skills = _skill_manager.list_skills()
        skill_names = [s['name'] for s in available_skills]

        return format_not_found_error(
            tool_name="read_skill",
            resource_type="skill",
            resource_identifier=skill_name,
            suggestions=[
                f"Available skills: {', '.join(skill_names)}",
                "Use list_skills() to see all available skills with descriptions"
            ],
            correct_example=f'''# First, list all available skills
skills = list_skills()

# Then read a specific skill
read_skill(skill_name="{skill_names[0] if skill_names else 'example'}")'''
        )

    return skill.get_skill_md_content()


@tool()
def list_skill_files(skill_name: str) -> str:
    """
    List all files in a skill's directory.

    Use this to discover additional documentation or script files within a skill.

    Args:
        skill_name: Name of the skill

    Returns:
        JSON string containing list of file paths relative to skill directory

    Raises:
        ValueError: If skill manager not initialized (system-level error)

    Examples:
        >>> list_skill_files("pdf")
        '["SKILL.md", "forms.md", "reference.md", "scripts/fill_form.py"]'
    """
    # System-level error
    if _skill_manager is None:
        raise ValueError("Skill manager not initialized")

    skill = _skill_manager.get_skill(skill_name)

    # Business-level error
    if skill is None:
        available_skills = _skill_manager.list_skills()
        skill_names = [s['name'] for s in available_skills]

        return format_not_found_error(
            tool_name="list_skill_files",
            resource_type="skill",
            resource_identifier=skill_name,
            suggestions=[
                f"Available skills: {', '.join(skill_names)}",
                "Use list_skills() to see all available skills"
            ],
            correct_example=f'list_skill_files(skill_name="{skill_names[0] if skill_names else "example"}")'
        )

    files = skill.list_files()
    return json.dumps(files, indent=2)


@tool()
def read_skill_file(skill_name: str, file_path: str) -> str:
    """
    Read a specific file from a skill's directory.

    Use this to access additional documentation (like forms.md, reference.md) or
    view script contents within a skill.

    Args:
        skill_name: Name of the skill
        file_path: Relative path to the file within the skill directory

    Returns:
        File contents as string

    Raises:
        ValueError: If skill manager not initialized (system-level error)

    Examples:
        >>> read_skill_file("pdf", "forms.md")
        '# PDF Form Filling Instructions\\n...'
        >>> read_skill_file("pdf", "scripts/fill_form.py")
        'import sys\\n...'
    """
    # System-level error
    if _skill_manager is None:
        raise ValueError("Skill manager not initialized")

    skill = _skill_manager.get_skill(skill_name)

    # Business-level error: skill not found
    if skill is None:
        available_skills = _skill_manager.list_skills()
        skill_names = [s['name'] for s in available_skills]

        return format_not_found_error(
            tool_name="read_skill_file",
            resource_type="skill",
            resource_identifier=skill_name,
            suggestions=[
                f"Available skills: {', '.join(skill_names)}",
                "Use list_skills() to see all available skills"
            ],
            correct_example=f'''# First, list files in a skill
files = list_skill_files(skill_name="{skill_names[0] if skill_names else "example"}")

# Then read a specific file
read_skill_file(skill_name="{skill_names[0] if skill_names else "example"}", file_path="SKILL.md")'''
        )

    try:
        return skill.read_file(file_path)
    except Exception as e:
        # Business-level error: file not found in skill
        skill_files = skill.list_files()
        return format_not_found_error(
            tool_name="read_skill_file",
            resource_type="file in skill",
            resource_identifier=file_path,
            suggestions=[
                f"Available files in '{skill_name}': {', '.join(skill_files)}",
                f"Use list_skill_files(skill_name='{skill_name}') to see all available files"
            ],
            correct_example=f'read_skill_file(skill_name="{skill_name}", file_path="{skill_files[0] if skill_files else "SKILL.md"}")'
        )


@tool()
def get_skill_script_path(skill_name: str, script_name: str) -> str:
    """
    Get the absolute path to a script file in a skill's directory.

    Use this to get the full path to a script that you want to execute using bash tools.

    Args:
        skill_name: Name of the skill
        script_name: Relative path to the script file (e.g., "scripts/fill_form.py")

    Returns:
        JSON string with absolute path to the script

    Raises:
        ValueError: If skill manager not initialized (system-level error)

    Examples:
        >>> get_skill_script_path("pdf", "scripts/fill_form.py")
        '{"script_path": "/absolute/path/to/skills/pdf/scripts/fill_form.py"}'
    """
    # System-level error
    if _skill_manager is None:
        raise ValueError("Skill manager not initialized")

    skill = _skill_manager.get_skill(skill_name)

    # Business-level error: skill not found
    if skill is None:
        available_skills = _skill_manager.list_skills()
        skill_names = [s['name'] for s in available_skills]

        return format_not_found_error(
            tool_name="get_skill_script_path",
            resource_type="skill",
            resource_identifier=skill_name,
            suggestions=[
                f"Available skills: {', '.join(skill_names)}",
                "Use list_skills() to see all available skills"
            ],
            correct_example=f'get_skill_script_path(skill_name="{skill_names[0] if skill_names else "example"}", script_name="scripts/example.py")'
        )

    script_path = skill.get_script_path(script_name)

    # Business-level error: script not found
    if script_path is None:
        skill_files = skill.list_files()
        return format_not_found_error(
            tool_name="get_skill_script_path",
            resource_type="script in skill",
            resource_identifier=script_name,
            suggestions=[
                f"Available files in '{skill_name}': {', '.join(skill_files)}",
                f"Use list_skill_files(skill_name='{skill_name}') to see all available files",
                "Make sure the script file exists in the skill directory"
            ],
            correct_example=f'''# First, list all files in the skill
files = list_skill_files(skill_name="{skill_name}")

# Then get the path to a script
get_skill_script_path(skill_name="{skill_name}", script_name="scripts/example.py")'''
        )

    return json.dumps({"script_path": str(script_path)}, indent=2)


@tool()
def execute_skill_script(
    skill_name: str,
    script_name: str,
    args: Optional[List[str]] = None,
    timeout: int = 300
) -> str:
    """
    Execute a Python script from a skill's directory.

    Supports cross-platform execution (Linux, Mac, Windows).
    Uses ShellExecutor for unified command execution.

    Args:
        skill_name: Name of the skill
        script_name: Relative path to the script file (e.g., "scripts/process.py")
        args: Optional list of command-line arguments to pass to the script
        timeout: Timeout in seconds (default: 300, max: 600)

    Returns:
        JSON string containing execution result with stdout, stderr, and exit code

    Raises:
        ValueError: If skill manager not initialized (system-level error)

    Examples:
        >>> execute_skill_script("pdf", "scripts/fill_form.py", args=["input.pdf", "output.pdf"])
        '{"success": true, "stdout": "...", "stderr": "", "exit_code": 0}'
    """
    # System-level error
    if _skill_manager is None:
        raise ValueError("Skill manager not initialized")

    # Validate timeout
    if timeout > 600:
        return format_tool_error(
            tool_name="execute_skill_script",
            error_message="Timeout too large",
            error_details=f"Maximum timeout is 600 seconds, but got {timeout} seconds.",
            correct_example='execute_skill_script(skill_name="pdf", script_name="scripts/process.py", timeout=300)'
        )

    skill = _skill_manager.get_skill(skill_name)

    # Business-level error: skill not found
    if skill is None:
        available_skills = _skill_manager.list_skills()
        skill_names = [s['name'] for s in available_skills]

        return format_not_found_error(
            tool_name="execute_skill_script",
            resource_type="skill",
            resource_identifier=skill_name,
            suggestions=[
                f"Available skills: {', '.join(skill_names)}",
                "Use list_skills() to see all available skills"
            ],
            correct_example=f'execute_skill_script(skill_name="{skill_names[0] if skill_names else "example"}", script_name="scripts/process.py")'
        )

    # Get script path
    script_path = skill.get_script_path(script_name)

    # Business-level error: script not found
    if script_path is None:
        skill_files = skill.list_files()
        # Filter for Python files
        py_files = [f for f in skill_files if f.endswith('.py')]

        return format_not_found_error(
            tool_name="execute_skill_script",
            resource_type="script in skill",
            resource_identifier=script_name,
            suggestions=[
                f"Available Python files in '{skill_name}': {', '.join(py_files) if py_files else 'None'}",
                f"Use list_skill_files(skill_name='{skill_name}') to see all files",
                "Make sure the script path is correct (e.g., 'scripts/process.py')"
            ],
            correct_example=f'execute_skill_script(skill_name="{skill_name}", script_name="{py_files[0] if py_files else "scripts/example.py"}")'
        )

    # Business-level error: not a Python file
    if not str(script_path).endswith('.py'):
        return format_tool_error(
            tool_name="execute_skill_script",
            error_message=f"Script is not a Python file: {script_name}",
            error_details="This tool only supports executing Python (.py) scripts.",
            correct_example=f'execute_skill_script(skill_name="{skill_name}", script_name="scripts/process.py")'
        )

    # Use ShellExecutor for cross-platform execution
    executor = ShellExecutor(
        working_dir=skill.skill_dir,
        timeout=timeout
    )

    result = executor.execute_script(
        script_path=script_path,
        args=args,
        timeout=timeout
    )

    return json.dumps(result, indent=2)


@tool()
def execute_python_code(
    code: str,
    working_dir: Optional[str] = None,
    timeout: int = 60,
    context_vars: Optional[Dict[str, Any]] = None
) -> str:
    """
    Execute Python code string in a temporary file.

    Useful for running code snippets from skill documentation.
    Uses ShellExecutor for cross-platform execution (Linux, Mac, Windows).

    Args:
        code: Python code string to execute
        working_dir: Optional working directory (defaults to current directory)
        timeout: Timeout in seconds (default: 60, max: 300)
        context_vars: Optional dictionary of variables to inject (as JSON string)

    Returns:
        JSON string containing execution result with stdout, stderr, and exit code

    Raises:
        ValueError: If code is empty or timeout is invalid (system-level error)

    Examples:
        >>> execute_python_code("print('Hello World')")
        '{"success": true, "stdout": "Hello World\\n", "stderr": "", "exit_code": 0}'

        >>> execute_python_code("import sys\\nprint(sys.version)")
        '{"success": true, "stdout": "3.9.0 ...\\n", "stderr": "", "exit_code": 0}'

        >>> # With context variables
        >>> execute_python_code(
        ...     "print(f'Name: {name}, Age: {age}')",
        ...     context_vars={"name": "Alice", "age": 30}
        ... )
    """
    # Validate code
    if not code or not code.strip():
        return format_tool_error(
            tool_name="execute_python_code",
            error_message="Empty code provided",
            error_details="The code parameter cannot be empty.",
            correct_example='execute_python_code(code="print(\'Hello World\')")'
        )

    # Validate timeout
    if timeout > 300:
        return format_tool_error(
            tool_name="execute_python_code",
            error_message="Timeout too large",
            error_details=f"Maximum timeout is 300 seconds, but got {timeout} seconds.",
            correct_example='execute_python_code(code="print(\'test\')", timeout=60)'
        )

    # Prepare working directory
    if working_dir is None:
        work_dir = Path.cwd()
    else:
        work_dir = Path(working_dir)
        if not work_dir.exists():
            return format_tool_error(
                tool_name="execute_python_code",
                error_message=f"Working directory does not exist: {working_dir}",
                error_details="Please provide a valid directory path.",
                correct_example='execute_python_code(code="print(\'test\')", working_dir=".")'
            )

    # Use ShellExecutor for cross-platform execution
    executor = ShellExecutor(
        working_dir=work_dir,
        timeout=timeout
    )

    result = executor.execute_python(
        code=code,
        timeout=timeout,
        context_vars=context_vars
    )

    # Add code length to result
    result["code_length"] = len(code)

    return json.dumps(result, indent=2)



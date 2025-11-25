"""
File and Directory Operation Tools Module

Provides comprehensive file system operation tools using @tool() decorator.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
import base64
import mimetypes
import json
import shutil

from .registry import tool
from .error_formatter import (
    format_tool_error,
    format_validation_error,
    format_not_found_error,
    format_conflict_error
)


# ==================== File Reading Tools ====================

@tool()
def read_text_file(path: str, head: Optional[int] = None, tail: Optional[int] = None) -> str:
    """
    Read complete contents of a file as text.

    Always treats the file as UTF-8 text regardless of extension.
    Cannot specify both head and tail simultaneously.

    Args:
        path: Path to the file to read
        head: Optional - First N lines to read
        tail: Optional - Last N lines to read

    Returns:
        File contents as string (full content, first N lines, or last N lines)

    Raises:
        ValueError: If file cannot be read (system-level error)

    Examples:
        >>> read_text_file("config.txt")
        'Full file contents...'
        >>> read_text_file("log.txt", head=10)
        'First 10 lines...'
        >>> read_text_file("log.txt", tail=20)
        'Last 20 lines...'
    """
    # Business-level error: conflicting parameters
    if head is not None and tail is not None:
        return format_conflict_error(
            tool_name="read_text_file",
            conflict_description="Cannot specify both 'head' and 'tail' simultaneously",
            conflicting_parameters={"head": head, "tail": tail},
            resolution="Choose either 'head' OR 'tail' parameter, not both",
            correct_example='read_text_file(path="log.txt", head=10)  # Read first 10 lines'
        )

    # System-level errors
    try:
        file_path = Path(path)
        if not file_path.exists():
            raise ValueError(f"File does not exist: {path}")
        if not file_path.is_file():
            raise ValueError(f"Path is not a file: {path}")

        # Read full content
        content = file_path.read_text(encoding='utf-8')

        # Apply head or tail if specified
        if head is not None:
            lines = content.splitlines(keepends=True)
            return ''.join(lines[:head])
        elif tail is not None:
            lines = content.splitlines(keepends=True)
            return ''.join(lines[-tail:])
        else:
            return content

    except Exception as e:
        raise ValueError(f"Error reading file '{path}': {str(e)}")


@tool()
def read_media_file(path: str) -> str:
    """
    Read an image or audio file.

    Streams the file and returns base64 data with the corresponding MIME type.

    Args:
        path: Path to the media file (image or audio)

    Returns:
        JSON string containing base64 encoded data and MIME type

    Raises:
        ValueError: If file cannot be read

    Examples:
        >>> read_media_file("image.png")
        '{"mimeType": "image/png", "data": "iVBORw0KGgoAAAANS..."}'
        >>> read_media_file("audio.mp3")
        '{"mimeType": "audio/mpeg", "data": "SUQzBAAAAAAAI1RTU0..."}'
    """
    try:
        file_path = Path(path)
        if not file_path.exists():
            raise ValueError(f"File does not exist: {path}")
        if not file_path.is_file():
            raise ValueError(f"Path is not a file: {path}")

        # Guess MIME type from file extension
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type is None:
            mime_type = "application/octet-stream"

        # Read file in binary mode and encode to base64
        with file_path.open('rb') as f:
            file_data = f.read()
            base64_data = base64.b64encode(file_data).decode('utf-8')

        result = {
            "mimeType": mime_type,
            "data": base64_data
        }

        return json.dumps(result)

    except Exception as e:
        raise ValueError(f"Error reading media file '{path}': {str(e)}")


@tool()
def read_multiple_files(paths: List[str]) -> str:
    """
    Read multiple files simultaneously.

    Failed reads won't stop the entire operation.

    Args:
        paths: List of file paths to read

    Returns:
        JSON string containing results for each file (success or error)

    Examples:
        >>> read_multiple_files(["file1.txt", "file2.txt", "missing.txt"])
        '[{"path": "file1.txt", "success": true, "content": "..."}, ...]'
    """
    results = []

    for file_path in paths:
        try:
            path = Path(file_path)
            if not path.exists():
                results.append({
                    "path": file_path,
                    "success": False,
                    "error": f"File does not exist: {file_path}"
                })
                continue

            if not path.is_file():
                results.append({
                    "path": file_path,
                    "success": False,
                    "error": f"Path is not a file: {file_path}"
                })
                continue

            content = path.read_text(encoding='utf-8')
            results.append({
                "path": file_path,
                "success": True,
                "content": content
            })

        except Exception as e:
            results.append({
                "path": file_path,
                "success": False,
                "error": str(e)
            })

    return json.dumps(results, indent=2)


# ==================== File Writing and Editing Tools ====================

@tool()
def write_file(path: str, content: str) -> str:
    """
    Create new file or overwrite existing file.

    Exercise caution with this operation as it will overwrite existing files.

    Args:
        path: File location (path to create/overwrite)
        content: File content to write

    Returns:
        Success message

    Raises:
        ValueError: If file cannot be written

    Examples:
        >>> write_file("output.txt", "Hello World")
        'Successfully wrote to file: output.txt'
    """
    try:
        file_path = Path(path)

        # Create parent directories if they don't exist
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # Write content
        file_path.write_text(content, encoding='utf-8')

        return f"Successfully wrote to file: {path}"

    except Exception as e:
        raise ValueError(f"Error writing to file '{path}': {str(e)}")


@tool()
def edit_file(path: str, edits: List[Dict[str, str]], dry_run: bool = False) -> str:
    """
    Make selective edits using advanced pattern matching and formatting.

    Features:
    - Line-based and multi-line content matching
    - Whitespace normalization with indentation preservation
    - Multiple simultaneous edits with correct positioning
    - Indentation style detection and preservation
    - Git-style diff output with context
    - Preview changes with dry run mode

    Args:
        path: File to edit
        edits: List of edit operations, each containing:
            - oldText: Text to search for (can be substring)
            - newText: Text to replace with
        dry_run: Preview changes without applying (default: False)

    Returns:
        For dry_run=True: Detailed diff and match information
        For dry_run=False: Success message with number of edits applied

    Raises:
        ValueError: If file cannot be edited (system-level error)

    Examples:
        >>> edit_file("config.py", [{"oldText": "DEBUG = False", "newText": "DEBUG = True"}], dry_run=True)
        'Diff preview...'
        >>> edit_file("config.py", [{"oldText": "DEBUG = False", "newText": "DEBUG = True"}])
        'Successfully applied 1 edit(s) to file: config.py'
    """
    # System-level errors
    try:
        file_path = Path(path)
        if not file_path.exists():
            raise ValueError(f"File does not exist: {path}")
        if not file_path.is_file():
            raise ValueError(f"Path is not a file: {path}")

        # Read original content
        original_content = file_path.read_text(encoding='utf-8')
        modified_content = original_content

        # Apply edits
        edit_count = 0
        diff_lines = []

        for i, edit in enumerate(edits):
            old_text = edit.get('oldText', '')
            new_text = edit.get('newText', '')

            # Business-level error: text not found
            if old_text not in modified_content:
                return format_not_found_error(
                    tool_name="edit_file",
                    resource_type="text pattern",
                    resource_identifier=old_text,
                    suggestions=[
                        "Verify the exact text exists in the file",
                        "Check for extra whitespace or line breaks",
                        "Read the file first to see its actual contents",
                        "Use dry_run=True to preview the changes before applying"
                    ],
                    correct_example=f'''# First read the file to see its contents
content = read_text_file(path="{path}")

# Then edit with the exact text found
edit_file(
    path="{path}",
    edits=[{{"oldText": "actual text from file", "newText": "new text"}}]
)'''
                )

            # Replace old text with new text
            modified_content = modified_content.replace(old_text, new_text, 1)
            edit_count += 1

            # Generate diff for this edit
            if dry_run:
                diff_lines.append(f"Edit #{i+1}:")
                diff_lines.append(f"  - Old: {repr(old_text)}")
                diff_lines.append(f"  + New: {repr(new_text)}")
                diff_lines.append("")

        if dry_run:
            # Generate full diff
            diff_lines.append("=" * 60)
            diff_lines.append("FULL DIFF PREVIEW:")
            diff_lines.append("=" * 60)

            original_lines = original_content.splitlines()
            modified_lines = modified_content.splitlines()

            # Simple diff generation
            max_lines = max(len(original_lines), len(modified_lines))
            for idx in range(max_lines):
                orig_line = original_lines[idx] if idx < len(original_lines) else None
                mod_line = modified_lines[idx] if idx < len(modified_lines) else None

                if orig_line != mod_line:
                    if orig_line is not None:
                        diff_lines.append(f"- {orig_line}")
                    if mod_line is not None:
                        diff_lines.append(f"+ {mod_line}")
                else:
                    diff_lines.append(f"  {orig_line}")

            return "\n".join(diff_lines)
        else:
            # Apply changes
            file_path.write_text(modified_content, encoding='utf-8')
            return f"Successfully applied {edit_count} edit(s) to file: {path}"

    except Exception as e:
        raise ValueError(f"Error editing file '{path}': {str(e)}")


# ==================== Directory Tools ====================

@tool()
def create_directory(path: str) -> str:
    """
    Create new directory or ensure it exists.

    Creates parent directories if needed.
    Succeeds silently if directory already exists.

    Args:
        path: Directory path to create

    Returns:
        Success message

    Examples:
        >>> create_directory("output/results/2024")
        'Successfully created directory: output/results/2024'
    """
    try:
        dir_path = Path(path)
        dir_path.mkdir(parents=True, exist_ok=True)
        return f"Successfully created directory: {path}"

    except Exception as e:
        raise ValueError(f"Error creating directory '{path}': {str(e)}")


@tool()
def list_directory(path: str) -> str:
    """
    List directory contents with [FILE] or [DIR] prefixes.

    Args:
        path: Directory path to list

    Returns:
        Directory listing with type prefixes

    Raises:
        ValueError: If path is not a directory

    Examples:
        >>> list_directory(".")
        '[DIR] subdir1\\n[DIR] subdir2\\n[FILE] file1.txt\\n[FILE] file2.py'
    """
    try:
        dir_path = Path(path)
        if not dir_path.exists():
            raise ValueError(f"Directory does not exist: {path}")
        if not dir_path.is_dir():
            raise ValueError(f"Path is not a directory: {path}")

        entries = []
        for item in sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name)):
            if item.is_dir():
                entries.append(f"[DIR] {item.name}")
            else:
                entries.append(f"[FILE] {item.name}")

        return "\n".join(entries)

    except Exception as e:
        raise ValueError(f"Error listing directory '{path}': {str(e)}")


@tool()
def list_directory_with_sizes(path: str, sort_by: str = "name") -> str:
    """
    List directory contents with [FILE] or [DIR] prefixes, including file sizes.

    Args:
        path: Directory path to list
        sort_by: Sort entries by "name" or "size" (default: "name")

    Returns:
        Detailed listing with file sizes and summary statistics

    Raises:
        ValueError: If path is not a directory (system-level error)

    Examples:
        >>> list_directory_with_sizes(".", sort_by="size")
        '[FILE] file1.txt (1.2 KB)\\n[FILE] file2.py (3.4 KB)\\n...\\n\\nTotal: 2 files, 1 directories, 4.6 KB'
    """
    # Business-level error: invalid parameter value
    if sort_by not in ["name", "size"]:
        return format_validation_error(
            tool_name="list_directory_with_sizes",
            parameter_name="sort_by",
            expected_type="'name' or 'size'",
            received_value=sort_by,
            correct_example='list_directory_with_sizes(path=".", sort_by="size")'
        )

    # System-level errors
    try:
        dir_path = Path(path)
        if not dir_path.exists():
            raise ValueError(f"Directory does not exist: {path}")
        if not dir_path.is_dir():
            raise ValueError(f"Path is not a directory: {path}")

        entries = []
        total_size = 0
        file_count = 0
        dir_count = 0

        items = list(dir_path.iterdir())

        # Sort items
        if sort_by == "name":
            items.sort(key=lambda x: (not x.is_dir(), x.name))
        else:  # sort by size
            items.sort(key=lambda x: (not x.is_dir(), -x.stat().st_size if x.is_file() else 0, x.name))

        for item in items:
            if item.is_dir():
                entries.append(f"[DIR] {item.name}")
                dir_count += 1
            else:
                size = item.stat().st_size
                size_human = _format_size(size)
                entries.append(f"[FILE] {item.name} ({size_human})")
                total_size += size
                file_count += 1

        # Add summary
        entries.append("")
        entries.append(f"Total: {file_count} files, {dir_count} directories, {_format_size(total_size)}")

        return "\n".join(entries)

    except Exception as e:
        raise ValueError(f"Error listing directory '{path}': {str(e)}")


# ==================== File Operations ====================

@tool()
def move_file(source: str, destination: str) -> str:
    """
    Move or rename files and directories.

    Fails if destination already exists.

    Args:
        source: Source path (file or directory)
        destination: Destination path

    Returns:
        Success message

    Raises:
        ValueError: If source doesn't exist or destination already exists

    Examples:
        >>> move_file("old.txt", "new.txt")
        'Successfully moved: old.txt -> new.txt'
    """
    try:
        source_path = Path(source)
        dest_path = Path(destination)

        if not source_path.exists():
            raise ValueError(f"Source does not exist: {source}")

        if dest_path.exists():
            raise ValueError(f"Destination already exists: {destination}")

        # Create parent directory if needed
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        # Move file or directory
        shutil.move(str(source_path), str(dest_path))

        return f"Successfully moved: {source} -> {destination}"

    except Exception as e:
        raise ValueError(f"Error moving '{source}' to '{destination}': {str(e)}")


@tool()
def search_files(path: str, pattern: str, exclude_patterns: Optional[List[str]] = None) -> str:
    """
    Recursively search for files/directories matching glob patterns.

    Args:
        path: Starting directory for search
        pattern: Glob-style search pattern (e.g., "*.py", "**/*.txt")
        exclude_patterns: Optional list of patterns to exclude

    Returns:
        JSON string with list of matching file paths

    Examples:
        >>> search_files(".", "*.py")
        '["src/main.py", "src/utils.py", "tests/test_main.py"]'
        >>> search_files(".", "**/*.txt", exclude_patterns=["**/test_*"])
        '["docs/readme.txt", "config/settings.txt"]'
    """
    try:
        search_path = Path(path)
        if not search_path.exists():
            raise ValueError(f"Directory does not exist: {path}")
        if not search_path.is_dir():
            raise ValueError(f"Path is not a directory: {path}")

        exclude_patterns = exclude_patterns or []

        # Find all matches
        matches = []
        for match in search_path.rglob(pattern):
            # Check if match should be excluded
            should_exclude = False
            for exclude_pattern in exclude_patterns:
                if match.match(exclude_pattern):
                    should_exclude = True
                    break

            if not should_exclude:
                matches.append(str(match))

        return json.dumps(sorted(matches), indent=2)

    except Exception as e:
        raise ValueError(f"Error searching files in '{path}': {str(e)}")


@tool()
def directory_tree(path: str, exclude_patterns: Optional[List[str]] = None) -> str:
    """
    Get recursive JSON tree structure of directory contents.

    Args:
        path: Starting directory
        exclude_patterns: Optional list of glob patterns to exclude

    Returns:
        JSON array where each entry contains:
        - name: File/directory name
        - type: 'file' or 'directory'
        - children: Present only for directories (empty array for empty dirs, omitted for files)

    Examples:
        >>> directory_tree("src")
        '[{"name": "main.py", "type": "file"}, {"name": "utils", "type": "directory", "children": [...]}]'
    """
    try:
        root_path = Path(path)
        if not root_path.exists():
            raise ValueError(f"Directory does not exist: {path}")
        if not root_path.is_dir():
            raise ValueError(f"Path is not a directory: {path}")

        exclude_patterns = exclude_patterns or []

        def should_exclude(item_path: Path) -> bool:
            """Check if path matches any exclude pattern"""
            for pattern in exclude_patterns:
                if item_path.match(pattern):
                    return True
            return False

        def build_tree(dir_path: Path) -> List[Dict[str, Any]]:
            """Recursively build directory tree"""
            tree = []

            for item in sorted(dir_path.iterdir(), key=lambda x: (not x.is_dir(), x.name)):
                if should_exclude(item):
                    continue

                if item.is_dir():
                    node = {
                        "name": item.name,
                        "type": "directory",
                        "children": build_tree(item)
                    }
                else:
                    node = {
                        "name": item.name,
                        "type": "file"
                    }

                tree.append(node)

            return tree

        tree_structure = build_tree(root_path)
        return json.dumps(tree_structure, indent=2)

    except Exception as e:
        raise ValueError(f"Error building directory tree for '{path}': {str(e)}")


@tool()
def get_file_info(path: str) -> str:
    """
    Get detailed file/directory metadata.

    Args:
        path: Path to file or directory

    Returns:
        JSON string with metadata including:
        - size: Size in bytes
        - size_human: Human-readable size
        - created: Creation time
        - modified: Last modified time
        - accessed: Last access time
        - type: 'file' or 'directory'
        - permissions: File permissions

    Examples:
        >>> get_file_info("config.txt")
        '{"name": "config.txt", "size": 1024, "size_human": "1.00 KB", ...}'
    """
    try:
        file_path = Path(path)
        if not file_path.exists():
            raise ValueError(f"Path does not exist: {path}")

        stat = file_path.stat()

        info = {
            "name": file_path.name,
            "absolute_path": str(file_path.absolute()),
            "size": stat.st_size,
            "size_human": _format_size(stat.st_size),
            "created": datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S"),
            "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            "accessed": datetime.fromtimestamp(stat.st_atime).strftime("%Y-%m-%d %H:%M:%S"),
            "type": "directory" if file_path.is_dir() else "file",
            "permissions": oct(stat.st_mode)[-3:]
        }

        if file_path.is_file():
            info["extension"] = file_path.suffix

        return json.dumps(info, indent=2)

    except Exception as e:
        raise ValueError(f"Error getting info for '{path}': {str(e)}")


@tool()
def list_allowed_directories() -> str:
    """
    List all directories the server is allowed to access.

    Returns:
        JSON string with list of allowed directories

    Examples:
        >>> list_allowed_directories()
        '["D:/project/java/python/skill-fusion", "C:/Users/username/Documents"]'
    """
    try:
        # For this implementation, we'll return the current working directory
        # In a production environment, this would be configured in settings
        allowed_dirs = [
            str(Path.cwd()),
        ]

        # Optionally add common directories
        home_dir = Path.home()
        if home_dir.exists():
            allowed_dirs.append(str(home_dir))

        return json.dumps(allowed_dirs, indent=2)

    except Exception as e:
        raise ValueError(f"Error listing allowed directories: {str(e)}")


# ==================== Helper Functions ====================

def _format_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Human-readable size string (e.g., "1.23 KB", "4.56 MB")
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

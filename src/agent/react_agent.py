"""
ReAct (Reason + Act) Agent Framework - Enhanced Version

This is a ReAct loop framework implementation based on OpenAI API, supporting:
- Thought → Action → Observation loop
- OpenAI function calling (tools) mechanism
- Extensible tool system (Pydantic support)
- Custom base_url and more OpenAI parameters
- Complete logging output
- Dynamic type validation
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Callable, Optional, Union

import tiktoken
from openai import OpenAI
from pydantic import BaseModel, Field

# 导入公共模块
from .. import tools
from ..core.config import (
    build_openai_client_kwargs,
    get_system_skills_directory,
    get_user_skills_directories
)
from ..core.exceptions import ToolError, ToolValidationError
from ..tools.registry import ToolRegistry, tool
from ..tools.shell_executor import get_system_info_prompt
from ..skills.manager import SkillManager


DEFAULT_BASE_PROMPT =  """You are an intelligent assistant using the ReAct (Reason + Act) framework.

You will approach this task using the ReAct pattern, which follows this cycle:

**Thought → Action → Observation → Thought → Action → Observation → ... → Answer**

When answering questions, please follow these steps:

1. **Thought**: Analyze the problem and think about what action to take
2. **Action**: If you need to get information or perform an operation, use available tools
3. **Observation**: Observe the results returned by the tools
4. Repeat the above steps until you have enough information
5. **Final Answer**: Provide a complete answer based on the collected information
"""

DEFAULT_TOOLS = [
    # Basic tools
    tools.calculator,
    tools.get_current_time,

    # File reading tools
    tools.read_text_file,
    tools.read_media_file,
    tools.read_multiple_files,

    # File writing and editing tools
    tools.write_file,
    tools.edit_file,

    # Directory tools
    tools.create_directory,
    tools.list_directory,
    tools.list_directory_with_sizes,

    # File operations
    tools.move_file,
    tools.search_files,
    tools.directory_tree,
    tools.get_file_info,
    tools.list_allowed_directories,

    # Skill tools
    tools.list_skills,
    tools.read_skill,
    tools.list_skill_files,
    tools.read_skill_file,
    tools.get_skill_script_path,

    # Shell executor tools
    tools.execute_shell_command,
    tools.get_system_environment,
]

class ReActAgent:
    """
    ReAct Agent Main Class (Enhanced Version)

    Implements Thought → Action → Observation loop.

    New features:
    - Support for custom base_url
    - Support for more OpenAI client parameters
    - Type validation using Pydantic
    - Improved error handling
    """

    def __init__(
            self,
            api_key: Optional[str] = None,
            base_url: Optional[str] = None,
            organization: Optional[str] = None,
            model: str = "gpt-4o-mini",
            max_iterations: int = 30,
            verbose: bool = True,
            timeout: Optional[float] = None,
            max_retries: int = 2,
            default_headers: Optional[Dict[str, str]] = None,
            default_query: Optional[Dict[str, str]] = None,
            http_client: Optional[Any] = None,
            system_prompt_template: Optional[str] = None,
            register_default_tools: bool = True,
            working_directory: Optional[str] = None,
            system_skills_dir: Optional[str] = None,
            user_skills_dirs: Optional[List[str]] = None,
            max_context_tokens: int = 50000,
            max_log_length: int = 1000,
            **openai_kwargs
    ):
        """
        Initialize ReAct Agent.

        Args:
            api_key: OpenAI API key (if None, read from environment variable OPENAI_API_KEY)
            base_url: OpenAI API base URL (optional, for custom endpoints or proxies)
            organization: OpenAI organization ID (optional)
            model: Model name to use
            max_iterations: Maximum loop iterations (prevents infinite loops)
            verbose: Whether to print detailed logs
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts
            default_headers: Default request headers
            default_query: Default query parameters
            http_client: Custom HTTP client
            system_prompt_template: Custom system prompt template (optional, tool list will be inserted)
            register_default_tools: Whether to register default tools (calculator, get_current_time, file operations)
            working_directory: Custom working directory for file operations (if None, uses current directory Path.cwd())
            system_skills_dir: System built-in skills directory (if None, reads from SYSTEM_SKILLS_DIR env or defaults to ./skills)
            user_skills_dirs: List of user custom skills directories (if None, reads from SKILLS_DIRECTORIES env)
            max_context_tokens: Maximum token limit for context (default: 50000, used for message optimization)
            max_log_length: Maximum length for log output (default: 1000, longer outputs will be truncated)
            **openai_kwargs: Other OpenAI client parameters
        """
        # Build client parameters using config module
        client_kwargs = build_openai_client_kwargs(
            api_key=api_key,
            base_url=base_url,
            organization=organization,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
            default_query=default_query,
            http_client=http_client,
            **openai_kwargs
        )

        # Save API key reference
        self.api_key = client_kwargs["api_key"]

        # Initialize OpenAI client
        self.client = OpenAI(**client_kwargs)
        self.model = model
        self.max_iterations = max_iterations
        self.verbose = verbose
        self.system_prompt_template = system_prompt_template
        self.max_context_tokens = max_context_tokens
        self.max_log_length = max_log_length

        # Initialize tiktoken encoder for token counting
        try:
            self.encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            # Fallback to cl100k_base encoding if model not found
            self.encoding = tiktoken.get_encoding("cl100k_base")

        # Set working directory
        if working_directory is None:
            self.working_directory = Path.cwd()
        else:
            self.working_directory = Path(working_directory).resolve()
            if not self.working_directory.exists():
                raise ValueError(f"Working directory does not exist: {working_directory}")
            if not self.working_directory.is_dir():
                raise ValueError(f"Working directory is not a directory: {working_directory}")

        if self.verbose:
            self._log(f"Working directory set to: {self.working_directory}", "INFO")

        # Initialize skill manager with multi-directory support
        # Determine system skills directory
        if system_skills_dir is not None:
            sys_skills_path = Path(system_skills_dir)
        else:
            sys_skills_path = get_system_skills_directory()

        # Determine user skills directories
        if user_skills_dirs is not None:
            user_skills_paths = [Path(d) for d in user_skills_dirs]
        else:
            user_skills_paths = get_user_skills_directories()

        self.skill_manager = SkillManager(
            system_skills_dir=sys_skills_path,
            skills_directories=user_skills_paths,
            verbose=verbose
        )
        tools.skill_operations.set_skill_manager(self.skill_manager)

        if self.verbose:
            total_skills = len(self.skill_manager.skills)
            system_skills = len(self.skill_manager.get_skills_by_source("system"))
            user_skills = len(self.skill_manager.get_skills_by_source("user"))
            self._log(f"Loaded {total_skills} skill(s): {system_skills} built-in, {user_skills} custom", "INFO")

        # Initialize tool registry
        self.tool_registry = ToolRegistry(verbose=verbose)

        # Register built-in tools based on parameter
        if register_default_tools:
            for tool_func in DEFAULT_TOOLS:
                self.register_tool(tool_func)


        # Conversation history
        self.messages: List[Dict[str, Any]] = []

    def _log(self, message: str, level: str = "INFO") -> None:
        """
        Print log message.

        Args:
            message: Log message
            level: Log level
        """
        if self.verbose:
            prefix = {
                "INFO": "ℹ️",
                "THOUGHT": "🤔",
                "ACTION": "⚡",
                "OBSERVATION": "👁️",
                "FINAL": "✅",
                "ERROR": "❌",
                "OPTIMIZE": "🔧"
            }.get(level, "•")
            print(f"\n{prefix} {level}: {message}")

    def _truncate_log(self, text: str, max_length: Optional[int] = None) -> str:
        """
        Truncate text for logging if it exceeds maximum length.
        Attempts to preserve format for structured content (JSON, etc.).

        Args:
            text: Text to truncate
            max_length: Maximum length (if None, uses self.max_log_length)

        Returns:
            Truncated text with ellipsis if needed
        """
        max_len = max_length or self.max_log_length
        if len(text) <= max_len:
            return text

        # Try to handle JSON content
        if text.strip().startswith('{') or text.strip().startswith('['):
            try:
                data = json.loads(text)
                return self._truncate_json(data, max_len)
            except (json.JSONDecodeError, ValueError):
                pass  # Not valid JSON, fall through to other methods

        # Try line-based truncation for formatted content
        lines = text.split('\n')
        if len(lines) > 10:  # If multi-line content
            return self._truncate_by_lines(lines, max_len)

        # Fallback: simple truncation
        half = (max_len - 20) // 2  # Reserve 20 chars for " ... [truncated] ... "
        if half < 50:  # If too short, just show beginning
            return text[:max_len - 15] + " ... [truncated]"

        return f"{text[:half]} ... [truncated {len(text) - max_len} chars] ... {text[-half:]}"

    def _truncate_json(self, data: Any, max_length: int) -> str:
        """
        Truncate JSON data intelligently.

        Args:
            data: Parsed JSON data (dict, list, etc.)
            max_length: Maximum output length

        Returns:
            Formatted and truncated JSON string
        """
        if isinstance(data, dict):
            # Show limited number of keys
            total_keys = len(data)
            if total_keys <= 5:
                # Small dict, show all
                result = json.dumps(data, indent=2, ensure_ascii=False)
                if len(result) <= max_length:
                    return result

            # Show first few keys
            shown_keys = 0
            preview = {}
            for key, value in list(data.items())[:5]:
                preview[key] = value
                shown_keys += 1
                temp = json.dumps(preview, indent=2, ensure_ascii=False)
                if len(temp) > max_length * 0.8:  # Don't exceed 80% of limit
                    break

            result = json.dumps(preview, indent=2, ensure_ascii=False)
            remaining = total_keys - shown_keys
            if remaining > 0:
                result += f"\n... {remaining} more key(s) ..."

            return result

        elif isinstance(data, list):
            # Show limited number of items
            total_items = len(data)
            if total_items <= 5:
                result = json.dumps(data, indent=2, ensure_ascii=False)
                if len(result) <= max_length:
                    return result

            # Show first few items
            shown_items = 0
            preview = []
            for item in data[:10]:
                preview.append(item)
                shown_items += 1
                temp = json.dumps(preview, indent=2, ensure_ascii=False)
                if len(temp) > max_length * 0.8:
                    break

            result = json.dumps(preview, indent=2, ensure_ascii=False)
            remaining = total_items - shown_items
            if remaining > 0:
                result += f"\n... {remaining} more item(s) ..."

            return result

        else:
            # Simple value, just convert to string
            result = json.dumps(data, indent=2, ensure_ascii=False)
            if len(result) > max_length:
                return result[:max_length - 20] + " ... [truncated]"
            return result

    def _truncate_by_lines(self, lines: List[str], max_length: int) -> str:
        """
        Truncate text by preserving complete lines.

        Args:
            lines: List of text lines
            max_length: Maximum output length

        Returns:
            Truncated text with complete lines
        """
        total_lines = len(lines)

        # Calculate how many lines from start and end we can show
        current_length = 0
        start_lines = []

        # Collect lines from the start
        for i, line in enumerate(lines):
            if current_length + len(line) + 1 > max_length * 0.6:  # Use 60% for start
                break
            start_lines.append(line)
            current_length += len(line) + 1  # +1 for newline

        # Collect lines from the end
        end_lines = []
        remaining_length = max_length - current_length - 50  # Reserve 50 for truncation message

        for line in reversed(lines[-(total_lines - len(start_lines)):]):
            if remaining_length - len(line) - 1 < 0:
                break
            end_lines.insert(0, line)
            remaining_length -= len(line) + 1

        # Build result
        result = '\n'.join(start_lines)

        middle_lines = total_lines - len(start_lines) - len(end_lines)
        if middle_lines > 0:
            result += f"\n... [{middle_lines} lines truncated] ...\n"
            result += '\n'.join(end_lines)

        return result

    def _count_tokens(self, messages: List[Dict[str, Any]]) -> int:
        """
        Count the total number of tokens in messages.

        Args:
            messages: List of message dictionaries

        Returns:
            Total token count
        """
        total_tokens = 0

        for message in messages:
            # Count tokens in role
            total_tokens += len(self.encoding.encode(message.get("role", "")))

            # Count tokens in content
            content = message.get("content")
            if content:
                total_tokens += len(self.encoding.encode(content))

            # Count tokens in tool_calls (if present)
            tool_calls = message.get("tool_calls")
            if tool_calls:
                for tool_call in tool_calls:
                    if hasattr(tool_call, "function"):
                        total_tokens += len(self.encoding.encode(tool_call.function.name))
                        total_tokens += len(self.encoding.encode(tool_call.function.arguments))

            # Count tokens in name (if present)
            name = message.get("name")
            if name:
                total_tokens += len(self.encoding.encode(name))

        return total_tokens

    def _optimize_messages(self) -> None:
        """
        Optimize messages to stay within token limits.

        Strategy:
        1. Check if messages exceed max_context_tokens
        2. If yes, first remove tool results (role="tool") except the last message
        3. If still exceeds, ask model to summarize conversation history
        4. Always preserve system prompt, last message, and critical context
        """
        # If only system prompt or less, don't optimize
        if len(self.messages) <= 1:
            return

        current_tokens = self._count_tokens(self.messages)

        if current_tokens <= self.max_context_tokens:
            return

        self._log(
            f"Context size ({current_tokens} tokens) exceeds limit ({self.max_context_tokens} tokens). Optimizing...",
            "OPTIMIZE"
        )

        # Strategy 1: Remove tool results (except the last message)
        optimized_messages = []
        removed_tool_count = 0

        for i, msg in enumerate(self.messages):
            # Always keep the last message
            if i == len(self.messages) - 1:
                optimized_messages.append(msg)
                continue

            # Remove tool results from history
            if msg.get("role") == "tool":
                removed_tool_count += 1
                continue

            optimized_messages.append(msg)

        self.messages = optimized_messages
        current_tokens = self._count_tokens(self.messages)

        if removed_tool_count > 0:
            self._log(
                f"Removed {removed_tool_count} tool result(s). New size: {current_tokens} tokens",
                "OPTIMIZE"
            )

        # Strategy 2: If still exceeds, ask model to summarize
        if current_tokens > self.max_context_tokens:
            self._log(
                f"Still exceeds limit after removing tool results. Requesting summarization...",
                "OPTIMIZE"
            )

            # Keep system prompt and last message
            system_msg = self.messages[0] if self.messages and self.messages[0]["role"] == "system" else None
            last_msg = self.messages[-1] if self.messages else None

            # Extract middle conversation history (exclude system and last message)
            start_idx = 1 if system_msg else 0
            end_idx = len(self.messages) - 1 if last_msg else len(self.messages)
            history_msgs = self.messages[start_idx:end_idx]

            # If no history to summarize, just keep what we have
            if not history_msgs:
                self._log("No history to summarize. Keeping current messages.", "OPTIMIZE")
                return

            # Create summarization request
            summary_request = [
                {
                    "role": "system",
                    "content": "You are a helpful assistant that summarizes conversation history. "
                               "Preserve key information, decisions, and context relevant to the ongoing task. "
                               "Remove redundant tool calls and results. Be concise but keep critical details."
                },
                {
                    "role": "user",
                    "content": f"Please summarize the following conversation history concisely:\n\n"
                               f"{json.dumps(history_msgs, ensure_ascii=False)}"
                }
            ]

            try:
                # Call model for summarization
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=summary_request,
                    temperature=0.3
                )
                summary = response.choices[0].message.content

                # Rebuild messages with summary
                self.messages = []
                if system_msg:
                    self.messages.append(system_msg)

                # Add summarized history as a context message
                self.messages.append({
                    "role": "user",
                    "content": f"[Previous conversation summary]: {summary}"
                })

                # Always append the last message
                if last_msg:
                    self.messages.append(last_msg)

                final_tokens = self._count_tokens(self.messages)
                self._log(
                    f"Summarization complete. New size: {final_tokens} tokens",
                    "OPTIMIZE"
                )

            except Exception as e:
                self._log(f"Summarization failed: {str(e)}. Keeping truncated messages.", "ERROR")

    def _generate_system_prompt(self) -> str:
        """
        Dynamically generate system prompt including currently registered tool list.

        Returns:
            System prompt string
        """
        # Use custom template or default template
        if self.system_prompt_template:
            base_prompt = self.system_prompt_template
        else:
            # Default base prompt
            base_prompt = DEFAULT_BASE_PROMPT

        # Add skills information (Level 1: Progressive Disclosure)
        if self.skill_manager.skills:
            base_prompt += "\n" + self.skill_manager.get_skills_summary()
            base_prompt += "\nTo use a skill, first call `read_skill(skill_name)` to load its full instructions.\n"
            base_prompt += "\nFor resource files related to skills, you must read them from the corresponding **Skill Directory** of that skill.\n"
            base_prompt += "\nIf skill execution depends on scripts requiring library installation, check and install those dependencies before execution.\n"

        # Add working directory information
        base_prompt += f"\n**Working Directory**: `{self.working_directory}`"
        base_prompt += "\n- When using file operation tools (read_text_file, write_file, create_directory, etc.), you can use relative paths."
        base_prompt += f"\n- Relative paths will be resolved based on the working directory: `{self.working_directory}`"
        base_prompt += "\n- You can also use absolute paths if needed."
        base_prompt += "\n- Do not search for skill resource files in the working directory."
        base_prompt += "\n- All intermediate and result files should be created in the working directory.\n"

        # Dynamically generate tool list
        if self.tool_registry.schemas:
            base_prompt += "\nAvailable tools:\n"
            for schema in self.tool_registry.schemas:
                tool_name = schema["function"]["name"]
                tool_desc = schema["function"]["description"]
                base_prompt += f"- {tool_name}: {tool_desc}\n"
        else:
            base_prompt += "\nNo tools currently available.\n"


        # Add system environment information at the beginning
        base_prompt = base_prompt + "\n" + get_system_info_prompt()

        # Add dependency installation guidance
        base_prompt += "\n**Handling Missing Dependencies**:"
        base_prompt += "\n- If you encounter 'No module named X' errors when executing scripts, use `execute_shell_command` to install the missing package."
        base_prompt += "\n- Example: `execute_shell_command(command=\"pip install pandas\")`"
        base_prompt += "\n- Common packages you might need: pandas, openpyxl, pillow, requests, etc."
        base_prompt += "\n- Always install dependencies before retrying script execution.\n"

        base_prompt += "\nPlease clearly express your reasoning process during your thought process."

        return base_prompt

    def _make_api_call(self) -> Any:
        """
        Make API call to OpenAI.

        Returns:
            API response message

        Raises:
            Exception: If API call fails
        """
        # Optimize messages before API call to stay within token limits
        self._optimize_messages()

        # Build API call parameters
        api_params = {
            "model": self.model,
            "messages": self.messages,
        }

        # Only add tools parameter if tools exist
        if self.tool_registry.schemas:
            api_params["tools"] = self.tool_registry.schemas
            api_params["tool_choice"] = "auto"

        response = self.client.chat.completions.create(**api_params)
        return response.choices[0].message

    def _process_thought(self, assistant_message: Any) -> Optional[str]:
        """
        Process thought logic: log assistant's thinking and add to message history.

        Args:
            assistant_message: Assistant message from API response

        Returns:
            Final answer if no tool calls are needed, None otherwise
        """
        # Check if there is thought content
        if assistant_message.content:
            self._log(assistant_message.content, "THOUGHT")

        # Add assistant message to history
        self.messages.append({
            "role": "assistant",
            "content": assistant_message.content,
            "tool_calls": assistant_message.tool_calls
        })

        # Check if there are tool calls
        if not assistant_message.tool_calls:
            # No tool calls means final answer has been reached
            final_answer = assistant_message.content or "Unable to generate answer"
            self._log(final_answer, "FINAL")
            self._log("=" * 80, "INFO")
            return final_answer

        return None

    def _execute_actions(self, assistant_message: Any) -> None:
        """
        Execute action logic: process tool calls and add results to message history.

        Args:
            assistant_message: Assistant message containing tool calls
        """

        # Process tool calls
        for tool_call in assistant_message.tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)

            self._log(
                f"Calling tool: {tool_name}\n   Arguments: {json.dumps(tool_args, ensure_ascii=False)}",
                "ACTION"
            )

            # Execute tool (with Pydantic validation)
            try:
                tool_result = self.tool_registry.execute(tool_name, tool_args)
                truncated_result = self._truncate_log(tool_result)
                self._log(f"Result: {truncated_result}", "OBSERVATION")

            except ToolValidationError as e:
                tool_result = f"Parameter validation error: {str(e)}"
                self._log(tool_result, "ERROR")
            except ToolError as e:
                tool_result = f"Tool execution error: {str(e)}"
                self._log(tool_result, "ERROR")

            # Add tool result to message history
            self.messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": tool_result
            })

    def run(self, user_input: str) -> str:
        """
        Run ReAct loop to process user input.

        Args:
            user_input: User's question or task

        Returns:
            Final answer
        """
        # Initialize conversation with dynamically generated system prompt
        self.messages = [
            {"role": "system", "content": self._generate_system_prompt()},
            {"role": "user", "content": user_input}
        ]

        self._log(f"User input: {user_input}", "INFO")
        self._log("=" * 80, "INFO")

        iteration = 0

        while iteration < self.max_iterations:
            iteration += 1
            self._log(f"Iteration {iteration}", "INFO")

            # Call OpenAI API
            try:
                assistant_message = self._make_api_call()
            except Exception as e:
                self._log(f"API call failed: {str(e)}", "ERROR")
                return f"Error: API call failed - {str(e)}"

            # Process thought and check for final answer
            final_answer = self._process_thought(assistant_message)
            if final_answer is not None:
                return final_answer

            # Execute actions (tool calls)
            self._execute_actions(assistant_message)

        # Reached maximum iterations
        self._log(f"Reached maximum iteration count ({self.max_iterations})", "INFO")
        return "Sorry, unable to complete the task within the specified number of steps."

    def register_tool(
            self,
            func_or_name: Union[Callable, str],
            func: Optional[Callable] = None,
            schema: Optional[Dict[str, Any]] = None,
            input_model: Optional[type[BaseModel]] = None
    ) -> None:
        """
        Register custom tool with flexible parameter options.

        This method supports multiple registration patterns:
        1. Register a @tool decorated function directly
        2. Traditional registration with explicit parameters

        Args:
            func_or_name: Can be either:
                - A function decorated with @tool (simplest usage)
                - A string tool name (traditional usage)
            func: Tool execution function (only used with traditional registration)
            schema: Tool's OpenAI schema definition (optional, if input_model is provided)
            input_model: Pydantic input model (optional, recommended)

        Example 1 - Register @tool decorated function (Recommended):
            >>> class MyToolInput(BaseModel):
            ...     text: str = Field(description="输入文本")
            >>>
            >>> @tool(name="my_tool", input_model=MyToolInput)
            ... def my_tool(text: str) -> str:
            ...     '''将文本转换为大写'''
            ...     return text.upper()
            >>>
            >>> agent.register_tool(my_tool)  # Automatically extracts all metadata

        Example 2 - Traditional registration:
            >>> def my_tool(text: str) -> str:
            ...     return text.upper()
            >>>
            >>> agent.register_tool("my_tool", my_tool, input_model=MyToolInput)
        """
        # Case 1: func_or_name is a decorated function
        if callable(func_or_name) and hasattr(func_or_name, '_tool_metadata'):
            metadata = func_or_name._tool_metadata
            tool_name = metadata['name']
            tool_func = metadata['func']
            tool_input_model = metadata['input_model']
            tool_description = metadata['description']

            if tool_input_model is not None:
                # Register using Pydantic model
                self.tool_registry.register_pydantic(
                    name=tool_name,
                    func=tool_func,
                    input_model=tool_input_model,
                    description=tool_description
                )
            else:
                # Auto-generate schema from function signature
                schema = self.tool_registry._generate_schema_from_signature(
                    tool_name,
                    tool_func,
                    tool_description
                )
                self.tool_registry.register(tool_name, tool_func, schema)

            return

        # Case 2: Traditional registration (backward compatible)
        if isinstance(func_or_name, str):
            name = func_or_name
            if func is None:
                raise ValueError("When using traditional registration, 'func' parameter is required")

            if input_model is not None:
                # Register using Pydantic model
                self.tool_registry.register_pydantic(
                    name=name,
                    func=func,
                    input_model=input_model,
                    description=func.__doc__
                )
            elif schema is not None:
                # Register using traditional method
                self.tool_registry.register(name, func, schema)
            else:
                raise ValueError("Must provide either schema or input_model")
        else:
            raise ValueError(
                "First parameter must be either a @tool decorated function or a string tool name"
            )

    def register_tool_with_decorator(self, func: Callable, input_model: type[BaseModel]) -> None:
        """
        Register tool using decorator style.

        Args:
            func: Tool function
            input_model: Pydantic input model
        """
        tool_decorator = tool(
            self.tool_registry,
            name=func.__name__,
            input_model=input_model
        )
        tool_decorator(func)

    def get_registered_tools(self) -> List[str]:
        """
        Get all registered tool names.

        Returns:
            List of tool names
        """
        return self.tool_registry.get_tool_names()

    def get_system_prompt(self) -> str:
        """
        Get current system prompt (including dynamic tool list).

        Returns:
            Complete system prompt
        """
        return self._generate_system_prompt()

    def get_working_directory(self) -> Path:
        """
        Get current working directory for file operations.

        Returns:
            Path object of current working directory
        """
        return self.working_directory

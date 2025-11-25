"""
Tool Registry Module with Pydantic Support

This module provides an enhanced tool registration system that supports:
- Type-safe tool registration based on Pydantic
- Decorator-style tool registration
- Automatic schema generation
- Dynamic type validation
- Improved error handling
- Automatic docstring parsing
- Zero-config tool registration
"""

import inspect
import re
from typing import Any, Callable, Dict, List, Optional, Type, get_type_hints, Union
from pydantic import BaseModel, ValidationError, Field, create_model

from ..core.exceptions import ToolError, ToolValidationError


# ==================== Docstring Parsing Utilities ====================

def parse_docstring(func: Callable) -> Dict[str, Any]:
    """
    Parse function docstring to extract description and parameter descriptions.

    Supports Google, NumPy, and Sphinx docstring formats.

    Args:
        func: Function to parse

    Returns:
        Dictionary with 'description' and 'params' (dict of param_name -> description)
    """
    docstring = inspect.getdoc(func)
    if not docstring:
        return {"description": "", "params": {}}

    lines = docstring.split('\n')
    description_lines = []
    params = {}

    in_args_section = False
    in_params_section = False
    current_param = None
    current_param_desc = []

    for line in lines:
        stripped = line.strip()

        # Check for Args/Arguments/Parameters section (Google/NumPy style)
        if re.match(r'^(Args?|Arguments?|Parameters?):?\s*$', stripped, re.IGNORECASE):
            in_args_section = True
            in_params_section = False
            continue

        # Check for Returns/Return section (end of parameters)
        if re.match(r'^(Returns?|Return|Yields?|Raises?|Note|Notes|Example|Examples):?\s*$',
                   stripped, re.IGNORECASE):
            in_args_section = False
            in_params_section = False
            # Save last parameter if any
            if current_param and current_param_desc:
                params[current_param] = ' '.join(current_param_desc).strip()
                current_param = None
                current_param_desc = []
            continue

        if in_args_section:
            # Try to match parameter definition
            # Google style: param_name: description
            # NumPy style: param_name : type
            #     description
            # Sphinx style: :param param_name: description

            # Google/NumPy style: param_name (type): description or param_name: description
            match = re.match(r'^\s*(\w+)\s*(?:\([^)]+\))?\s*:\s*(.*)$', line)
            if match:
                # Save previous parameter if any
                if current_param and current_param_desc:
                    params[current_param] = ' '.join(current_param_desc).strip()

                current_param = match.group(1)
                desc = match.group(2).strip()
                current_param_desc = [desc] if desc else []
                continue

            # Sphinx style: :param param_name: description
            match = re.match(r'^\s*:param\s+(\w+)\s*:\s*(.*)$', line)
            if match:
                if current_param and current_param_desc:
                    params[current_param] = ' '.join(current_param_desc).strip()

                current_param = match.group(1)
                desc = match.group(2).strip()
                current_param_desc = [desc] if desc else []
                continue

            # Continuation of parameter description (indented)
            if current_param and stripped:
                current_param_desc.append(stripped)
                continue

        # Collect description (before Args section)
        if not in_args_section and not in_params_section and stripped:
            description_lines.append(stripped)

    # Save last parameter if any
    if current_param and current_param_desc:
        params[current_param] = ' '.join(current_param_desc).strip()

    # Get description (first paragraph or first line)
    description = ' '.join(description_lines).strip()

    return {
        "description": description,
        "params": params
    }


def auto_generate_input_model(
    func: Callable,
    model_name: Optional[str] = None,
    param_descriptions: Optional[Dict[str, str]] = None
) -> Type[BaseModel]:
    """
    Automatically generate Pydantic input model from function signature.

    Args:
        func: Function to generate model from
        model_name: Name for the model (defaults to function name + 'Input')
        param_descriptions: Parameter descriptions (from docstring or manual)

    Returns:
        Dynamically generated Pydantic BaseModel
    """
    if model_name is None:
        # Convert function name to PascalCase and add 'Input'
        func_name = func.__name__
        model_name = ''.join(word.capitalize() for word in func_name.split('_')) + 'Input'

    sig = inspect.signature(func)
    type_hints = get_type_hints(func)
    param_descriptions = param_descriptions or {}

    fields = {}

    for param_name, param in sig.parameters.items():
        # Skip self and cls
        if param_name in ('self', 'cls'):
            continue

        # Get type hint
        param_type = type_hints.get(param_name, str)

        # Get description
        description = param_descriptions.get(param_name, f"Parameter {param_name}")

        # Check if parameter has default value
        if param.default == inspect.Parameter.empty:
            # Required parameter
            fields[param_name] = (param_type, Field(description=description))
        else:
            # Optional parameter with default
            fields[param_name] = (param_type, Field(default=param.default, description=description))

    # Create dynamic model
    return create_model(model_name, **fields)


class ToolRegistry:
    """
    Enhanced tool registry with Pydantic type validation.

    Features:
    - Manual tool registration (backward compatible)
    - Automatic registration with Pydantic models
    - Decorator registration
    - Automatic type validation
    - Detailed error messages
    """

    def __init__(self, verbose: bool = False):
        """
        Initialize tool registry.

        Args:
            verbose: Whether to output detailed logs
        """
        self.tools: Dict[str, Callable] = {}
        self.schemas: List[Dict[str, Any]] = []
        self.validators: Dict[str, Optional[Type[BaseModel]]] = {}
        self.verbose = verbose

    def _log(self, message: str) -> None:
        """Print log message"""
        if self.verbose:
            print(f"[ToolRegistry] {message}")

    def register(
        self,
        name: str,
        func: Callable,
        schema: Optional[Dict[str, Any]] = None,
        validator: Optional[Type[BaseModel]] = None
    ) -> None:
        """
        Register a tool (manual method, backward compatible).

        Args:
            name: Tool name
            func: Tool execution function
            schema: OpenAI schema definition (optional, auto-generated if validator provided)
            validator: Pydantic validator model (optional)
        """
        if schema is None and validator is not None:
            schema = self._generate_schema_from_model(name, func, validator)
        elif schema is None:
            raise ValueError(f"Tool '{name}' must provide either schema or validator")

        self.tools[name] = func
        self.schemas.append(schema)
        self.validators[name] = validator

        self._log(f"✓ Registered tool: {name}")

    def register_pydantic(
        self,
        name: str,
        func: Callable,
        input_model: Type[BaseModel],
        description: Optional[str] = None
    ) -> None:
        """
        Register tool using Pydantic model.

        Args:
            name: Tool name
            func: Tool execution function
            input_model: Pydantic input model
            description: Tool description (optional, extracted from function docstring)
        """
        schema = self._generate_schema_from_model(name, func, input_model, description)
        self.register(name, func, schema, input_model)

    def _generate_schema_from_model(
        self,
        name: str,
        func: Callable,
        model: Type[BaseModel],
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate OpenAI function schema from Pydantic model.

        Args:
            name: Tool name
            func: Tool function
            model: Pydantic model
            description: Tool description

        Returns:
            OpenAI function schema
        """
        # Get function description
        if description is None:
            description = func.__doc__ or f"{name} tool"
            description = description.strip()

        # Get Pydantic model's JSON schema
        model_schema = model.model_json_schema()

        # Build OpenAI function schema
        parameters = {
            "type": "object",
            "properties": model_schema.get("properties", {}),
            "required": model_schema.get("required", [])
        }

        # Handle definitions if present
        if "$defs" in model_schema:
            parameters["$defs"] = model_schema["$defs"]

        return {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        }

    def _generate_schema_from_signature(
        self,
        name: str,
        func: Callable,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Auto-generate schema from function signature (basic types).

        Args:
            name: Tool name
            func: Tool function
            description: Tool description

        Returns:
            OpenAI function schema
        """
        if description is None:
            description = func.__doc__ or f"{name} tool"
            description = description.strip()

        sig = inspect.signature(func)
        type_hints = get_type_hints(func)

        properties = {}
        required = []

        for param_name, param in sig.parameters.items():
            # Skip self and cls
            if param_name in ('self', 'cls'):
                continue

            param_type = type_hints.get(param_name, str)
            param_info = self._python_type_to_json_schema(param_type)

            # Add parameter description if available
            if hasattr(param, 'description'):
                param_info['description'] = param.description

            properties[param_name] = param_info

            # Determine if required
            if param.default == inspect.Parameter.empty:
                required.append(param_name)

        return {
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": {
                    "type": "object",
                    "properties": properties,
                    "required": required
                }
            }
        }

    def _python_type_to_json_schema(self, python_type: Type) -> Dict[str, Any]:
        """
        Convert Python type to JSON schema type.

        Args:
            python_type: Python type

        Returns:
            JSON schema type definition
        """
        type_mapping = {
            str: {"type": "string"},
            int: {"type": "integer"},
            float: {"type": "number"},
            bool: {"type": "boolean"},
            list: {"type": "array"},
            dict: {"type": "object"},
        }

        # Handle Optional types
        if hasattr(python_type, '__origin__'):
            if python_type.__origin__ is Union:
                # Check if it's Optional (Union[X, None])
                args = python_type.__args__
                if type(None) in args:
                    # Find non-None type
                    actual_type = next(t for t in args if t is not type(None))
                    return self._python_type_to_json_schema(actual_type)
            elif python_type.__origin__ is list:
                return {"type": "array"}
            elif python_type.__origin__ is dict:
                return {"type": "object"}

        return type_mapping.get(python_type, {"type": "string"})

    def execute(self, name: str, arguments: Dict[str, Any]) -> str:
        """
        Execute specified tool (with Pydantic validation).

        Args:
            name: Tool name
            arguments: Tool parameters

        Returns:
            Tool execution result (string format)

        Raises:
            ToolValidationError: Parameter validation failed (system-level)
            ToolError: Tool execution failed (system-level)
        """
        # Business-level error: tool not found
        if name not in self.tools:
            from .error_formatter import format_not_found_error

            available_tools = self.get_tool_names()
            return format_not_found_error(
                tool_name="execute",
                resource_type="tool",
                resource_identifier=name,
                suggestions=[
                    f"Available tools: {', '.join(available_tools[:10])}{'...' if len(available_tools) > 10 else ''}",
                    "Check the tool name for typos",
                    "Use get_tool_names() to see all available tools"
                ],
                correct_example=f'''# List available tools
available_tools = registry.get_tool_names()

# Execute a valid tool
registry.execute(name="{available_tools[0] if available_tools else 'calculator'}", arguments={{"expression": "2 + 2"}})'''
            )

        # If Pydantic validator exists, validate parameters first
        validator = self.validators.get(name)
        if validator is not None:
            try:
                # Validate parameters using Pydantic
                validated_args = validator(**arguments)
                # Convert validated model to dictionary
                arguments = validated_args.model_dump()
            except ValidationError as e:
                # System-level error: Pydantic validation failed
                error_msg = self._format_validation_error(e)
                raise ToolValidationError(f"Tool '{name}' parameter validation failed:\n{error_msg}")

        try:
            result = self.tools[name](**arguments)
            return str(result)
        except Exception as e:
            # System-level error: tool execution failed
            # Note: Business-level errors should be handled within the tool functions
            # and returned as formatted markdown strings, not raised as exceptions
            raise ToolError(f"Exception occurred while executing tool '{name}': {str(e)}")

    def _format_validation_error(self, error: ValidationError) -> str:
        """
        Format Pydantic validation error message.

        Args:
            error: ValidationError instance

        Returns:
            Formatted error message
        """
        errors = []
        for err in error.errors():
            loc = " -> ".join(str(l) for l in err['loc'])
            msg = err['msg']
            errors.append(f"  - {loc}: {msg}")
        return "\n".join(errors)

    def get_tool_names(self) -> List[str]:
        """Get all registered tool names"""
        return list(self.tools.keys())

    def get_tool_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about specified tool.

        Args:
            name: Tool name

        Returns:
            Tool information dictionary containing name, description, parameters, etc.
            Returns None if tool does not exist
        """
        for schema in self.schemas:
            if schema["function"]["name"] == name:
                return schema["function"]
        return None

    def get_all_tools_info(self) -> List[Dict[str, Any]]:
        """
        Get information about all registered tools.

        Returns:
            List of tool information
        """
        return [schema["function"] for schema in self.schemas]

    def clear(self) -> None:
        """Clear all registered tools"""
        self.tools.clear()
        self.schemas.clear()
        self.validators.clear()
        self._log("Cleared all tools")


# ==================== Decorators ====================

def tool(
    registry: Optional[ToolRegistry] = None,
    name: Optional[str] = None,
    description: Optional[str] = None,
    input_model: Optional[Type[BaseModel]] = None,
    auto_model: bool = True
):
    """
    Smart tool decorator with automatic metadata extraction.

    This decorator intelligently extracts metadata from the function:
    - name: Auto-extracted from function name if not provided
    - description: Auto-extracted from docstring if not provided
    - input_model: Auto-generated from function signature and docstring if not provided

    Usage patterns:
    1. Zero-config (fully automatic):
        @tool()  # or just @tool
        def my_function(param1: str, param2: int = 10) -> str:
            '''
            Function description here.

            Args:
                param1: Description of param1
                param2: Description of param2
            '''
            pass

    2. With registry (auto-register):
        @tool(registry)
        def my_function(...):
            pass

    3. With custom parameters:
        @tool(name="custom_name", description="Custom description")
        def my_function(...):
            pass

    4. With manual input_model:
        @tool(input_model=MyCustomModel)
        def my_function(...):
            pass

    Args:
        registry: Tool registry instance (optional, for auto-registration)
        name: Tool name (optional, defaults to function name)
        description: Tool description (optional, auto-extracted from docstring)
        input_model: Pydantic input model (optional, auto-generated if not provided)
        auto_model: Whether to auto-generate input_model from signature (default: True)

    Returns:
        Decorated function with metadata attached

    Example 1 - Zero-config (recommended):
        >>> @tool()
        ... def reverse_text(text: str) -> str:
        ...     '''
        ...     Reverse the input text.
        ...
        ...     Args:
        ...         text: The text to reverse
        ...     '''
        ...     return text[::-1]
        >>>
        >>> agent.register_tool(reverse_text)  # Everything auto-extracted!

    Example 2 - With registry:
        >>> registry = ToolRegistry()
        >>>
        >>> @tool(registry)
        ... def calculator(expression: str) -> float:
        ...     '''Calculate mathematical expression'''
        ...     return eval(expression)

    Example 3 - Custom parameters:
        >>> @tool(name="my_tool", description="Custom description")
        ... def my_tool_func(query: str) -> str:
        ...     return f"Processing: {query}"
    """
    def decorator(func: Callable) -> Callable:
        # Parse docstring for description and parameter descriptions
        docstring_data = parse_docstring(func)

        # Extract or auto-generate name
        tool_name = name or func.__name__

        # Extract or auto-generate description
        if description:
            tool_desc = description
        elif docstring_data['description']:
            tool_desc = docstring_data['description']
        else:
            # Fallback to function docstring or generic description
            tool_desc = func.__doc__.strip() if func.__doc__ else f"Tool: {tool_name}"

        # Extract or auto-generate input_model
        if input_model is not None:
            # Use provided input_model
            tool_input_model = input_model
        elif auto_model:
            # Auto-generate input_model from function signature and docstring
            tool_input_model = auto_generate_input_model(
                func,
                model_name=f"{tool_name.capitalize()}Input",
                param_descriptions=docstring_data['params']
            )
        else:
            # No input_model
            tool_input_model = None

        # Store metadata on the function
        func._tool_metadata = {
            "name": tool_name,
            "description": tool_desc,
            "input_model": tool_input_model,
            "func": func
        }

        # If registry is provided, register immediately
        if registry is not None:
            if tool_input_model is not None:
                # Register using Pydantic model
                registry.register_pydantic(
                    name=tool_name,
                    func=func,
                    input_model=tool_input_model,
                    description=tool_desc
                )
            else:
                # Auto-generate schema from function signature
                schema = registry._generate_schema_from_signature(
                    tool_name,
                    func,
                    tool_desc
                )
                registry.register(tool_name, func, schema)

        return func

    return decorator


# ==================== Helper Functions ====================

def create_input_model(
    model_name: str,
    **field_definitions
) -> Type[BaseModel]:
    """
    Dynamically create Pydantic input model.

    Args:
        model_name: Model name
        **field_definitions: Field definitions, format: field_name=(type, Field(...))

    Returns:
        Dynamically created Pydantic model

    Example:
        >>> CalculatorInput = create_input_model(
        ...     'CalculatorInput',
        ...     expression=(str, Field(description="数学表达式"))
        ... )
    """
    return create_model(model_name, **field_definitions)

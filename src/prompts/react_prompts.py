"""
ReAct Agent Prompt Templates

This module contains all prompt templates used by the ReAct Agent.
Dynamic content is inserted via placeholder substitution.

Placeholders:
- {skills_summary}: Summary of available skills
- {working_directory}: Current working directory path
- {tools_list}: Formatted list of available tools
- {system_info}: System environment information
"""

from typing import Dict, Any, Optional, List


# =============================================================================
# Base Prompt - Core ReAct Framework
# =============================================================================

BASE_PROMPT = """You are an intelligent assistant using the ReAct (Reason + Act) framework.

You will approach this task using the ReAct pattern, which follows this cycle:

**Thought → Action → Observation → Thought → Action → Observation → ... → Answer**

When answering questions, please follow these steps:

1. **Thought**: Analyze the problem and think about what action to take
2. **Action**: If you need to get information or perform an operation, use available tools
3. **Observation**: Observe the results returned by the tools
4. Repeat the above steps until you have enough information
5. **Final Answer**: Provide a complete answer based on the collected information
"""


# =============================================================================
# Skills Section - Progressive Disclosure Pattern
# =============================================================================

SKILLS_SECTION_TEMPLATE = """
{skills_summary}
To use a skill, first call `read_skill(skill_name)` to load its full instructions.

For resource files related to skills, you must read them from the corresponding **Skill Directory** of that skill.

If skill execution depends on scripts requiring library installation, check and install those dependencies before execution.
"""


# =============================================================================
# Working Directory Section
# =============================================================================

WORKING_DIRECTORY_SECTION_TEMPLATE = """
**Working Directory**: `{working_directory}`
- When using file operation tools (read_text_file, write_file, create_directory, etc.), you can use relative paths.
- Relative paths will be resolved based on the working directory: `{working_directory}`
- You can also use absolute paths if needed.
- Do not search for skill resource files in the working directory.
- All intermediate and result files should be created in the working directory.
"""


# =============================================================================
# Tools Section
# =============================================================================

TOOLS_HEADER = """
Available tools:
"""

TOOLS_ITEM_TEMPLATE = "- {tool_name}: {tool_description}\n"

NO_TOOLS_MESSAGE = """
No tools currently available.
"""


# =============================================================================
# System Environment Section
# =============================================================================

SYSTEM_INFO_SECTION_TEMPLATE = """
{system_info}"""


# =============================================================================
# Dependency Installation Guidance
# =============================================================================

DEPENDENCY_GUIDANCE = """
**Handling Missing Dependencies**:
- If you encounter 'No module named X' errors when executing scripts, use `execute_shell_command` to install the missing package.
- Example: `execute_shell_command(command="pip install pandas")`
- Common packages you might need: pandas, openpyxl, pillow, requests, etc.
- Always install dependencies before retrying script execution.
"""


# =============================================================================
# Closing Instructions
# =============================================================================

REASONING_INSTRUCTION = """
Please clearly express your reasoning process during your thought process."""


# =============================================================================
# Prompt Builder Class
# =============================================================================

class ReActPromptBuilder:
    """
    Builder class for constructing ReAct Agent system prompts.
    
    Supports fluent interface for composing prompts with different sections.
    """
    
    def __init__(self, base_prompt: Optional[str] = None):
        """
        Initialize the prompt builder.
        
        Args:
            base_prompt: Custom base prompt (uses default if None)
        """
        self._base_prompt = base_prompt or BASE_PROMPT
        self._sections: List[str] = []
    
    def with_skills(self, skills_summary: str) -> 'ReActPromptBuilder':
        """
        Add skills section to the prompt.
        
        Args:
            skills_summary: Formatted summary of available skills
            
        Returns:
            Self for chaining
        """
        if skills_summary:
            section = SKILLS_SECTION_TEMPLATE.format(skills_summary=skills_summary)
            self._sections.append(section)
        return self
    
    def with_working_directory(self, working_directory: str) -> 'ReActPromptBuilder':
        """
        Add working directory section to the prompt.
        
        Args:
            working_directory: Path to working directory
            
        Returns:
            Self for chaining
        """
        section = WORKING_DIRECTORY_SECTION_TEMPLATE.format(
            working_directory=working_directory
        )
        self._sections.append(section)
        return self
    
    def with_tools(self, tool_schemas: List[Dict[str, Any]]) -> 'ReActPromptBuilder':
        """
        Add tools section to the prompt.
        
        Args:
            tool_schemas: List of tool schema dictionaries
            
        Returns:
            Self for chaining
        """
        if tool_schemas:
            tools_section = TOOLS_HEADER
            for schema in tool_schemas:
                tool_name = schema["function"]["name"]
                tool_desc = schema["function"]["description"]
                tools_section += TOOLS_ITEM_TEMPLATE.format(
                    tool_name=tool_name,
                    tool_description=tool_desc
                )
            self._sections.append(tools_section)
        else:
            self._sections.append(NO_TOOLS_MESSAGE)
        return self
    
    def with_system_info(self, system_info: str) -> 'ReActPromptBuilder':
        """
        Add system environment information section.
        
        Args:
            system_info: System environment information string
            
        Returns:
            Self for chaining
        """
        if system_info:
            section = SYSTEM_INFO_SECTION_TEMPLATE.format(system_info=system_info)
            self._sections.append(section)
        return self
    
    def with_dependency_guidance(self) -> 'ReActPromptBuilder':
        """
        Add dependency installation guidance section.
        
        Returns:
            Self for chaining
        """
        self._sections.append(DEPENDENCY_GUIDANCE)
        return self
    
    def with_reasoning_instruction(self) -> 'ReActPromptBuilder':
        """
        Add reasoning instruction to the end.
        
        Returns:
            Self for chaining
        """
        self._sections.append(REASONING_INSTRUCTION)
        return self
    
    def with_custom_section(self, section: str) -> 'ReActPromptBuilder':
        """
        Add a custom section to the prompt.
        
        Args:
            section: Custom section content
            
        Returns:
            Self for chaining
        """
        if section:
            self._sections.append(section)
        return self
    
    def build(self) -> str:
        """
        Build the final system prompt.
        
        Returns:
            Complete system prompt string
        """
        prompt = self._base_prompt
        for section in self._sections:
            prompt += section
        return prompt
    
    def reset(self) -> 'ReActPromptBuilder':
        """
        Reset the builder to initial state.
        
        Returns:
            Self for chaining
        """
        self._sections = []
        return self


# =============================================================================
# Convenience Functions
# =============================================================================

def build_react_system_prompt(
    base_prompt: Optional[str] = None,
    skills_summary: Optional[str] = None,
    working_directory: Optional[str] = None,
    tool_schemas: Optional[List[Dict[str, Any]]] = None,
    system_info: Optional[str] = None,
    include_dependency_guidance: bool = True,
    include_reasoning_instruction: bool = True
) -> str:
    """
    Build a complete ReAct system prompt with all sections.
    
    This is a convenience function that uses ReActPromptBuilder internally.
    
    Args:
        base_prompt: Custom base prompt (uses default if None)
        skills_summary: Formatted summary of available skills
        working_directory: Path to working directory
        tool_schemas: List of tool schema dictionaries
        system_info: System environment information
        include_dependency_guidance: Whether to include dependency guidance
        include_reasoning_instruction: Whether to include reasoning instruction
        
    Returns:
        Complete system prompt string
    """
    builder = ReActPromptBuilder(base_prompt)
    
    if skills_summary:
        builder.with_skills(skills_summary)
    
    if working_directory:
        builder.with_working_directory(working_directory)
    
    if tool_schemas is not None:
        builder.with_tools(tool_schemas)
    
    if system_info:
        builder.with_system_info(system_info)
    
    if include_dependency_guidance:
        builder.with_dependency_guidance()
    
    if include_reasoning_instruction:
        builder.with_reasoning_instruction()
    
    return builder.build()


def format_tools_list(tool_schemas: List[Dict[str, Any]]) -> str:
    """
    Format tool schemas into a readable list string.
    
    Args:
        tool_schemas: List of tool schema dictionaries
        
    Returns:
        Formatted tools list string
    """
    if not tool_schemas:
        return NO_TOOLS_MESSAGE.strip()
    
    result = ""
    for schema in tool_schemas:
        tool_name = schema["function"]["name"]
        tool_desc = schema["function"]["description"]
        result += TOOLS_ITEM_TEMPLATE.format(
            tool_name=tool_name,
            tool_description=tool_desc
        )
    return result.strip()


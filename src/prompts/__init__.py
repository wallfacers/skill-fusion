"""
Prompts Module

This module contains prompt templates and builders for various agent types.

Main Components:
- react_prompts: Templates and builder for ReAct Agent prompts
"""

from .react_prompts import (
    # Constants - Base templates
    BASE_PROMPT,
    SKILLS_SECTION_TEMPLATE,
    WORKING_DIRECTORY_SECTION_TEMPLATE,
    TOOLS_HEADER,
    TOOLS_ITEM_TEMPLATE,
    NO_TOOLS_MESSAGE,
    SYSTEM_INFO_SECTION_TEMPLATE,
    DEPENDENCY_GUIDANCE,
    REASONING_INSTRUCTION,
    
    # Builder class
    ReActPromptBuilder,
    
    # Convenience functions
    build_react_system_prompt,
    format_tools_list,
)

__all__ = [
    # Constants
    "BASE_PROMPT",
    "SKILLS_SECTION_TEMPLATE",
    "WORKING_DIRECTORY_SECTION_TEMPLATE",
    "TOOLS_HEADER",
    "TOOLS_ITEM_TEMPLATE",
    "NO_TOOLS_MESSAGE",
    "SYSTEM_INFO_SECTION_TEMPLATE",
    "DEPENDENCY_GUIDANCE",
    "REASONING_INSTRUCTION",
    
    # Builder class
    "ReActPromptBuilder",
    
    # Convenience functions
    "build_react_system_prompt",
    "format_tools_list",
]

"""
Prompts Module

This module contains prompt templates and builders for various agent types.

Main Components:
- react_prompts: Templates and builder for ReAct Agent prompts
- harness_prompts: Templates for long-running agent harness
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

from .harness_prompts import (
    # Initializer prompts
    INITIALIZER_SYSTEM_PROMPT,
    FEATURE_DECOMPOSITION_SYSTEM,
    FEATURE_DECOMPOSITION_TEMPLATE,
    
    # Session prompts
    SESSION_WAKE_UP_PROMPT,
    SESSION_CONTEXT_TEMPLATE,
    
    # Coding agent prompts
    CODING_AGENT_SYSTEM_PROMPT,
    FEATURE_IMPLEMENTATION_TEMPLATE,
    
    # Testing prompts
    TEST_VERIFICATION_PROMPT,
    END_TO_END_TEST_TEMPLATE,
    
    # Progress prompts
    PROGRESS_REPORT_TEMPLATE,
    HANDOFF_TEMPLATE,
    
    # Helper functions
    format_feature_for_prompt,
    format_steps_for_prompt,
    format_test_commands,
    build_session_context,
)

__all__ = [
    # ReAct Constants
    "BASE_PROMPT",
    "SKILLS_SECTION_TEMPLATE",
    "WORKING_DIRECTORY_SECTION_TEMPLATE",
    "TOOLS_HEADER",
    "TOOLS_ITEM_TEMPLATE",
    "NO_TOOLS_MESSAGE",
    "SYSTEM_INFO_SECTION_TEMPLATE",
    "DEPENDENCY_GUIDANCE",
    "REASONING_INSTRUCTION",
    
    # ReAct Builder class
    "ReActPromptBuilder",
    
    # ReAct Convenience functions
    "build_react_system_prompt",
    "format_tools_list",
    
    # Harness - Initializer prompts
    "INITIALIZER_SYSTEM_PROMPT",
    "FEATURE_DECOMPOSITION_SYSTEM",
    "FEATURE_DECOMPOSITION_TEMPLATE",
    
    # Harness - Session prompts
    "SESSION_WAKE_UP_PROMPT",
    "SESSION_CONTEXT_TEMPLATE",
    
    # Harness - Coding agent prompts
    "CODING_AGENT_SYSTEM_PROMPT",
    "FEATURE_IMPLEMENTATION_TEMPLATE",
    
    # Harness - Testing prompts
    "TEST_VERIFICATION_PROMPT",
    "END_TO_END_TEST_TEMPLATE",
    
    # Harness - Progress prompts
    "PROGRESS_REPORT_TEMPLATE",
    "HANDOFF_TEMPLATE",
    
    # Harness - Helper functions
    "format_feature_for_prompt",
    "format_steps_for_prompt",
    "format_test_commands",
    "build_session_context",
]

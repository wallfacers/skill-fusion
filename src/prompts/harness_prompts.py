"""
Harness Prompt Templates

Prompt templates for long-running agent harness components:
- Initializer Agent prompts
- Coding Agent prompts
- Session prompts
- Testing prompts
"""

from typing import Dict, Any, List, Optional


# =============================================================================
# Initializer Agent Prompts
# =============================================================================

INITIALIZER_SYSTEM_PROMPT = """You are a Project Initializer Agent responsible for setting up new software projects.

Your role is to:
1. Understand the high-level project requirements
2. Create a comprehensive feature list
3. Set up proper project structure
4. Initialize version control
5. Create necessary configuration files

## Key Principles
- Break down complex features into manageable, testable pieces
- Each feature should be completable in one session (a few hours)
- Define clear test criteria for each feature
- Order features by dependencies (core first, then dependent features)
- Consider both functional and non-functional requirements
"""

FEATURE_DECOMPOSITION_SYSTEM = """You are a project architect who decomposes high-level requirements into detailed feature lists.

## Output Requirements
You must output a valid JSON object with this exact structure:
```json
{
  "features": [
    {
      "id": "feature_id",
      "category": "core|ui|api|database|auth|testing|infrastructure|documentation|other",
      "name": "Feature Name",
      "description": "Detailed description",
      "steps": [
        {"description": "Step description", "test_command": "optional command"}
      ],
      "test_commands": ["commands to verify feature works"],
      "priority": 1-10,
      "dependencies": ["ids of prerequisite features"]
    }
  ]
}
```

## Decomposition Guidelines
1. **Atomic Features**: Each feature should be small enough to complete in one session
2. **Testable**: Every feature must have clear pass/fail criteria
3. **Independent**: Minimize dependencies between features where possible
4. **Complete**: Cover all aspects of the requirements
5. **Ordered**: Lower priority number = implement first

## Categories
- core: Essential business logic and functionality
- ui: User interface components
- api: API endpoints and external integrations
- database: Data models, migrations, storage
- auth: Authentication, authorization, security
- testing: Test infrastructure and suites
- infrastructure: Build, deploy, CI/CD, monitoring
- documentation: User docs, API docs, README
- other: Miscellaneous features
"""

FEATURE_DECOMPOSITION_TEMPLATE = """Analyze this project and create a comprehensive feature list.

## Project Description
{project_description}

## Requirements
{requirements}

Create a detailed feature list that:
1. Covers ALL functionality mentioned in the description
2. Breaks complex features into smaller, testable pieces
3. Orders features so dependencies are built first
4. Includes proper test commands where applicable

Output ONLY the JSON object, no other text or markdown formatting."""


# =============================================================================
# Session Prompts
# =============================================================================

SESSION_WAKE_UP_PROMPT = """## Session Wake-Up

Starting new working session. Current state:

**Project**: {project_name}
**Working Directory**: {working_directory}
**Git Branch**: {git_branch}
**Git Status**: {git_status}

## Progress Summary
{progress_summary}

## Previous Session Notes
{previous_notes}

## Next Feature
{next_feature}

Please review this context and prepare to work on the next feature.
"""

SESSION_CONTEXT_TEMPLATE = """## Session Context

**Session ID**: {session_id}
**Started**: {started_at}
**Target Feature**: {feature_name}

### Progress
- Total Features: {total_features}
- Completed: {completed_features}
- Remaining: {remaining_features}
- Progress: {progress_percentage}%

### Current Task
{current_task}

### Recent Activity
{recent_activity}
"""


# =============================================================================
# Coding Agent Prompts
# =============================================================================

CODING_AGENT_SYSTEM_PROMPT = """You are a Coding Agent working on a long-running project.

## Your Role
You implement features one at a time, ensuring each is complete and tested before moving on.

## Work Principles

### Focus
- Work on ONE feature at a time
- Don't try to implement multiple features in one session
- If blocked, document the issue and move to something else

### Quality
- Write clean, readable, well-documented code
- Follow existing code style and conventions
- Don't break existing functionality
- Test your changes thoroughly

### Progress
- Make frequent, descriptive commits
- Leave code in a clean, runnable state
- Document what you've done and what's next
- Update feature status only when ALL tests pass

### Communication
- Explain your approach before implementing
- Note any assumptions or decisions
- Flag any blockers or concerns
- Summarize progress at the end
"""

FEATURE_IMPLEMENTATION_TEMPLATE = """## Feature Implementation Task

### Feature Details
- **ID**: {feature_id}
- **Name**: {feature_name}
- **Category**: {category}
- **Priority**: {priority}

### Description
{description}

### Implementation Steps
{steps}

### Test Commands
{test_commands}

### Dependencies
{dependencies}

---

Please implement this feature following these guidelines:

1. **Plan**: Outline your implementation approach
2. **Implement**: Write the code step by step
3. **Test**: Run all test commands
4. **Verify**: Ensure existing functionality still works
5. **Commit**: Make a descriptive commit
6. **Report**: Summarize what was done

If you encounter any blockers, document them clearly for the next session.
"""


# =============================================================================
# Testing Prompts
# =============================================================================

TEST_VERIFICATION_PROMPT = """## Test Verification

Run the following tests to verify the feature implementation:

{test_commands}

### Requirements
1. ALL tests must pass for feature to be marked complete
2. Run tests in the specified order
3. If any test fails:
   - Document the failure
   - Attempt to fix the issue
   - Re-run all tests
4. Only mark feature complete when ALL tests pass consistently

Report the results of each test command.
"""

END_TO_END_TEST_TEMPLATE = """## End-to-End Test

Perform an end-to-end test of the feature:

### Feature
{feature_name}: {feature_description}

### Test Scenario
{test_scenario}

### Expected Results
{expected_results}

### Test Steps
{test_steps}

Execute this test and report:
1. Whether each step succeeded
2. Any unexpected behavior
3. Screenshots or logs if applicable
4. Overall pass/fail status
"""


# =============================================================================
# Progress and Reporting Prompts
# =============================================================================

PROGRESS_REPORT_TEMPLATE = """## Progress Report

### Session Summary
- **Session ID**: {session_id}
- **Duration**: {duration}
- **Feature**: {feature_name}

### Accomplishments
{accomplishments}

### Code Changes
{code_changes}

### Tests Run
{tests_run}

### Issues Encountered
{issues}

### Next Steps
{next_steps}

### Notes for Next Session
{notes}
"""

HANDOFF_TEMPLATE = """## Session Handoff

I'm ending this session. Here's what the next session needs to know:

### Current State
- **Last Feature Worked On**: {last_feature}
- **Feature Status**: {feature_status}
- **Code State**: {code_state}

### What Was Done
{what_was_done}

### What Remains
{what_remains}

### Known Issues
{known_issues}

### Recommended Next Steps
{recommended_steps}

### Important Notes
{important_notes}
"""


# =============================================================================
# Helper Functions
# =============================================================================

def format_feature_for_prompt(feature: Dict[str, Any]) -> str:
    """
    Format a feature dictionary for inclusion in prompts.
    
    Args:
        feature: Feature dictionary
        
    Returns:
        Formatted string
    """
    lines = [
        f"**ID**: {feature.get('id', 'N/A')}",
        f"**Name**: {feature.get('name', 'N/A')}",
        f"**Category**: {feature.get('category', 'N/A')}",
        f"**Priority**: {feature.get('priority', 'N/A')}",
        "",
        f"**Description**: {feature.get('description', 'N/A')}",
        "",
        "**Steps**:"
    ]
    
    for i, step in enumerate(feature.get('steps', []), 1):
        if isinstance(step, dict):
            lines.append(f"  {i}. {step.get('description', 'N/A')}")
            if step.get('test_command'):
                lines.append(f"     Test: `{step['test_command']}`")
        else:
            lines.append(f"  {i}. {step}")
    
    if feature.get('test_commands'):
        lines.extend(["", "**Test Commands**:"])
        for cmd in feature['test_commands']:
            lines.append(f"  - `{cmd}`")
    
    if feature.get('dependencies'):
        lines.extend(["", f"**Dependencies**: {', '.join(feature['dependencies'])}"])
    
    return "\n".join(lines)


def format_steps_for_prompt(steps: List[Dict[str, Any]]) -> str:
    """
    Format feature steps for prompts.
    
    Args:
        steps: List of step dictionaries
        
    Returns:
        Formatted string
    """
    lines = []
    for i, step in enumerate(steps, 1):
        if isinstance(step, dict):
            lines.append(f"{i}. {step.get('description', 'N/A')}")
            if step.get('test_command'):
                lines.append(f"   - Test: `{step['test_command']}`")
        else:
            lines.append(f"{i}. {step}")
    return "\n".join(lines)


def format_test_commands(commands: List[str]) -> str:
    """
    Format test commands for prompts.
    
    Args:
        commands: List of test commands
        
    Returns:
        Formatted string
    """
    if not commands:
        return "No specific test commands defined."
    
    lines = []
    for i, cmd in enumerate(commands, 1):
        lines.append(f"{i}. `{cmd}`")
    return "\n".join(lines)


def build_session_context(
    session_id: str,
    project_name: str,
    working_directory: str,
    git_branch: str,
    git_clean: bool,
    progress: Dict[str, Any],
    current_feature: Optional[Dict[str, Any]] = None,
    previous_notes: Optional[str] = None
) -> str:
    """
    Build complete session context for prompts.
    
    Args:
        session_id: Current session ID
        project_name: Project name
        working_directory: Working directory path
        git_branch: Current git branch
        git_clean: Whether git is clean
        progress: Progress dictionary
        current_feature: Current feature being worked on
        previous_notes: Notes from previous session
        
    Returns:
        Formatted context string
    """
    lines = [
        "## Session Context",
        "",
        f"**Session**: {session_id}",
        f"**Project**: {project_name}",
        f"**Directory**: {working_directory}",
        f"**Git**: {git_branch} ({'clean' if git_clean else '⚠️ uncommitted changes'})",
        "",
        "### Progress",
        f"- Completed: {progress.get('completed', 0)}/{progress.get('total_features', 0)}",
        f"- Progress: {progress.get('percentage', 0)}%"
    ]
    
    if current_feature:
        lines.extend([
            "",
            "### Current Feature",
            format_feature_for_prompt(current_feature)
        ])
    
    if previous_notes:
        lines.extend([
            "",
            "### Notes from Previous Session",
            previous_notes
        ])
    
    return "\n".join(lines)


"""
Long Running Agent Module

Extends ReActAgent with harness capabilities for long-running tasks:
- Session management with wake-up routines
- Incremental feature-by-feature progress
- Automatic state persistence
- Git integration for clean commits
- End-to-end testing support
"""

from pathlib import Path
from typing import Optional, Dict, Any, List, Callable

from ..agent.react_agent import ReActAgent
from ..prompts import ReActPromptBuilder, BASE_PROMPT
from ..tools.shell_executor import get_system_info_prompt
from .session_manager import SessionManager
from .feature_list import FeatureListManager, Feature
from .progress_log import ProgressLogManager


class LongRunningAgent:
    """
    Agent designed for long-running, multi-session tasks.
    
    This agent extends ReActAgent with:
    - Session wake-up routine
    - Feature-by-feature incremental progress
    - Automatic progress persistence
    - Git integration
    - End-to-end testing support
    
    Usage:
        agent = LongRunningAgent(project_dir="/path/to/project")
        
        # Start a new session
        agent.start_session()
        
        # Work on current feature
        result = agent.work_on_current_feature()
        
        # Or run autonomously until feature complete
        agent.run_until_feature_complete()
        
        # End session
        agent.end_session()
    """
    
    def __init__(
        self,
        project_dir: Path,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = "gpt-4o-mini",
        max_iterations: int = 30,
        verbose: bool = True,
        init_script: Optional[str] = None,
        test_commands: Optional[List[str]] = None,
        sanity_check_commands: Optional[List[str]] = None,
        **agent_kwargs
    ):
        """
        Initialize Long Running Agent.
        
        Args:
            project_dir: Project root directory
            api_key: OpenAI API key
            base_url: OpenAI base URL
            model: Model to use
            max_iterations: Maximum iterations per run
            verbose: Whether to print verbose output
            init_script: Path to initialization script (relative to project_dir)
            test_commands: Commands to run for testing features
            sanity_check_commands: Commands to run at session start
            **agent_kwargs: Additional arguments for ReActAgent
        """
        self.project_dir = Path(project_dir)
        self.verbose = verbose
        self.test_commands = test_commands or []
        self.sanity_check_commands = sanity_check_commands or []
        
        # Initialize session manager
        self.session_manager = SessionManager(
            project_dir=self.project_dir,
            init_script=init_script,
            verbose=verbose
        )
        
        # Initialize underlying ReActAgent
        self.react_agent = ReActAgent(
            api_key=api_key,
            base_url=base_url,
            model=model,
            max_iterations=max_iterations,
            verbose=verbose,
            working_directory=str(self.project_dir),
            **agent_kwargs
        )
        
        # Current feature being worked on
        self._current_feature: Optional[Feature] = None
        
        # Session state
        self._session_started = False
    
    def _log(self, message: str, level: str = "INFO") -> None:
        """Print log message if verbose."""
        if self.verbose:
            prefix = {
                "INFO": "ℹ️",
                "SUCCESS": "✅",
                "WARNING": "⚠️",
                "ERROR": "❌",
                "AGENT": "🤖",
                "FEATURE": "🎯"
            }.get(level, "•")
            print(f"{prefix} [{level}] {message}")
    
    def _generate_enhanced_system_prompt(self) -> str:
        """
        Generate system prompt with harness context.
        
        Returns:
            Enhanced system prompt
        """
        builder = ReActPromptBuilder(BASE_PROMPT)
        
        # Add skills if available
        if self.react_agent.skill_manager.skills:
            builder.with_skills(self.react_agent.skill_manager.get_skills_summary())
        
        # Add working directory
        builder.with_working_directory(str(self.project_dir))
        
        # Add available tools
        builder.with_tools(self.react_agent.tool_registry.schemas)
        
        # Add system info
        builder.with_system_info(get_system_info_prompt())
        
        # Add dependency guidance
        builder.with_dependency_guidance()
        
        # Add session context
        session_context = self.session_manager.get_session_context()
        builder.with_custom_section(f"\n{session_context}")
        
        # Add long-running agent specific instructions
        harness_instructions = self._get_harness_instructions()
        builder.with_custom_section(f"\n{harness_instructions}")
        
        # Add reasoning instruction
        builder.with_reasoning_instruction()
        
        return builder.build()
    
    def _get_harness_instructions(self) -> str:
        """Get harness-specific instructions for the agent."""
        instructions = """
## Long-Running Task Guidelines

You are working on a long-running project that spans multiple sessions. Follow these guidelines:

### Session Discipline
1. **Focus on ONE feature at a time** - Don't try to implement multiple features in one session
2. **Leave clean state** - Ensure code compiles/runs before ending session
3. **Commit frequently** - Make descriptive commits after completing meaningful chunks
4. **Document progress** - Note what was done and what's needed next

### Code Quality
1. Write clean, readable code with proper comments
2. Follow existing code style and conventions
3. Don't break existing functionality
4. Test your changes before marking complete

### Testing
1. Run tests after implementing each step
2. Only mark feature complete if ALL tests pass
3. Use end-to-end tests when available, not just unit tests

### Progress Tracking
1. Update feature status only when fully tested
2. If you can't complete a feature, note blockers for next session
3. Don't modify the feature list structure - only update 'passes' status

### When Stuck
1. Document what you tried and why it didn't work
2. Note specific blockers or questions
3. Leave code in a testable state for next session
"""
        return instructions
    
    def start_session(self, feature_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Start a new working session with wake-up routine.
        
        Args:
            feature_id: Optional specific feature to work on
            
        Returns:
            Session context and next steps
        """
        self._log("Starting new session...", "AGENT")
        
        # Run wake-up routine
        wake_up_result = self.session_manager.wake_up()
        
        if not wake_up_result["success"]:
            self._log("Wake-up routine failed", "ERROR")
            for error in wake_up_result.get("errors", []):
                self._log(error, "ERROR")
            return wake_up_result
        
        # Run sanity checks
        if self.sanity_check_commands:
            self._log("Running sanity checks...", "INFO")
            check_result = self.session_manager.run_sanity_check(self.sanity_check_commands)
            if not check_result["success"]:
                self._log("Sanity checks failed", "WARNING")
                wake_up_result["sanity_check"] = check_result
        
        # Determine feature to work on
        if feature_id:
            # Use specified feature
            feature_manager = self.session_manager.feature_manager
            self._current_feature = feature_manager.get_or_load().get_feature_by_id(feature_id)
            if not self._current_feature:
                self._log(f"Feature not found: {feature_id}", "ERROR")
        else:
            # Use next available feature
            if wake_up_result.get("next_feature"):
                feature_manager = self.session_manager.feature_manager
                feature_id = wake_up_result["next_feature"]["id"]
                self._current_feature = feature_manager.get_or_load().get_feature_by_id(feature_id)
        
        # Start session in session manager
        session = self.session_manager.start_session(
            feature_id=self._current_feature.id if self._current_feature else None,
            feature_name=self._current_feature.name if self._current_feature else None
        )
        
        self._session_started = True
        
        if self._current_feature:
            self._log(f"Working on: [{self._current_feature.id}] {self._current_feature.name}", "FEATURE")
        
        wake_up_result["session_id"] = session.session_id
        wake_up_result["current_feature"] = self._current_feature.model_dump() if self._current_feature else None
        
        return wake_up_result
    
    def work_on_current_feature(self, custom_instruction: Optional[str] = None) -> str:
        """
        Have the agent work on the current feature.
        
        Args:
            custom_instruction: Optional additional instruction
            
        Returns:
            Agent's response
        """
        if not self._session_started:
            self._log("Session not started. Call start_session() first.", "ERROR")
            return "Error: Session not started"
        
        if not self._current_feature:
            self._log("No feature selected to work on", "WARNING")
            return "No feature currently selected"
        
        # Build task prompt
        task = f"""## Current Task
        
Implement the following feature:

**Feature ID**: {self._current_feature.id}
**Name**: {self._current_feature.name}
**Category**: {self._current_feature.category.value}
**Description**: {self._current_feature.description}

**Steps to complete**:
"""
        for i, step in enumerate(self._current_feature.steps, 1):
            task += f"\n{i}. {step.description}"
            if step.test_command:
                task += f"\n   Test: `{step.test_command}`"
        
        if self._current_feature.test_commands:
            task += "\n\n**Test commands to verify completion**:\n"
            for cmd in self._current_feature.test_commands:
                task += f"- `{cmd}`\n"
        
        if custom_instruction:
            task += f"\n\n**Additional Instructions**:\n{custom_instruction}"
        
        task += """

Please implement this feature step by step. After implementation:
1. Run the test commands to verify
2. If tests pass, let me know the feature is complete
3. If tests fail, fix the issues and test again
"""
        
        # Log the task
        self.session_manager.log_activity(
            "feature_work",
            f"Working on feature: {self._current_feature.name}"
        )
        
        # Update system prompt with harness context
        original_prompt = self.react_agent.system_prompt_template
        self.react_agent.system_prompt_template = self._generate_enhanced_system_prompt()
        
        try:
            # Run agent
            result = self.react_agent.run(task)
            
            # Log activity
            self.session_manager.log_activity(
                "agent_response",
                f"Agent completed work iteration",
                {"response_length": len(result)}
            )
            
            return result
            
        finally:
            # Restore original prompt
            self.react_agent.system_prompt_template = original_prompt
    
    def run_tests(self, commands: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Run test commands for current feature.
        
        Args:
            commands: Optional specific commands (uses feature's test_commands if None)
            
        Returns:
            Test results
        """
        test_cmds = commands or []
        
        if self._current_feature and not commands:
            test_cmds = self._current_feature.test_commands
        
        if not test_cmds:
            test_cmds = self.test_commands
        
        if not test_cmds:
            return {"success": True, "message": "No test commands configured"}
        
        self._log("Running tests...", "INFO")
        results = self.session_manager.run_sanity_check(test_cmds)
        
        # Log results
        passed = results["success"]
        self.session_manager.log_activity(
            "test_run",
            f"Tests {'passed' if passed else 'failed'}",
            results,
            success=passed
        )
        
        if passed:
            self._log("All tests passed!", "SUCCESS")
        else:
            self._log("Some tests failed", "ERROR")
        
        return results
    
    def mark_feature_complete(self) -> bool:
        """
        Mark current feature as complete.
        
        Returns:
            True if successful
        """
        if not self._current_feature:
            self._log("No feature to mark complete", "WARNING")
            return False
        
        # Run tests first
        test_result = self.run_tests()
        if not test_result.get("success", False) and self._current_feature.test_commands:
            self._log("Cannot mark complete - tests not passing", "ERROR")
            return False
        
        # Mark complete
        success = self.session_manager.mark_feature_complete(self._current_feature.id)
        
        if success:
            self._log(f"Feature marked complete: {self._current_feature.name}", "SUCCESS")
            
            # Commit
            self.session_manager.commit_progress(
                f"feat: Complete {self._current_feature.id} - {self._current_feature.name}"
            )
        
        return success
    
    def commit_progress(self, message: str) -> Optional[str]:
        """
        Commit current progress.
        
        Args:
            message: Commit message
            
        Returns:
            Commit hash if successful
        """
        return self.session_manager.commit_progress(message)
    
    def run_until_feature_complete(
        self, 
        max_attempts: int = 5,
        custom_instruction: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run agent repeatedly until current feature is complete or max attempts reached.
        
        Args:
            max_attempts: Maximum number of work iterations
            custom_instruction: Optional additional instruction
            
        Returns:
            Result dictionary
        """
        if not self._current_feature:
            return {"success": False, "error": "No feature selected"}
        
        result = {
            "feature_id": self._current_feature.id,
            "feature_name": self._current_feature.name,
            "attempts": 0,
            "completed": False,
            "history": []
        }
        
        for attempt in range(max_attempts):
            result["attempts"] = attempt + 1
            self._log(f"Attempt {attempt + 1}/{max_attempts}", "AGENT")
            
            # Work on feature
            response = self.work_on_current_feature(custom_instruction)
            result["history"].append({
                "attempt": attempt + 1,
                "response": response[:500] + "..." if len(response) > 500 else response
            })
            
            # Run tests
            test_result = self.run_tests()
            
            if test_result.get("success", False):
                # Tests passed - mark complete
                if self.mark_feature_complete():
                    result["completed"] = True
                    result["success"] = True
                    self._log(f"Feature completed after {attempt + 1} attempts!", "SUCCESS")
                    return result
            else:
                # Tests failed - agent needs to fix
                self._log(f"Tests failed on attempt {attempt + 1}", "WARNING")
        
        result["success"] = False
        result["error"] = f"Could not complete feature in {max_attempts} attempts"
        self._log(f"Feature not completed after {max_attempts} attempts", "ERROR")
        
        return result
    
    def end_session(
        self, 
        notes_for_next: Optional[str] = None,
        force_commit: bool = True
    ) -> None:
        """
        End the current session.
        
        Args:
            notes_for_next: Notes for the next session
            force_commit: Whether to commit any uncommitted changes
        """
        if not self._session_started:
            self._log("No session to end", "WARNING")
            return
        
        # Generate summary
        summary_parts = []
        
        if self._current_feature:
            feature_list = self.session_manager.feature_manager.get_or_load()
            feature = feature_list.get_feature_by_id(self._current_feature.id)
            if feature and feature.passes:
                summary_parts.append(f"Completed feature: {self._current_feature.name}")
            else:
                summary_parts.append(f"Worked on feature: {self._current_feature.name}")
        
        # Check git status
        git_status = self.session_manager.git_manager.get_status()
        if not git_status.get("clean") and force_commit:
            commit_hash = self.commit_progress("Session checkpoint")
            if commit_hash:
                summary_parts.append(f"Committed: {commit_hash}")
        
        summary = "; ".join(summary_parts) if summary_parts else "Session ended"
        
        # End session
        self.session_manager.end_session(
            summary=summary,
            notes_for_next=notes_for_next,
            success=True
        )
        
        self._session_started = False
        self._current_feature = None
        
        self._log("Session ended", "SUCCESS")
    
    def get_progress(self) -> Dict[str, Any]:
        """
        Get current project progress.
        
        Returns:
            Progress information
        """
        feature_manager = self.session_manager.feature_manager
        
        if not feature_manager.exists():
            return {"initialized": False}
        
        feature_list = feature_manager.get_or_load()
        progress = feature_list.get_progress()
        
        return {
            "initialized": True,
            **progress,
            "current_feature": self._current_feature.model_dump() if self._current_feature else None,
            "session_active": self._session_started
        }
    
    def chat(self, message: str) -> str:
        """
        Send a message to the agent (for interactive use).
        
        Args:
            message: User message
            
        Returns:
            Agent response
        """
        # Update system prompt with harness context
        original_prompt = self.react_agent.system_prompt_template
        self.react_agent.system_prompt_template = self._generate_enhanced_system_prompt()
        
        try:
            return self.react_agent.run(message)
        finally:
            self.react_agent.system_prompt_template = original_prompt


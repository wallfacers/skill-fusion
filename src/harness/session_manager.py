"""
Session Manager Module

Manages session lifecycle for long-running agents:
- Session wake-up routine (bootstrap)
- Git integration
- Environment setup
- State restoration
"""

import subprocess
import os
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime

from .feature_list import FeatureListManager, Feature
from .progress_log import ProgressLogManager, SessionEntry


class GitManager:
    """
    Git operations manager for version control integration.
    """
    
    def __init__(self, project_dir: Path):
        """
        Initialize Git manager.
        
        Args:
            project_dir: Project root directory (should be git root)
        """
        self.project_dir = Path(project_dir)
    
    def _run_git(self, *args: str, check: bool = True) -> Tuple[int, str, str]:
        """
        Run a git command.
        
        Args:
            *args: Git command arguments
            check: Whether to raise on non-zero exit
            
        Returns:
            Tuple of (return_code, stdout, stderr)
        """
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.project_dir,
                capture_output=True,
                text=True,
                timeout=60
            )
            return result.returncode, result.stdout.strip(), result.stderr.strip()
        except subprocess.TimeoutExpired:
            return -1, "", "Git command timed out"
        except FileNotFoundError:
            return -1, "", "Git not found. Please install git."
    
    def is_initialized(self) -> bool:
        """Check if git repo is initialized."""
        git_dir = self.project_dir / ".git"
        return git_dir.exists()
    
    def init(self) -> bool:
        """
        Initialize git repository.
        
        Returns:
            True if successful
        """
        if self.is_initialized():
            return True
        
        code, _, _ = self._run_git("init")
        return code == 0
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current git status.
        
        Returns:
            Dictionary with status information
        """
        if not self.is_initialized():
            return {"initialized": False}
        
        # Get branch
        code, branch, _ = self._run_git("branch", "--show-current")
        
        # Get status
        code, status_output, _ = self._run_git("status", "--porcelain")
        
        # Parse status
        modified = []
        untracked = []
        staged = []
        
        for line in status_output.split("\n"):
            if not line:
                continue
            status_code = line[:2]
            filename = line[3:]
            
            if status_code[0] in "MADRCU":
                staged.append(filename)
            if status_code[1] in "MADRCU":
                modified.append(filename)
            if status_code == "??":
                untracked.append(filename)
        
        return {
            "initialized": True,
            "branch": branch or "main",
            "clean": len(modified) == 0 and len(untracked) == 0 and len(staged) == 0,
            "modified": modified,
            "untracked": untracked,
            "staged": staged
        }
    
    def get_recent_commits(self, count: int = 5) -> List[Dict[str, str]]:
        """
        Get recent commit history.
        
        Args:
            count: Number of commits to retrieve
            
        Returns:
            List of commit dictionaries
        """
        if not self.is_initialized():
            return []
        
        code, output, _ = self._run_git(
            "log", f"-{count}", 
            "--pretty=format:%H|%s|%ai|%an",
            check=False
        )
        
        if code != 0 or not output:
            return []
        
        commits = []
        for line in output.split("\n"):
            if not line:
                continue
            parts = line.split("|", 3)
            if len(parts) >= 4:
                commits.append({
                    "hash": parts[0][:8],
                    "full_hash": parts[0],
                    "message": parts[1],
                    "date": parts[2],
                    "author": parts[3]
                })
        
        return commits
    
    def add_all(self) -> bool:
        """Stage all changes."""
        code, _, _ = self._run_git("add", "-A")
        return code == 0
    
    def commit(self, message: str) -> Optional[str]:
        """
        Create a commit with the given message.
        
        Args:
            message: Commit message
            
        Returns:
            Commit hash if successful, None otherwise
        """
        # Stage all changes first
        self.add_all()
        
        code, output, _ = self._run_git("commit", "-m", message, check=False)
        
        if code == 0:
            # Get the commit hash
            code, hash_output, _ = self._run_git("rev-parse", "HEAD")
            return hash_output[:8] if code == 0 else None
        
        return None
    
    def ensure_clean_state(self) -> bool:
        """
        Check if working directory is in a clean state.
        
        Returns:
            True if clean (no uncommitted changes)
        """
        status = self.get_status()
        return status.get("clean", False)
    
    def create_branch(self, branch_name: str) -> bool:
        """Create and checkout a new branch."""
        code, _, _ = self._run_git("checkout", "-b", branch_name, check=False)
        return code == 0
    
    def checkout(self, branch_name: str) -> bool:
        """Checkout a branch."""
        code, _, _ = self._run_git("checkout", branch_name, check=False)
        return code == 0


class SessionManager:
    """
    Manages session lifecycle for long-running agents.
    
    Responsibilities:
    - Session wake-up routine
    - State restoration
    - Environment setup
    - Clean shutdown
    """
    
    def __init__(
        self, 
        project_dir: Path,
        init_script: Optional[str] = None,
        verbose: bool = True
    ):
        """
        Initialize session manager.
        
        Args:
            project_dir: Project root directory
            init_script: Optional initialization script path
            verbose: Whether to print verbose output
        """
        self.project_dir = Path(project_dir)
        self.init_script = init_script
        self.verbose = verbose
        
        # Initialize managers
        self.feature_manager = FeatureListManager(self.project_dir)
        self.progress_manager = ProgressLogManager(self.project_dir)
        self.git_manager = GitManager(self.project_dir)
        
        # Current session
        self._current_session: Optional[SessionEntry] = None
    
    def _log(self, message: str, level: str = "INFO") -> None:
        """Print log message if verbose."""
        if self.verbose:
            prefix = {
                "INFO": "ℹ️",
                "SUCCESS": "✅",
                "WARNING": "⚠️",
                "ERROR": "❌",
                "SESSION": "🔄"
            }.get(level, "•")
            print(f"{prefix} [{level}] {message}")
    
    def wake_up(self) -> Dict[str, Any]:
        """
        Perform session wake-up routine.
        
        This is called at the start of each session to restore state
        and prepare the environment.
        
        Steps:
        1. Check current working directory
        2. Read progress log + feature list + git log
        3. Run initialization script (if exists)
        4. Run sanity checks
        5. Select next feature to work on
        
        Returns:
            Dictionary with wake-up results and context
        """
        self._log("Starting session wake-up routine...", "SESSION")
        
        result = {
            "success": True,
            "project_dir": str(self.project_dir),
            "timestamp": datetime.now().isoformat(),
            "checks": {},
            "context": {},
            "next_feature": None,
            "errors": []
        }
        
        # Step 1: Verify project directory
        if not self.project_dir.exists():
            result["success"] = False
            result["errors"].append(f"Project directory not found: {self.project_dir}")
            return result
        
        result["checks"]["project_dir"] = True
        self._log(f"Project directory: {self.project_dir}", "INFO")
        
        # Step 2: Check git status
        git_status = self.git_manager.get_status()
        result["checks"]["git"] = git_status
        
        if git_status.get("initialized"):
            self._log(f"Git branch: {git_status.get('branch')}", "INFO")
            if not git_status.get("clean"):
                self._log("Warning: Working directory has uncommitted changes", "WARNING")
        else:
            self._log("Git not initialized", "WARNING")
        
        # Step 3: Load progress log
        try:
            if self.progress_manager.exists():
                progress_log = self.progress_manager.load()
                result["context"]["progress"] = progress_log.get_context_for_new_session()
                result["context"]["recent_summary"] = progress_log.get_recent_summary(3)
                self._log(f"Loaded progress log: {len(progress_log.sessions)} previous sessions", "INFO")
            else:
                result["context"]["progress"] = None
                self._log("No previous progress log found", "INFO")
            result["checks"]["progress_log"] = True
        except Exception as e:
            result["checks"]["progress_log"] = False
            result["errors"].append(f"Failed to load progress log: {str(e)}")
        
        # Step 4: Load feature list
        try:
            if self.feature_manager.exists():
                feature_list = self.feature_manager.load()
                progress = feature_list.get_progress()
                result["context"]["feature_progress"] = progress
                result["context"]["feature_summary"] = feature_list.to_summary_string()
                self._log(
                    f"Feature progress: {progress['completed']}/{progress['total_features']} "
                    f"({progress['percentage']}%)", 
                    "INFO"
                )
                
                # Get next feature
                next_feature = feature_list.get_next_feature()
                if next_feature:
                    result["next_feature"] = {
                        "id": next_feature.id,
                        "name": next_feature.name,
                        "category": next_feature.category.value,
                        "description": next_feature.description,
                        "steps": [s.description for s in next_feature.steps],
                        "priority": next_feature.priority
                    }
                    self._log(f"Next feature to implement: [{next_feature.id}] {next_feature.name}", "INFO")
                else:
                    if feature_list.is_complete():
                        self._log("All features completed! 🎉", "SUCCESS")
                    else:
                        self._log("No available features (check dependencies)", "WARNING")
            else:
                result["context"]["feature_progress"] = None
                self._log("No feature list found - project may need initialization", "WARNING")
            result["checks"]["feature_list"] = True
        except Exception as e:
            result["checks"]["feature_list"] = False
            result["errors"].append(f"Failed to load feature list: {str(e)}")
        
        # Step 5: Get recent git commits
        if git_status.get("initialized"):
            commits = self.git_manager.get_recent_commits(5)
            result["context"]["recent_commits"] = commits
            if commits:
                self._log(f"Recent commits: {len(commits)}", "INFO")
        
        # Step 6: Run initialization script (if exists)
        if self.init_script:
            init_path = self.project_dir / self.init_script
            if init_path.exists():
                try:
                    self._log(f"Running init script: {self.init_script}", "INFO")
                    subprocess.run(
                        [str(init_path)],
                        cwd=self.project_dir,
                        timeout=120,
                        check=True
                    )
                    result["checks"]["init_script"] = True
                except Exception as e:
                    result["checks"]["init_script"] = False
                    result["errors"].append(f"Init script failed: {str(e)}")
        
        # Final status
        if result["errors"]:
            result["success"] = False
            self._log(f"Wake-up completed with {len(result['errors'])} error(s)", "WARNING")
        else:
            self._log("Wake-up routine completed successfully", "SUCCESS")
        
        return result
    
    def start_session(
        self, 
        feature_id: Optional[str] = None,
        feature_name: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> SessionEntry:
        """
        Start a new working session.
        
        Args:
            feature_id: ID of feature to work on (auto-selects if None)
            feature_name: Name of feature (for logging)
            session_id: Optional custom session ID
            
        Returns:
            SessionEntry for the new session
        """
        # Auto-select feature if not specified
        if feature_id is None and self.feature_manager.exists():
            feature_list = self.feature_manager.get_or_load()
            next_feature = feature_list.get_next_feature()
            if next_feature:
                feature_id = next_feature.id
                feature_name = next_feature.name
        
        # Create session
        self._current_session = self.progress_manager.start_session(
            session_id=session_id,
            feature_id=feature_id,
            feature_name=feature_name
        )
        
        self._log(f"Started session: {self._current_session.session_id}", "SESSION")
        if feature_name:
            self._log(f"Working on: {feature_name}", "INFO")
        
        return self._current_session
    
    def get_current_session(self) -> Optional[SessionEntry]:
        """Get current session."""
        return self._current_session
    
    def log_activity(
        self, 
        activity_type: str, 
        description: str,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True
    ) -> None:
        """
        Log an activity in the current session.
        
        Args:
            activity_type: Type of activity
            description: Activity description
            details: Optional details
            success: Whether activity was successful
        """
        if self._current_session:
            self._current_session.add_activity(activity_type, description, details, success)
            self.progress_manager.save()
    
    def commit_progress(self, message: str) -> Optional[str]:
        """
        Commit current progress to git.
        
        Args:
            message: Commit message
            
        Returns:
            Commit hash if successful
        """
        commit_hash = self.git_manager.commit(message)
        
        if commit_hash and self._current_session:
            self._current_session.add_commit(commit_hash)
            self.progress_manager.save()
            self._log(f"Committed: {commit_hash} - {message}", "SUCCESS")
        
        return commit_hash
    
    def mark_feature_complete(self, feature_id: str) -> bool:
        """
        Mark a feature as complete.
        
        Args:
            feature_id: Feature ID to mark complete
            
        Returns:
            True if successful
        """
        result = self.feature_manager.mark_complete(feature_id)
        
        if result:
            self._log(f"Feature completed: {feature_id}", "SUCCESS")
            self.log_activity("feature_complete", f"Completed feature: {feature_id}")
            
            # Update progress in progress log
            feature_list = self.feature_manager.get_or_load()
            progress = feature_list.get_progress()
            self.progress_manager.get_or_load().update_progress(
                total=progress["total_features"],
                completed=progress["completed"]
            )
            self.progress_manager.save()
        
        return result
    
    def end_session(
        self, 
        summary: str,
        notes_for_next: Optional[str] = None,
        success: bool = True
    ) -> None:
        """
        End the current session.
        
        Args:
            summary: Session summary
            notes_for_next: Notes for next session
            success: Whether session was successful
        """
        if not self._current_session:
            self._log("No active session to end", "WARNING")
            return
        
        session_id = self._current_session.session_id
        
        # Commit any remaining changes
        git_status = self.git_manager.get_status()
        if not git_status.get("clean"):
            self.commit_progress(f"Session {session_id} checkpoint: {summary[:50]}")
        
        # End the session
        self.progress_manager.end_session(
            session_id=session_id,
            summary=summary,
            notes_for_next=notes_for_next,
            success=success
        )
        
        status = "SUCCESS" if success else "ERROR"
        self._log(f"Session {session_id} ended: {summary}", status)
        
        self._current_session = None
    
    def get_session_context(self) -> str:
        """
        Get context string for agent prompt.
        
        Returns:
            Context string to include in system prompt
        """
        lines = [
            "## Session Context",
            f"Working Directory: {self.project_dir}"
        ]
        
        # Git status
        git_status = self.git_manager.get_status()
        if git_status.get("initialized"):
            lines.append(f"Git Branch: {git_status.get('branch')}")
            if not git_status.get("clean"):
                lines.append("⚠️ Uncommitted changes present")
        
        # Progress context
        if self.progress_manager.exists():
            lines.append("")
            lines.append(self.progress_manager.get_context_for_resume())
        
        # Feature context
        if self.feature_manager.exists():
            feature_list = self.feature_manager.get_or_load()
            progress = feature_list.get_progress()
            lines.extend([
                "",
                "## Feature Progress",
                f"Completed: {progress['completed']}/{progress['total_features']} ({progress['percentage']}%)"
            ])
            
            next_feature = feature_list.get_next_feature()
            if next_feature:
                lines.extend([
                    "",
                    "## Current Task",
                    f"Feature: [{next_feature.id}] {next_feature.name}",
                    f"Description: {next_feature.description}",
                    "",
                    "Steps:"
                ])
                for i, step in enumerate(next_feature.steps, 1):
                    lines.append(f"  {i}. {step.description}")
        
        return "\n".join(lines)
    
    def run_sanity_check(self, commands: List[str]) -> Dict[str, Any]:
        """
        Run sanity check commands.
        
        Args:
            commands: List of commands to run
            
        Returns:
            Dictionary with results
        """
        results = {
            "success": True,
            "checks": []
        }
        
        for cmd in commands:
            try:
                result = subprocess.run(
                    cmd,
                    shell=True,
                    cwd=self.project_dir,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                check_result = {
                    "command": cmd,
                    "success": result.returncode == 0,
                    "output": result.stdout[:500] if result.stdout else None,
                    "error": result.stderr[:500] if result.stderr else None
                }
                results["checks"].append(check_result)
                
                if not check_result["success"]:
                    results["success"] = False
                    
            except Exception as e:
                results["checks"].append({
                    "command": cmd,
                    "success": False,
                    "error": str(e)
                })
                results["success"] = False
        
        return results


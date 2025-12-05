"""
Progress Log Management Module

Manages progress logging for long-running agents across multiple sessions.
Each session records its activities, achievements, and state for the next session to resume.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    """Status of a session."""
    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


class SessionActivity(BaseModel):
    """A single activity within a session."""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    activity_type: str = Field(..., description="Type of activity (e.g., 'feature_start', 'test_run', 'commit')")
    description: str = Field(..., description="Description of the activity")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Additional details")
    success: bool = Field(default=True, description="Whether activity was successful")


class SessionEntry(BaseModel):
    """A single session entry in the progress log."""
    session_id: str = Field(..., description="Unique session identifier")
    started_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    ended_at: Optional[str] = Field(default=None, description="When session ended")
    status: SessionStatus = Field(default=SessionStatus.STARTED)
    
    # What this session worked on
    target_feature_id: Optional[str] = Field(default=None, description="Feature being worked on")
    target_feature_name: Optional[str] = Field(default=None, description="Feature name for readability")
    
    # Activities during session
    activities: List[SessionActivity] = Field(default_factory=list)
    
    # Summary
    summary: Optional[str] = Field(default=None, description="Session summary")
    commits: List[str] = Field(default_factory=list, description="Git commits made")
    tests_passed: int = Field(default=0)
    tests_failed: int = Field(default=0)
    
    # State for next session
    notes_for_next_session: Optional[str] = Field(
        default=None, 
        description="Important notes for the next session"
    )
    blockers: List[str] = Field(default_factory=list, description="Known blockers or issues")
    
    def add_activity(self, activity_type: str, description: str, 
                     details: Optional[Dict[str, Any]] = None, success: bool = True) -> None:
        """Add an activity to the session."""
        self.activities.append(SessionActivity(
            activity_type=activity_type,
            description=description,
            details=details,
            success=success
        ))
    
    def complete(self, summary: str, notes_for_next: Optional[str] = None) -> None:
        """Mark session as completed."""
        self.status = SessionStatus.COMPLETED
        self.ended_at = datetime.now().isoformat()
        self.summary = summary
        self.notes_for_next_session = notes_for_next
    
    def fail(self, reason: str) -> None:
        """Mark session as failed."""
        self.status = SessionStatus.FAILED
        self.ended_at = datetime.now().isoformat()
        self.summary = f"Failed: {reason}"
    
    def add_commit(self, commit_hash: str) -> None:
        """Record a git commit."""
        self.commits.append(commit_hash)
        self.add_activity("commit", f"Git commit: {commit_hash}")


class ProgressLog(BaseModel):
    """
    Complete progress log for a project.
    
    Tracks all sessions and provides context for new sessions to resume work.
    """
    project_name: str = Field(..., description="Project name")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    last_updated: str = Field(default_factory=lambda: datetime.now().isoformat())
    
    # All sessions
    sessions: List[SessionEntry] = Field(default_factory=list)
    
    # Overall project state
    total_features: int = Field(default=0)
    completed_features: int = Field(default=0)
    current_phase: str = Field(default="initialization", description="Current project phase")
    
    def get_latest_session(self) -> Optional[SessionEntry]:
        """Get the most recent session."""
        return self.sessions[-1] if self.sessions else None
    
    def get_completed_sessions(self) -> List[SessionEntry]:
        """Get all completed sessions."""
        return [s for s in self.sessions if s.status == SessionStatus.COMPLETED]
    
    def create_session(self, session_id: Optional[str] = None) -> SessionEntry:
        """
        Create a new session entry.
        
        Args:
            session_id: Optional custom session ID (auto-generated if not provided)
            
        Returns:
            New SessionEntry
        """
        if session_id is None:
            session_id = f"session_{len(self.sessions) + 1:04d}"
        
        session = SessionEntry(session_id=session_id)
        self.sessions.append(session)
        self.last_updated = datetime.now().isoformat()
        
        return session
    
    def get_context_for_new_session(self) -> Dict[str, Any]:
        """
        Generate context summary for a new session to understand project state.
        
        Returns:
            Dictionary with relevant context
        """
        context = {
            "project_name": self.project_name,
            "total_sessions": len(self.sessions),
            "completed_sessions": len(self.get_completed_sessions()),
            "current_phase": self.current_phase,
            "progress": {
                "total_features": self.total_features,
                "completed_features": self.completed_features,
                "percentage": round(self.completed_features / self.total_features * 100, 1) 
                              if self.total_features > 0 else 0
            }
        }
        
        # Add info from last session
        last_session = self.get_latest_session()
        if last_session:
            context["last_session"] = {
                "session_id": last_session.session_id,
                "status": last_session.status.value,
                "target_feature": last_session.target_feature_name,
                "summary": last_session.summary,
                "notes_for_next": last_session.notes_for_next_session,
                "blockers": last_session.blockers,
                "commits": last_session.commits
            }
        
        # Collect recent blockers
        recent_blockers = []
        for session in self.sessions[-3:]:  # Last 3 sessions
            recent_blockers.extend(session.blockers)
        context["recent_blockers"] = list(set(recent_blockers))
        
        return context
    
    def get_recent_summary(self, num_sessions: int = 5) -> str:
        """
        Generate human-readable summary of recent sessions.
        
        Args:
            num_sessions: Number of recent sessions to include
            
        Returns:
            Summary string
        """
        lines = [
            f"# Progress Log: {self.project_name}",
            f"Total Sessions: {len(self.sessions)}",
            f"Progress: {self.completed_features}/{self.total_features} features",
            f"Current Phase: {self.current_phase}",
            ""
        ]
        
        recent = self.sessions[-num_sessions:] if self.sessions else []
        
        if recent:
            lines.append("## Recent Sessions")
            for session in reversed(recent):
                status_icon = {
                    SessionStatus.COMPLETED: "✅",
                    SessionStatus.FAILED: "❌",
                    SessionStatus.IN_PROGRESS: "🔄",
                    SessionStatus.STARTED: "⏳",
                    SessionStatus.INTERRUPTED: "⚠️"
                }.get(session.status, "•")
                
                lines.append(f"\n### {status_icon} {session.session_id}")
                lines.append(f"- Started: {session.started_at}")
                if session.target_feature_name:
                    lines.append(f"- Feature: {session.target_feature_name}")
                if session.summary:
                    lines.append(f"- Summary: {session.summary}")
                if session.commits:
                    lines.append(f"- Commits: {', '.join(session.commits[:3])}")
                if session.notes_for_next_session:
                    lines.append(f"- Notes: {session.notes_for_next_session}")
        
        return "\n".join(lines)
    
    def update_progress(self, total: int, completed: int, phase: Optional[str] = None) -> None:
        """Update overall progress."""
        self.total_features = total
        self.completed_features = completed
        if phase:
            self.current_phase = phase
        self.last_updated = datetime.now().isoformat()


class ProgressLogManager:
    """
    Manager for loading, saving, and updating progress logs.
    """
    
    DEFAULT_FILENAME = "progress_log.json"
    TEXT_LOG_FILENAME = "progress.txt"
    
    def __init__(self, project_dir: Path):
        """
        Initialize progress log manager.
        
        Args:
            project_dir: Project root directory
        """
        self.project_dir = Path(project_dir)
        self.file_path = self.project_dir / self.DEFAULT_FILENAME
        self.text_log_path = self.project_dir / self.TEXT_LOG_FILENAME
        self._progress_log: Optional[ProgressLog] = None
    
    def exists(self) -> bool:
        """Check if progress log file exists."""
        return self.file_path.exists()
    
    def load(self) -> ProgressLog:
        """
        Load progress log from file.
        
        Returns:
            Loaded ProgressLog
            
        Raises:
            FileNotFoundError: If file doesn't exist
        """
        if not self.exists():
            raise FileNotFoundError(f"Progress log not found: {self.file_path}")
        
        with open(self.file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self._progress_log = ProgressLog(**data)
        return self._progress_log
    
    def save(self, progress_log: Optional[ProgressLog] = None) -> None:
        """
        Save progress log to file.
        
        Args:
            progress_log: Progress log to save (uses cached if None)
        """
        pl = progress_log or self._progress_log
        if pl is None:
            raise ValueError("No progress log to save")
        
        pl.last_updated = datetime.now().isoformat()
        
        # Ensure directory exists
        self.project_dir.mkdir(parents=True, exist_ok=True)
        
        # Save JSON
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(pl.model_dump(), f, indent=2, ensure_ascii=False)
        
        # Also save human-readable text version
        with open(self.text_log_path, 'w', encoding='utf-8') as f:
            f.write(pl.get_recent_summary(num_sessions=10))
        
        self._progress_log = pl
    
    def create(self, project_name: str) -> ProgressLog:
        """
        Create a new progress log.
        
        Args:
            project_name: Name of the project
            
        Returns:
            Created ProgressLog
        """
        progress_log = ProgressLog(project_name=project_name)
        self.save(progress_log)
        return progress_log
    
    def get_or_load(self) -> ProgressLog:
        """Get cached progress log or load from file."""
        if self._progress_log is None:
            return self.load()
        return self._progress_log
    
    def start_session(self, session_id: Optional[str] = None, 
                      feature_id: Optional[str] = None,
                      feature_name: Optional[str] = None) -> SessionEntry:
        """
        Start a new session.
        
        Args:
            session_id: Optional custom session ID
            feature_id: ID of feature to work on
            feature_name: Name of feature for readability
            
        Returns:
            New SessionEntry
        """
        pl = self.get_or_load()
        session = pl.create_session(session_id)
        session.target_feature_id = feature_id
        session.target_feature_name = feature_name
        session.status = SessionStatus.IN_PROGRESS
        self.save(pl)
        return session
    
    def end_session(self, session_id: str, summary: str, 
                    notes_for_next: Optional[str] = None,
                    success: bool = True) -> None:
        """
        End a session.
        
        Args:
            session_id: Session to end
            summary: Session summary
            notes_for_next: Notes for next session
            success: Whether session was successful
        """
        pl = self.get_or_load()
        
        for session in pl.sessions:
            if session.session_id == session_id:
                if success:
                    session.complete(summary, notes_for_next)
                else:
                    session.fail(summary)
                break
        
        self.save(pl)
    
    def add_activity(self, session_id: str, activity_type: str, 
                     description: str, details: Optional[Dict[str, Any]] = None,
                     success: bool = True) -> None:
        """
        Add an activity to a session.
        
        Args:
            session_id: Session to add activity to
            activity_type: Type of activity
            description: Activity description
            details: Optional details
            success: Whether activity was successful
        """
        pl = self.get_or_load()
        
        for session in pl.sessions:
            if session.session_id == session_id:
                session.add_activity(activity_type, description, details, success)
                break
        
        self.save(pl)
    
    def get_context_for_resume(self) -> str:
        """
        Get context string for agent to resume work.
        
        Returns:
            Context string for system prompt
        """
        if not self.exists():
            return "No previous progress log found. This appears to be a new project."
        
        pl = self.get_or_load()
        context = pl.get_context_for_new_session()
        
        lines = [
            "## Previous Progress Context",
            f"- Total Sessions Completed: {context['completed_sessions']}",
            f"- Current Phase: {context['current_phase']}",
            f"- Progress: {context['progress']['completed_features']}/{context['progress']['total_features']} features ({context['progress']['percentage']}%)"
        ]
        
        if 'last_session' in context:
            last = context['last_session']
            lines.extend([
                "",
                "### Last Session",
                f"- Status: {last['status']}",
                f"- Feature: {last['target_feature'] or 'N/A'}",
                f"- Summary: {last['summary'] or 'N/A'}"
            ])
            if last['notes_for_next']:
                lines.append(f"- Notes for this session: {last['notes_for_next']}")
        
        if context.get('recent_blockers'):
            lines.extend([
                "",
                "### Known Blockers",
                *[f"- {b}" for b in context['recent_blockers']]
            ])
        
        return "\n".join(lines)


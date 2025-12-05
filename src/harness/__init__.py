"""
Harness Module

Long-running agent support framework implementing Anthropic's
"Effective harnesses for long-running agents" patterns.

Key Components:
- FeatureList: Structured task/feature management with strict validation
- ProgressLog: Session-based progress tracking
- SessionManager: Session lifecycle and state management
- InitializerAgent: Project setup and feature decomposition
- LongRunningAgent: Agent for incremental feature implementation

Usage:
    from src.harness import (
        InitializerAgent,
        LongRunningAgent,
        FeatureListManager,
        ProgressLogManager,
        SessionManager
    )
    
    # Initialize a new project
    initializer = InitializerAgent()
    initializer.initialize_project(
        project_dir="./my_project",
        project_name="My Project",
        project_description="A web application that..."
    )
    
    # Work on the project
    agent = LongRunningAgent(project_dir="./my_project")
    agent.start_session()
    agent.run_until_feature_complete()
    agent.end_session()
"""

# Feature List Management
from .feature_list import (
    Feature,
    FeatureStep,
    FeatureCategory,
    FeatureList,
    FeatureListManager,
)

# Progress Log Management
from .progress_log import (
    SessionStatus,
    SessionActivity,
    SessionEntry,
    ProgressLog,
    ProgressLogManager,
)

# Session Management
from .session_manager import (
    GitManager,
    SessionManager,
)

# Agents
from .initializer import InitializerAgent
from .long_running_agent import LongRunningAgent


__all__ = [
    # Feature List
    "Feature",
    "FeatureStep",
    "FeatureCategory",
    "FeatureList",
    "FeatureListManager",
    
    # Progress Log
    "SessionStatus",
    "SessionActivity",
    "SessionEntry",
    "ProgressLog",
    "ProgressLogManager",
    
    # Session Management
    "GitManager",
    "SessionManager",
    
    # Agents
    "InitializerAgent",
    "LongRunningAgent",
]


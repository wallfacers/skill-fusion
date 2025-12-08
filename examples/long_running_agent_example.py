"""
Long Running Agent Example

This example demonstrates how to use the Long Running Agent Harness
for managing complex, multi-session projects.

Based on Anthropic's "Effective harnesses for long-running agents" patterns.
"""

from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.harness import (
    InitializerAgent,
    LongRunningAgent,
    FeatureListManager,
    ProgressLogManager,
)


def example_initialize_project():
    """
    Example: Initialize a new project with feature decomposition.
    
    The InitializerAgent will:
    1. Create project directory structure
    2. Initialize git repository
    3. Decompose requirements into features
    4. Create feature_list.json and progress_log.json
    """
    print("=" * 60)
    print("Example 1: Initialize a New Project")
    print("=" * 60)
    
    # Create initializer agent
    initializer = InitializerAgent(verbose=True, model="qwen3-max")
    
    # Define project
    project_dir = Path("./example_project")
    project_name = "Task Manager App"
    project_description = """
    A simple task manager web application with the following features:
    
    - User authentication (login/logout)
    - Create, read, update, delete tasks
    - Task categories and tags
    - Due dates with reminders
    - Task priority levels
    - Search and filter tasks
    - Simple dashboard with statistics
    
    Tech stack: Python Flask backend, SQLite database, simple HTML/CSS frontend.
    """
    
    # Initialize project
    result = initializer.initialize_project(
        project_dir=project_dir,
        project_name=project_name,
        project_description=project_description,
        create_git=True,
        create_init_script=True
    )
    
    print("\nInitialization Result:")
    print(f"  Success: {result['success']}")
    print(f"  Created files: {result.get('created_files', [])}")
    print(f"  Feature count: {result.get('feature_count', 0)}")
    
    if result.get('errors'):
        print(f"  Errors: {result['errors']}")
    
    return result['success']


def example_work_session():
    """
    Example: Run a working session on an existing project.
    
    The LongRunningAgent will:
    1. Wake up and restore context
    2. Select next feature to implement
    3. Work on the feature
    4. Run tests
    5. Commit progress
    """
    print("\n" + "=" * 60)
    print("Example 2: Work Session")
    print("=" * 60)
    
    project_dir = Path("./example_project")
    
    if not project_dir.exists():
        print("Project not found. Run example_initialize_project first.")
        return False
    
    # Create long-running agent
    agent = LongRunningAgent(
        project_dir=project_dir,
        model="qwen3-max",
        verbose=True,
        # Optional: specify test commands
        sanity_check_commands=["python --version"],
    )
    
    # Start session with wake-up routine
    print("\n--- Starting Session ---")
    wake_up_result = agent.start_session()
    
    print(f"\nWake-up success: {wake_up_result['success']}")
    if wake_up_result.get('next_feature'):
        print(f"Next feature: {wake_up_result['next_feature']['name']}")
    
    # Work on feature (interactive)
    if wake_up_result.get('next_feature'):
        print("\n--- Working on Feature ---")
        # In a real scenario, this would run the agent
        # result = agent.work_on_current_feature()
        # Or run until complete:
        # result = agent.run_until_feature_complete(max_attempts=3)
    
    # Get progress
    print("\n--- Current Progress ---")
    progress = agent.get_progress()
    print(f"  Total features: {progress.get('total_features', 0)}")
    print(f"  Completed: {progress.get('completed', 0)}")
    print(f"  Progress: {progress.get('percentage', 0)}%")
    
    # End session
    print("\n--- Ending Session ---")
    agent.end_session(
        notes_for_next="This is an example session - no actual work was done."
    )
    
    return True


def example_view_progress():
    """
    Example: View project progress without running agent.
    """
    print("\n" + "=" * 60)
    print("Example 3: View Progress")
    print("=" * 60)
    
    project_dir = Path("./example_project")
    
    if not project_dir.exists():
        print("Project not found. Run example_initialize_project first.")
        return
    
    # Load feature list
    feature_manager = FeatureListManager(project_dir)
    if feature_manager.exists():
        feature_list = feature_manager.load()
        
        print("\n--- Feature List ---")
        print(feature_list.to_summary_string())
        
        print("\n--- Progress ---")
        progress = feature_list.get_progress()
        print(f"  Total: {progress['total_features']}")
        print(f"  Completed: {progress['completed']}")
        print(f"  Pending: {progress['pending']}")
        print(f"  Progress: {progress['percentage']}%")
    
    # Load progress log
    progress_manager = ProgressLogManager(project_dir)
    if progress_manager.exists():
        progress_log = progress_manager.load()
        
        print("\n--- Session History ---")
        print(progress_log.get_recent_summary(5))


def example_custom_features():
    """
    Example: Initialize project with custom pre-defined features.
    
    Useful when you want to define features manually instead of
    using AI decomposition.
    """
    print("\n" + "=" * 60)
    print("Example 4: Custom Features")
    print("=" * 60)
    
    # Define custom features manually
    custom_features = [
        {
            "id": "setup_001",
            "category": "infrastructure",
            "name": "Project Setup",
            "description": "Set up basic project structure and dependencies",
            "steps": [
                {"description": "Create directory structure", "test_command": None},
                {"description": "Create requirements.txt", "test_command": "pip install -r requirements.txt"},
                {"description": "Create basic Flask app", "test_command": "python -c 'from app import app'"}
            ],
            "test_commands": ["python -c 'from app import app'"],
            "priority": 1,
            "dependencies": []
        },
        {
            "id": "db_001",
            "category": "database",
            "name": "Database Setup",
            "description": "Set up SQLite database with basic models",
            "steps": [
                {"description": "Create database configuration", "test_command": None},
                {"description": "Create User model", "test_command": None},
                {"description": "Create Task model", "test_command": None},
                {"description": "Create database migration", "test_command": "python -c 'from models import db'"}
            ],
            "test_commands": ["python -c 'from models import db, User, Task'"],
            "priority": 2,
            "dependencies": ["setup_001"]
        },
        {
            "id": "auth_001",
            "category": "auth",
            "name": "User Authentication",
            "description": "Implement user login and logout",
            "steps": [
                {"description": "Create login route", "test_command": None},
                {"description": "Create logout route", "test_command": None},
                {"description": "Add session management", "test_command": None},
                {"description": "Create login template", "test_command": None}
            ],
            "test_commands": ["pytest tests/test_auth.py -v"],
            "priority": 3,
            "dependencies": ["db_001"]
        }
    ]
    
    # Initialize with custom features
    initializer = InitializerAgent(verbose=True, model="qwen3-max")
    
    result = initializer.initialize_project(
        project_dir=Path("./custom_project"),
        project_name="Custom Project",
        project_description="A project with manually defined features",
        custom_features=custom_features
    )
    
    print(f"\nCreated project with {result.get('feature_count', 0)} custom features")
    
    return result['success']


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("LONG RUNNING AGENT HARNESS - EXAMPLES")
    print("=" * 60)
    
    # Note: These examples require OPENAI_API_KEY to be set
    # for AI-based feature decomposition
    
    try:
        # Example 1: Initialize project
        # example_initialize_project()
        
        # Example 2: Work session
        # example_work_session()
        
        # Example 3: View progress
        example_view_progress()
        
        # Example 4: Custom features
        example_custom_features()
        
        print("\n" + "-" * 60)
        print("Uncomment the example functions above to run them.")
        print("Make sure OPENAI_API_KEY is set for AI features.")
        print("-" * 60)
        
    except Exception as e:
        print(f"\nError: {str(e)}")
        raise


if __name__ == "__main__":
    main()


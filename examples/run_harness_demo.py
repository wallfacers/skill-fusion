"""
Long Running Agent Harness - Runnable Demo

This is a complete, runnable example demonstrating the full workflow:
1. Initialize a new project with AI-generated feature list
2. Run a working session to implement features
3. Track progress across sessions

Usage:
    python examples/run_harness_demo.py

Requirements:
    - Set OPENAI_API_KEY environment variable
    - Or set OPENAI_BASE_URL for custom API endpoint
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.harness import (
    InitializerAgent,
    LongRunningAgent,
    FeatureListManager,
    ProgressLogManager,
)


# =============================================================================
# Configuration
# =============================================================================

# Project configuration
PROJECT_DIR = Path("./harness_demo_project")
PROJECT_NAME = "Todo CLI App"
PROJECT_DESCRIPTION = """
A simple command-line todo application with the following features:

Core Features:
- Add new tasks with title and optional description
- List all tasks (with filtering: all/pending/completed)
- Mark tasks as complete
- Delete tasks
- Save tasks to JSON file for persistence

Nice to Have:
- Task priorities (high/medium/low)
- Due dates
- Search tasks by keyword

Tech stack: Pure Python, JSON file storage, argparse for CLI.
The app should be a single Python file that can be run from command line.
"""

# Model configuration (adjust based on your API)
# For OpenAI: "gpt-4o-mini", "gpt-4o", etc.
# For custom endpoints: use the model name your endpoint supports
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")


# =============================================================================
# Demo Functions
# =============================================================================

def step1_initialize_project():
    """
    Step 1: Initialize a new project.
    
    This creates:
    - Project directory structure
    - Git repository
    - feature_list.json (AI-generated from description)
    - progress_log.json
    - init.sh / init.bat scripts
    - README.md
    """
    print("\n" + "=" * 70)
    print("STEP 1: Initialize Project")
    print("=" * 70)
    
    # Check if project already exists
    if PROJECT_DIR.exists():
        print(f"\n⚠️  Project directory already exists: {PROJECT_DIR}")
        response = input("Delete and recreate? (y/N): ").strip().lower()
        if response == 'y':
            import shutil
            shutil.rmtree(PROJECT_DIR)
            print("Deleted existing project.")
        else:
            print("Skipping initialization. Using existing project.")
            return True
    
    print(f"\n📁 Creating project: {PROJECT_NAME}")
    print(f"📍 Location: {PROJECT_DIR.absolute()}")
    print(f"🤖 Model: {MODEL}")
    
    # Create initializer agent
    initializer = InitializerAgent(
        verbose=True,
        model=MODEL
    )
    
    # Initialize the project
    result = initializer.initialize_project(
        project_dir=PROJECT_DIR,
        project_name=PROJECT_NAME,
        project_description=PROJECT_DESCRIPTION,
        create_git=True,
        create_init_script=True
    )
    
    # Print results
    print("\n" + "-" * 50)
    print("Initialization Result:")
    print(f"  ✅ Success: {result['success']}")
    print(f"  📄 Created files: {', '.join(result.get('created_files', []))}")
    print(f"  🎯 Features generated: {result.get('feature_count', 0)}")
    
    if result.get('errors'):
        print(f"  ❌ Errors: {result['errors']}")
        return False
    
    if result.get('initial_commit'):
        print(f"  📝 Initial commit: {result['initial_commit']}")
    
    return result['success']


def step2_view_features():
    """
    Step 2: View the generated feature list.
    """
    print("\n" + "=" * 70)
    print("STEP 2: View Generated Features")
    print("=" * 70)
    
    if not PROJECT_DIR.exists():
        print("❌ Project not found. Run step 1 first.")
        return False
    
    feature_manager = FeatureListManager(PROJECT_DIR)
    
    if not feature_manager.exists():
        print("❌ Feature list not found.")
        return False
    
    feature_list = feature_manager.load()
    
    # Print summary
    print(f"\n📋 Project: {feature_list.project_name}")
    print(f"📝 Description: {feature_list.project_description[:100]}...")
    print(f"\n🎯 Features ({len(feature_list.features)} total):\n")
    
    for i, feature in enumerate(feature_list.features, 1):
        status = "✅" if feature.passes else "⬜"
        deps = f" (deps: {', '.join(feature.dependencies)})" if feature.dependencies else ""
        print(f"  {status} {i}. [{feature.id}] {feature.name}")
        print(f"       Category: {feature.category.value} | Priority: {feature.priority}{deps}")
        print(f"       {feature.description[:80]}...")
        print()
    
    # Progress
    progress = feature_list.get_progress()
    print("-" * 50)
    print(f"Progress: {progress['completed']}/{progress['total_features']} ({progress['percentage']}%)")
    
    return True


def step3_run_session():
    """
    Step 3: Run a working session to implement features.
    """
    print("\n" + "=" * 70)
    print("STEP 3: Run Working Session")
    print("=" * 70)
    
    if not PROJECT_DIR.exists():
        print("❌ Project not found. Run step 1 first.")
        return False
    
    # Create long-running agent
    agent = LongRunningAgent(
        project_dir=PROJECT_DIR,
        model=MODEL,
        verbose=True,
        max_iterations=50,  # Allow more iterations for complex tasks
    )
    
    # Start session with wake-up routine
    print("\n🔄 Starting session (wake-up routine)...")
    wake_up_result = agent.start_session()
    
    if not wake_up_result['success']:
        print("❌ Wake-up failed!")
        for error in wake_up_result.get('errors', []):
            print(f"   Error: {error}")
        return False
    
    print(f"\n✅ Session started: {wake_up_result.get('session_id', 'N/A')}")
    
    # Show current feature
    current_feature = wake_up_result.get('next_feature')
    if not current_feature:
        print("\n🎉 All features completed! Nothing to do.")
        agent.end_session(notes_for_next="All features completed.")
        return True
    
    print(f"\n🎯 Working on feature: [{current_feature['id']}] {current_feature['name']}")
    print(f"   Category: {current_feature['category']}")
    print(f"   Description: {current_feature['description']}")
    
    if current_feature.get('steps'):
        print("\n   Steps:")
        for i, step in enumerate(current_feature['steps'], 1):
            print(f"     {i}. {step}")
    
    # Ask user if they want to proceed
    print("\n" + "-" * 50)
    response = input("Run agent to implement this feature? (Y/n): ").strip().lower()
    
    if response == 'n':
        print("Skipping implementation.")
        agent.end_session(notes_for_next="User skipped implementation.")
        return True
    
    # Run until feature complete
    print("\n🤖 Agent working on feature...")
    print("-" * 50)
    
    result = agent.run_until_feature_complete(max_attempts=3)
    
    print("\n" + "-" * 50)
    print(f"Feature completed: {result.get('completed', False)}")
    print(f"Attempts used: {result.get('attempts', 0)}")
    
    if result.get('error'):
        print(f"Error: {result['error']}")
    
    # End session
    notes = "Feature completed successfully" if result.get('completed') else "Feature not completed - needs more work"
    agent.end_session(notes_for_next=notes)
    
    return result.get('completed', False)


def step4_view_progress():
    """
    Step 4: View overall project progress.
    """
    print("\n" + "=" * 70)
    print("STEP 4: View Progress")
    print("=" * 70)
    
    if not PROJECT_DIR.exists():
        print("❌ Project not found.")
        return
    
    # Feature progress
    feature_manager = FeatureListManager(PROJECT_DIR)
    if feature_manager.exists():
        feature_list = feature_manager.load()
        progress = feature_list.get_progress()
        
        print(f"\n📊 Feature Progress:")
        print(f"   Total features: {progress['total_features']}")
        print(f"   Completed: {progress['completed']}")
        print(f"   Pending: {progress['pending']}")
        print(f"   Progress: {progress['percentage']}%")
        
        # Progress bar
        bar_length = 40
        filled = int(bar_length * progress['percentage'] / 100)
        bar = "█" * filled + "░" * (bar_length - filled)
        print(f"\n   [{bar}] {progress['percentage']}%")
        
        if progress['is_complete']:
            print("\n   🎉 PROJECT COMPLETE!")
    
    # Session history
    progress_manager = ProgressLogManager(PROJECT_DIR)
    if progress_manager.exists():
        progress_log = progress_manager.load()
        
        print(f"\n📜 Session History:")
        print(f"   Total sessions: {len(progress_log.sessions)}")
        
        if progress_log.sessions:
            print("\n   Recent sessions:")
            for session in progress_log.sessions[-5:]:
                status_icon = {
                    "completed": "✅",
                    "failed": "❌",
                    "in_progress": "🔄",
                    "started": "⏳",
                    "interrupted": "⚠️"
                }.get(session.status.value, "•")
                
                feature_info = f" - {session.target_feature_name}" if session.target_feature_name else ""
                print(f"     {status_icon} {session.session_id}{feature_info}")
                if session.summary:
                    print(f"        Summary: {session.summary[:60]}...")


def run_interactive_demo():
    """
    Run the demo interactively, allowing user to choose steps.
    """
    print("\n" + "=" * 70)
    print("🚀 LONG RUNNING AGENT HARNESS - INTERACTIVE DEMO")
    print("=" * 70)
    print(f"\nProject: {PROJECT_NAME}")
    print(f"Location: {PROJECT_DIR.absolute()}")
    print(f"Model: {MODEL}")
    
    while True:
        print("\n" + "-" * 50)
        print("Choose an action:")
        print("  1. Initialize project (creates feature list)")
        print("  2. View features")
        print("  3. Run working session (implement a feature)")
        print("  4. View progress")
        print("  5. Run continuous (implement all features)")
        print("  q. Quit")
        print("-" * 50)
        
        choice = input("Enter choice: ").strip().lower()
        
        if choice == '1':
            step1_initialize_project()
        elif choice == '2':
            step2_view_features()
        elif choice == '3':
            step3_run_session()
        elif choice == '4':
            step4_view_progress()
        elif choice == '5':
            run_continuous()
        elif choice == 'q':
            print("\n👋 Goodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


def run_continuous():
    """
    Run continuously until all features are complete.
    """
    print("\n" + "=" * 70)
    print("🔄 CONTINUOUS MODE - Implementing all features")
    print("=" * 70)
    
    if not PROJECT_DIR.exists():
        print("❌ Project not found. Initialize first.")
        return
    
    feature_manager = FeatureListManager(PROJECT_DIR)
    if not feature_manager.exists():
        print("❌ Feature list not found.")
        return
    
    max_sessions = 20  # Safety limit
    session_count = 0
    
    while session_count < max_sessions:
        feature_list = feature_manager.load()
        progress = feature_list.get_progress()
        
        if progress['is_complete']:
            print("\n🎉 All features completed!")
            break
        
        print(f"\n--- Session {session_count + 1} ---")
        print(f"Progress: {progress['completed']}/{progress['total_features']}")
        
        # Run a session
        agent = LongRunningAgent(
            project_dir=PROJECT_DIR,
            model=MODEL,
            verbose=True,
            max_iterations=50,
        )
        
        wake_up = agent.start_session()
        if not wake_up['success'] or not wake_up.get('next_feature'):
            agent.end_session(notes_for_next="No feature available")
            break
        
        feature = wake_up['next_feature']
        print(f"Working on: {feature['name']}")
        
        result = agent.run_until_feature_complete(max_attempts=3)
        
        status = "completed" if result.get('completed') else "incomplete"
        agent.end_session(notes_for_next=f"Feature {status}")
        
        session_count += 1
        
        if not result.get('completed'):
            print(f"\n⚠️ Feature not completed after 3 attempts. Stopping.")
            break
    
    # Final progress
    step4_view_progress()


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Long Running Agent Harness Demo")
    parser.add_argument("--init", action="store_true", help="Initialize project only")
    parser.add_argument("--run", action="store_true", help="Run one session")
    parser.add_argument("--continuous", action="store_true", help="Run until all features complete")
    parser.add_argument("--progress", action="store_true", help="View progress only")
    parser.add_argument("--interactive", action="store_true", help="Interactive mode (default)")
    
    args = parser.parse_args()
    
    # Check API key
    if not os.getenv("OPENAI_API_KEY"):
        print("⚠️  Warning: OPENAI_API_KEY not set.")
        print("   Set it or configure OPENAI_BASE_URL for custom endpoints.")
    
    if args.init:
        step1_initialize_project()
    elif args.run:
        step3_run_session()
    elif args.continuous:
        if not PROJECT_DIR.exists():
            step1_initialize_project()
        run_continuous()
    elif args.progress:
        step4_view_progress()
    else:
        # Default: interactive mode
        run_interactive_demo()


if __name__ == "__main__":
    main()


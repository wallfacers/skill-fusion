"""
Skill Manager Module

Manages agent skills with progressive disclosure pattern.
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any


class Skill:
    """Represents a single skill."""

    def __init__(self, skill_dir: Path, source: str = "user"):
        """
        Initialize a skill from a directory.

        Args:
            skill_dir: Path to the skill directory
            source: Source of the skill ("system" for built-in, "user" for custom)
        """
        self.skill_dir = skill_dir
        self.name = skill_dir.name
        self.description = ""
        self.skill_md_path = skill_dir / "SKILL.md"
        self.metadata = {}
        self.source = source  # "system" or "user"

        if not self.skill_md_path.exists():
            raise ValueError(f"Skill directory must contain SKILL.md: {skill_dir}")

        self._parse_skill_md()

    def _parse_skill_md(self) -> None:
        """Parse SKILL.md to extract YAML frontmatter."""
        content = self.skill_md_path.read_text(encoding='utf-8')

        # Check for YAML frontmatter (between --- markers)
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                try:
                    # Parse YAML frontmatter
                    self.metadata = yaml.safe_load(parts[1])
                    if isinstance(self.metadata, dict):
                        self.name = self.metadata.get('name', self.name)
                        self.description = self.metadata.get('description', '')
                except yaml.YAMLError as e:
                    raise ValueError(f"Invalid YAML frontmatter in {self.skill_md_path}: {e}")

    def get_skill_md_content(self) -> str:
        """
        Get the full content of SKILL.md.

        Returns:
            Full content of SKILL.md file
        """
        return self.skill_md_path.read_text(encoding='utf-8')

    def list_files(self) -> List[str]:
        """
        List all files in the skill directory.

        Returns:
            List of relative file paths within the skill directory
        """
        files = []
        for item in self.skill_dir.rglob('*'):
            if item.is_file():
                relative_path = item.relative_to(self.skill_dir)
                files.append(str(relative_path))
        return sorted(files)

    def read_file(self, file_path: str) -> str:
        """
        Read a file from the skill directory.

        Args:
            file_path: Relative path to the file within skill directory

        Returns:
            File contents as string

        Raises:
            ValueError: If file doesn't exist or path is invalid
        """
        target_file = self.skill_dir / file_path

        # Security check: ensure file is within skill directory
        try:
            target_file = target_file.resolve()
            target_file.relative_to(self.skill_dir.resolve())
        except ValueError:
            raise ValueError(f"Invalid file path: {file_path}")

        if not target_file.exists():
            raise ValueError(f"File not found: {file_path}")
        if not target_file.is_file():
            raise ValueError(f"Path is not a file: {file_path}")

        return target_file.read_text(encoding='utf-8')

    def get_script_path(self, script_name: str) -> Optional[Path]:
        """
        Get the absolute path to a script file in the skill directory.

        Args:
            script_name: Name of the script file (can include subdirectories)

        Returns:
            Absolute path to the script, or None if not found
        """
        script_path = self.skill_dir / script_name

        # Security check: ensure script is within skill directory
        try:
            script_path = script_path.resolve()
            script_path.relative_to(self.skill_dir.resolve())
        except ValueError:
            return None

        if script_path.exists() and script_path.is_file():
            return script_path
        return None

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert skill to dictionary representation.

        Returns:
            Dictionary with skill metadata
        """
        return {
            "name": self.name,
            "description": self.description,
            "directory": str(self.skill_dir),
            "source": self.source,
            "metadata": self.metadata
        }


class SkillManager:
    """Manages multiple skills with progressive disclosure."""

    def __init__(
        self,
        skills_directories: Optional[List[Path]] = None,
        system_skills_dir: Optional[Path] = None,
        verbose: bool = False
    ):
        """
        Initialize skill manager with support for multiple skill directories.

        Args:
            skills_directories: List of paths to directories containing user skills
            system_skills_dir: Path to system built-in skills directory (default: ./skills)
            verbose: Whether to print verbose logs
        """
        # System built-in skills directory
        if system_skills_dir is None:
            system_skills_dir = Path.cwd() / "skills"
        self.system_skills_dir = Path(system_skills_dir)

        # User skills directories
        if skills_directories is None:
            skills_directories = []
        self.user_skills_dirs = [Path(d) for d in skills_directories]

        self.verbose = verbose
        self.skills: Dict[str, Skill] = {}

        # Load skills from all directories
        self._load_all_skills()

    def _load_all_skills(self) -> None:
        """Load skills from all configured directories."""
        # Load system built-in skills first
        if self.system_skills_dir.exists():
            self._load_skills_from_directory(self.system_skills_dir, source="system")
        elif self.verbose:
            print(f"[SkillManager] System skills directory not found: {self.system_skills_dir}")

        # Load user skills from additional directories
        for user_dir in self.user_skills_dirs:
            if user_dir.exists():
                self._load_skills_from_directory(user_dir, source="user")
            elif self.verbose:
                print(f"[SkillManager] User skills directory not found: {user_dir}")

    def _load_skills_from_directory(self, directory: Path, source: str) -> None:
        """
        Scan a directory and load all skills.

        Args:
            directory: Directory to scan for skills
            source: Source type ("system" or "user")
        """
        if not directory.is_dir():
            return

        for skill_dir in directory.iterdir():
            if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists():
                try:
                    skill = Skill(skill_dir, source=source)

                    # Handle name conflicts: user skills override system skills
                    if skill.name in self.skills:
                        existing_skill = self.skills[skill.name]
                        if self.verbose:
                            print(f"[SkillManager] Skill name conflict: {skill.name}")
                            print(f"  Existing: {existing_skill.source} - {existing_skill.skill_dir}")
                            print(f"  New: {source} - {skill_dir}")

                        # User skills take precedence over system skills
                        if source == "user" and existing_skill.source == "system":
                            self.skills[skill.name] = skill
                            if self.verbose:
                                print(f"  -> User skill overrides system skill")
                        elif self.verbose:
                            print(f"  -> Keeping existing {existing_skill.source} skill")
                    else:
                        self.skills[skill.name] = skill
                        if self.verbose:
                            print(f"[SkillManager] Loaded {source} skill: {skill.name}")

                except Exception as e:
                    if self.verbose:
                        print(f"[SkillManager] Failed to load skill from {skill_dir}: {e}")

    def get_skill(self, skill_name: str) -> Optional[Skill]:
        """
        Get a skill by name.

        Args:
            skill_name: Name of the skill

        Returns:
            Skill object or None if not found
        """
        return self.skills.get(skill_name)

    def list_skills(self) -> List[Dict[str, str]]:
        """
        List all available skills with their metadata.

        Returns:
            List of dictionaries with skill name, description, and source
        """
        return [
            {
                "name": skill.name,
                "description": skill.description,
                "source": skill.source
            }
            for skill in self.skills.values()
        ]

    def get_skills_summary(self) -> str:
        """
        Get a formatted summary of all skills for system prompt.

        Returns:
            Formatted string with skills summary, grouped by source with directory paths
        """
        if not self.skills:
            return "No skills available."

        # Group skills by source
        system_skills = [s for s in self.skills.values() if s.source == "system"]
        user_skills = [s for s in self.skills.values() if s.source == "user"]

        summary = ""

        if system_skills:
            summary += "**Built-in Skills**:\n"
            for skill in sorted(system_skills, key=lambda s: s.name):
                summary += f"- **{skill.name}**: {skill.description}\n"
                summary += f"- **Skill Directory**: `{skill.skill_dir}`\n"

        if user_skills:
            if summary:
                summary += "\n"
            summary += "**Custom Skills**:\n"
            for skill in sorted(user_skills, key=lambda s: s.name):
                summary += f"- **{skill.name}**: {skill.description}\n"
                summary += f"- **Skill Directory**: `{skill.skill_dir}`\n"

        return summary

    def reload_skills(self) -> None:
        """Reload all skills from all configured directories."""
        self.skills.clear()
        self._load_all_skills()

    def add_skills_directory(self, directory: Path, source: str = "user") -> None:
        """
        Add a new skills directory and load skills from it.

        Args:
            directory: Path to the skills directory
            source: Source type ("system" or "user", default: "user")
        """
        directory = Path(directory)
        if not directory.exists():
            if self.verbose:
                print(f"[SkillManager] Directory not found: {directory}")
            return

        if source == "user" and directory not in self.user_skills_dirs:
            self.user_skills_dirs.append(directory)

        self._load_skills_from_directory(directory, source=source)

    def get_skills_by_source(self, source: str) -> List[Skill]:
        """
        Get all skills from a specific source.

        Args:
            source: Source type ("system" or "user")

        Returns:
            List of skills from the specified source
        """
        return [skill for skill in self.skills.values() if skill.source == source]

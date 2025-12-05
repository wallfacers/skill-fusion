"""
Feature List Management Module

Manages the structured feature list for long-running agents.
Features are stored in JSON format with strict schema validation.

Key constraints:
- Agent can ONLY modify the 'passes' field
- Structure changes (add/remove features, modify descriptions) are forbidden
- All features must pass before project is considered complete
"""

import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, field_validator


class FeatureCategory(str, Enum):
    """Categories for features."""
    CORE = "core"
    UI = "ui"
    API = "api"
    DATABASE = "database"
    AUTH = "auth"
    TESTING = "testing"
    INFRASTRUCTURE = "infrastructure"
    DOCUMENTATION = "documentation"
    OTHER = "other"


class FeatureStep(BaseModel):
    """A step within a feature."""
    description: str = Field(..., description="Step description")
    test_command: Optional[str] = Field(None, description="Command to test this step")
    
    def get_hash(self) -> str:
        """Get hash of step content for integrity check."""
        content = f"{self.description}|{self.test_command or ''}"
        return hashlib.md5(content.encode()).hexdigest()[:8]


class Feature(BaseModel):
    """A single feature in the feature list."""
    id: str = Field(..., description="Unique feature identifier")
    category: FeatureCategory = Field(..., description="Feature category")
    name: str = Field(..., description="Feature name")
    description: str = Field(..., description="Detailed feature description")
    steps: List[FeatureStep] = Field(default_factory=list, description="Implementation steps")
    test_commands: List[str] = Field(default_factory=list, description="Commands to test this feature")
    passes: bool = Field(default=False, description="Whether feature passes all tests")
    priority: int = Field(default=5, ge=1, le=10, description="Priority (1=highest, 10=lowest)")
    dependencies: List[str] = Field(default_factory=list, description="IDs of features this depends on")
    
    # Metadata (set automatically)
    created_at: Optional[str] = Field(None, description="Creation timestamp")
    completed_at: Optional[str] = Field(None, description="Completion timestamp")
    
    def get_structure_hash(self) -> str:
        """
        Get hash of feature structure (excluding 'passes' and timestamps).
        Used to detect unauthorized modifications.
        """
        content = f"{self.id}|{self.category}|{self.name}|{self.description}|{self.priority}"
        content += "|".join([s.get_hash() for s in self.steps])
        content += "|".join(self.test_commands)
        content += "|".join(self.dependencies)
        return hashlib.md5(content.encode()).hexdigest()
    
    def mark_complete(self) -> None:
        """Mark feature as complete."""
        self.passes = True
        self.completed_at = datetime.now().isoformat()
    
    def mark_incomplete(self) -> None:
        """Mark feature as incomplete."""
        self.passes = False
        self.completed_at = None


class FeatureList(BaseModel):
    """
    Complete feature list for a project.
    
    Enforces strict schema validation and prevents unauthorized modifications.
    """
    project_name: str = Field(..., description="Project name")
    project_description: str = Field(..., description="High-level project description")
    features: List[Feature] = Field(default_factory=list, description="List of features")
    
    # Metadata
    version: str = Field(default="1.0.0", description="Feature list version")
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    last_modified: str = Field(default_factory=lambda: datetime.now().isoformat())
    
    # Integrity hash (computed from structure)
    _structure_hash: Optional[str] = None
    
    def model_post_init(self, __context: Any) -> None:
        """Compute structure hash after initialization."""
        self._structure_hash = self._compute_structure_hash()
    
    def _compute_structure_hash(self) -> str:
        """Compute hash of entire structure (excluding passes fields and timestamps)."""
        content = f"{self.project_name}|{self.project_description}|{self.version}"
        for feature in self.features:
            content += f"|{feature.get_structure_hash()}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def verify_integrity(self) -> bool:
        """
        Verify that structure hasn't been modified (only passes allowed to change).
        
        Returns:
            True if structure is intact, False if unauthorized changes detected
        """
        current_hash = self._compute_structure_hash()
        return current_hash == self._structure_hash
    
    def get_feature_by_id(self, feature_id: str) -> Optional[Feature]:
        """Get feature by ID."""
        for feature in self.features:
            if feature.id == feature_id:
                return feature
        return None
    
    def get_pending_features(self) -> List[Feature]:
        """Get all features that haven't passed yet."""
        return [f for f in self.features if not f.passes]
    
    def get_completed_features(self) -> List[Feature]:
        """Get all features that have passed."""
        return [f for f in self.features if f.passes]
    
    def get_next_feature(self) -> Optional[Feature]:
        """
        Get next feature to work on based on priority and dependencies.
        
        Returns:
            Next feature to implement, or None if all complete
        """
        pending = self.get_pending_features()
        if not pending:
            return None
        
        # Sort by priority (lower number = higher priority)
        pending.sort(key=lambda f: f.priority)
        
        # Find first feature whose dependencies are all satisfied
        completed_ids = {f.id for f in self.get_completed_features()}
        
        for feature in pending:
            if all(dep_id in completed_ids for dep_id in feature.dependencies):
                return feature
        
        # If no feature has satisfied dependencies, return highest priority pending
        return pending[0] if pending else None
    
    def mark_feature_complete(self, feature_id: str) -> bool:
        """
        Mark a feature as complete (passes = True).
        This is the ONLY allowed modification.
        
        Args:
            feature_id: ID of feature to mark complete
            
        Returns:
            True if successful, False if feature not found
        """
        feature = self.get_feature_by_id(feature_id)
        if feature:
            feature.mark_complete()
            self.last_modified = datetime.now().isoformat()
            return True
        return False
    
    def mark_feature_incomplete(self, feature_id: str) -> bool:
        """
        Mark a feature as incomplete (passes = False).
        Used when a feature regresses or needs rework.
        
        Args:
            feature_id: ID of feature to mark incomplete
            
        Returns:
            True if successful, False if feature not found
        """
        feature = self.get_feature_by_id(feature_id)
        if feature:
            feature.mark_incomplete()
            self.last_modified = datetime.now().isoformat()
            return True
        return False
    
    def is_complete(self) -> bool:
        """Check if all features pass."""
        return all(f.passes for f in self.features)
    
    def get_progress(self) -> Dict[str, Any]:
        """Get progress summary."""
        total = len(self.features)
        completed = len(self.get_completed_features())
        pending = len(self.get_pending_features())
        
        return {
            "total_features": total,
            "completed": completed,
            "pending": pending,
            "percentage": round(completed / total * 100, 1) if total > 0 else 0,
            "is_complete": self.is_complete()
        }
    
    def get_features_by_category(self, category: FeatureCategory) -> List[Feature]:
        """Get all features in a category."""
        return [f for f in self.features if f.category == category]
    
    def to_summary_string(self) -> str:
        """Generate human-readable summary."""
        progress = self.get_progress()
        
        lines = [
            f"# {self.project_name}",
            f"{self.project_description}",
            "",
            f"## Progress: {progress['completed']}/{progress['total_features']} ({progress['percentage']}%)",
            ""
        ]
        
        # Group by category
        categories = {}
        for feature in self.features:
            cat = feature.category.value
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(feature)
        
        for cat_name, features in categories.items():
            lines.append(f"### {cat_name.upper()}")
            for f in features:
                status = "✅" if f.passes else "⬜"
                lines.append(f"  {status} [{f.id}] {f.name}")
            lines.append("")
        
        return "\n".join(lines)


class FeatureListManager:
    """
    Manager for loading, saving, and validating feature lists.
    """
    
    DEFAULT_FILENAME = "feature_list.json"
    
    def __init__(self, project_dir: Path):
        """
        Initialize feature list manager.
        
        Args:
            project_dir: Project root directory
        """
        self.project_dir = Path(project_dir)
        self.file_path = self.project_dir / self.DEFAULT_FILENAME
        self._feature_list: Optional[FeatureList] = None
        self._original_hash: Optional[str] = None
    
    def exists(self) -> bool:
        """Check if feature list file exists."""
        return self.file_path.exists()
    
    def load(self) -> FeatureList:
        """
        Load feature list from file.
        
        Returns:
            Loaded FeatureList
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is invalid
        """
        if not self.exists():
            raise FileNotFoundError(f"Feature list not found: {self.file_path}")
        
        with open(self.file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self._feature_list = FeatureList(**data)
        self._original_hash = self._feature_list._compute_structure_hash()
        
        return self._feature_list
    
    def save(self, feature_list: Optional[FeatureList] = None) -> None:
        """
        Save feature list to file.
        
        Args:
            feature_list: Feature list to save (uses cached if None)
        """
        fl = feature_list or self._feature_list
        if fl is None:
            raise ValueError("No feature list to save")
        
        # Verify integrity before saving
        if self._original_hash and fl._compute_structure_hash() != self._original_hash:
            raise ValueError(
                "Feature list structure has been modified! "
                "Only 'passes' field can be changed."
            )
        
        fl.last_modified = datetime.now().isoformat()
        
        # Ensure directory exists
        self.project_dir.mkdir(parents=True, exist_ok=True)
        
        with open(self.file_path, 'w', encoding='utf-8') as f:
            json.dump(fl.model_dump(), f, indent=2, ensure_ascii=False)
        
        self._feature_list = fl
    
    def create(self, project_name: str, project_description: str, 
               features: List[Dict[str, Any]]) -> FeatureList:
        """
        Create a new feature list.
        
        Args:
            project_name: Name of the project
            project_description: High-level project description
            features: List of feature dictionaries
            
        Returns:
            Created FeatureList
        """
        # Add created_at to features if not present
        now = datetime.now().isoformat()
        for feature in features:
            if 'created_at' not in feature:
                feature['created_at'] = now
        
        feature_list = FeatureList(
            project_name=project_name,
            project_description=project_description,
            features=[Feature(**f) for f in features]
        )
        
        self.save(feature_list)
        self._original_hash = feature_list._compute_structure_hash()
        
        return feature_list
    
    def get_or_load(self) -> FeatureList:
        """Get cached feature list or load from file."""
        if self._feature_list is None:
            return self.load()
        return self._feature_list
    
    def mark_complete(self, feature_id: str) -> bool:
        """
        Mark feature as complete and save.
        
        Args:
            feature_id: Feature ID to mark complete
            
        Returns:
            True if successful
        """
        fl = self.get_or_load()
        result = fl.mark_feature_complete(feature_id)
        if result:
            # Save without integrity check for passes changes
            fl.last_modified = datetime.now().isoformat()
            self.project_dir.mkdir(parents=True, exist_ok=True)
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(fl.model_dump(), f, indent=2, ensure_ascii=False)
        return result
    
    def mark_incomplete(self, feature_id: str) -> bool:
        """
        Mark feature as incomplete and save.
        
        Args:
            feature_id: Feature ID to mark incomplete
            
        Returns:
            True if successful
        """
        fl = self.get_or_load()
        result = fl.mark_feature_incomplete(feature_id)
        if result:
            fl.last_modified = datetime.now().isoformat()
            self.project_dir.mkdir(parents=True, exist_ok=True)
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(fl.model_dump(), f, indent=2, ensure_ascii=False)
        return result


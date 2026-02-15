"""Data loader utility for sample data."""

from typing import List, Dict, Any
import json
from pathlib import Path

from gramsathi_ai.models import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)

from .schemes import get_sample_schemes
from .jobs import get_sample_jobs
from .education import get_sample_education_programs
from .skills import get_sample_skill_programs
from .test_queries import get_test_queries, get_queries_by_intent, get_queries_by_language


class SampleDataLoader:
    """Utility class for loading and managing sample data."""
    
    def __init__(self):
        """Initialize the sample data loader."""
        self._schemes = None
        self._jobs = None
        self._education = None
        self._skills = None
        self._queries = None
    
    @property
    def schemes(self) -> List[GovernmentScheme]:
        """Get sample government schemes."""
        if self._schemes is None:
            self._schemes = get_sample_schemes()
        return self._schemes
    
    @property
    def jobs(self) -> List[JobOpportunity]:
        """Get sample job opportunities."""
        if self._jobs is None:
            self._jobs = get_sample_jobs()
        return self._jobs
    
    @property
    def education_programs(self) -> List[EducationProgram]:
        """Get sample education programs."""
        if self._education is None:
            self._education = get_sample_education_programs()
        return self._education
    
    @property
    def skill_programs(self) -> List[SkillProgram]:
        """Get sample skill development programs."""
        if self._skills is None:
            self._skills = get_sample_skill_programs()
        return self._skills
    
    @property
    def test_queries(self) -> List[Dict[str, str]]:
        """Get test queries."""
        if self._queries is None:
            self._queries = get_test_queries()
        return self._queries
    
    def get_all_data(self) -> Dict[str, List[Any]]:
        """
        Get all sample data in a single dictionary.
        
        Returns:
            Dictionary with all sample data categories
        """
        return {
            "schemes": self.schemes,
            "jobs": self.jobs,
            "education_programs": self.education_programs,
            "skill_programs": self.skill_programs,
            "test_queries": self.test_queries
        }
    
    def get_data_statistics(self) -> Dict[str, int]:
        """
        Get statistics about the sample data.
        
        Returns:
            Dictionary with counts for each data category
        """
        return {
            "schemes_count": len(self.schemes),
            "jobs_count": len(self.jobs),
            "education_programs_count": len(self.education_programs),
            "skill_programs_count": len(self.skill_programs),
            "test_queries_count": len(self.test_queries),
            "total_records": (
                len(self.schemes) + 
                len(self.jobs) + 
                len(self.education_programs) + 
                len(self.skill_programs)
            )
        }
    
    def export_to_json(self, output_dir: str = "tests/sample_data/json") -> Dict[str, str]:
        """
        Export all sample data to JSON files.
        
        Args:
            output_dir: Directory to save JSON files
            
        Returns:
            Dictionary mapping data type to file path
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        file_paths = {}
        
        # Export schemes
        schemes_file = output_path / "schemes.json"
        with open(schemes_file, "w", encoding="utf-8") as f:
            json.dump(
                [s.model_dump() for s in self.schemes],
                f,
                ensure_ascii=False,
                indent=2,
                default=str
            )
        file_paths["schemes"] = str(schemes_file)
        
        # Export jobs
        jobs_file = output_path / "jobs.json"
        with open(jobs_file, "w", encoding="utf-8") as f:
            json.dump(
                [j.model_dump() for j in self.jobs],
                f,
                ensure_ascii=False,
                indent=2,
                default=str
            )
        file_paths["jobs"] = str(jobs_file)
        
        # Export education programs
        education_file = output_path / "education_programs.json"
        with open(education_file, "w", encoding="utf-8") as f:
            json.dump(
                [e.model_dump() for e in self.education_programs],
                f,
                ensure_ascii=False,
                indent=2,
                default=str
            )
        file_paths["education_programs"] = str(education_file)
        
        # Export skill programs
        skills_file = output_path / "skill_programs.json"
        with open(skills_file, "w", encoding="utf-8") as f:
            json.dump(
                [s.model_dump() for s in self.skill_programs],
                f,
                ensure_ascii=False,
                indent=2,
                default=str
            )
        file_paths["skill_programs"] = str(skills_file)
        
        # Export test queries
        queries_file = output_path / "test_queries.json"
        with open(queries_file, "w", encoding="utf-8") as f:
            json.dump(
                self.test_queries,
                f,
                ensure_ascii=False,
                indent=2
            )
        file_paths["test_queries"] = str(queries_file)
        
        return file_paths
    
    def get_queries_by_intent(self, intent: str) -> List[Dict[str, str]]:
        """Get test queries filtered by intent."""
        return get_queries_by_intent(intent)
    
    def get_queries_by_language(self, language: str) -> List[Dict[str, str]]:
        """Get test queries filtered by language."""
        return get_queries_by_language(language)


# Global instance for easy access
sample_data = SampleDataLoader()

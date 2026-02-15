"""Tests for sample data validation."""

import pytest
from tests.sample_data.loader import sample_data
from gramsathi_ai.models import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram,
    IntentType
)


class TestSampleDataStructure:
    """Test sample data structure and validity."""
    
    def test_schemes_data_loaded(self):
        """Test that schemes data is loaded correctly."""
        schemes = sample_data.schemes
        assert len(schemes) > 0
        assert all(isinstance(s, GovernmentScheme) for s in schemes)
    
    def test_jobs_data_loaded(self):
        """Test that jobs data is loaded correctly."""
        jobs = sample_data.jobs
        assert len(jobs) > 0
        assert all(isinstance(j, JobOpportunity) for j in jobs)
    
    def test_education_data_loaded(self):
        """Test that education programs data is loaded correctly."""
        programs = sample_data.education_programs
        assert len(programs) > 0
        assert all(isinstance(p, EducationProgram) for p in programs)
    
    def test_skill_programs_data_loaded(self):
        """Test that skill programs data is loaded correctly."""
        programs = sample_data.skill_programs
        assert len(programs) > 0
        assert all(isinstance(p, SkillProgram) for p in programs)
    
    def test_test_queries_loaded(self):
        """Test that test queries are loaded correctly."""
        queries = sample_data.test_queries
        assert len(queries) > 0
        assert all(isinstance(q, dict) for q in queries)
        assert all("query" in q and "language" in q and "expected_intent" in q for q in queries)


class TestSchemeData:
    """Test government scheme data."""
    
    def test_scheme_multilingual_content(self):
        """Test that schemes have multilingual content."""
        schemes = sample_data.schemes
        
        for scheme in schemes:
            # Check multilingual names
            assert scheme.name.te is not None, f"Scheme {scheme.id} missing Telugu name"
            assert scheme.name.hi is not None, f"Scheme {scheme.id} missing Hindi name"
            assert scheme.name.en is not None, f"Scheme {scheme.id} missing English name"
            
            # Check multilingual descriptions
            assert scheme.description.te is not None, f"Scheme {scheme.id} missing Telugu description"
            assert scheme.description.hi is not None, f"Scheme {scheme.id} missing Hindi description"
    
    def test_scheme_required_fields(self):
        """Test that schemes have all required fields."""
        schemes = sample_data.schemes
        
        for scheme in schemes:
            assert scheme.id is not None
            assert len(scheme.benefits) > 0, f"Scheme {scheme.id} has no benefits"
            assert len(scheme.eligibility) >= 0  # Can be empty for universal schemes
            assert scheme.contact_info is not None, f"Scheme {scheme.id} missing contact info"
    
    def test_scheme_application_process(self):
        """Test that schemes have application process steps."""
        schemes = sample_data.schemes
        
        for scheme in schemes:
            if len(scheme.application_process) > 0:
                # Check steps are numbered correctly
                step_numbers = [step.step_number for step in scheme.application_process]
                assert step_numbers == sorted(step_numbers), f"Scheme {scheme.id} has misordered steps"
                
                # Check each step has multilingual content
                for step in scheme.application_process:
                    assert step.title.te is not None
                    assert step.title.hi is not None
                    assert step.description.te is not None
                    assert step.description.hi is not None


class TestJobData:
    """Test job opportunity data."""
    
    def test_job_multilingual_content(self):
        """Test that jobs have multilingual content."""
        jobs = sample_data.jobs
        
        for job in jobs:
            assert job.title.te is not None, f"Job {job.id} missing Telugu title"
            assert job.title.hi is not None, f"Job {job.id} missing Hindi title"
    
    def test_job_required_fields(self):
        """Test that jobs have all required fields."""
        jobs = sample_data.jobs
        
        for job in jobs:
            assert job.id is not None
            assert job.organization is not None
            assert job.location is not None
            assert len(job.qualifications) > 0, f"Job {job.id} has no qualifications"
            assert job.job_type in ["government", "private", "contract"]
    
    def test_job_salary_range(self):
        """Test that jobs with salary have valid ranges."""
        jobs = sample_data.jobs
        
        for job in jobs:
            if job.salary_range:
                if job.salary_range.min_amount and job.salary_range.max_amount:
                    assert job.salary_range.min_amount <= job.salary_range.max_amount, \
                        f"Job {job.id} has invalid salary range"


class TestEducationData:
    """Test education program data."""
    
    def test_education_multilingual_content(self):
        """Test that education programs have multilingual content."""
        programs = sample_data.education_programs
        
        for program in programs:
            assert program.name.te is not None, f"Program {program.id} missing Telugu name"
            assert program.name.hi is not None, f"Program {program.id} missing Hindi name"
    
    def test_education_required_fields(self):
        """Test that education programs have all required fields."""
        programs = sample_data.education_programs
        
        for program in programs:
            assert program.id is not None
            assert program.institution is not None
            assert program.duration is not None
            assert len(program.eligibility) > 0, f"Program {program.id} has no eligibility criteria"
    
    def test_education_admission_process(self):
        """Test that education programs have admission process."""
        programs = sample_data.education_programs
        
        for program in programs:
            if len(program.admission_process) > 0:
                # Check steps are numbered correctly
                step_numbers = [step.step_number for step in program.admission_process]
                assert step_numbers == sorted(step_numbers), \
                    f"Program {program.id} has misordered admission steps"


class TestSkillProgramData:
    """Test skill development program data."""
    
    def test_skill_multilingual_content(self):
        """Test that skill programs have multilingual content."""
        programs = sample_data.skill_programs
        
        for program in programs:
            assert program.name.te is not None, f"Skill program {program.id} missing Telugu name"
            assert program.name.hi is not None, f"Skill program {program.id} missing Hindi name"
    
    def test_skill_required_fields(self):
        """Test that skill programs have all required fields."""
        programs = sample_data.skill_programs
        
        for program in programs:
            assert program.id is not None
            assert program.provider is not None
            assert program.category is not None
            assert program.duration is not None
            assert len(program.learning_outcomes) > 0, \
                f"Skill program {program.id} has no learning outcomes"
    
    def test_skill_certification(self):
        """Test that skill programs have certification info."""
        programs = sample_data.skill_programs
        
        for program in programs:
            if program.certification:
                assert program.certification.name.te is not None
                assert program.certification.name.hi is not None
                assert program.certification.issuing_authority is not None


class TestQueryData:
    """Test query data."""
    
    def test_query_coverage(self):
        """Test that queries cover all intent categories."""
        queries = sample_data.test_queries
        
        intents = set(q["expected_intent"] for q in queries)
        expected_intents = {"scheme", "job", "education", "skill", "general"}
        
        assert intents == expected_intents, f"Missing intents: {expected_intents - intents}"
    
    def test_query_language_coverage(self):
        """Test that queries cover both languages."""
        queries = sample_data.test_queries
        
        languages = set(q["language"] for q in queries)
        expected_languages = {"te", "hi"}
        
        assert languages == expected_languages, f"Missing languages: {expected_languages - languages}"
    
    def test_query_balance(self):
        """Test that queries are reasonably balanced across intents."""
        queries = sample_data.test_queries
        
        intent_counts = {}
        for query in queries:
            intent = query["expected_intent"]
            intent_counts[intent] = intent_counts.get(intent, 0) + 1
        
        # Each intent should have at least 4 queries
        for intent, count in intent_counts.items():
            assert count >= 4, f"Intent {intent} has only {count} queries"
    
    def test_queries_by_intent_filter(self):
        """Test filtering queries by intent."""
        scheme_queries = sample_data.get_queries_by_intent("scheme")
        assert all(q["expected_intent"] == "scheme" for q in scheme_queries)
        
        job_queries = sample_data.get_queries_by_intent("job")
        assert all(q["expected_intent"] == "job" for q in job_queries)
    
    def test_queries_by_language_filter(self):
        """Test filtering queries by language."""
        telugu_queries = sample_data.get_queries_by_language("te")
        assert all(q["language"] == "te" for q in telugu_queries)
        
        hindi_queries = sample_data.get_queries_by_language("hi")
        assert all(q["language"] == "hi" for q in hindi_queries)


class TestDataStatistics:
    """Test data statistics."""
    
    def test_statistics_accuracy(self):
        """Test that statistics are calculated correctly."""
        stats = sample_data.get_data_statistics()
        
        assert stats["schemes_count"] == len(sample_data.schemes)
        assert stats["jobs_count"] == len(sample_data.jobs)
        assert stats["education_programs_count"] == len(sample_data.education_programs)
        assert stats["skill_programs_count"] == len(sample_data.skill_programs)
        assert stats["test_queries_count"] == len(sample_data.test_queries)
        
        expected_total = (
            stats["schemes_count"] + 
            stats["jobs_count"] + 
            stats["education_programs_count"] + 
            stats["skill_programs_count"]
        )
        assert stats["total_records"] == expected_total
    
    def test_minimum_data_requirements(self):
        """Test that minimum data requirements are met."""
        stats = sample_data.get_data_statistics()
        
        # Minimum requirements for testing
        assert stats["schemes_count"] >= 3, "Need at least 3 sample schemes"
        assert stats["jobs_count"] >= 3, "Need at least 3 sample jobs"
        assert stats["education_programs_count"] >= 3, "Need at least 3 sample education programs"
        assert stats["skill_programs_count"] >= 3, "Need at least 3 sample skill programs"
        assert stats["test_queries_count"] >= 40, "Need at least 40 test queries"


class TestDataExport:
    """Test data export functionality."""
    
    def test_json_export(self, tmp_path):
        """Test exporting data to JSON files."""
        output_dir = tmp_path / "json_export"
        file_paths = sample_data.export_to_json(str(output_dir))
        
        # Check that all files were created
        assert "schemes" in file_paths
        assert "jobs" in file_paths
        assert "education_programs" in file_paths
        assert "skill_programs" in file_paths
        assert "test_queries" in file_paths
        
        # Check that files exist
        import os
        for file_path in file_paths.values():
            assert os.path.exists(file_path), f"File not created: {file_path}"
    
    def test_json_content_validity(self, tmp_path):
        """Test that exported JSON is valid."""
        import json
        
        output_dir = tmp_path / "json_export"
        file_paths = sample_data.export_to_json(str(output_dir))
        
        # Try to load each JSON file
        for data_type, file_path in file_paths.items():
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                assert isinstance(data, list) or isinstance(data, dict), \
                    f"Invalid JSON structure in {data_type}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

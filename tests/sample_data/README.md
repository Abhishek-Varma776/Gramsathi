# Sample Data for GramSathi AI Testing

This directory contains comprehensive sample data for testing the GramSathi AI system. The data includes government schemes, job opportunities, education programs, skill development programs, and test queries in Telugu and Hindi.

## Contents

### 1. Government Schemes (`schemes.py`)
Sample government schemes with multilingual content:
- **PM-KISAN**: Financial assistance for farmers (₹6000/year)
- **Ayushman Bharat**: Health insurance for poor families (₹5 lakh coverage)
- **Pradhan Mantri Awas Yojana**: Housing assistance for rural poor

Each scheme includes:
- Multilingual names and descriptions (Telugu, Hindi, English)
- Eligibility criteria
- Benefits and application process
- Required documents
- Contact information

### 2. Job Opportunities (`jobs.py`)
Sample job postings across various sectors:
- **Primary School Teacher**: Government teaching position
- **Police Constable**: State police recruitment
- **Bank Clerk**: SBI clerical position
- **ASHA Worker**: Community health worker
- **Railway Technician**: Technical position in Indian Railways

Each job includes:
- Multilingual job titles and descriptions
- Qualifications and skills required
- Salary range
- Application process and deadlines
- Selection process details

### 3. Education Programs (`education.py`)
Sample educational programs and courses:
- **ITI - Electrician**: 2-year vocational training
- **Polytechnic Diploma - Civil Engineering**: 3-year diploma
- **GNM (General Nursing and Midwifery)**: 3.5-year nursing program

Each program includes:
- Multilingual program names and descriptions
- Eligibility criteria and age limits
- Fee structure and scholarships
- Admission process
- Career prospects and placement statistics

### 4. Skill Development Programs (`skills.py`)
Sample skill training programs:
- **Tailoring Training**: PMKVY 3-month course (free)
- **Computer Basics and Office Automation**: NIELIT CCC course
- **Mobile Phone Repair**: 2-month technical training

Each program includes:
- Multilingual program details
- Learning outcomes and certification
- Training duration and schedule
- Job prospects and salary expectations
- Placement assistance information

### 5. Test Queries (`test_queries.py`)
Comprehensive test queries covering all intent categories:
- **Scheme queries**: 8 queries (4 Telugu, 4 Hindi)
- **Job queries**: 10 queries (5 Telugu, 5 Hindi)
- **Education queries**: 10 queries (5 Telugu, 5 Hindi)
- **Skill queries**: 10 queries (5 Telugu, 5 Hindi)
- **General queries**: 8 queries (4 Telugu, 4 Hindi)
- **Complex queries**: 4 queries (2 Telugu, 2 Hindi)

**Total: 50 test queries** covering various scenarios and user intents.

## Usage

### Loading Sample Data

```python
from tests.sample_data.loader import sample_data

# Get all schemes
schemes = sample_data.schemes

# Get all jobs
jobs = sample_data.jobs

# Get all education programs
education_programs = sample_data.education_programs

# Get all skill programs
skill_programs = sample_data.skill_programs

# Get all test queries
test_queries = sample_data.test_queries

# Get statistics
stats = sample_data.get_data_statistics()
print(f"Total records: {stats['total_records']}")
```

### Filtering Test Queries

```python
from tests.sample_data.loader import sample_data

# Get queries by intent
scheme_queries = sample_data.get_queries_by_intent("scheme")
job_queries = sample_data.get_queries_by_intent("job")

# Get queries by language
telugu_queries = sample_data.get_queries_by_language("te")
hindi_queries = sample_data.get_queries_by_language("hi")
```

### Exporting to JSON

```python
from tests.sample_data.loader import sample_data

# Export all data to JSON files
file_paths = sample_data.export_to_json("tests/sample_data/json")
print("Exported files:", file_paths)
```

### Using in Tests

```python
import pytest
from tests.sample_data.loader import sample_data

def test_scheme_data_structure():
    """Test that scheme data has correct structure."""
    schemes = sample_data.schemes
    assert len(schemes) > 0
    
    for scheme in schemes:
        assert scheme.name.te is not None
        assert scheme.name.hi is not None
        assert len(scheme.benefits) > 0
        assert len(scheme.eligibility) > 0

def test_intent_classification_with_queries():
    """Test intent classification with sample queries."""
    from gramsathi_ai.services.intent_classification import IntentClassifier
    
    classifier = IntentClassifier()
    
    # Test scheme queries
    scheme_queries = sample_data.get_queries_by_intent("scheme")
    for query_data in scheme_queries:
        result = classifier.classify(query_data["query"])
        assert result.intent == "scheme"
```

## Data Statistics

- **Government Schemes**: 3 schemes
- **Job Opportunities**: 5 jobs
- **Education Programs**: 3 programs
- **Skill Programs**: 3 programs
- **Test Queries**: 50 queries
  - Telugu: 25 queries
  - Hindi: 25 queries
  - By intent:
    - Scheme: 8 queries
    - Job: 10 queries
    - Education: 10 queries
    - Skill: 10 queries
    - General: 8 queries
    - Complex: 4 queries

## Audio Test Files

For testing speech-to-text functionality, audio files should be created separately:

### Required Audio Files
1. **Telugu audio samples** (5-10 files):
   - Scheme-related queries
   - Job-related queries
   - Education-related queries
   - Skill-related queries
   - General queries

2. **Hindi audio samples** (5-10 files):
   - Scheme-related queries
   - Job-related queries
   - Education-related queries
   - Skill-related queries
   - General queries

### Audio File Specifications
- Format: WAV or MP3
- Sample rate: 16 kHz or higher
- Channels: Mono
- Duration: 5-15 seconds per query
- Quality: Clear speech with minimal background noise

### Creating Audio Files
Audio files can be created using:
1. Text-to-speech services (Google TTS, Azure TTS)
2. Recording native speakers
3. Synthetic voice generation tools

Place audio files in: `tests/sample_data/audio/`
- `tests/sample_data/audio/telugu/`
- `tests/sample_data/audio/hindi/`

## Notes

- All data is in Pydantic model format for type safety
- Multilingual content uses the `MultilingualText` model
- Data follows the schema defined in `gramsathi_ai/models/`
- Sample data is representative but not exhaustive
- Real production data should be more comprehensive

## Validation Requirements (Requirements 9.1-9.4)

This sample data validates:
- **Requirement 9.1**: Government schemes with structured information
- **Requirement 9.2**: Education and scholarship opportunities
- **Requirement 9.3**: Skill training programs
- **Requirement 9.4**: Job guidance and employment opportunities

All data includes:
- Multilingual support (Telugu, Hindi, English)
- Eligibility criteria
- Application/registration processes
- Contact information
- Benefits and outcomes

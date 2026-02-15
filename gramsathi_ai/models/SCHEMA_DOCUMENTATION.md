# Knowledge Base Data Models - Schema Documentation

## Overview

This document provides comprehensive documentation for the GramSathi AI knowledge base data models. These models define the structure for storing and managing government schemes, job opportunities, education programs, and skill development programs.

## Design Principles

1. **Multilingual Support**: All user-facing content supports Telugu, Hindi, and English
2. **Data Validation**: Pydantic models ensure type safety and data integrity
3. **Extensibility**: Models are designed to accommodate future enhancements
4. **MongoDB Compatibility**: Models serialize cleanly to MongoDB documents
5. **API-Ready**: Models can be directly used in FastAPI endpoints

## Core Data Models

### 1. Government Schemes (`GovernmentScheme`)

Stores information about government schemes and programs available to citizens.

**Key Fields:**
- `name`: Multilingual scheme name (required in at least one language)
- `description`: Multilingual description of the scheme
- `ministry`: Ministry or department managing the scheme
- `scheme_type`: Classification (central, state, district)
- `eligibility`: List of eligibility criteria
- `benefits`: List of benefits (at least one required)
- `application_process`: Step-by-step application instructions
- `required_documents`: Documents needed for application
- `contact_info`: Contact details for inquiries
- `geographical_coverage`: States/districts covered or "national"
- `keywords`: Search keywords for better discoverability

**Validation Rules:**
- At least one benefit must be provided
- Name must be provided in at least one language
- All dates are validated for proper format

**MongoDB Collection:** `schemes`

**Indexes:**
- Text index on name and description (all languages)
- Index on is_active, scheme_type, keywords, geographical_coverage
- Descending index on created_at for recent schemes

**Example:**
```python
scheme = GovernmentScheme(
    name=MultilingualText(
        hi="प्रधानमंत्री आवास योजना",
        te="ప్రధాన మంత్రి ఆవాస్ యోజన",
        en="Pradhan Mantri Awas Yojana"
    ),
    description=MultilingualText(
        hi="सभी के लिए आवास योजना",
        te="అందరికీ గృహ పథకం"
    ),
    scheme_type="central",
    benefits=["Free housing", "Subsidized loans"],
    eligibility=[
        EligibilityCriteria(
            type="income",
            condition="less_than",
            value=300000,
            description=MultilingualText(
                hi="वार्षिक आय 3 लाख से कम"
            )
        )
    ],
    geographical_coverage=["national"],
    keywords=["housing", "awas", "home", "loan"]
)
```

### 2. Job Opportunities (`JobOpportunity`)

Stores information about employment opportunities, primarily government jobs.

**Key Fields:**
- `title`: Multilingual job title
- `organization`: Hiring organization name
- `location`: Job location
- `job_type`: Type (government, private, contract)
- `qualifications`: Required qualifications (at least one required)
- `skills_required`: Required skills
- `salary_range`: Salary information
- `application_deadline`: Last date to apply
- `application_url`: Online application link
- `vacancy_count`: Number of positions
- `reservation_details`: SC/ST/OBC reservation information
- `selection_process`: Steps in selection (written test, interview, etc.)

**Validation Rules:**
- At least one qualification must be provided
- Title must be provided in at least one language
- Application deadline must be a future date (if provided)

**MongoDB Collection:** `jobs`

**Indexes:**
- Text index on title and organization
- Index on is_active, job_type, location, application_deadline
- Descending index on created_at

**Example:**
```python
job = JobOpportunity(
    title=MultilingualText(
        hi="सरकारी शिक्षक",
        te="ప్రభుత్వ ఉపాధ్యాయుడు",
        en="Government Teacher"
    ),
    organization="Department of Education",
    location="Delhi",
    job_type=JobType.GOVERNMENT,
    qualifications=["B.Ed degree", "Graduate in relevant subject"],
    skills_required=["Teaching", "Communication"],
    salary_range=SalaryRange(
        min_amount=35000,
        max_amount=50000,
        currency="INR",
        period="monthly"
    ),
    application_deadline=datetime(2024, 12, 31),
    vacancy_count=50,
    reservation_details="SC: 15%, ST: 7.5%, OBC: 27%"
)
```

### 3. Education Programs (`EducationProgram`)

Stores information about educational programs and institutions.

**Key Fields:**
- `name`: Multilingual program name
- `institution`: Institution offering the program
- `level`: Education level (primary, secondary, higher, vocational)
- `duration`: Program duration
- `description`: Multilingual program description
- `eligibility`: Eligibility criteria
- `fees`: Fee structure
- `scholarships`: Available scholarships
- `admission_process`: Admission steps
- `career_prospects`: Career opportunities after completion

**Validation Rules:**
- Duration cannot be empty
- Name must be provided in at least one language
- Level must be one of the defined education levels

**MongoDB Collection:** `education`

**Indexes:**
- Text index on name and institution
- Index on is_active, level, institution_type
- Descending index on created_at

**Example:**
```python
program = EducationProgram(
    name=MultilingualText(
        hi="कंप्यूटर विज्ञान में स्नातक",
        te="కంప్యూటర్ సైన్స్ లో బ్యాచిలర్",
        en="Bachelor of Computer Science"
    ),
    institution="Delhi University",
    level=EducationLevel.HIGHER,
    duration="3 years",
    fees=FeeStructure(
        total_fee=150000,
        currency="INR",
        scholarships_available=True
    ),
    eligibility=[
        EligibilityCriteria(
            type="education",
            condition="completed",
            value="12th grade with 60% marks"
        )
    ],
    career_prospects=["Software Developer", "Data Analyst", "IT Consultant"]
)
```

### 4. Skill Programs (`SkillProgram`)

Stores information about skill development and training programs.

**Key Fields:**
- `name`: Multilingual program name
- `provider`: Training provider
- `category`: Skill category (IT, healthcare, manufacturing, etc.)
- `duration`: Training duration
- `certification`: Certification details
- `eligibility`: Eligibility criteria
- `fees`: Fee structure
- `job_prospects`: Career opportunities
- `placement_assistance`: Whether placement support is provided
- `industry_partnerships`: Partner companies/organizations

**Validation Rules:**
- Category cannot be empty
- Name must be provided in at least one language

**MongoDB Collection:** `skills`

**Indexes:**
- Text index on name and provider
- Index on is_active, category, skill_level
- Descending index on created_at

**Example:**
```python
skill_program = SkillProgram(
    name=MultilingualText(
        hi="डिजिटल मार्केटिंग प्रशिक्षण",
        te="డిజిటల్ మార్కెటింగ్ శిక్షణ",
        en="Digital Marketing Training"
    ),
    provider="National Skill Development Corporation",
    category="Digital Marketing",
    duration="3 months",
    certification=CertificationInfo(
        name=MultilingualText(
            hi="डिजिटल मार्केटिंग प्रमाणपत्र"
        ),
        issuing_authority="NSDC",
        recognition_level="national"
    ),
    job_prospects=["Digital Marketing Executive", "SEO Specialist", "Social Media Manager"],
    placement_assistance=True,
    fees=FeeStructure(total_fee=15000, currency="INR")
)
```

## Supporting Data Models

### MultilingualText

Stores text content in multiple languages with automatic fallback.

**Fields:**
- `te`: Telugu text (optional)
- `hi`: Hindi text (optional)
- `en`: English text (optional)

**Validation:** At least one language must be provided

**Methods:**
- `get_text(language)`: Get text in specified language with fallback

### EligibilityCriteria

Defines eligibility requirements for schemes and programs.

**Fields:**
- `type`: Criteria type (age, income, education, location, category)
- `condition`: Condition description
- `value`: Criteria value (string, int, or float)
- `description`: Multilingual description (optional)

### ContactInformation

Contact details for schemes and programs.

**Fields:**
- `phone`: Phone number
- `email`: Email address
- `website`: Website URL
- `address`: Multilingual address
- `office_hours`: Office hours description

### SalaryRange

Salary information for jobs.

**Fields:**
- `min_amount`: Minimum salary
- `max_amount`: Maximum salary
- `currency`: Currency code (default: INR)
- `period`: Payment period (monthly, yearly, hourly)

### FeeStructure

Fee information for education and skill programs.

**Fields:**
- `total_fee`: Total fee amount
- `currency`: Currency code (default: INR)
- `payment_schedule`: Payment schedule description
- `fee_breakdown`: Detailed fee breakdown
- `scholarships_available`: Whether scholarships are available

### ApplicationStep

Step in an application process.

**Fields:**
- `step_number`: Step sequence number
- `title`: Multilingual step title
- `description`: Multilingual step description
- `required_documents`: Documents needed for this step
- `estimated_time`: Time estimate for completion
- `online_url`: URL for online completion

### RequiredDocument

Document required for application.

**Fields:**
- `name`: Multilingual document name
- `description`: Multilingual document description
- `is_mandatory`: Whether document is mandatory
- `format_requirements`: Format requirements
- `sample_url`: URL to sample document

### CertificationInfo

Certification details for skill programs.

**Fields:**
- `name`: Multilingual certification name
- `issuing_authority`: Authority issuing the certificate
- `validity_period`: Certificate validity period
- `recognition_level`: Recognition level (state, national, international)
- `digital_certificate`: Whether digital certificate is provided

### ScholarshipInfo

Scholarship information for education programs.

**Fields:**
- `name`: Multilingual scholarship name
- `amount`: Scholarship amount
- `eligibility`: Eligibility criteria
- `application_deadline`: Application deadline
- `coverage`: Coverage type (full, partial, specific components)

## Database Schema

### Collections

1. **schemes**: Government schemes
2. **jobs**: Job opportunities
3. **education**: Education programs
4. **skills**: Skill development programs
5. **stats**: Knowledge base statistics

### Common Fields (BaseEntity)

All entities inherit these fields:
- `id`: Unique identifier (UUID)
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp
- `is_active`: Active status (for soft deletes)

### Indexing Strategy

**Text Search Indexes:**
- Enable full-text search on multilingual content
- Support Telugu, Hindi, and English text

**Filter Indexes:**
- Optimize filtering by type, status, location, etc.
- Support efficient pagination

**Sort Indexes:**
- Enable sorting by date (most recent first)
- Support relevance-based sorting for search results

## Data Validation

### Pydantic Validation

All models use Pydantic for:
- Type checking
- Required field validation
- Custom validation rules
- Automatic serialization/deserialization

### Custom Validators

1. **MultilingualText**: Ensures at least one language is provided
2. **GovernmentScheme**: Validates at least one benefit exists
3. **JobOpportunity**: Validates at least one qualification exists
4. **EducationProgram**: Validates duration format
5. **SkillProgram**: Validates category is not empty

## Serialization

### MongoDB Serialization

Models use `model_dump(mode='json')` for MongoDB storage:
- Converts datetime to ISO format
- Handles nested models
- Preserves enum values

### API Serialization

Models can be directly used in FastAPI:
- Automatic JSON schema generation
- Request/response validation
- OpenAPI documentation

## Usage Examples

### Creating a Scheme

```python
from gramsathi_ai.models.knowledge import GovernmentScheme
from gramsathi_ai.models.base import MultilingualText

scheme = GovernmentScheme(
    name=MultilingualText(hi="योजना का नाम"),
    description=MultilingualText(hi="योजना का विवरण"),
    benefits=["लाभ 1", "लाभ 2"]
)
```

### Querying with Filters

```python
from gramsathi_ai.services.database import get_database_service

db = get_database_service()
await db.connect()

# Get active schemes
schemes = await db.list_schemes(
    filters={"scheme_type": "central"},
    active_only=True,
    skip=0,
    limit=10
)
```

### Text Search

```python
# Search schemes
results = await db.search_schemes("housing")

# Search jobs
jobs = await db.search_jobs("teacher")
```

## Requirements Mapping

This implementation satisfies the following requirements:

**Requirement 9.1**: Government scheme information storage
- ✅ Structured GovernmentScheme model with all required fields
- ✅ Eligibility criteria, benefits, and application steps
- ✅ Multilingual support for accessibility

**Requirement 9.2**: Education and scholarship information
- ✅ EducationProgram model with comprehensive fields
- ✅ ScholarshipInfo model for scholarship details
- ✅ Admission process and fee structure

**Requirement 9.3**: Skill training program information
- ✅ SkillProgram model with training details
- ✅ Certification information
- ✅ Job prospects and placement assistance

**Requirement 9.4**: Job guidance and employment information
- ✅ JobOpportunity model with job details
- ✅ Qualifications, skills, and salary information
- ✅ Application process and deadlines

**Requirement 9.5**: Data integrity and consistency
- ✅ Pydantic validation ensures data integrity
- ✅ Custom validators for business rules
- ✅ Type safety and required field validation

**Requirement 9.6**: Accurate and complete data retrieval
- ✅ Comprehensive CRUD operations
- ✅ Text search capabilities
- ✅ Filtering and pagination support

## Testing

Comprehensive tests are provided in:
- `tests/test_models.py`: Unit tests for data models
- `tests/test_database.py`: Database service tests
- `tests/property_tests/test_knowledge_base_integrity.py`: Property-based tests

Run tests with:
```bash
pytest tests/test_models.py -v
pytest tests/test_database.py -v
```

## Future Enhancements

1. **Versioning**: Track changes to schemes and programs over time
2. **Relationships**: Link related schemes, jobs, and programs
3. **Analytics**: Track popular schemes and user interactions
4. **Recommendations**: Suggest relevant programs based on user profile
5. **Notifications**: Alert users about deadlines and new opportunities
6. **Localization**: Add support for more Indian languages
7. **Rich Media**: Support for images, videos, and documents
8. **Geospatial**: Location-based search and filtering

## Conclusion

The knowledge base data models provide a robust, scalable foundation for storing and managing information about government schemes, jobs, education, and skill programs. The models are designed with multilingual support, data validation, and MongoDB compatibility in mind, ensuring data integrity and ease of use throughout the GramSathi AI system.

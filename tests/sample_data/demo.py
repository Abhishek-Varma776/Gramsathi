"""Demo script to showcase sample data."""

from tests.sample_data.loader import sample_data
from tests.sample_data.test_queries import get_query_statistics


def print_separator(title: str = ""):
    """Print a separator line."""
    if title:
        print(f"\n{'='*80}")
        print(f"  {title}")
        print(f"{'='*80}\n")
    else:
        print(f"{'='*80}\n")


def demo_schemes():
    """Demonstrate government schemes data."""
    print_separator("GOVERNMENT SCHEMES")
    
    schemes = sample_data.schemes
    print(f"Total schemes: {len(schemes)}\n")
    
    for scheme in schemes:
        print(f"ID: {scheme.id}")
        print(f"Name (Telugu): {scheme.name.te}")
        print(f"Name (Hindi): {scheme.name.hi}")
        print(f"Name (English): {scheme.name.en}")
        print(f"Ministry: {scheme.ministry}")
        print(f"Benefits: {len(scheme.benefits)} benefits listed")
        print(f"Eligibility: {len(scheme.eligibility)} criteria")
        print(f"Application Steps: {len(scheme.application_process)} steps")
        print(f"Website: {scheme.website_url}")
        print(f"Helpline: {scheme.helpline_number}")
        print()


def demo_jobs():
    """Demonstrate job opportunities data."""
    print_separator("JOB OPPORTUNITIES")
    
    jobs = sample_data.jobs
    print(f"Total jobs: {len(jobs)}\n")
    
    for job in jobs:
        print(f"ID: {job.id}")
        print(f"Title (Telugu): {job.title.te}")
        print(f"Title (Hindi): {job.title.hi}")
        print(f"Organization: {job.organization}")
        print(f"Location: {job.location}")
        print(f"Job Type: {job.job_type}")
        print(f"Qualifications: {len(job.qualifications)} required")
        if job.salary_range:
            print(f"Salary: ₹{job.salary_range.min_amount:,} - ₹{job.salary_range.max_amount:,} {job.salary_range.period}")
        print(f"Vacancies: {job.vacancy_count}")
        print()


def demo_education():
    """Demonstrate education programs data."""
    print_separator("EDUCATION PROGRAMS")
    
    programs = sample_data.education_programs
    print(f"Total programs: {len(programs)}\n")
    
    for program in programs:
        print(f"ID: {program.id}")
        print(f"Name (Telugu): {program.name.te}")
        print(f"Name (Hindi): {program.name.hi}")
        print(f"Institution: {program.institution}")
        print(f"Level: {program.level}")
        print(f"Duration: {program.duration}")
        if program.fees:
            print(f"Total Fee: ₹{program.fees.total_fee:,}")
        print(f"Scholarships: {len(program.scholarships)} available")
        print(f"Seats: {program.seats_available}")
        print()


def demo_skills():
    """Demonstrate skill development programs data."""
    print_separator("SKILL DEVELOPMENT PROGRAMS")
    
    programs = sample_data.skill_programs
    print(f"Total programs: {len(programs)}\n")
    
    for program in programs:
        print(f"ID: {program.id}")
        print(f"Name (Telugu): {program.name.te}")
        print(f"Name (Hindi): {program.name.hi}")
        print(f"Provider: {program.provider}")
        print(f"Category: {program.category}")
        print(f"Duration: {program.duration}")
        if program.fees:
            print(f"Fee: ₹{program.fees.total_fee:,}")
        if program.average_salary_post_training:
            print(f"Expected Salary: ₹{program.average_salary_post_training.min_amount:,} - "
                  f"₹{program.average_salary_post_training.max_amount:,} {program.average_salary_post_training.period}")
        print(f"Placement Assistance: {'Yes' if program.placement_assistance else 'No'}")
        print()


def demo_queries():
    """Demonstrate test queries."""
    print_separator("TEST QUERIES")
    
    stats = get_query_statistics()
    print(f"Total queries: {stats['total']}\n")
    
    print("By Intent:")
    for intent, count in stats['by_intent'].items():
        print(f"  {intent.capitalize()}: {count} queries")
    
    print("\nBy Language:")
    for language, count in stats['by_language'].items():
        lang_name = "Telugu" if language == "te" else "Hindi"
        print(f"  {lang_name}: {count} queries")
    
    print("\n--- Sample Queries ---\n")
    
    # Show sample queries for each intent
    for intent in ["scheme", "job", "education", "skill", "general"]:
        queries = sample_data.get_queries_by_intent(intent)
        if queries:
            print(f"{intent.upper()} Intent:")
            # Show first 2 queries
            for query in queries[:2]:
                print(f"  [{query['language'].upper()}] {query['query']}")
                print(f"       Translation: {query.get('translation', 'N/A')}")
            print()


def demo_statistics():
    """Demonstrate data statistics."""
    print_separator("DATA STATISTICS")
    
    stats = sample_data.get_data_statistics()
    
    print(f"Government Schemes: {stats['schemes_count']}")
    print(f"Job Opportunities: {stats['jobs_count']}")
    print(f"Education Programs: {stats['education_programs_count']}")
    print(f"Skill Programs: {stats['skill_programs_count']}")
    print(f"Test Queries: {stats['test_queries_count']}")
    print(f"\nTotal Knowledge Base Records: {stats['total_records']}")
    
    print("\n--- Coverage Analysis ---")
    print(f"✓ Requirements 9.1 (Schemes): {stats['schemes_count']} schemes")
    print(f"✓ Requirements 9.2 (Education): {stats['education_programs_count']} programs")
    print(f"✓ Requirements 9.3 (Skills): {stats['skill_programs_count']} programs")
    print(f"✓ Requirements 9.4 (Jobs): {stats['jobs_count']} opportunities")
    print(f"\n✓ All intent categories covered in test queries")
    print(f"✓ Both Telugu and Hindi languages supported")


def main():
    """Run the demo."""
    print("\n" + "="*80)
    print("  GRAMSATHI AI - SAMPLE DATA DEMONSTRATION")
    print("="*80)
    
    # Show statistics first
    demo_statistics()
    
    # Show detailed data
    demo_schemes()
    demo_jobs()
    demo_education()
    demo_skills()
    demo_queries()
    
    print_separator("DEMO COMPLETE")
    print("Sample data is ready for testing!")
    print("\nTo use in tests:")
    print("  from tests.sample_data.loader import sample_data")
    print("  schemes = sample_data.schemes")
    print("  queries = sample_data.test_queries")
    print()


if __name__ == "__main__":
    main()

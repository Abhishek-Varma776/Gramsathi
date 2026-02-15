"""Sample job opportunities data for testing."""

from datetime import datetime, timedelta
from gramsathi_ai.models import (
    JobOpportunity, MultilingualText, SalaryRange,
    ContactInformation, JobType
)


def get_sample_jobs():
    """Get sample job opportunities for testing."""
    
    jobs = [
        # Government Teaching Position
        JobOpportunity(
            id="job-001",
            title=MultilingualText(
                te="ప్రాథమిక పాఠశాల ఉపాధ్యాయుడు",
                hi="प्राथमिक विद्यालय शिक्षक",
                en="Primary School Teacher"
            ),
            organization="Department of School Education",
            department="Primary Education",
            location="Telangana",
            job_type=JobType.GOVERNMENT,
            employment_type="full-time",
            experience_required="Freshers can apply",
            qualifications=[
                "B.Ed or equivalent teaching degree",
                "Graduation in any discipline",
                "TET (Teacher Eligibility Test) qualified"
            ],
            skills_required=[
                "Teaching skills",
                "Communication in Telugu",
                "Basic computer knowledge"
            ],
            job_description=MultilingualText(
                te="ప్రాథమిక పాఠశాలల్లో 1-5 తరగతుల విద్యార్థులకు బోధించడం. పాఠ్య ప్రణాళికలు తయారు చేయడం మరియు విద్యార్థుల పురోగతిని పర్యవేక్షించడం.",
                hi="प्राथमिक विद्यालयों में कक्षा 1-5 के छात्रों को पढ़ाना। पाठ योजना तैयार करना और छात्रों की प्रगति की निगरानी करना।",
                en="Teaching students of classes 1-5 in primary schools. Preparing lesson plans and monitoring student progress."
            ),
            responsibilities=[
                "Conduct classes for primary students",
                "Prepare and execute lesson plans",
                "Assess student performance",
                "Maintain classroom discipline",
                "Participate in school activities"
            ],
            salary_range=SalaryRange(
                min_amount=25000,
                max_amount=35000,
                currency="INR",
                period="monthly"
            ),
            application_deadline=datetime.utcnow() + timedelta(days=30),
            application_url="https://tspsc.gov.in",
            contact_info=ContactInformation(
                phone="040-23450000",
                website="https://tspsc.gov.in",
                email="info@tspsc.gov.in"
            ),
            vacancy_count=500,
            reservation_details="SC: 15%, ST: 6%, BC: 29%, EWS: 10%",
            age_limit="18-35 years (relaxation as per rules)",
            selection_process=[
                "Written examination",
                "Document verification",
                "Medical examination"
            ]
        ),
        
        # Police Constable Position
        JobOpportunity(
            id="job-002",
            title=MultilingualText(
                te="పోలీస్ కానిస్టేబుల్",
                hi="पुलिस कांस्टेबल",
                en="Police Constable"
            ),
            organization="State Police Department",
            department="Law and Order",
            location="Andhra Pradesh",
            job_type=JobType.GOVERNMENT,
            employment_type="full-time",
            experience_required="No experience required",
            qualifications=[
                "Intermediate (10+2) or equivalent",
                "Physical fitness standards must be met"
            ],
            skills_required=[
                "Physical fitness",
                "Basic Telugu/Hindi knowledge",
                "Discipline and alertness"
            ],
            job_description=MultilingualText(
                te="చట్టం మరియు క్రమాన్ని నిర్వహించడం, పౌరులకు సహాయం చేయడం, నేరాలను నివారించడం మరియు దర్యాప్తు చేయడం.",
                hi="कानून और व्यवस्था बनाए रखना, नागरिकों की सहायता करना, अपराधों को रोकना और जांच करना।",
                en="Maintaining law and order, assisting citizens, preventing and investigating crimes."
            ),
            responsibilities=[
                "Patrol assigned areas",
                "Respond to emergency calls",
                "Maintain law and order",
                "Assist in crime investigation",
                "Traffic management"
            ],
            salary_range=SalaryRange(
                min_amount=21000,
                max_amount=28000,
                currency="INR",
                period="monthly"
            ),
            application_deadline=datetime.utcnow() + timedelta(days=45),
            application_url="https://appolice.gov.in",
            contact_info=ContactInformation(
                phone="0863-2340100",
                website="https://appolice.gov.in",
                email="recruitment@appolice.gov.in"
            ),
            vacancy_count=1200,
            reservation_details="As per government norms",
            age_limit="18-25 years (relaxation for reserved categories)",
            selection_process=[
                "Physical Efficiency Test (PET)",
                "Physical Standard Test (PST)",
                "Written examination",
                "Medical examination"
            ]
        ),
        
        # Bank Clerk Position
        JobOpportunity(
            id="job-003",
            title=MultilingualText(
                te="బ్యాంకు క్లర్క్",
                hi="बैंक क्लर्क",
                en="Bank Clerk"
            ),
            organization="State Bank of India",
            department="Retail Banking",
            location="Multiple locations across India",
            job_type=JobType.GOVERNMENT,
            employment_type="full-time",
            experience_required="Freshers can apply",
            qualifications=[
                "Graduation in any discipline",
                "Computer literacy required",
                "Knowledge of local language preferred"
            ],
            skills_required=[
                "Computer skills",
                "Communication skills",
                "Numerical ability",
                "Customer service"
            ],
            job_description=MultilingualText(
                te="బ్యాంకింగ్ కార్యకలాపాలు నిర్వహించడం, కస్టమర్ సేవ అందించడం, నగదు లావాదేవీలు నిర్వహించడం.",
                hi="बैंकिंग कार्य संभालना, ग्राहक सेवा प्रदान करना, नकद लेनदेन का प्रबंधन करना।",
                en="Handling banking operations, providing customer service, managing cash transactions."
            ),
            responsibilities=[
                "Customer account management",
                "Cash handling and transactions",
                "Processing loan applications",
                "Maintaining records",
                "Customer query resolution"
            ],
            salary_range=SalaryRange(
                min_amount=19900,
                max_amount=35000,
                currency="INR",
                period="monthly"
            ),
            application_deadline=datetime.utcnow() + timedelta(days=20),
            application_url="https://sbi.co.in/careers",
            contact_info=ContactInformation(
                phone="1800-11-2211",
                website="https://sbi.co.in/careers",
                email="careers@sbi.co.in"
            ),
            vacancy_count=8000,
            reservation_details="SC: 15%, ST: 7.5%, OBC: 27%, EWS: 10%",
            age_limit="20-28 years (relaxation as per rules)",
            selection_process=[
                "Preliminary examination",
                "Main examination",
                "Language proficiency test",
                "Document verification"
            ]
        ),
        
        # ASHA Worker Position
        JobOpportunity(
            id="job-004",
            title=MultilingualText(
                te="ఆశా వర్కర్",
                hi="आशा कार्यकर्ता",
                en="ASHA Worker"
            ),
            organization="National Health Mission",
            department="Community Health",
            location="Rural areas - All states",
            job_type=JobType.GOVERNMENT,
            employment_type="contract",
            experience_required="No formal experience required",
            qualifications=[
                "Class 8th pass minimum",
                "Preferably married woman",
                "Resident of the village",
                "Age 25-45 years"
            ],
            skills_required=[
                "Communication skills",
                "Local language proficiency",
                "Basic health awareness",
                "Community mobilization"
            ],
            job_description=MultilingualText(
                te="గ్రామీణ ప్రాంతాల్లో ప్రాథమిక ఆరోగ్య సేవలు అందించడం, గర్భిణీ స్త్రీలకు సహాయం చేయడం, టీకాలు వేయించడం.",
                hi="ग्रामीण क्षेत्रों में बुनियादी स्वास्थ्य सेवाएं प्रदान करना, गर्भवती महिलाओं की सहायता करना, टीकाकरण करवाना।",
                en="Providing basic health services in rural areas, assisting pregnant women, facilitating immunization."
            ),
            responsibilities=[
                "Health awareness in community",
                "Assist in institutional deliveries",
                "Facilitate immunization",
                "Distribute contraceptives",
                "Maintain health records"
            ],
            salary_range=SalaryRange(
                min_amount=3000,
                max_amount=8000,
                currency="INR",
                period="monthly"
            ),
            application_deadline=datetime.utcnow() + timedelta(days=60),
            application_url="https://nhm.gov.in",
            contact_info=ContactInformation(
                phone="1800-180-1104",
                website="https://nhm.gov.in",
                email="info@nhm.gov.in"
            ),
            vacancy_count=5000,
            reservation_details="As per state government norms",
            age_limit="25-45 years",
            selection_process=[
                "Written test",
                "Interview",
                "Training program"
            ]
        ),
        
        # Railway Technician Position
        JobOpportunity(
            id="job-005",
            title=MultilingualText(
                te="రైల్వే టెక్నీషియన్",
                hi="रेलवे तकनीशियन",
                en="Railway Technician"
            ),
            organization="Indian Railways",
            department="Technical Services",
            location="Multiple railway zones",
            job_type=JobType.GOVERNMENT,
            employment_type="full-time",
            experience_required="ITI or equivalent technical qualification",
            qualifications=[
                "ITI in relevant trade (Fitter, Electrician, Welder, etc.)",
                "10th pass with ITI certificate",
                "Age 18-33 years"
            ],
            skills_required=[
                "Technical skills in respective trade",
                "Basic computer knowledge",
                "Physical fitness"
            ],
            job_description=MultilingualText(
                te="రైల్వే పరికరాల నిర్వహణ మరియు మరమ్మత్తు, సాంకేతిక సహాయం అందించడం.",
                hi="रेलवे उपकरणों का रखरखाव और मरम्मत, तकनीकी सहायता प्रदान करना।",
                en="Maintenance and repair of railway equipment, providing technical support."
            ),
            responsibilities=[
                "Maintain railway equipment",
                "Repair and troubleshoot technical issues",
                "Ensure safety standards",
                "Assist in installation work",
                "Maintain work records"
            ],
            salary_range=SalaryRange(
                min_amount=18000,
                max_amount=30000,
                currency="INR",
                period="monthly"
            ),
            application_deadline=datetime.utcnow() + timedelta(days=35),
            application_url="https://rrbcdg.gov.in",
            contact_info=ContactInformation(
                phone="011-23389292",
                website="https://rrbcdg.gov.in",
                email="info@rrbcdg.gov.in"
            ),
            vacancy_count=3500,
            reservation_details="SC: 15%, ST: 7.5%, OBC: 27%",
            age_limit="18-33 years (relaxation as per rules)",
            selection_process=[
                "Computer Based Test (CBT)",
                "Trade test",
                "Document verification",
                "Medical examination"
            ]
        )
    ]
    
    return jobs

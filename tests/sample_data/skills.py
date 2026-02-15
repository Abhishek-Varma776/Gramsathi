"""Sample skill development programs data for testing."""

from datetime import datetime, timedelta
from gramsathi_ai.models import (
    SkillProgram, MultilingualText, EligibilityCriteria,
    EligibilityCriteriaType, FeeStructure, CertificationInfo,
    RegistrationStep, RequiredDocument, ContactInformation,
    SalaryRange
)


def get_sample_skill_programs():
    """Get sample skill development programs for testing."""
    
    programs = [
        # PMKVY - Tailoring
        SkillProgram(
            id="skill-001",
            name=MultilingualText(
                te="దర్జీ శిక్షణ కార్యక్రమం",
                hi="दर्जी प्रशिक्षण कार्यक्रम",
                en="Tailoring Training Program"
            ),
            provider="Pradhan Mantri Kaushal Vikas Yojana (PMKVY)",
            provider_type="government",
            category="Textile and Apparel",
            skill_level="beginner",
            duration="3 months (240 hours)",
            mode_of_training="classroom",
            description=MultilingualText(
                te="దుస్తుల కత్తిరింపు మరియు కుట్టు నైపుణ్యాలు నేర్చుకోండి. చేతితో మరియు మెషీన్‌తో కుట్టు, డిజైన్ మరియు ఫినిషింగ్.",
                hi="कपड़ों की कटाई और सिलाई कौशल सीखें। हाथ और मशीन से सिलाई, डिजाइन और फिनिशिंग।",
                en="Learn garment cutting and stitching skills. Hand and machine stitching, design and finishing."
            ),
            learning_outcomes=[
                "Basic and advanced stitching techniques",
                "Pattern making and cutting",
                "Machine operation and maintenance",
                "Garment finishing",
                "Customer measurement and fitting",
                "Business basics for self-employment"
            ],
            certification=CertificationInfo(
                name=MultilingualText(
                    te="NSDC ధృవీకరణ పత్రం",
                    hi="NSDC प्रमाणन",
                    en="NSDC Certification"
                ),
                issuing_authority="National Skill Development Corporation",
                validity_period="Lifetime",
                recognition_level="national",
                digital_certificate=True
            ),
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.EDUCATION,
                    condition="minimum",
                    value="5th pass",
                    description=MultilingualText(
                        te="5వ తరగతి ఉత్తీర్ణత",
                        hi="5वीं कक्षा उत्तीर्ण",
                        en="5th class pass"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.AGE,
                    condition="between",
                    value="18-45",
                    description=MultilingualText(
                        te="వయస్సు 18-45 సంవత్సరాలు",
                        hi="आयु 18-45 वर्ष",
                        en="Age 18-45 years"
                    )
                )
            ],
            fees=FeeStructure(
                total_fee=0,
                currency="INR",
                payment_schedule="Free training",
                scholarships_available=False
            ),
            registration_process=[
                RegistrationStep(
                    step_number=1,
                    title=MultilingualText(
                        te="PMKVY వెబ్‌సైట్‌లో నమోదు",
                        hi="PMKVY वेबसाइट पर पंजीकरण",
                        en="Register on PMKVY website"
                    ),
                    description=MultilingualText(
                        te="www.pmkvyofficial.org లో ఆన్‌లైన్ నమోదు",
                        hi="www.pmkvyofficial.org पर ऑनलाइन पंजीकरण",
                        en="Online registration at www.pmkvyofficial.org"
                    ),
                    online_url="https://www.pmkvyofficial.org"
                ),
                RegistrationStep(
                    step_number=2,
                    title=MultilingualText(
                        te="శిక్షణా కేంద్రం ఎంపిక",
                        hi="प्रशिक्षण केंद्र चयन",
                        en="Training center selection"
                    ),
                    description=MultilingualText(
                        te="సమీప శిక్షణా కేంద్రాన్ని ఎంచుకోండి",
                        hi="निकटतम प्रशिक्षण केंद्र चुनें",
                        en="Choose nearest training center"
                    )
                ),
                RegistrationStep(
                    step_number=3,
                    title=MultilingualText(
                        te="పత్రాలతో హాజరు కావండి",
                        hi="दस्तावेजों के साथ उपस्थित हों",
                        en="Attend with documents"
                    ),
                    description=MultilingualText(
                        te="ఆధార్ మరియు విద్యా ధృవపత్రాలతో కేంద్రానికి వెళ్లండి",
                        hi="आधार और शिक्षा प्रमाणपत्र के साथ केंद्र जाएं",
                        en="Visit center with Aadhaar and education certificates"
                    )
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="ఆధార్ కార్డు", hi="आधार कार्ड", en="Aadhaar Card"),
                    description=MultilingualText(
                        te="చెల్లుబాటు అయ్యే ఆధార్ కార్డు",
                        hi="वैध आधार कार्ड",
                        en="Valid Aadhaar Card"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="విద్యా ధృవపత్రం", hi="शिक्षा प्रमाणपत्र", en="Education certificate"),
                    description=MultilingualText(
                        te="5వ తరగతి ఉత్తీర్ణత ధృవపత్రం",
                        hi="5वीं कक्षा उत्तीर्णता प्रमाणपत्र",
                        en="5th class pass certificate"
                    ),
                    is_mandatory=True
                )
            ],
            contact_info=ContactInformation(
                phone="08800-055-555",
                website="https://www.pmkvyofficial.org",
                email="info@pmkvyofficial.org"
            ),
            job_prospects=[
                "Self-employment as tailor",
                "Work in garment factories",
                "Boutique employment",
                "Fashion designer assistant",
                "Alteration services"
            ],
            average_salary_post_training=SalaryRange(
                min_amount=8000,
                max_amount=15000,
                currency="INR",
                period="monthly"
            ),
            placement_assistance=True,
            industry_partnerships=["Garment manufacturers", "Fashion boutiques", "Textile companies"],
            batch_size=30,
            training_schedule="Monday to Saturday, 9 AM to 4 PM",
            practical_training_hours=180,
            theory_training_hours=60
        ),
        
        # Computer Training
        SkillProgram(
            id="skill-002",
            name=MultilingualText(
                te="కంప్యూటర్ బేసిక్స్ మరియు ఆఫీస్ ఆటోమేషన్",
                hi="कंप्यूटर बेसिक्स और ऑफिस ऑटोमेशन",
                en="Computer Basics and Office Automation"
            ),
            provider="National Institute of Electronics and Information Technology (NIELIT)",
            provider_type="government",
            category="IT and Software",
            skill_level="beginner",
            duration="3 months (120 hours)",
            mode_of_training="classroom",
            description=MultilingualText(
                te="కంప్యూటర్ ప్రాథమిక విషయాలు, MS Office, ఇంటర్నెట్ మరియు ఇమెయిల్ వాడకం నేర్చుకోండి.",
                hi="कंप्यूटर की बुनियादी बातें, MS Office, इंटरनेट और ईमेल उपयोग सीखें।",
                en="Learn computer basics, MS Office, internet and email usage."
            ),
            learning_outcomes=[
                "Computer fundamentals and operating system",
                "MS Word for document creation",
                "MS Excel for data management",
                "MS PowerPoint for presentations",
                "Internet browsing and email",
                "Basic troubleshooting"
            ],
            certification=CertificationInfo(
                name=MultilingualText(
                    te="CCC (కోర్స్ ఆన్ కంప్యూటర్ కాన్సెప్ట్స్) ధృవీకరణ",
                    hi="CCC (कोर्स ऑन कंप्यूटर कॉन्सेप्ट्स) प्रमाणन",
                    en="CCC (Course on Computer Concepts) Certification"
                ),
                issuing_authority="NIELIT",
                validity_period="Lifetime",
                recognition_level="national",
                digital_certificate=True
            ),
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.EDUCATION,
                    condition="minimum",
                    value="8th pass",
                    description=MultilingualText(
                        te="8వ తరగతి ఉత్తీర్ణత",
                        hi="8वीं कक्षा उत्तीर्ण",
                        en="8th class pass"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.AGE,
                    condition="minimum",
                    value="14",
                    description=MultilingualText(
                        te="కనీస వయస్సు 14 సంవత్సరాలు",
                        hi="न्यूनतम आयु 14 वर्ष",
                        en="Minimum age 14 years"
                    )
                )
            ],
            fees=FeeStructure(
                total_fee=3500,
                currency="INR",
                payment_schedule="One-time payment",
                fee_breakdown={
                    "course_fee": 2500,
                    "examination_fee": 1000
                },
                scholarships_available=True
            ),
            registration_process=[
                RegistrationStep(
                    step_number=1,
                    title=MultilingualText(
                        te="NIELIT వెబ్‌సైట్‌లో నమోదు",
                        hi="NIELIT वेबसाइट पर पंजीकरण",
                        en="Register on NIELIT website"
                    ),
                    description=MultilingualText(
                        te="student.nielit.gov.in లో ఆన్‌లైన్ నమోదు",
                        hi="student.nielit.gov.in पर ऑनलाइन पंजीकरण",
                        en="Online registration at student.nielit.gov.in"
                    ),
                    online_url="https://student.nielit.gov.in",
                    fee=3500
                ),
                RegistrationStep(
                    step_number=2,
                    title=MultilingualText(
                        te="శిక్షణ ప్రారంభం",
                        hi="प्रशिक्षण शुरू",
                        en="Training commencement"
                    ),
                    description=MultilingualText(
                        te="ఆమోదిత కేంద్రంలో శిక్షణ ప్రారంభించండి",
                        hi="अनुमोदित केंद्र में प्रशिक्षण शुरू करें",
                        en="Start training at approved center"
                    )
                ),
                RegistrationStep(
                    step_number=3,
                    title=MultilingualText(
                        te="పరీక్ష మరియు ధృవీకరణ",
                        hi="परीक्षा और प्रमाणन",
                        en="Examination and certification"
                    ),
                    description=MultilingualText(
                        te="శిక్షణ తర్వాత ఆన్‌లైన్ పరీక్ష రాయండి",
                        hi="प्रशिक्षण के बाद ऑनलाइन परीक्षा दें",
                        en="Take online exam after training"
                    )
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="ఆధార్ కార్డు", hi="आधार कार्ड", en="Aadhaar Card"),
                    description=MultilingualText(
                        te="చెల్లుబాటు అయ్యే ఆధార్ కార్డు",
                        hi="वैध आधार कार्ड",
                        en="Valid Aadhaar Card"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="విద్యా ధృవపత్రం", hi="शिक्षा प्रमाणपत्र", en="Education certificate"),
                    description=MultilingualText(
                        te="8వ తరగతి ఉత్తీర్ణత ధృవపత్రం",
                        hi="8वीं कक्षा उत्तीर्णता प्रमाणपत्र",
                        en="8th class pass certificate"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="ఫోటో", hi="फोटो", en="Photograph"),
                    description=MultilingualText(
                        te="పాస్‌పోర్ట్ సైజ్ ఫోటో",
                        hi="पासपोर्ट साइज फोटो",
                        en="Passport size photograph"
                    ),
                    is_mandatory=True
                )
            ],
            contact_info=ContactInformation(
                phone="011-24363311",
                website="https://www.nielit.gov.in",
                email="info@nielit.gov.in"
            ),
            job_prospects=[
                "Data entry operator",
                "Office assistant",
                "Computer operator",
                "Receptionist with computer skills",
                "Basic IT support"
            ],
            average_salary_post_training=SalaryRange(
                min_amount=10000,
                max_amount=18000,
                currency="INR",
                period="monthly"
            ),
            placement_assistance=False,
            industry_partnerships=["Government offices", "Private companies", "Banks"],
            batch_size=25,
            training_schedule="Flexible batches - morning/evening",
            practical_training_hours=90,
            theory_training_hours=30
        ),
        
        # Mobile Repair
        SkillProgram(
            id="skill-003",
            name=MultilingualText(
                te="మొబైల్ ఫోన్ రిపేర్ టెక్నీషియన్",
                hi="मोबाइल फोन रिपेयर तकनीशियन",
                en="Mobile Phone Repair Technician"
            ),
            provider="Skill India - Electronics Sector Skill Council",
            provider_type="government",
            category="Electronics and Hardware",
            skill_level="beginner",
            duration="2 months (180 hours)",
            mode_of_training="classroom",
            description=MultilingualText(
                te="మొబైల్ ఫోన్ల మరమ్మత్తు మరియు నిర్వహణ నైపుణ్యాలు నేర్చుకోండి. హార్డ్‌వేర్ మరియు సాఫ్ట్‌వేర్ సమస్యల పరిష్కారం.",
                hi="मोबाइल फोन की मरम्मत और रखरखाव कौशल सीखें। हार्डवेयर और सॉफ्टवेयर समस्याओं का समाधान।",
                en="Learn mobile phone repair and maintenance skills. Hardware and software troubleshooting."
            ),
            learning_outcomes=[
                "Mobile phone hardware components",
                "Fault diagnosis and troubleshooting",
                "Screen replacement and repair",
                "Battery and charging issues",
                "Software flashing and updates",
                "Customer service and business setup"
            ],
            certification=CertificationInfo(
                name=MultilingualText(
                    te="మొబైల్ రిపేర్ టెక్నీషియన్ ధృవీకరణ",
                    hi="मोबाइल रिपेयर तकनीशियन प्रमाणन",
                    en="Mobile Repair Technician Certification"
                ),
                issuing_authority="Electronics Sector Skill Council of India",
                validity_period="3 years",
                recognition_level="national",
                digital_certificate=True
            ),
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.EDUCATION,
                    condition="minimum",
                    value="8th pass",
                    description=MultilingualText(
                        te="8వ తరగతి ఉత్తీర్ణత",
                        hi="8वीं कक्षा उत्तीर्ण",
                        en="8th class pass"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.AGE,
                    condition="between",
                    value="18-40",
                    description=MultilingualText(
                        te="వయస్సు 18-40 సంవత్సరాలు",
                        hi="आयु 18-40 वर्ष",
                        en="Age 18-40 years"
                    )
                )
            ],
            fees=FeeStructure(
                total_fee=5000,
                currency="INR",
                payment_schedule="One-time payment",
                fee_breakdown={
                    "training_fee": 4000,
                    "toolkit": 1000
                },
                scholarships_available=True
            ),
            registration_process=[
                RegistrationStep(
                    step_number=1,
                    title=MultilingualText(
                        te="సమీప శిక్షణా కేంద్రానికి సంప్రదించండి",
                        hi="निकटतम प्रशिक्षण केंद्र से संपर्क करें",
                        en="Contact nearest training center"
                    ),
                    description=MultilingualText(
                        te="ESSC ఆమోదిత కేంద్రానికి వెళ్లండి",
                        hi="ESSC अनुमोदित केंद्र पर जाएं",
                        en="Visit ESSC approved center"
                    )
                ),
                RegistrationStep(
                    step_number=2,
                    title=MultilingualText(
                        te="పత్రాలతో నమోదు",
                        hi="दस्तावेजों के साथ पंजीकरण",
                        en="Registration with documents"
                    ),
                    description=MultilingualText(
                        te="అవసరమైన పత్రాలతో నమోదు పూర్తి చేయండి",
                        hi="आवश्यक दस्तावेजों के साथ पंजीकरण पूरा करें",
                        en="Complete registration with required documents"
                    ),
                    fee=5000
                ),
                RegistrationStep(
                    step_number=3,
                    title=MultilingualText(
                        te="శిక్షణ మరియు ధృవీకరణ",
                        hi="प्रशिक्षण और प्रमाणन",
                        en="Training and certification"
                    ),
                    description=MultilingualText(
                        te="శిక్షణ పూర్తి చేసి పరీక్ష రాయండి",
                        hi="प्रशिक्षण पूरा करें और परीक्षा दें",
                        en="Complete training and take examination"
                    )
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="ఆధార్ కార్డు", hi="आधार कार्ड", en="Aadhaar Card"),
                    description=MultilingualText(
                        te="చెల్లుబాటు అయ్యే ఆధార్ కార్డు",
                        hi="वैध आधार कार्ड",
                        en="Valid Aadhaar Card"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="విద్యా ధృవపత్రం", hi="शिक्षा प्रमाणपत्र", en="Education certificate"),
                    description=MultilingualText(
                        te="8వ తరగతి ఉత్తీర్ణత ధృవపత్రం",
                        hi="8वीं कक्षा उत्तीर्णता प्रमाणपत्र",
                        en="8th class pass certificate"
                    ),
                    is_mandatory=True
                )
            ],
            contact_info=ContactInformation(
                phone="011-41054444",
                website="https://essc-india.org",
                email="info@essc-india.org"
            ),
            job_prospects=[
                "Self-employment - mobile repair shop",
                "Service center technician",
                "Mobile company service engineer",
                "Freelance repair services",
                "Online repair services"
            ],
            average_salary_post_training=SalaryRange(
                min_amount=12000,
                max_amount=25000,
                currency="INR",
                period="monthly"
            ),
            placement_assistance=True,
            industry_partnerships=["Mobile service centers", "Electronics retailers", "Mobile brands"],
            batch_size=20,
            training_schedule="Monday to Saturday, 10 AM to 5 PM",
            practical_training_hours=140,
            theory_training_hours=40
        )
    ]
    
    return programs

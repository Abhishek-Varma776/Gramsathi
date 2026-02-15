"""Sample education programs data for testing."""

from datetime import datetime, timedelta
from gramsathi_ai.models import (
    EducationProgram, MultilingualText, EligibilityCriteria,
    EligibilityCriteriaType, FeeStructure, ScholarshipInfo,
    AdmissionStep, RequiredDocument, ContactInformation,
    EducationLevel
)


def get_sample_education_programs():
    """Get sample education programs for testing."""
    
    programs = [
        # ITI Program
        EducationProgram(
            id="edu-001",
            name=MultilingualText(
                te="ఇండస్ట్రియల్ ట్రైనింగ్ ఇన్స్టిట్యూట్ - ఎలక్ట్రీషియన్",
                hi="औद्योगिक प्रशिक्षण संस्थान - इलेक्ट्रीशियन",
                en="Industrial Training Institute - Electrician"
            ),
            institution="Government ITI",
            institution_type="government",
            level=EducationLevel.VOCATIONAL,
            program_type="certificate",
            duration="2 years",
            mode_of_study="full-time",
            description=MultilingualText(
                te="విద్యుత్ పనులలో ప్రాథమిక మరియు అధునాతన నైపుణ్యాలను నేర్పించే కోర్సు. ఇంటి వైరింగ్, మోటార్ రివైండింగ్, పారిశ్రామిక విద్యుత్ వ్యవస్థలు.",
                hi="बिजली के कामों में बुनियादी और उन्नत कौशल सिखाने वाला कोर्स। घरेलू वायरिंग, मोटर रिवाइंडिंग, औद्योगिक विद्युत प्रणाली।",
                en="Course teaching basic and advanced skills in electrical work. House wiring, motor rewinding, industrial electrical systems."
            ),
            curriculum_highlights=[
                "Basic electrical theory",
                "House wiring and installation",
                "Motor winding and repair",
                "Industrial electrical systems",
                "Safety practices",
                "Hands-on practical training"
            ],
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.EDUCATION,
                    condition="minimum",
                    value="10th pass",
                    description=MultilingualText(
                        te="10వ తరగతి ఉత్తీర్ణత",
                        hi="10वीं कक्षा उत्तीर्ण",
                        en="10th class pass"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.AGE,
                    condition="between",
                    value="14-40",
                    description=MultilingualText(
                        te="వయస్సు 14-40 సంవత్సరాలు",
                        hi="आयु 14-40 वर्ष",
                        en="Age 14-40 years"
                    )
                )
            ],
            fees=FeeStructure(
                total_fee=5000,
                currency="INR",
                payment_schedule="Annual",
                fee_breakdown={
                    "tuition": 3000,
                    "examination": 1000,
                    "other": 1000
                },
                scholarships_available=True
            ),
            scholarships=[
                ScholarshipInfo(
                    name=MultilingualText(
                        te="SC/ST విద్యార్థులకు ఉచిత విద్య",
                        hi="SC/ST छात्रों के लिए मुफ्त शिक्षा",
                        en="Free education for SC/ST students"
                    ),
                    amount=5000,
                    eligibility=[
                        EligibilityCriteria(
                            type=EligibilityCriteriaType.CATEGORY,
                            condition="belongs_to",
                            value="SC/ST",
                            description=MultilingualText(
                                te="SC/ST వర్గానికి చెందిన విద్యార్థులు",
                                hi="SC/ST वर्ग के छात्र",
                                en="SC/ST category students"
                            )
                        )
                    ],
                    coverage="Full fee waiver"
                )
            ],
            admission_process=[
                AdmissionStep(
                    step_number=1,
                    title=MultilingualText(
                        te="ఆన్‌లైన్ దరఖాస్తు",
                        hi="ऑनलाइन आवेदन",
                        en="Online application"
                    ),
                    description=MultilingualText(
                        te="DTE వెబ్‌సైట్‌లో ఆన్‌లైన్ దరఖాస్తు సమర్పించండి",
                        hi="DTE वेबसाइट पर ऑनलाइन आवेदन जमा करें",
                        en="Submit online application on DTE website"
                    ),
                    online_url="https://dte.telangana.gov.in",
                    fee=100
                ),
                AdmissionStep(
                    step_number=2,
                    title=MultilingualText(
                        te="మెరిట్ జాబితా",
                        hi="मेरिट सूची",
                        en="Merit list"
                    ),
                    description=MultilingualText(
                        te="10వ తరగతి మార్కుల ఆధారంగా మెరిట్ జాబితా ప్రకటన",
                        hi="10वीं कक्षा के अंकों के आधार पर मेरिट सूची घोषणा",
                        en="Merit list announcement based on 10th marks"
                    )
                ),
                AdmissionStep(
                    step_number=3,
                    title=MultilingualText(
                        te="కౌన్సెలింగ్ మరియు ప్రవేశం",
                        hi="काउंसलिंग और प्रवेश",
                        en="Counseling and admission"
                    ),
                    description=MultilingualText(
                        te="కౌన్సెలింగ్‌కు హాజరై ప్రవేశం పొందండి",
                        hi="काउंसलिंग में भाग लें और प्रवेश लें",
                        en="Attend counseling and take admission"
                    )
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="10వ తరగతి మార్క్ షీట్", hi="10वीं कक्षा मार्कशीट", en="10th class marksheet"),
                    description=MultilingualText(
                        te="10వ తరగతి ఉత్తీర్ణత ధృవపత్రం",
                        hi="10वीं कक्षा उत्तीर्णता प्रमाणपत्र",
                        en="10th class pass certificate"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="జాతి ధృవపత్రం", hi="जाति प्रमाणपत्र", en="Caste certificate"),
                    description=MultilingualText(
                        te="SC/ST/OBC జాతి ధృవపత్రం (వర్తిస్తే)",
                        hi="SC/ST/OBC जाति प्रमाणपत्र (यदि लागू हो)",
                        en="SC/ST/OBC caste certificate (if applicable)"
                    ),
                    is_mandatory=False
                )
            ],
            contact_info=ContactInformation(
                phone="040-23456789",
                website="https://dte.telangana.gov.in",
                email="info@dte.telangana.gov.in"
            ),
            seats_available=60,
            accreditation="NCVT (National Council for Vocational Training)",
            placement_statistics="85% placement rate",
            career_prospects=[
                "Electrician in industries",
                "House wiring contractor",
                "Maintenance technician",
                "Self-employment opportunities"
            ]
        ),
        
        # Polytechnic Diploma
        EducationProgram(
            id="edu-002",
            name=MultilingualText(
                te="పాలిటెక్నిక్ డిప్లొమా - సివిల్ ఇంజనీరింగ్",
                hi="पॉलिटेक्निक डिप्लोमा - सिविल इंजीनियरिंग",
                en="Polytechnic Diploma - Civil Engineering"
            ),
            institution="Government Polytechnic College",
            institution_type="government",
            level=EducationLevel.VOCATIONAL,
            program_type="diploma",
            duration="3 years",
            mode_of_study="full-time",
            description=MultilingualText(
                te="సివిల్ ఇంజనీరింగ్‌లో డిప్లొమా కోర్సు. భవన నిర్మాణం, రోడ్లు, వంతెనల రూపకల్పన మరియు నిర్మాణం.",
                hi="सिविल इंजीनियरिंग में डिप्लोमा कोर्स। भवन निर्माण, सड़कें, पुलों का डिजाइन और निर्माण।",
                en="Diploma course in Civil Engineering. Building construction, design and construction of roads and bridges."
            ),
            curriculum_highlights=[
                "Engineering drawing",
                "Building construction",
                "Surveying",
                "Concrete technology",
                "Structural design",
                "Highway engineering",
                "Project work"
            ],
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.EDUCATION,
                    condition="minimum",
                    value="10th with Math and Science",
                    description=MultilingualText(
                        te="గణితం మరియు సైన్స్‌తో 10వ తరగతి ఉత్తీర్ణత",
                        hi="गणित और विज्ञान के साथ 10वीं कक्षा उत्तीर्ण",
                        en="10th pass with Math and Science"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.AGE,
                    condition="maximum",
                    value="25",
                    description=MultilingualText(
                        te="గరిష్ట వయస్సు 25 సంవత్సరాలు",
                        hi="अधिकतम आयु 25 वर्ष",
                        en="Maximum age 25 years"
                    )
                )
            ],
            fees=FeeStructure(
                total_fee=15000,
                currency="INR",
                payment_schedule="Annual (₹5000 per year)",
                fee_breakdown={
                    "tuition": 12000,
                    "examination": 2000,
                    "other": 1000
                },
                scholarships_available=True
            ),
            scholarships=[
                ScholarshipInfo(
                    name=MultilingualText(
                        te="మైనారిటీ స్కాలర్‌షిప్",
                        hi="अल्पसंख्यक छात्रवृत्ति",
                        en="Minority Scholarship"
                    ),
                    amount=10000,
                    eligibility=[
                        EligibilityCriteria(
                            type=EligibilityCriteriaType.CATEGORY,
                            condition="belongs_to",
                            value="minority",
                            description=MultilingualText(
                                te="మైనారిటీ వర్గానికి చెందిన విద్యార్థులు",
                                hi="अल्पसंख्यक वर्ग के छात्र",
                                en="Minority category students"
                            )
                        )
                    ],
                    coverage="Partial fee coverage"
                )
            ],
            admission_process=[
                AdmissionStep(
                    step_number=1,
                    title=MultilingualText(
                        te="ప్రవేశ పరీక్ష",
                        hi="प्रवेश परीक्षा",
                        en="Entrance examination"
                    ),
                    description=MultilingualText(
                        te="POLYCET పరీక్షకు హాజరు కావాలి",
                        hi="POLYCET परीक्षा में शामिल होना होगा",
                        en="Must appear for POLYCET examination"
                    ),
                    online_url="https://polycet.sbtet.ap.gov.in",
                    fee=400
                ),
                AdmissionStep(
                    step_number=2,
                    title=MultilingualText(
                        te="ర్యాంక్ కార్డు",
                        hi="रैंक कार्ड",
                        en="Rank card"
                    ),
                    description=MultilingualText(
                        te="పరీక్ష ఫలితాల ఆధారంగా ర్యాంక్ కార్డు జారీ",
                        hi="परीक्षा परिणाम के आधार पर रैंक कार्ड जारी",
                        en="Rank card issued based on exam results"
                    )
                ),
                AdmissionStep(
                    step_number=3,
                    title=MultilingualText(
                        te="వెబ్ కౌన్సెలింగ్",
                        hi="वेब काउंसलिंग",
                        en="Web counseling"
                    ),
                    description=MultilingualText(
                        te="ఆన్‌లైన్ కౌన్సెలింగ్ ద్వారా కళాశాల ఎంపిక",
                        hi="ऑनलाइन काउंसलिंग के माध्यम से कॉलेज चयन",
                        en="College selection through online counseling"
                    )
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="10వ తరగతి మార్క్ షీట్", hi="10वीं कक्षा मार्कशीट", en="10th class marksheet"),
                    description=MultilingualText(
                        te="10వ తరగతి ఉత్తీర్ణత ధృవపత్రం",
                        hi="10वीं कक्षा उत्तीर्णता प्रमाणपत्र",
                        en="10th class pass certificate"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="POLYCET హాల్ టికెట్", hi="POLYCET हॉल टिकट", en="POLYCET hall ticket"),
                    description=MultilingualText(
                        te="ప్రవేశ పరీక్ష హాల్ టికెట్",
                        hi="प्रवेश परीक्षा हॉल टिकट",
                        en="Entrance exam hall ticket"
                    ),
                    is_mandatory=True
                )
            ],
            contact_info=ContactInformation(
                phone="0866-2474888",
                website="https://sbtet.ap.gov.in",
                email="info@sbtet.ap.gov.in"
            ),
            seats_available=120,
            accreditation="AICTE approved",
            placement_statistics="70% placement in construction companies",
            career_prospects=[
                "Junior engineer in PWD",
                "Site supervisor",
                "Quantity surveyor",
                "CAD technician",
                "Further studies (B.Tech lateral entry)"
            ]
        ),
        
        # Nursing Program
        EducationProgram(
            id="edu-003",
            name=MultilingualText(
                te="జనరల్ నర్సింగ్ అండ్ మిడ్‌వైఫరీ (GNM)",
                hi="जनरल नर्सिंग एंड मिडवाइफरी (GNM)",
                en="General Nursing and Midwifery (GNM)"
            ),
            institution="Government Nursing School",
            institution_type="government",
            level=EducationLevel.VOCATIONAL,
            program_type="diploma",
            duration="3.5 years (3 years + 6 months internship)",
            mode_of_study="full-time",
            description=MultilingualText(
                te="నర్సింగ్ మరియు మిడ్‌వైఫరీలో డిప్లొమా కోర్సు. రోగుల సంరక్షణ, ప్రసవ సంరక్షణ, ఆరోగ్య విద్య.",
                hi="नर्सिंग और मिडवाइफरी में डिप्लोमा कोर्स। रोगी देखभाल, प्रसव देखभाल, स्वास्थ्य शिक्षा।",
                en="Diploma course in Nursing and Midwifery. Patient care, maternity care, health education."
            ),
            curriculum_highlights=[
                "Fundamentals of nursing",
                "Medical-surgical nursing",
                "Child health nursing",
                "Midwifery and obstetrics",
                "Community health nursing",
                "Mental health nursing",
                "Clinical practice"
            ],
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.EDUCATION,
                    condition="minimum",
                    value="12th with Biology",
                    description=MultilingualText(
                        te="జీవశాస్త్రంతో 12వ తరగతి ఉత్తీర్ణత",
                        hi="जीव विज्ञान के साथ 12वीं कक्षा उत्तीर्ण",
                        en="12th pass with Biology"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.AGE,
                    condition="between",
                    value="17-35",
                    description=MultilingualText(
                        te="వయస్సు 17-35 సంవత్సరాలు",
                        hi="आयु 17-35 वर्ष",
                        en="Age 17-35 years"
                    )
                )
            ],
            fees=FeeStructure(
                total_fee=25000,
                currency="INR",
                payment_schedule="Annual",
                fee_breakdown={
                    "tuition": 20000,
                    "hostel": 3000,
                    "other": 2000
                },
                scholarships_available=True
            ),
            scholarships=[
                ScholarshipInfo(
                    name=MultilingualText(
                        te="బాలికల విద్యా స్కాలర్‌షిప్",
                        hi="बालिका शिक्षा छात्रवृत्ति",
                        en="Girl child education scholarship"
                    ),
                    amount=15000,
                    eligibility=[
                        EligibilityCriteria(
                            type=EligibilityCriteriaType.INCOME,
                            condition="below",
                            value="200000",
                            description=MultilingualText(
                                te="కుటుంబ ఆదాయం ₹2 లక్షల కంటే తక్కువ",
                                hi="परिवार की आय ₹2 लाख से कम",
                                en="Family income below ₹2 lakh"
                            )
                        )
                    ],
                    coverage="Partial fee coverage"
                )
            ],
            admission_process=[
                AdmissionStep(
                    step_number=1,
                    title=MultilingualText(
                        te="ఆన్‌లైన్ దరఖాస్తు",
                        hi="ऑनलाइन आवेदन",
                        en="Online application"
                    ),
                    description=MultilingualText(
                        te="రాష్ట్ర నర్సింగ్ కౌన్సిల్ వెబ్‌సైట్‌లో దరఖాస్తు",
                        hi="राज्य नर्सिंग परिषद वेबसाइट पर आवेदन",
                        en="Application on State Nursing Council website"
                    ),
                    fee=500
                ),
                AdmissionStep(
                    step_number=2,
                    title=MultilingualText(
                        te="మెరిట్ ఆధారిత ఎంపిక",
                        hi="मेरिट आधारित चयन",
                        en="Merit-based selection"
                    ),
                    description=MultilingualText(
                        te="12వ తరగతి మార్కుల ఆధారంగా ఎంపిక",
                        hi="12वीं कक्षा के अंकों के आधार पर चयन",
                        en="Selection based on 12th marks"
                    )
                ),
                AdmissionStep(
                    step_number=3,
                    title=MultilingualText(
                        te="ప్రవేశం మరియు హాస్టల్ కేటాయింపు",
                        hi="प्रवेश और हॉस्टल आवंटन",
                        en="Admission and hostel allotment"
                    ),
                    description=MultilingualText(
                        te="ప్రవేశం పొంది హాస్టల్ సౌకర్యం పొందండి",
                        hi="प्रवेश लें और हॉस्टल सुविधा प्राप्त करें",
                        en="Take admission and get hostel facility"
                    )
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="12వ తరగతి మార్క్ షీట్", hi="12वीं कक्षा मार्कशीट", en="12th class marksheet"),
                    description=MultilingualText(
                        te="జీవశాస్త్రంతో 12వ తరగతి ఉత్తీర్ణత",
                        hi="जीव विज्ञान के साथ 12वीं उत्तीर्ण",
                        en="12th pass with Biology"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="వైద్య ధృవపత్రం", hi="चिकित्सा प्रमाणपत्र", en="Medical certificate"),
                    description=MultilingualText(
                        te="శారీరక దృఢత్వ ధృవపత్రం",
                        hi="शारीरिक फिटनेस प्रमाणपत्र",
                        en="Physical fitness certificate"
                    ),
                    is_mandatory=True
                )
            ],
            contact_info=ContactInformation(
                phone="040-24651234",
                website="https://tsnc.telangana.gov.in",
                email="info@tsnc.telangana.gov.in"
            ),
            seats_available=100,
            accreditation="Indian Nursing Council approved",
            placement_statistics="95% placement in hospitals",
            career_prospects=[
                "Staff nurse in government/private hospitals",
                "Community health nurse",
                "School health nurse",
                "Further studies (B.Sc Nursing)",
                "Nursing tutor"
            ]
        )
    ]
    
    return programs

"""Sample government schemes data for testing."""

from datetime import datetime, timedelta
from gramsathi_ai.models import (
    GovernmentScheme, MultilingualText, EligibilityCriteria,
    EligibilityCriteriaType, ApplicationStep, RequiredDocument,
    ContactInformation
)


def get_sample_schemes():
    """Get sample government schemes for testing."""
    
    schemes = [
        # PM-KISAN Scheme
        GovernmentScheme(
            id="scheme-001",
            name=MultilingualText(
                te="ప్రధాన మంత్రి కిసాన్ సమ్మాన్ నిధి",
                hi="प्रधानमंत्री किसान सम्मान निधि",
                en="PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)"
            ),
            description=MultilingualText(
                te="రైతులకు ఆర్థిక సహాయం అందించే పథకం. సంవత్సరానికి ₹6000 మూడు సమాన వాయిదాలలో నేరుగా బ్యాంకు ఖాతాలో జమ చేయబడుతుంది.",
                hi="किसानों को वित्तीय सहायता प्रदान करने की योजना। प्रति वर्ष ₹6000 तीन समान किस्तों में सीधे बैंक खाते में जमा किए जाते हैं।",
                en="Financial assistance scheme for farmers. ₹6000 per year paid in three equal installments directly to bank accounts."
            ),
            ministry="Ministry of Agriculture and Farmers Welfare",
            scheme_type="central",
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.CATEGORY,
                    condition="must_be",
                    value="farmer",
                    description=MultilingualText(
                        te="భూమి కలిగిన రైతు కుటుంబం",
                        hi="भूमि धारक किसान परिवार",
                        en="Landholder farmer family"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.LOCATION,
                    condition="resident_of",
                    value="India",
                    description=MultilingualText(
                        te="భారత పౌరుడు",
                        hi="भारतीय नागरिक",
                        en="Indian citizen"
                    )
                )
            ],
            benefits=[
                "₹6000 per year in three installments",
                "Direct bank transfer",
                "No intermediaries"
            ],
            application_process=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(
                        te="స్థానిక పటవారి కార్యాలయానికి వెళ్లండి",
                        hi="स्थानीय पटवारी कार्यालय में जाएं",
                        en="Visit local Patwari office"
                    ),
                    description=MultilingualText(
                        te="మీ గ్రామ పటవారి కార్యాలయానికి వెళ్లి దరఖాస్తు ఫారం పొందండి",
                        hi="अपने गांव के पटवारी कार्यालय में जाकर आवेदन फॉर्म प्राप्त करें",
                        en="Go to your village Patwari office and get application form"
                    ),
                    estimated_time="1 day"
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(
                        te="పత్రాలతో దరఖాస్తు సమర్పించండి",
                        hi="दस्तावेजों के साथ आवेदन जमा करें",
                        en="Submit application with documents"
                    ),
                    description=MultilingualText(
                        te="భూమి రికార్డులు, ఆధార్, బ్యాంకు వివరాలతో దరఖాస్తు సమర్పించండి",
                        hi="भूमि रिकॉर्ड, आधार, बैंक विवरण के साथ आवेदन जमा करें",
                        en="Submit application with land records, Aadhaar, bank details"
                    ),
                    estimated_time="1 day"
                ),
                ApplicationStep(
                    step_number=3,
                    title=MultilingualText(
                        te="ధృవీకరణ కోసం వేచి ఉండండి",
                        hi="सत्यापन की प्रतीक्षा करें",
                        en="Wait for verification"
                    ),
                    description=MultilingualText(
                        te="అధికారులు మీ వివరాలను ధృవీకరిస్తారు",
                        hi="अधिकारी आपके विवरण की पुष्टि करेंगे",
                        en="Officials will verify your details"
                    ),
                    estimated_time="7-15 days"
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
                    name=MultilingualText(te="భూమి రికార్డులు", hi="भूमि रिकॉर्ड", en="Land Records"),
                    description=MultilingualText(
                        te="భూ యాజమాన్య పత్రాలు",
                        hi="भूमि स्वामित्व दस्तावेज",
                        en="Land ownership documents"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="బ్యాంకు పాస్‌బుక్", hi="बैंक पासबुक", en="Bank Passbook"),
                    description=MultilingualText(
                        te="బ్యాంకు ఖాతా వివరాలు",
                        hi="बैंक खाता विवरण",
                        en="Bank account details"
                    ),
                    is_mandatory=True
                )
            ],
            contact_info=ContactInformation(
                phone="155261",
                website="https://pmkisan.gov.in",
                email="pmkisan-ict@gov.in"
            ),
            keywords=["farmer", "agriculture", "financial assistance", "PM-KISAN", "kisan"],
            target_demographics=["farmers", "agricultural workers"],
            geographical_coverage=["national"],
            website_url="https://pmkisan.gov.in",
            helpline_number="155261"
        ),
        
        # Ayushman Bharat
        GovernmentScheme(
            id="scheme-002",
            name=MultilingualText(
                te="ఆయుష్మాన్ భారత్ - ప్రధాన మంత్రి జన ఆరోగ్య యోజన",
                hi="आयुष्मान भारत - प्रधानमंत्री जन आरोग्य योजना",
                en="Ayushman Bharat - Pradhan Mantri Jan Arogya Yojana"
            ),
            description=MultilingualText(
                te="పేద కుటుంబాలకు ఉచిత ఆరోగ్య బీమా. సంవత్సరానికి ₹5 లక్షల వరకు ఆసుపత్రి ఖర్చులు కవర్ చేస్తుంది.",
                hi="गरीब परिवारों के लिए मुफ्त स्वास्थ्य बीमा। प्रति वर्ष ₹5 लाख तक अस्पताल खर्च कवर करता है।",
                en="Free health insurance for poor families. Covers up to ₹5 lakh per year for hospital expenses."
            ),
            ministry="Ministry of Health and Family Welfare",
            scheme_type="central",
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.INCOME,
                    condition="below",
                    value="BPL",
                    description=MultilingualText(
                        te="దారిద్య్ర రేఖకు దిగువన ఉన్న కుటుంబాలు",
                        hi="गरीबी रेखा से नीचे के परिवार",
                        en="Below Poverty Line families"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.CATEGORY,
                    condition="listed_in",
                    value="SECC_database",
                    description=MultilingualText(
                        te="SECC డేటాబేస్‌లో జాబితా చేయబడిన కుటుంబాలు",
                        hi="SECC डेटाबेस में सूचीबद्ध परिवार",
                        en="Families listed in SECC database"
                    )
                )
            ],
            benefits=[
                "₹5 lakh health cover per family per year",
                "Cashless treatment at empanelled hospitals",
                "Coverage for secondary and tertiary care",
                "Pre and post-hospitalization expenses covered"
            ],
            application_process=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(
                        te="అర్హత తనిఖీ చేయండి",
                        hi="पात्रता जांचें",
                        en="Check eligibility"
                    ),
                    description=MultilingualText(
                        te="మీ కుటుంబం SECC జాబితాలో ఉందో లేదో తనిఖీ చేయండి",
                        hi="जांचें कि आपका परिवार SECC सूची में है या नहीं",
                        en="Check if your family is in SECC list"
                    ),
                    online_url="https://pmjay.gov.in/am-i-eligible",
                    estimated_time="5 minutes"
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(
                        te="ఆయుష్మాన్ కార్డు పొందండి",
                        hi="आयुष्मान कार्ड प्राप्त करें",
                        en="Get Ayushman Card"
                    ),
                    description=MultilingualText(
                        te="సమీప ఆసుపత్రి లేదా CSC కేంద్రంలో కార్డు కోసం దరఖాస్తు చేయండి",
                        hi="निकटतम अस्पताल या CSC केंद्र में कार्ड के लिए आवेदन करें",
                        en="Apply for card at nearest hospital or CSC center"
                    ),
                    estimated_time="1 day"
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="ఆధార్ కార్డు", hi="आधार कार्ड", en="Aadhaar Card"),
                    description=MultilingualText(
                        te="కుటుంబ సభ్యుల ఆధార్ కార్డులు",
                        hi="परिवार के सदस्यों के आधार कार्ड",
                        en="Aadhaar cards of family members"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="రేషన్ కార్డు", hi="राशन कार्ड", en="Ration Card"),
                    description=MultilingualText(
                        te="BPL రేషన్ కార్డు",
                        hi="BPL राशन कार्ड",
                        en="BPL Ration Card"
                    ),
                    is_mandatory=False
                )
            ],
            contact_info=ContactInformation(
                phone="14555",
                website="https://pmjay.gov.in",
                email="info@pmjay.gov.in"
            ),
            keywords=["health", "insurance", "ayushman", "medical", "hospital"],
            target_demographics=["BPL families", "economically weaker sections"],
            geographical_coverage=["national"],
            website_url="https://pmjay.gov.in",
            helpline_number="14555"
        ),
        
        # Pradhan Mantri Awas Yojana
        GovernmentScheme(
            id="scheme-003",
            name=MultilingualText(
                te="ప్రధాన మంత్రి ఆవాస్ యోజన - గ్రామీణ",
                hi="प्रधानमंत्री आवास योजना - ग्रामीण",
                en="Pradhan Mantri Awas Yojana - Gramin"
            ),
            description=MultilingualText(
                te="గ్రామీణ ప్రాంతాల్లో పేద కుటుంబాలకు పక్కా ఇళ్లు నిర్మించడానికి ఆర్థిక సహాయం. మైదాన ప్రాంతాలకు ₹1.2 లక్షలు, కొండ ప్రాంతాలకు ₹1.3 లక్షలు.",
                hi="ग्रामीण क्षेत्रों में गरीब परिवारों को पक्के घर बनाने के लिए वित्तीय सहायता। मैदानी क्षेत्रों के लिए ₹1.2 लाख, पहाड़ी क्षेत्रों के लिए ₹1.3 लाख।",
                en="Financial assistance to build pucca houses for poor families in rural areas. ₹1.2 lakh for plain areas, ₹1.3 lakh for hilly areas."
            ),
            ministry="Ministry of Rural Development",
            scheme_type="central",
            eligibility=[
                EligibilityCriteria(
                    type=EligibilityCriteriaType.CATEGORY,
                    condition="must_be",
                    value="homeless_or_kutcha_house",
                    description=MultilingualText(
                        te="ఇల్లు లేని లేదా కచ్చా ఇల్లు ఉన్న కుటుంబాలు",
                        hi="बेघर या कच्चे घर वाले परिवार",
                        en="Homeless or families with kutcha houses"
                    )
                ),
                EligibilityCriteria(
                    type=EligibilityCriteriaType.LOCATION,
                    condition="resident_of",
                    value="rural_area",
                    description=MultilingualText(
                        te="గ్రామీణ ప్రాంతాల నివాసులు",
                        hi="ग्रामीण क्षेत्र के निवासी",
                        en="Rural area residents"
                    )
                )
            ],
            benefits=[
                "₹1.2 lakh for plain areas",
                "₹1.3 lakh for hilly/difficult areas",
                "90 days of unskilled labor under MGNREGA",
                "Technical assistance for construction"
            ],
            application_process=[
                ApplicationStep(
                    step_number=1,
                    title=MultilingualText(
                        te="గ్రామ పంచాయతీలో నమోదు చేయండి",
                        hi="ग्राम पंचायत में पंजीकरण करें",
                        en="Register at Gram Panchayat"
                    ),
                    description=MultilingualText(
                        te="మీ గ్రామ పంచాయతీలో దరఖాస్తు సమర్పించండి",
                        hi="अपनी ग्राम पंचायत में आवेदन जमा करें",
                        en="Submit application at your Gram Panchayat"
                    ),
                    estimated_time="1 day"
                ),
                ApplicationStep(
                    step_number=2,
                    title=MultilingualText(
                        te="సర్వే మరియు ధృవీకరణ",
                        hi="सर्वेक्षण और सत्यापन",
                        en="Survey and verification"
                    ),
                    description=MultilingualText(
                        te="అధికారులు మీ అర్హతను ధృవీకరిస్తారు",
                        hi="अधिकारी आपकी पात्रता की पुष्टि करेंगे",
                        en="Officials will verify your eligibility"
                    ),
                    estimated_time="15-30 days"
                ),
                ApplicationStep(
                    step_number=3,
                    title=MultilingualText(
                        te="మంజూరు మరియు నిర్మాణం",
                        hi="स्वीकृति और निर्माण",
                        en="Sanction and construction"
                    ),
                    description=MultilingualText(
                        te="మంజూరు తర్వాత నిర్మాణం ప్రారంభించండి",
                        hi="स्वीकृति के बाद निर्माण शुरू करें",
                        en="Start construction after sanction"
                    ),
                    estimated_time="Variable"
                )
            ],
            required_documents=[
                RequiredDocument(
                    name=MultilingualText(te="ఆధార్ కార్డు", hi="आधार कार्ड", en="Aadhaar Card"),
                    description=MultilingualText(
                        te="కుటుంబ సభ్యుల ఆధార్ కార్డులు",
                        hi="परिवार के सदस्यों के आधार कार्ड",
                        en="Aadhaar cards of family members"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="SECC డేటా", hi="SECC डेटा", en="SECC Data"),
                    description=MultilingualText(
                        te="సామాజిక ఆర్థిక కులాల జనాభా లెక్కల డేటా",
                        hi="सामाजिक आर्थिक जाति जनगणना डेटा",
                        en="Socio-Economic Caste Census data"
                    ),
                    is_mandatory=True
                ),
                RequiredDocument(
                    name=MultilingualText(te="బ్యాంకు ఖాతా", hi="बैंक खाता", en="Bank Account"),
                    description=MultilingualText(
                        te="బ్యాంకు ఖాతా వివరాలు",
                        hi="बैंक खाता विवरण",
                        en="Bank account details"
                    ),
                    is_mandatory=True
                )
            ],
            contact_info=ContactInformation(
                phone="1800-11-6446",
                website="https://pmayg.nic.in",
                email="support-pmayg@gov.in"
            ),
            keywords=["housing", "awas", "home", "construction", "rural"],
            target_demographics=["homeless", "kutcha house owners", "rural poor"],
            geographical_coverage=["national"],
            website_url="https://pmayg.nic.in",
            helpline_number="1800-11-6446"
        )
    ]
    
    return schemes

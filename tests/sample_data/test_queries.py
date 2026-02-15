"""Test queries covering all intent categories for GramSathi AI."""

from typing import List, Dict


def get_test_queries() -> List[Dict[str, str]]:
    """
    Get test queries covering all intent categories.
    
    Returns:
        List of dictionaries with 'query', 'language', and 'expected_intent' keys.
    """
    
    queries = [
        # SCHEME Intent - Telugu
        {
            "query": "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?",
            "language": "te",
            "expected_intent": "scheme",
            "translation": "What schemes are available for farmers?"
        },
        {
            "query": "PM-KISAN పథకం కోసం ఎలా దరఖాస్తు చేయాలి?",
            "language": "te",
            "expected_intent": "scheme",
            "translation": "How to apply for PM-KISAN scheme?"
        },
        {
            "query": "ఆయుష్మాన్ భారత్ కార్డు ఎలా పొందాలి?",
            "language": "te",
            "expected_intent": "scheme",
            "translation": "How to get Ayushman Bharat card?"
        },
        {
            "query": "ఇల్లు నిర్మించడానికి ప్రభుత్వం సహాయం చేస్తుందా?",
            "language": "te",
            "expected_intent": "scheme",
            "translation": "Does government help in building house?"
        },
        
        # SCHEME Intent - Hindi
        {
            "query": "किसानों के लिए कौन सी योजनाएं उपलब्ध हैं?",
            "language": "hi",
            "expected_intent": "scheme",
            "translation": "What schemes are available for farmers?"
        },
        {
            "query": "PM-KISAN योजना के लिए कैसे आवेदन करें?",
            "language": "hi",
            "expected_intent": "scheme",
            "translation": "How to apply for PM-KISAN scheme?"
        },
        {
            "query": "आयुष्मान भारत कार्ड कैसे प्राप्त करें?",
            "language": "hi",
            "expected_intent": "scheme",
            "translation": "How to get Ayushman Bharat card?"
        },
        {
            "query": "घर बनाने के लिए सरकार मदद करती है क्या?",
            "language": "hi",
            "expected_intent": "scheme",
            "translation": "Does government help in building house?"
        },
        
        # JOB Intent - Telugu
        {
            "query": "ప్రభుత్వ ఉద్యోగాల కోసం ఎక్కడ దరఖాస్తు చేయాలి?",
            "language": "te",
            "expected_intent": "job",
            "translation": "Where to apply for government jobs?"
        },
        {
            "query": "ఉపాధ్యాయుడి ఉద్యోగానికి అర్హతలు ఏమిటి?",
            "language": "te",
            "expected_intent": "job",
            "translation": "What are the qualifications for teacher job?"
        },
        {
            "query": "పోలీస్ కానిస్టేబుల్ ఉద్యోగం కోసం వయస్సు పరిమితి ఎంత?",
            "language": "te",
            "expected_intent": "job",
            "translation": "What is the age limit for police constable job?"
        },
        {
            "query": "బ్యాంకు ఉద్యోగాల గురించి చెప్పండి",
            "language": "te",
            "expected_intent": "job",
            "translation": "Tell me about bank jobs"
        },
        {
            "query": "గ్రామీణ ప్రాంతాల్లో ఏ ఉద్యోగాలు అందుబాటులో ఉన్నాయి?",
            "language": "te",
            "expected_intent": "job",
            "translation": "What jobs are available in rural areas?"
        },
        
        # JOB Intent - Hindi
        {
            "query": "सरकारी नौकरियों के लिए कहां आवेदन करें?",
            "language": "hi",
            "expected_intent": "job",
            "translation": "Where to apply for government jobs?"
        },
        {
            "query": "शिक्षक की नौकरी के लिए योग्यता क्या है?",
            "language": "hi",
            "expected_intent": "job",
            "translation": "What are the qualifications for teacher job?"
        },
        {
            "query": "पुलिस कांस्टेबल की नौकरी के लिए उम्र सीमा क्या है?",
            "language": "hi",
            "expected_intent": "job",
            "translation": "What is the age limit for police constable job?"
        },
        {
            "query": "बैंक की नौकरियों के बारे में बताएं",
            "language": "hi",
            "expected_intent": "job",
            "translation": "Tell me about bank jobs"
        },
        {
            "query": "ग्रामीण क्षेत्रों में कौन सी नौकरियां उपलब्ध हैं?",
            "language": "hi",
            "expected_intent": "job",
            "translation": "What jobs are available in rural areas?"
        },
        
        # EDUCATION Intent - Telugu
        {
            "query": "ITI కోర్సులు ఎలా చేరాలి?",
            "language": "te",
            "expected_intent": "education",
            "translation": "How to join ITI courses?"
        },
        {
            "query": "పాలిటెక్నిక్ ప్రవేశానికి అర్హత ఏమిటి?",
            "language": "te",
            "expected_intent": "education",
            "translation": "What is the eligibility for polytechnic admission?"
        },
        {
            "query": "నర్సింగ్ కోర్సు ఫీజు ఎంత?",
            "language": "te",
            "expected_intent": "education",
            "translation": "What is the nursing course fee?"
        },
        {
            "query": "స్కాలర్‌షిప్‌లు ఎలా పొందాలి?",
            "language": "te",
            "expected_intent": "education",
            "translation": "How to get scholarships?"
        },
        {
            "query": "10వ తరగతి తర్వాత ఏ కోర్సులు చేయవచ్చు?",
            "language": "te",
            "expected_intent": "education",
            "translation": "What courses can be done after 10th class?"
        },
        
        # EDUCATION Intent - Hindi
        {
            "query": "ITI कोर्स में कैसे शामिल हों?",
            "language": "hi",
            "expected_intent": "education",
            "translation": "How to join ITI courses?"
        },
        {
            "query": "पॉलिटेक्निक प्रवेश के लिए योग्यता क्या है?",
            "language": "hi",
            "expected_intent": "education",
            "translation": "What is the eligibility for polytechnic admission?"
        },
        {
            "query": "नर्सिंग कोर्स की फीस कितनी है?",
            "language": "hi",
            "expected_intent": "education",
            "translation": "What is the nursing course fee?"
        },
        {
            "query": "छात्रवृत्ति कैसे प्राप्त करें?",
            "language": "hi",
            "expected_intent": "education",
            "translation": "How to get scholarships?"
        },
        {
            "query": "10वीं कक्षा के बाद कौन से कोर्स कर सकते हैं?",
            "language": "hi",
            "expected_intent": "education",
            "translation": "What courses can be done after 10th class?"
        },
        
        # SKILL Intent - Telugu
        {
            "query": "దర్జీ శిక్షణ ఎక్కడ పొందవచ్చు?",
            "language": "te",
            "expected_intent": "skill",
            "translation": "Where can I get tailoring training?"
        },
        {
            "query": "కంప్యూటర్ కోర్సు ఉచితంగా ఉందా?",
            "language": "te",
            "expected_intent": "skill",
            "translation": "Is computer course free?"
        },
        {
            "query": "మొబైల్ రిపేర్ నేర్చుకోవాలి",
            "language": "te",
            "expected_intent": "skill",
            "translation": "Want to learn mobile repair"
        },
        {
            "query": "PMKVY పథకం గురించి చెప్పండి",
            "language": "te",
            "expected_intent": "skill",
            "translation": "Tell me about PMKVY scheme"
        },
        {
            "query": "నైపుణ్య శిక్షణ తర్వాత ఉద్యోగం దొరుకుతుందా?",
            "language": "te",
            "expected_intent": "skill",
            "translation": "Will I get job after skill training?"
        },
        
        # SKILL Intent - Hindi
        {
            "query": "दर्जी प्रशिक्षण कहां मिल सकता है?",
            "language": "hi",
            "expected_intent": "skill",
            "translation": "Where can I get tailoring training?"
        },
        {
            "query": "कंप्यूटर कोर्स मुफ्त है क्या?",
            "language": "hi",
            "expected_intent": "skill",
            "translation": "Is computer course free?"
        },
        {
            "query": "मोबाइल रिपेयर सीखना है",
            "language": "hi",
            "expected_intent": "skill",
            "translation": "Want to learn mobile repair"
        },
        {
            "query": "PMKVY योजना के बारे में बताएं",
            "language": "hi",
            "expected_intent": "skill",
            "translation": "Tell me about PMKVY scheme"
        },
        {
            "query": "कौशल प्रशिक्षण के बाद नौकरी मिलेगी क्या?",
            "language": "hi",
            "expected_intent": "skill",
            "translation": "Will I get job after skill training?"
        },
        
        # GENERAL Intent - Telugu
        {
            "query": "మీరు ఎలా సహాయం చేయగలరు?",
            "language": "te",
            "expected_intent": "general",
            "translation": "How can you help?"
        },
        {
            "query": "ధన్యవాదాలు",
            "language": "te",
            "expected_intent": "general",
            "translation": "Thank you"
        },
        {
            "query": "మీ పేరు ఏమిటి?",
            "language": "te",
            "expected_intent": "general",
            "translation": "What is your name?"
        },
        {
            "query": "నాకు మరింత సమాచారం కావాలి",
            "language": "te",
            "expected_intent": "general",
            "translation": "I need more information"
        },
        
        # GENERAL Intent - Hindi
        {
            "query": "आप कैसे मदद कर सकते हैं?",
            "language": "hi",
            "expected_intent": "general",
            "translation": "How can you help?"
        },
        {
            "query": "धन्यवाद",
            "language": "hi",
            "expected_intent": "general",
            "translation": "Thank you"
        },
        {
            "query": "आपका नाम क्या है?",
            "language": "hi",
            "expected_intent": "general",
            "translation": "What is your name?"
        },
        {
            "query": "मुझे और जानकारी चाहिए",
            "language": "hi",
            "expected_intent": "general",
            "translation": "I need more information"
        },
        
        # Complex queries - Telugu
        {
            "query": "నేను 10వ తరగతి పాస్ అయ్యాను. నాకు ఏ ఉద్యోగాలు లేదా కోర్సులు అందుబాటులో ఉన్నాయి?",
            "language": "te",
            "expected_intent": "education",
            "translation": "I passed 10th class. What jobs or courses are available for me?"
        },
        {
            "query": "రైతు కుటుంబానికి చెందిన విద్యార్థులకు స్కాలర్‌షిప్‌లు ఉన్నాయా?",
            "language": "te",
            "expected_intent": "education",
            "translation": "Are there scholarships for students from farmer families?"
        },
        
        # Complex queries - Hindi
        {
            "query": "मैं 10वीं कक्षा पास हूं। मेरे लिए कौन सी नौकरियां या कोर्स उपलब्ध हैं?",
            "language": "hi",
            "expected_intent": "education",
            "translation": "I passed 10th class. What jobs or courses are available for me?"
        },
        {
            "query": "किसान परिवार के छात्रों के लिए छात्रवृत्ति है क्या?",
            "language": "hi",
            "expected_intent": "education",
            "translation": "Are there scholarships for students from farmer families?"
        }
    ]
    
    return queries


def get_queries_by_intent(intent: str) -> List[Dict[str, str]]:
    """
    Get test queries filtered by intent category.
    
    Args:
        intent: Intent category (scheme, job, education, skill, general)
        
    Returns:
        List of queries matching the specified intent
    """
    all_queries = get_test_queries()
    return [q for q in all_queries if q["expected_intent"] == intent]


def get_queries_by_language(language: str) -> List[Dict[str, str]]:
    """
    Get test queries filtered by language.
    
    Args:
        language: Language code (te, hi)
        
    Returns:
        List of queries in the specified language
    """
    all_queries = get_test_queries()
    return [q for q in all_queries if q["language"] == language]


def get_query_statistics() -> Dict[str, int]:
    """
    Get statistics about test queries.
    
    Returns:
        Dictionary with counts by intent and language
    """
    queries = get_test_queries()
    
    stats = {
        "total": len(queries),
        "by_intent": {},
        "by_language": {}
    }
    
    for query in queries:
        intent = query["expected_intent"]
        language = query["language"]
        
        stats["by_intent"][intent] = stats["by_intent"].get(intent, 0) + 1
        stats["by_language"][language] = stats["by_language"].get(language, 0) + 1
    
    return stats

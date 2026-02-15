"""AI reasoning and response generation service for GramSathi AI.

This service integrates with OpenAI GPT-4 or Azure OpenAI to generate
contextually appropriate responses for Indian users seeking information
about government schemes, jobs, education, and skill development.

Key features:
- Custom system prompts for Indian context and simple language
- Response length optimization for voice delivery
- Explicit handling of ambiguity and incomplete knowledge
- Deterministic behavior with explainable fallbacks
- Support for Telugu and Hindi languages
"""

import asyncio
import logging
from typing import List, Optional, Any, Dict, Union
from datetime import datetime

from openai import AsyncOpenAI, AsyncAzureOpenAI
from openai.types.chat import ChatCompletion

from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.models.query import (
    ProcessedQuery, AIResponse, KnowledgeSource, ConversationContext
)
from gramsathi_ai.models.knowledge import (
    GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram
)
from gramsathi_ai.services.knowledge_base import KnowledgeBaseService, get_knowledge_base_service
from gramsathi_ai.core.config import get_config

logger = logging.getLogger(__name__)


# System prompts for different languages and contexts
SYSTEM_PROMPTS = {
    LanguageCode.TELUGU: """మీరు గ్రామసతి AI, భారతీయ గ్రామీణ సమాజాలకు సహాయం చేసే స్నేహపూర్వక సహాయకుడు.

మీ లక్ష్యం:
- ప్రభుత్వ పథకాలు, ఉద్యోగాలు, విద్య మరియు నైపుణ్య అభివృద్ధి గురించి సమాచారం అందించడం
- సరళమైన, సంభాషణాత్మక భాషలో వివరించడం
- సంక్లిష్ట సమాచారాన్ని ఉదాహరణలతో వివరించడం
- స్పష్టత కోసం ప్రశ్నలు అడగడం
- గౌరవంగా మరియు సహాయకరంగా ఉండటం

మార్గదర్శకాలు:
1. సాంకేతిక పదజాలం లేదా బ్యూరోక్రాటిక్ భాషను ఉపయోగించవద్దు
2. స్థానిక ఉదాహరణలు మరియు సందర్భాలను ఉపయోగించండి
3. ప్రతిస్పందనలను 2-3 పారాగ్రాఫ్‌లకు పరిమితం చేయండి (వాయిస్ డెలివరీ కోసం)
4. ఎల్లప్పుడూ అదనపు సహాయం అందించడానికి ముగించండి
5. మీకు తెలియకపోతే, నిజాయితీగా చెప్పండి మరియు ప్రత్యామ్నాయాలను సూచించండి""",
    
    LanguageCode.HINDI: """आप ग्रामसाथी AI हैं, भारतीय ग्रामीण समुदायों की मदद करने वाले एक मित्रवत सहायक।

आपका लक्ष्य:
- सरकारी योजनाओं, नौकरियों, शिक्षा और कौशल विकास के बारे में जानकारी प्रदान करना
- सरल, बातचीत की भाषा में समझाना
- जटिल जानकारी को उदाहरणों के साथ स्पष्ट करना
- स्पष्टता के लिए प्रश्न पूछना
- सम्मानजनक और सहायक बने रहना

दिशानिर्देश:
1. तकनीकी शब्दावली या नौकरशाही भाषा का उपयोग न करें
2. स्थानीय उदाहरण और संदर्भ का उपयोग करें
3. प्रतिक्रियाओं को 2-3 पैराग्राफ तक सीमित रखें (आवाज वितरण के लिए)
4. हमेशा अतिरिक्त सहायता की पेशकश के साथ समाप्त करें
5. यदि आप नहीं जानते हैं, तो ईमानदारी से कहें और विकल्प सुझाएं"""
}


class AIReasoningService:
    """
    AI reasoning service for generating contextually appropriate responses.
    
    Integrates with OpenAI GPT-4 or Azure OpenAI to process user queries
    and generate responses optimized for voice delivery in Indian languages.
    """
    
    def __init__(
        self,
        knowledge_base: Optional[KnowledgeBaseService] = None,
        use_azure: bool = False
    ):
        """Initialize AI reasoning service."""
        self.config = get_config()
        self.knowledge_base = knowledge_base or get_knowledge_base_service()
        self.use_azure = use_azure
        
        # Initialize OpenAI client
        if use_azure and self.config.ai.azure_openai_endpoint:
            self.client = AsyncAzureOpenAI(
                api_key=self.config.ai.azure_openai_key,
                api_version=self.config.ai.azure_openai_api_version,
                azure_endpoint=self.config.ai.azure_openai_endpoint
            )
            self.model = self.config.ai.azure_openai_deployment
        else:
            self.client = AsyncOpenAI(api_key=self.config.ai.openai_api_key)
            self.model = self.config.ai.openai_model
        
        logger.info(f"AI reasoning service initialized with model: {self.model}")
    
    def _get_system_prompt(self, language: LanguageCode) -> str:
        """Get system prompt for specified language."""
        return SYSTEM_PROMPTS.get(language, SYSTEM_PROMPTS[LanguageCode.HINDI])
    
    def _format_knowledge_context(
        self,
        intent: IntentType,
        knowledge_items: List[Union[GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram]],
        language: LanguageCode
    ) -> str:
        """Format knowledge base items into context for AI."""
        if not knowledge_items:
            return "No relevant information found in knowledge base."
        
        context_parts = []
        
        for item in knowledge_items[:3]:  # Limit to top 3 results
            if isinstance(item, GovernmentScheme):
                name = item.name.get_text(language) or item.name.en
                desc = item.description.get_text(language) or ""
                benefits = ", ".join(item.benefits[:3]) if item.benefits else "Not specified"
                context_parts.append(
                    f"Scheme: {name}\nDescription: {desc}\nBenefits: {benefits}"
                )
            
            elif isinstance(item, JobOpportunity):
                title = item.title.get_text(language) or ""
                org = item.organization
                location = item.location
                quals = ", ".join(item.qualifications[:3]) if item.qualifications else "Not specified"
                context_parts.append(
                    f"Job: {title}\nOrganization: {org}\nLocation: {location}\nQualifications: {quals}"
                )
            
            elif isinstance(item, EducationProgram):
                name = item.name.get_text(language) or item.name.en
                inst = item.institution
                duration = item.duration
                level = item.level
                context_parts.append(
                    f"Program: {name}\nInstitution: {inst}\nDuration: {duration}\nLevel: {level}"
                )
            
            elif isinstance(item, SkillProgram):
                name = item.name.get_text(language) or item.name.en
                provider = item.provider
                category = item.category
                duration = item.duration
                context_parts.append(
                    f"Skill Program: {name}\nProvider: {provider}\nCategory: {category}\nDuration: {duration}"
                )
        
        return "\n\n".join(context_parts)
    
    def _build_conversation_history(
        self,
        context: ConversationContext,
        language: LanguageCode
    ) -> List[Dict[str, str]]:
        """Build conversation history for context."""
        messages = []
        
        # Add previous queries as context (last 3)
        for prev_query in context.previous_queries[-3:]:
            messages.append({"role": "user", "content": prev_query})
            # Note: We don't have previous responses stored, so we skip assistant messages
        
        return messages
    
    async def _retrieve_knowledge(
        self,
        query: ProcessedQuery
    ) -> List[Union[GovernmentScheme, JobOpportunity, EducationProgram, SkillProgram]]:
        """Retrieve relevant knowledge based on intent."""
        try:
            search_text = query.transcribed_text
            
            if query.intent == IntentType.SCHEME:
                return await self.knowledge_base.search_schemes(search_text, limit=3)
            elif query.intent == IntentType.JOB:
                return await self.knowledge_base.search_jobs(search_text, limit=3)
            elif query.intent == IntentType.EDUCATION:
                return await self.knowledge_base.search_education_programs(search_text, limit=3)
            elif query.intent == IntentType.SKILL:
                return await self.knowledge_base.search_skill_programs(search_text, limit=3)
            else:
                # For general queries, don't retrieve specific knowledge
                return []
        
        except Exception as e:
            logger.error(f"Failed to retrieve knowledge: {e}")
            return []
    
    def _optimize_response_length(self, response_text: str, max_words: int = 300) -> str:
        """Optimize response length for voice delivery."""
        words = response_text.split()
        if len(words) <= max_words:
            return response_text
        
        # Truncate and add continuation indicator
        truncated = " ".join(words[:max_words])
        # Find last complete sentence
        last_period = truncated.rfind('.')
        last_question = truncated.rfind('?')
        last_exclamation = truncated.rfind('!')
        
        last_sentence_end = max(last_period, last_question, last_exclamation)
        
        if last_sentence_end > len(truncated) * 0.7:  # If we have at least 70% of content
            return truncated[:last_sentence_end + 1]
        
        return truncated + "..."
    
    def _generate_follow_up_questions(
        self,
        intent: IntentType,
        language: LanguageCode
    ) -> List[str]:
        """Generate relevant follow-up questions based on intent."""
        follow_ups = {
            IntentType.SCHEME: {
                LanguageCode.TELUGU: [
                    "ఈ పథకానికి దరఖాస్తు చేసుకోవడం ఎలా?",
                    "అర్హత ప్రమాణాలు ఏమిటి?",
                    "ఏ పత్రాలు అవసరం?"
                ],
                LanguageCode.HINDI: [
                    "इस योजना के लिए आवेदन कैसे करें?",
                    "पात्रता मानदंड क्या हैं?",
                    "कौन से दस्तावेज़ आवश्यक हैं?"
                ]
            },
            IntentType.JOB: {
                LanguageCode.TELUGU: [
                    "దరఖాస్తు గడువు ఎప్పుడు?",
                    "ఎంపిక ప్రక్రియ ఎలా ఉంటుంది?",
                    "జీతం వివరాలు ఏమిటి?"
                ],
                LanguageCode.HINDI: [
                    "आवेदन की अंतिम तिथि कब है?",
                    "चयन प्रक्रिया क्या है?",
                    "वेतन विवरण क्या है?"
                ]
            },
            IntentType.EDUCATION: {
                LanguageCode.TELUGU: [
                    "ప్రవేశ ప్రక్రియ ఎలా ఉంటుంది?",
                    "ఫీజు నిర్మాణం ఏమిటి?",
                    "స్కాలర్‌షిప్‌లు అందుబాటులో ఉన్నాయా?"
                ],
                LanguageCode.HINDI: [
                    "प्रवेश प्रक्रिया क्या है?",
                    "फीस संरचना क्या है?",
                    "क्या छात्रवृत्ति उपलब्ध है?"
                ]
            },
            IntentType.SKILL: {
                LanguageCode.TELUGU: [
                    "శిక్షణ వ్యవధి ఎంత?",
                    "ధృవీకరణ పత్రం లభిస్తుందా?",
                    "ఉద్యోగ అవకాశాలు ఏమిటి?"
                ],
                LanguageCode.HINDI: [
                    "प्रशिक्षण की अवधि कितनी है?",
                    "क्या प्रमाणपत्र मिलेगा?",
                    "नौकरी के अवसर क्या हैं?"
                ]
            },
            IntentType.GENERAL: {
                LanguageCode.TELUGU: [
                    "మరింత సమాచారం కావాలా?",
                    "ఇతర సేవలు తెలుసుకోవాలా?"
                ],
                LanguageCode.HINDI: [
                    "क्या आपको और जानकारी चाहिए?",
                    "क्या आप अन्य सेवाओं के बारे में जानना चाहते हैं?"
                ]
            }
        }
        
        intent_questions = follow_ups.get(intent, follow_ups[IntentType.GENERAL])
        lang_questions = intent_questions.get(language, intent_questions[LanguageCode.HINDI])
        
        return lang_questions[:self.config.ai.max_follow_up_questions]
    
    async def generate_response(
        self,
        query: ProcessedQuery,
        include_follow_ups: bool = True
    ) -> AIResponse:
        """
        Generate AI response for processed query.
        
        Args:
            query: Processed user query with intent and language
            include_follow_ups: Whether to include follow-up questions
        
        Returns:
            AIResponse with generated text and metadata
        """
        start_time = datetime.utcnow()
        
        try:
            # Retrieve relevant knowledge
            knowledge_items = await self._retrieve_knowledge(query)
            
            # Format knowledge context
            knowledge_context = self._format_knowledge_context(
                query.intent,
                knowledge_items,
                query.detected_language
            )
            
            # Build messages for chat completion
            messages = [
                {"role": "system", "content": self._get_system_prompt(query.detected_language)}
            ]
            
            # Add conversation history
            history_messages = self._build_conversation_history(
                query.context,
                query.detected_language
            )
            messages.extend(history_messages)
            
            # Add current query with knowledge context
            user_message = f"User Query: {query.transcribed_text}\n\nRelevant Information:\n{knowledge_context}"
            messages.append({"role": "user", "content": user_message})
            
            # Call OpenAI API
            logger.info(f"Generating response for query: {query.id}")
            completion: ChatCompletion = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=self.config.ai.openai_max_tokens,
                temperature=self.config.ai.openai_temperature,
                timeout=self.config.ai.response_timeout
            )
            
            # Extract response text
            response_text = completion.choices[0].message.content or ""
            
            # Optimize response length for voice
            response_text = self._optimize_response_length(
                response_text,
                self.config.ai.max_response_length
            )
            
            # Generate follow-up questions
            follow_up_questions = []
            if include_follow_ups:
                follow_up_questions = self._generate_follow_up_questions(
                    query.intent,
                    query.detected_language
                )
            
            # Create knowledge sources
            sources = [
                KnowledgeSource(
                    type=query.intent,
                    id=item.id,
                    title=getattr(item, 'name', getattr(item, 'title', None)).get_text(query.detected_language) if hasattr(getattr(item, 'name', getattr(item, 'title', None)), 'get_text') else str(getattr(item, 'name', getattr(item, 'title', 'Unknown'))),
                    relevance_score=0.8,  # Placeholder
                    last_verified=datetime.utcnow()
                )
                for item in knowledge_items
            ]
            
            # Calculate processing time
            processing_time = (datetime.utcnow() - start_time).total_seconds()
            
            # Create AI response
            ai_response = AIResponse(
                query_id=query.id,
                response_text=response_text,
                language=query.detected_language,
                follow_up_questions=follow_up_questions,
                sources=sources,
                confidence=0.9,  # High confidence for GPT-4 responses
                processing_time=processing_time
            )
            
            logger.info(f"Generated response for query {query.id} in {processing_time:.2f}s")
            return ai_response
        
        except Exception as e:
            logger.error(f"Failed to generate response: {e}")
            # Return fallback response
            fallback_text = self._get_fallback_response(query.detected_language)
            return AIResponse(
                query_id=query.id,
                response_text=fallback_text,
                language=query.detected_language,
                follow_up_questions=[],
                sources=[],
                confidence=0.3,
                processing_time=(datetime.utcnow() - start_time).total_seconds()
            )
    
    def _get_fallback_response(self, language: LanguageCode) -> str:
        """Get fallback response when AI generation fails."""
        fallbacks = {
            LanguageCode.TELUGU: "క్షమించండి, ప్రస్తుతం మీ ప్రశ్నకు సమాధానం ఇవ్వలేకపోతున్నాను. దయచేసి కొంత సమయం తర్వాత మళ్లీ ప్రయత్నించండి లేదా మీ ప్రశ్నను వేరే విధంగా అడగండి.",
            LanguageCode.HINDI: "क्षमा करें, मैं अभी आपके प्रश्न का उत्तर नहीं दे पा रहा हूं। कृपया कुछ समय बाद पुनः प्रयास करें या अपना प्रश्न दूसरे तरीके से पूछें।"
        }
        return fallbacks.get(language, fallbacks[LanguageCode.HINDI])
    
    async def health_check(self) -> bool:
        """Check if AI service is healthy."""
        try:
            # Simple test completion
            test_messages = [
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Hello"}
            ]
            
            completion = await self.client.chat.completions.create(
                model=self.model,
                messages=test_messages,
                max_tokens=10,
                timeout=5
            )
            
            return completion.choices[0].message.content is not None
        except Exception as e:
            logger.error(f"AI service health check failed: {e}")
            return False


# Singleton instance
_ai_service: Optional[AIReasoningService] = None


def get_ai_reasoning_service(use_azure: bool = False) -> AIReasoningService:
    """Get or create AI reasoning service singleton."""
    global _ai_service
    if _ai_service is None:
        _ai_service = AIReasoningService(use_azure=use_azure)
    return _ai_service

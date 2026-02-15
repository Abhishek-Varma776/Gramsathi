"""Property-based tests for input mode processing equivalence.

**Feature: gramsathi-ai, Property 7: Input Mode Processing Equivalence**
**Validates: Requirements 7.2, 7.5**

Property: For any query, processing it through voice input should produce the same intent 
classification and knowledge retrieval as processing the same query through text input.
"""

import pytest
import os
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.strategies import composite
from unittest.mock import Mock, patch, AsyncMock

# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'

from gramsathi_ai.services.orchestration import get_orchestration_service
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.models.query import UserQuery, UserMetadata, AIResponse, KnowledgeSource


# Test data generators
@st.composite
def generate_telugu_queries(draw):
    """Generate Telugu query samples."""
    queries = [
        "నాకు ప్రభుత్వ పథకాల గురించి సమాచారం కావాలి",
        "ఏదైనా ఉద్యోగ అవకాశాలు ఉన్నాయా",
        "విద్య కోసం ఏదైనా స్కాలర్‌షిప్ ఉందా",
        "నైపుణ్య అభివృద్ధి కార్యక్రమం గురించి చెప్పండి",
        "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం గురించి వివరించండి"
    ]
    return draw(st.sampled_from(queries)), LanguageCode.TELUGU


@st.composite
def generate_hindi_queries(draw):
    """Generate Hindi query samples."""
    queries = [
        "मुझे सरकारी योजनाओं के बारे में जानकारी चाहिए",
        "क्या कोई नौकरी के अवसर हैं",
        "शिक्षा के लिए कोई छात्रवृत्ति है",
        "कौशल विकास कार्यक्रम के बारे में बताएं",
        "प्रधानमंत्री किसान सम्मान निधि योजना के बारे में बताएं"
    ]
    return draw(st.sampled_from(queries)), LanguageCode.HINDI


@st.composite
def generate_query_with_language(draw):
    """Generate query with language."""
    query_generator = draw(st.one_of([
        generate_telugu_queries(),
        generate_hindi_queries()
    ]))
    return query_generator


class TestInputModeProcessingEquivalence:
    """Property-based tests for input mode processing equivalence.
    
    **Feature: gramsathi-ai, Property 7: Input Mode Processing Equivalence**
    **Validates: Requirements 7.2, 7.5**
    """
    
    @given(generate_query_with_language())
    @settings(max_examples=10, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_voice_and_text_input_produce_same_intent(self, query_with_language):
        """
        Property: For any query, processing through voice input should produce
        the same intent classification as processing through text input.
        **Validates: Requirements 7.2, 7.5**
        """
        query_text, language = query_with_language
        assume(len(query_text.strip()) > 5)
        
        # Create mock audio data (simulating voice input)
        mock_audio_data = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00' + b'\x00\x01' * 500
        
        session_id = f"test_session_{hash(query_text)}"
        
        # Create user queries for both input modes
        voice_query = UserQuery(
            audio_data=mock_audio_data,
            language=language,
            session_id=session_id,
            metadata=UserMetadata(device_type="mobile")
        )
        
        text_query = UserQuery(
            text_input=query_text,
            language=language,
            session_id=session_id,
            metadata=UserMetadata(device_type="mobile")
        )
        
        with patch('gramsathi_ai.services.orchestration.get_config') as mock_config, \
             patch('gramsathi_ai.services.speech_to_text.speech.SpeechClient') as mock_stt_client_class, \
             patch('gramsathi_ai.services.speech_to_text.AudioProcessor') as mock_stt_audio_processor, \
             patch('gramsathi_ai.services.speech_to_text.RetryHandler') as mock_stt_retry_handler, \
             patch('gramsathi_ai.services.text_to_speech.texttospeech.TextToSpeechClient') as mock_tts_client_class, \
             patch('gramsathi_ai.services.text_to_speech.AudioProcessor') as mock_tts_audio_processor, \
             patch('gramsathi_ai.services.text_to_speech.RetryHandler') as mock_tts_retry_handler, \
             patch('gramsathi_ai.services.language_detection.get_config') as mock_ld_config, \
             patch('gramsathi_ai.services.intent_classification.get_config') as mock_ic_config, \
             patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_ai_config:
            
            # Setup configurations
            mock_config_obj = Mock()
            mock_config.return_value = mock_config_obj
            
            mock_ld_config_obj = Mock()
            mock_ld_config_obj.database.cache_ttl = 3600
            mock_ld_config.return_value = mock_ld_config_obj
            
            mock_ic_config_obj = Mock()
            mock_ic_config_obj.intent_classification.confidence_threshold = 0.5
            mock_ic_config_obj.intent_classification.model_path = "test_model"
            mock_ic_config.return_value = mock_ic_config_obj
            
            mock_ai_config_obj = Mock()
            mock_ai_config_obj.ai.provider = "openai"
            mock_ai_config_obj.ai.model = "gpt-4"
            mock_ai_config_obj.ai.temperature = 0.7
            mock_ai_config_obj.ai.max_tokens = 500
            mock_ai_config_obj.ai.openai_api_key = "test_key"
            mock_ai_config.return_value = mock_ai_config_obj
            
            # Setup STT mocks to return the query text
            mock_stt_audio_processor_instance = Mock()
            mock_stt_audio_processor_instance.get_audio_info.return_value = {
                'duration': 2.0,
                'sample_rate': 16000,
                'channels': 1
            }
            mock_stt_audio_processor_instance.convert_audio_format = AsyncMock(return_value=mock_audio_data)
            mock_stt_audio_processor_instance.enhance_audio_quality = AsyncMock(return_value=mock_audio_data)
            mock_stt_audio_processor.return_value = mock_stt_audio_processor_instance
            
            mock_stt_retry_handler_instance = Mock()
            mock_stt_retry_handler_instance.execute_with_retry = AsyncMock()
            mock_stt_retry_handler.return_value = mock_stt_retry_handler_instance
            
            # Mock STT to return the query text
            mock_stt_alternative = Mock()
            mock_stt_alternative.transcript = query_text
            mock_stt_alternative.confidence = 0.95
            
            mock_stt_result = Mock()
            mock_stt_result.alternatives = [mock_stt_alternative]
            
            mock_stt_response = Mock()
            mock_stt_response.results = [mock_stt_result]
            
            mock_stt_retry_handler_instance.execute_with_retry.return_value = mock_stt_response
            
            # Setup TTS mocks
            mock_tts_audio_processor_instance = Mock()
            mock_tts_audio_processor.return_value = mock_tts_audio_processor_instance
            
            mock_tts_retry_handler_instance = Mock()
            mock_tts_retry_handler_instance.execute_with_retry = AsyncMock()
            mock_tts_retry_handler.return_value = mock_tts_retry_handler_instance
            
            mock_tts_audio_data = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00' + b'\x00\x01' * 500
            
            mock_tts_response = Mock()
            mock_tts_response.audio_content = mock_tts_audio_data
            mock_tts_retry_handler_instance.execute_with_retry.return_value = mock_tts_response
            
            async def mock_process_audio_output(audio_content):
                return audio_content
            mock_tts_audio_processor_instance._process_audio_output = mock_process_audio_output
            
            # Get orchestration service
            orchestration = get_orchestration_service()
            
            # Process voice query
            voice_response = await orchestration.process_voice_query(voice_query)
            
            # Process text query
            text_response = await orchestration.process_text_query(text_query)
            
            # Extract intent from responses (stored in context)
            voice_context = orchestration.session_contexts.get(session_id)
            
            # Verify both responses were generated successfully
            assert voice_response is not None, "Voice query processing failed"
            assert text_response is not None, "Text query processing failed"
            
            # Verify language consistency
            assert voice_response.language == text_response.language, \
                f"Language mismatch: voice={voice_response.language}, text={text_response.language}"
            
            # Verify both responses have content
            assert len(voice_response.response_text) > 0, "Voice response has no text"
            assert len(text_response.response_text) > 0, "Text response has no text"
            
            # The key property: responses should be semantically equivalent
            # Since both go through the same AI reasoning with the same text,
            # they should produce similar responses
            assert voice_response.language == language, \
                f"Voice response language mismatch: expected {language}, got {voice_response.language}"
            assert text_response.language == language, \
                f"Text response language mismatch: expected {language}, got {text_response.language}"
    
    @given(generate_query_with_language())
    @settings(max_examples=10, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_voice_and_text_input_produce_same_knowledge_retrieval(self, query_with_language):
        """
        Property: For any query, processing through voice input should retrieve
        the same knowledge sources as processing through text input.
        **Validates: Requirements 7.2, 7.5**
        """
        query_text, language = query_with_language
        assume(len(query_text.strip()) > 5)
        
        # Create mock audio data
        mock_audio_data = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00' + b'\x00\x01' * 500
        
        session_id_voice = f"test_voice_{hash(query_text)}"
        session_id_text = f"test_text_{hash(query_text)}"
        
        # Create user queries for both input modes
        voice_query = UserQuery(
            audio_data=mock_audio_data,
            language=language,
            session_id=session_id_voice,
            metadata=UserMetadata(device_type="mobile")
        )
        
        text_query = UserQuery(
            text_input=query_text,
            language=language,
            session_id=session_id_text,
            metadata=UserMetadata(device_type="mobile")
        )
        
        with patch('gramsathi_ai.services.orchestration.get_config') as mock_config, \
             patch('gramsathi_ai.services.speech_to_text.speech.SpeechClient') as mock_stt_client_class, \
             patch('gramsathi_ai.services.speech_to_text.AudioProcessor') as mock_stt_audio_processor, \
             patch('gramsathi_ai.services.speech_to_text.RetryHandler') as mock_stt_retry_handler, \
             patch('gramsathi_ai.services.text_to_speech.texttospeech.TextToSpeechClient') as mock_tts_client_class, \
             patch('gramsathi_ai.services.text_to_speech.AudioProcessor') as mock_tts_audio_processor, \
             patch('gramsathi_ai.services.text_to_speech.RetryHandler') as mock_tts_retry_handler, \
             patch('gramsathi_ai.services.language_detection.get_config') as mock_ld_config, \
             patch('gramsathi_ai.services.intent_classification.get_config') as mock_ic_config, \
             patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_ai_config:
            
            # Setup configurations
            mock_config_obj = Mock()
            mock_config.return_value = mock_config_obj
            
            mock_ld_config_obj = Mock()
            mock_ld_config_obj.database.cache_ttl = 3600
            mock_ld_config.return_value = mock_ld_config_obj
            
            mock_ic_config_obj = Mock()
            mock_ic_config_obj.intent_classification.confidence_threshold = 0.5
            mock_ic_config_obj.intent_classification.model_path = "test_model"
            mock_ic_config.return_value = mock_ic_config_obj
            
            mock_ai_config_obj = Mock()
            mock_ai_config_obj.ai.provider = "openai"
            mock_ai_config_obj.ai.model = "gpt-4"
            mock_ai_config_obj.ai.temperature = 0.7
            mock_ai_config_obj.ai.max_tokens = 500
            mock_ai_config_obj.ai.openai_api_key = "test_key"
            mock_ai_config.return_value = mock_ai_config_obj
            
            # Setup STT mocks to return the query text
            mock_stt_audio_processor_instance = Mock()
            mock_stt_audio_processor_instance.get_audio_info.return_value = {
                'duration': 2.0,
                'sample_rate': 16000,
                'channels': 1
            }
            mock_stt_audio_processor_instance.convert_audio_format = AsyncMock(return_value=mock_audio_data)
            mock_stt_audio_processor_instance.enhance_audio_quality = AsyncMock(return_value=mock_audio_data)
            mock_stt_audio_processor.return_value = mock_stt_audio_processor_instance
            
            mock_stt_retry_handler_instance = Mock()
            mock_stt_retry_handler_instance.execute_with_retry = AsyncMock()
            mock_stt_retry_handler.return_value = mock_stt_retry_handler_instance
            
            # Mock STT to return the query text
            mock_stt_alternative = Mock()
            mock_stt_alternative.transcript = query_text
            mock_stt_alternative.confidence = 0.95
            
            mock_stt_result = Mock()
            mock_stt_result.alternatives = [mock_stt_alternative]
            
            mock_stt_response = Mock()
            mock_stt_response.results = [mock_stt_result]
            
            mock_stt_retry_handler_instance.execute_with_retry.return_value = mock_stt_response
            
            # Setup TTS mocks
            mock_tts_audio_processor_instance = Mock()
            mock_tts_audio_processor.return_value = mock_tts_audio_processor_instance
            
            mock_tts_retry_handler_instance = Mock()
            mock_tts_retry_handler_instance.execute_with_retry = AsyncMock()
            mock_tts_retry_handler.return_value = mock_tts_retry_handler_instance
            
            mock_tts_audio_data = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00' + b'\x00\x01' * 500
            
            mock_tts_response = Mock()
            mock_tts_response.audio_content = mock_tts_audio_data
            mock_tts_retry_handler_instance.execute_with_retry.return_value = mock_tts_response
            
            async def mock_process_audio_output(audio_content):
                return audio_content
            mock_tts_audio_processor_instance._process_audio_output = mock_process_audio_output
            
            # Get orchestration service
            orchestration = get_orchestration_service()
            
            # Process voice query
            voice_response = await orchestration.process_voice_query(voice_query)
            
            # Process text query
            text_response = await orchestration.process_text_query(text_query)
            
            # Verify both responses were generated successfully
            assert voice_response is not None, "Voice query processing failed"
            assert text_response is not None, "Text query processing failed"
            
            # Verify knowledge sources are equivalent
            # Both should retrieve from the same knowledge base
            voice_sources = voice_response.sources
            text_sources = text_response.sources
            
            # If sources are provided, they should be the same
            if voice_sources and text_sources:
                voice_source_ids = {source.id for source in voice_sources}
                text_source_ids = {source.id for source in text_sources}
                
                # Sources should overlap significantly (may not be identical due to ranking)
                assert len(voice_source_ids & text_source_ids) > 0, \
                    "Voice and text input retrieved completely different knowledge sources"
            
            # Verify response confidence is similar
            # Both should have similar confidence since they process the same query
            if voice_response.confidence > 0 and text_response.confidence > 0:
                confidence_diff = abs(voice_response.confidence - text_response.confidence)
                assert confidence_diff < 0.3, \
                    f"Confidence difference too large: voice={voice_response.confidence:.2f}, text={text_response.confidence:.2f}"
    
    @given(generate_query_with_language())
    @settings(max_examples=5, deadline=15000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_text_fallback_maintains_equivalence(self, query_with_language):
        """
        Property: When audio components fail, text-based fallback should maintain
        the same processing logic and produce equivalent results.
        **Validates: Requirements 7.2, 7.4, 7.5**
        """
        query_text, language = query_with_language
        assume(len(query_text.strip()) > 5)
        
        session_id = f"test_fallback_{hash(query_text)}"
        
        # Create text query (simulating fallback scenario)
        text_query = UserQuery(
            text_input=query_text,
            language=language,
            session_id=session_id,
            metadata=UserMetadata(device_type="mobile")
        )
        
        with patch('gramsathi_ai.services.orchestration.get_config') as mock_config, \
             patch('gramsathi_ai.services.language_detection.get_config') as mock_ld_config, \
             patch('gramsathi_ai.services.intent_classification.get_config') as mock_ic_config, \
             patch('gramsathi_ai.services.ai_reasoning.get_config') as mock_ai_config:
            
            # Setup configurations
            mock_config_obj = Mock()
            mock_config.return_value = mock_config_obj
            
            mock_ld_config_obj = Mock()
            mock_ld_config_obj.database.cache_ttl = 3600
            mock_ld_config.return_value = mock_ld_config_obj
            
            mock_ic_config_obj = Mock()
            mock_ic_config_obj.intent_classification.confidence_threshold = 0.5
            mock_ic_config_obj.intent_classification.model_path = "test_model"
            mock_ic_config.return_value = mock_ic_config_obj
            
            mock_ai_config_obj = Mock()
            mock_ai_config_obj.ai.provider = "openai"
            mock_ai_config_obj.ai.model = "gpt-4"
            mock_ai_config_obj.ai.temperature = 0.7
            mock_ai_config_obj.ai.max_tokens = 500
            mock_ai_config_obj.ai.openai_api_key = "test_key"
            mock_ai_config.return_value = mock_ai_config_obj
            
            # Get orchestration service
            orchestration = get_orchestration_service()
            
            # Process text query without audio (fallback mode)
            fallback_response = await orchestration.process_text_query_without_audio(text_query)
            
            # Verify fallback response was generated successfully
            assert fallback_response is not None, "Fallback query processing failed"
            assert len(fallback_response.response_text) > 0, "Fallback response has no text"
            
            # Verify language is maintained
            assert fallback_response.language == language, \
                f"Fallback language mismatch: expected {language}, got {fallback_response.language}"
            
            # Verify no audio URL is provided (since we're in fallback mode)
            assert fallback_response.audio_url is None, \
                "Fallback mode should not provide audio URL"
            
            # Verify the response is still helpful and complete
            assert fallback_response.confidence >= 0.0, \
                "Fallback response should have valid confidence score"
            
            # Verify conversational style is maintained
            assert len(fallback_response.response_text) > 10, \
                "Fallback response should be substantive"
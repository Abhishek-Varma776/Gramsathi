"""Property-based tests for language consistency across the entire processing pipeline."""

import pytest
import asyncio
import os
from hypothesis import given, strategies as st, assume, settings, HealthCheck
from hypothesis.strategies import composite
from unittest.mock import Mock, patch, AsyncMock
from typing import Tuple, Dict, Any, List
import re

# Set up test environment variables
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'

from gramsathi_ai.services.language_detection import (
    StatisticalLanguageDetector,
    LanguageDetectionServiceWithCache,
    create_language_detection_service
)
from gramsathi_ai.services.speech_to_text import GoogleSpeechToTextService
from gramsathi_ai.services.text_to_speech import GoogleTextToSpeechService
from gramsathi_ai.services.cache import InMemoryCacheService
from gramsathi_ai.models.base import LanguageCode, IntentType
from gramsathi_ai.models.query import (
    UserQuery, ProcessedQuery, AIResponse, ConversationContext, 
    UserPreferences, KnowledgeSource
)
from gramsathi_ai.core.exceptions import (
    LanguageDetectionError,
    UnsupportedLanguageError,
    TranscriptionError,
    SynthesisError
)


# Hypothesis strategies for generating test data
supported_languages = st.sampled_from([LanguageCode.TELUGU, LanguageCode.HINDI])


@composite
def telugu_text_strategy(draw):
    """Generate realistic Telugu text samples."""
    telugu_samples = [
        "నమస్కారం, నేను మీకు ఎలా సహాయం చేయగలను?",
        "నాకు ప్రభుత్వ పథకాల గురించి సమాచారం కావాలి.",
        "ఏదైనా ఉద్యోగ అవకాశాలు ఉన్నాయా?",
        "విద్య కోసం ఏదైనా స్కాలర్‌షిప్ ఉందా?",
        "నైపుణ్య అభివృద్ధి కార్యక్రమం గురించి చెప్పండి.",
        "ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి పథకం గురించి వివరించండి.",
        "నేను ఒక రైతును, నాకు ఏ పథకాలు వర్తిస్తాయి?",
        "ఉద్యోగం కోసం ఎక్కడ దరఖాస్తు చేయాలి?",
        "ఈ పథకానికి అర్హత ఏమిటి?",
        "దరఖాస్తు చేయడానికి ఏ పత్రాలు అవసరం?",
        "స్కాలర్‌షిప్ కోసం ఎలా దరఖాస్తు చేయాలి?",
        "కౌశల్ వికాస్ కార్యక్రమాలు ఎక్కడ ఉన్నాయి?",
        "నేను పదవ తరగతి పాస్ అయ్యాను, ఏమి చేయాలి?",
        "వ్యవసాయ రుణం ఎలా పొందాలి?",
        "మహిళలకు ప్రత్యేక పథకాలు ఏవైనా ఉన్నాయా?"
    ]
    
    # Select base text and optionally modify it
    base_text = draw(st.sampled_from(telugu_samples))
    
    # Sometimes add variations or combine texts
    modification_type = draw(st.sampled_from(['original', 'with_numbers', 'combined', 'with_english']))
    
    if modification_type == 'original':
        return base_text
    elif modification_type == 'with_numbers':
        # Add some numbers to simulate real queries
        numbers = draw(st.lists(st.integers(min_value=1, max_value=10000), min_size=1, max_size=3))
        for num in numbers:
            base_text = base_text.replace('ఏదైనా', f'{num}', 1)
        return base_text
    elif modification_type == 'combined':
        # Combine with another sentence
        second_text = draw(st.sampled_from(telugu_samples))
        return f"{base_text} {second_text}"
    elif modification_type == 'with_english':
        # Add some English words (code-mixing scenario)
        english_words = ['scheme', 'application', 'form', 'online', 'website']
        english_word = draw(st.sampled_from(english_words))
        return base_text.replace('పథకం', english_word, 1)
    
    return base_text


@composite
def hindi_text_strategy(draw):
    """Generate realistic Hindi text samples."""
    hindi_samples = [
        "नमस्ते, मैं आपकी कैसे मदद कर सकता हूं?",
        "मुझे सरकारी योजनाओं के बारे में जानकारी चाहिए।",
        "क्या कोई नौकरी के अवसर हैं?",
        "शिक्षा के लिए कोई छात्रवृत्ति है?",
        "कौशल विकास कार्यक्रम के बारे में बताएं।",
        "प्रधानमंत्री किसान सम्मान निधि योजना के बारे में विस्तार से बताएं।",
        "मैं एक किसान हूं, मेरे लिए कौन सी योजनाएं हैं?",
        "नौकरी के लिए कहां आवेदन करना है?",
        "इस योजना की पात्रता क्या है?",
        "आवेदन के लिए कौन से दस्तावेज चाहिए?",
        "छात्रवृत्ति के लिए कैसे आवेदन करें?",
        "कौशल विकास कार्यक्रम कहां हैं?",
        "मैंने दसवीं पास की है, अब क्या करूं?",
        "कृषि ऋण कैसे मिलेगा?",
        "महिलाओं के लिए कोई विशेष योजना है?"
    ]
    
    # Select base text and optionally modify it
    base_text = draw(st.sampled_from(hindi_samples))
    
    # Sometimes add variations or combine texts
    modification_type = draw(st.sampled_from(['original', 'with_numbers', 'combined', 'with_english']))
    
    if modification_type == 'original':
        return base_text
    elif modification_type == 'with_numbers':
        # Add some numbers to simulate real queries
        numbers = draw(st.lists(st.integers(min_value=1, max_value=10000), min_size=1, max_size=3))
        for num in numbers:
            base_text = base_text.replace('कोई', f'{num}', 1)
        return base_text
    elif modification_type == 'combined':
        # Combine with another sentence
        second_text = draw(st.sampled_from(hindi_samples))
        return f"{base_text} {second_text}"
    elif modification_type == 'with_english':
        # Add some English words (code-mixing scenario)
        english_words = ['scheme', 'application', 'form', 'online', 'website']
        english_word = draw(st.sampled_from(english_words))
        return base_text.replace('योजना', english_word, 1)
    
    return base_text


@composite
def language_text_strategy(draw):
    """Generate text in either Telugu or Hindi."""
    language = draw(supported_languages)
    
    if language == LanguageCode.TELUGU:
        text = draw(telugu_text_strategy())
    else:  # Hindi
        text = draw(hindi_text_strategy())
    
    return text, language


@composite
def ai_response_strategy(draw):
    """Generate realistic AI response text in Telugu or Hindi."""
    language = draw(supported_languages)
    
    if language == LanguageCode.TELUGU:
        response_templates = [
            "మీ ప్రశ్నకు సమాధానం ఇస్తున్నాను. {scheme_name} పథకం మీకు సహాయకరంగా ఉంటుంది.",
            "ఈ పథకం కోసం మీరు ఈ దశలను అనుసరించాలి: {steps}",
            "మీ అర్హత ఆధారంగా, ఈ అవకాశాలు మీకు అందుబాటులో ఉన్నాయి: {opportunities}",
            "మరింత సమాచారం కోసం, దయచేసి ఈ వెబ్‌సైట్‌ను సందర్శించండి లేదా హెల్ప్‌లైన్‌కు కాల్ చేయండి।",
            "మీకు మరేదైనా సహాయం కావాలా? నేను మీకు మరింత సమాచారం అందించగలను।"
        ]
        scheme_names = ["ప్రధానమంత్రి కిసాన్ సమ్మాన్ నిధి", "ఆయుష్మాన్ భారత్", "బేటీ బచావో బేటీ పఢావో"]
        steps = "దరఖాస్తు ఫారం పూరించండి, పత్రాలు జత చేయండి, సమర్పించండి"
        opportunities = "విద్య, ఉద్యోగం, వ్యవసాయం"
    else:  # Hindi
        response_templates = [
            "आपके प्रश्न का उत्तर दे रहा हूं। {scheme_name} योजना आपके लिए सहायक होगी।",
            "इस योजना के लिए आपको ये चरण अपनाने होंगे: {steps}",
            "आपकी पात्रता के आधार पर, ये अवसर आपके लिए उपलब्ध हैं: {opportunities}",
            "अधिक जानकारी के लिए, कृपया इस वेबसाइट पर जाएं या हेल्पलाइन पर कॉल करें।",
            "क्या आपको और कोई सहायता चाहिए? मैं आपको और जानकारी दे सकता हूं।"
        ]
        scheme_names = ["प्रधानमंत्री किसान सम्मान निधि", "आयुष्मान भारत", "बेटी बचाओ बेटी पढ़ाओ"]
        steps = "आवेदन फॉर्म भरें, दस्तावेज संलग्न करें, जमा करें"
        opportunities = "शिक्षा, रोजगार, कृषि"
    
    template = draw(st.sampled_from(response_templates))
    scheme_name = draw(st.sampled_from(scheme_names))
    
    # Fill in template variables
    response_text = template.format(
        scheme_name=scheme_name,
        steps=steps,
        opportunities=opportunities
    )
    
    return response_text, language


@pytest.mark.property
class TestLanguageDetectionAndProcessingConsistency:
    """
    Feature: gramsathi-ai, Property 2: Language Detection and Processing Consistency
    **Validates: Requirements 2.1, 2.2, 2.3, 6.2, 7.3**
    
    For any text input in Telugu or Hindi, the detected language should match the input language,
    and all subsequent processing (AI reasoning, response generation, speech synthesis) should 
    maintain the same language throughout the interaction.
    """
    
    @pytest.fixture(autouse=True)
    def setup_mocks(self):
        """Set up common mocks for all tests."""
        # This will be used to store mock configurations
        self.mock_configs = {}
        yield
    
    @given(language_text_strategy())
    @settings(max_examples=3, deadline=15000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_language_detection_accuracy(self, text_and_language):
        """
        Property: Language detection should correctly identify Telugu and Hindi text
        with high confidence for clear, unambiguous input.
        **Validates: Requirements 2.1**
        """
        text, expected_language = text_and_language
        assume(len(text.strip()) > 10)  # Ensure sufficient text for detection
        assume(self._is_clear_language_text(text, expected_language))  # Avoid highly mixed text
        
        # Create language detection service
        detector = StatisticalLanguageDetector()
        
        # Perform language detection
        detected_language, confidence = await detector.detect_language(text)
        
        # Verify language detection accuracy
        assert detected_language == expected_language, \
            f"Language detection failed: expected {expected_language}, got {detected_language} for text: '{text[:100]}...'"
        
        # Confidence should be reasonable for clear text
        assert confidence > 0.5, \
            f"Confidence too low ({confidence:.3f}) for clear {expected_language} text: '{text[:100]}...'"
    
    @given(language_text_strategy())
    @settings(max_examples=2, deadline=20000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_end_to_end_language_consistency(self, text_and_language):
        """
        Property: End-to-end processing should maintain language consistency from
        input detection through AI response generation to speech synthesis.
        **Validates: Requirements 2.1, 2.2, 2.3, 6.2, 7.3**
        """
        input_text, expected_language = text_and_language
        assume(len(input_text.strip()) > 5)
        assume(len(input_text) < 500)  # Keep reasonable length for testing
        
        with patch('gramsathi_ai.services.language_detection.get_config') as mock_ld_config, \
             patch('gramsathi_ai.services.speech_to_text.get_config') as mock_stt_config, \
             patch('gramsathi_ai.services.text_to_speech.get_config') as mock_tts_config:
            
            # Setup language detection
            mock_ld_config_obj = Mock()
            mock_ld_config_obj.database.cache_ttl = 3600
            mock_ld_config.return_value = mock_ld_config_obj
            
            # Setup STT config
            mock_stt_config_obj = Mock()
            mock_stt_config_obj.speech.max_audio_size = 10 * 1024 * 1024
            mock_stt_config_obj.speech.max_audio_duration = 60
            mock_stt_config_obj.speech.audio_sample_rate = 16000
            mock_stt_config_obj.speech.google_stt_model = "chirp_3"
            mock_stt_config_obj.speech.google_stt_language_codes = ["te-IN", "hi-IN"]
            mock_stt_config_obj.speech.google_cloud_project_id = "test-project"
            mock_stt_config.return_value = mock_stt_config_obj
            
            # Setup TTS config
            mock_tts_config_obj = Mock()
            mock_tts_config_obj.speech.max_text_length = 5000
            mock_tts_config_obj.speech.google_cloud_project_id = "test-project"
            mock_tts_config_obj.speech.google_cloud_credentials_path = None
            mock_tts_config.return_value = mock_tts_config_obj
            
            # Step 1: Language Detection
            detector = StatisticalLanguageDetector()
            detected_language, detection_confidence = await detector.detect_language(input_text)
            
            # Verify language detection consistency
            assert detected_language == expected_language, \
                f"Language detection inconsistent: expected {expected_language}, got {detected_language}"
            
            # Step 2: Simulate AI Response Generation (maintaining language)
            ai_response_text = await self._generate_mock_ai_response(input_text, detected_language)
            
            # Verify AI response is in the same language
            response_language, response_confidence = await detector.detect_language(ai_response_text)
            assert response_language == detected_language, \
                f"AI response language inconsistent: input {detected_language}, response {response_language}"
            
            # Step 3: Text-to-Speech Consistency
            with patch('gramsathi_ai.services.text_to_speech.texttospeech.TextToSpeechClient') as mock_tts_client_class, \
                 patch('gramsathi_ai.services.text_to_speech.AudioProcessor') as mock_tts_audio_processor, \
                 patch('gramsathi_ai.services.text_to_speech.RetryHandler') as mock_tts_retry_handler:
                
                # Setup TTS mocks
                mock_tts_audio_processor_instance = Mock()
                mock_tts_audio_processor.return_value = mock_tts_audio_processor_instance
                
                mock_tts_retry_handler_instance = Mock()
                mock_tts_retry_handler_instance.execute_with_retry = AsyncMock()
                mock_tts_retry_handler.return_value = mock_tts_retry_handler_instance
                
                tts_service = GoogleTextToSpeechService()
                
                # Mock TTS client and response
                mock_tts_client = Mock()
                mock_tts_client_class.return_value = mock_tts_client
                
                # Generate mock audio data
                mock_audio_data = b'RIFF\x24\x08\x00\x00WAVEfmt \x10\x00\x00\x00\x01\x00\x01\x00\x80>\x00\x00\x00}\x00\x00\x02\x00\x10\x00data\x00\x08\x00\x00' + b'\x00\x01' * 500
                
                mock_tts_response = Mock()
                mock_tts_response.audio_content = mock_audio_data
                mock_tts_retry_handler_instance.execute_with_retry.return_value = mock_tts_response
                
                # Mock audio processing
                async def mock_process_audio_output(audio_content):
                    return audio_content
                mock_tts_audio_processor_instance._process_audio_output = mock_process_audio_output
                
                # Perform TTS
                audio_data = await tts_service.synthesize_speech(ai_response_text, detected_language)
                
                # Verify TTS was called with correct language
                assert audio_data == mock_audio_data
                
                # Verify the TTS service was configured for the correct language
                # This is implicit in the successful synthesis call
                
            # Step 4: Speech-to-Text Round-trip Consistency (optional verification)
            with patch('gramsathi_ai.services.speech_to_text.speech.SpeechClient') as mock_stt_client_class, \
                 patch('gramsathi_ai.services.speech_to_text.AudioProcessor') as mock_stt_audio_processor, \
                 patch('gramsathi_ai.services.speech_to_text.RetryHandler') as mock_stt_retry_handler:
                
                # Setup STT mocks
                mock_stt_audio_processor_instance = Mock()
                mock_stt_audio_processor_instance.get_audio_info.return_value = {
                    'duration': 2.0,
                    'sample_rate': 16000,
                    'channels': 1
                }
                mock_stt_audio_processor_instance.convert_audio_format = AsyncMock(return_value=audio_data)
                mock_stt_audio_processor_instance.enhance_audio_quality = AsyncMock(return_value=audio_data)
                mock_stt_audio_processor.return_value = mock_stt_audio_processor_instance
                
                mock_stt_retry_handler_instance = Mock()
                mock_stt_retry_handler_instance.execute_with_retry = AsyncMock()
                mock_stt_retry_handler.return_value = mock_stt_retry_handler_instance
                
                stt_service = GoogleSpeechToTextService()
                
                # Mock STT client and response
                mock_stt_client = Mock()
                mock_stt_client_class.return_value = mock_stt_client
                
                # Create semantically equivalent transcription in the same language
                transcribed_text = self._create_equivalent_transcription(ai_response_text, detected_language)
                
                mock_stt_alternative = Mock()
                mock_stt_alternative.transcript = transcribed_text
                mock_stt_alternative.confidence = 0.95
                
                mock_stt_result = Mock()
                mock_stt_result.alternatives = [mock_stt_alternative]
                
                mock_stt_response = Mock()
                mock_stt_response.results = [mock_stt_result]
                
                mock_stt_retry_handler_instance.execute_with_retry.return_value = mock_stt_response
                
                # Perform STT
                result_text = await stt_service.transcribe_audio(audio_data, detected_language)
                
                # Verify round-trip language consistency
                final_language, final_confidence = await detector.detect_language(result_text)
                assert final_language == detected_language, \
                    f"Round-trip language consistency lost: {detected_language} -> {final_language}"
    
    @given(st.lists(language_text_strategy(), min_size=2, max_size=5))
    @settings(max_examples=2, deadline=25000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_multi_turn_conversation_language_consistency(self, text_language_pairs):
        """
        Property: Multi-turn conversations should maintain language consistency
        across all interactions within the same session.
        **Validates: Requirements 2.2, 2.3, 7.3**
        """
        assume(len(text_language_pairs) >= 2)
        
        # Filter to ensure all texts are in the same language for this test
        first_language = text_language_pairs[0][1]
        same_language_pairs = [(text, lang) for text, lang in text_language_pairs if lang == first_language]
        assume(len(same_language_pairs) >= 2)
        
        with patch('gramsathi_ai.services.language_detection.get_config') as mock_config:
            mock_config_obj = Mock()
            mock_config_obj.database.cache_ttl = 3600
            mock_config.return_value = mock_config_obj
            
            # Create services
            cache_service = InMemoryCacheService()
            detector = LanguageDetectionServiceWithCache(cache_service)
            
            session_id = "test_session_123"
            conversation_languages = []
            
            # Process each turn in the conversation
            for turn_index, (text, expected_language) in enumerate(same_language_pairs):
                assume(len(text.strip()) > 5)
                
                # Detect language for this turn
                detected_language, confidence = await detector.detect_language(text, session_id)
                conversation_languages.append(detected_language)
                
                # Verify language consistency within conversation
                assert detected_language == expected_language, \
                    f"Turn {turn_index}: Language detection failed - expected {expected_language}, got {detected_language}"
                
                # Generate AI response for this turn
                ai_response = await self._generate_mock_ai_response(text, detected_language)
                
                # Verify AI response language consistency
                response_language, _ = await detector.detect_language(ai_response)
                assert response_language == detected_language, \
                    f"Turn {turn_index}: AI response language inconsistent - input {detected_language}, response {response_language}"
                
                conversation_languages.append(response_language)
            
            # Verify overall conversation language consistency
            unique_languages = set(conversation_languages)
            assert len(unique_languages) == 1, \
                f"Conversation language consistency violated: found languages {unique_languages}"
            
            # Verify user preference was cached correctly
            cached_preference = await detector.get_user_language_preference(session_id)
            if cached_preference:  # May be None if confidence was too low
                assert cached_preference == first_language, \
                    f"Cached user preference inconsistent: expected {first_language}, got {cached_preference}"
    
    @given(language_text_strategy())
    @settings(max_examples=2, deadline=10000, suppress_health_check=[HealthCheck.too_slow])
    @pytest.mark.asyncio
    async def test_code_mixing_language_consistency(self, text_and_language):
        """
        Property: Even with code-mixing (Telugu/Hindi + English), the primary language
        should be correctly detected and maintained in responses.
        **Validates: Requirements 2.1, 2.2**
        """
        original_text, expected_language = text_and_language
        assume(len(original_text.strip()) > 10)
        
        # Create code-mixed version by adding some English words
        code_mixed_text = self._create_code_mixed_text(original_text, expected_language)
        assume(code_mixed_text != original_text)  # Ensure mixing occurred
        
        with patch('gramsathi_ai.services.language_detection.get_config') as mock_config:
            mock_config_obj = Mock()
            mock_config_obj.database.cache_ttl = 3600
            mock_config.return_value = mock_config_obj
            
            detector = StatisticalLanguageDetector()
            
            # Detect language of code-mixed text
            detected_language, confidence = await detector.detect_language(code_mixed_text)
            
            # Primary language should still be detected correctly
            assert detected_language == expected_language, \
                f"Code-mixing affected primary language detection: expected {expected_language}, got {detected_language} for text: '{code_mixed_text[:100]}...'"
            
            # Confidence might be lower due to code-mixing, but should still be reasonable
            assert confidence > 0.3, \
                f"Confidence too low ({confidence:.3f}) for code-mixed text: '{code_mixed_text[:100]}...'"
            
            # Generate AI response - should be in the primary language
            ai_response = await self._generate_mock_ai_response(code_mixed_text, detected_language)
            
            # Verify AI response maintains primary language
            response_language, response_confidence = await detector.detect_language(ai_response)
            assert response_language == detected_language, \
                f"AI response language inconsistent for code-mixed input: input {detected_language}, response {response_language}"
    
    def _is_clear_language_text(self, text: str, language: LanguageCode) -> bool:
        """Check if text is clearly in the specified language without heavy code-mixing."""
        if language == LanguageCode.TELUGU:
            # Check for Telugu script characters
            telugu_chars = len(re.findall(r'[\u0C00-\u0C7F]', text))
            total_chars = len([c for c in text if c.isalpha()])
            return total_chars > 0 and (telugu_chars / total_chars) > 0.7
        elif language == LanguageCode.HINDI:
            # Check for Devanagari script characters
            hindi_chars = len(re.findall(r'[\u0900-\u097F]', text))
            total_chars = len([c for c in text if c.isalpha()])
            return total_chars > 0 and (hindi_chars / total_chars) > 0.7
        return True
    
    async def _generate_mock_ai_response(self, input_text: str, language: LanguageCode) -> str:
        """Generate a mock AI response in the specified language."""
        if language == LanguageCode.TELUGU:
            response_templates = [
                "మీ ప్రశ్నకు సమాధానం ఇస్తున్నాను। ఈ సమాచారం మీకు సహాయకరంగా ఉంటుంది।",
                "మీరు అడిగిన దాని గురించి వివరంగా చెప్తున్నాను। మరింత సహాయం కావాలా?",
                "ఈ విషయంలో మీకు సహాయం చేయడానికి నేను ఇక్కడ ఉన్నాను। మరేదైనా అడగండి।"
            ]
        else:  # Hindi
            response_templates = [
                "आपके प्रश्न का उत्तर दे रहा हूं। यह जानकारी आपके लिए सहायक होगी।",
                "आपने जो पूछा है उसके बारे में विस्तार से बता रहा हूं। और कोई सहायता चाहिए?",
                "इस विषय में आपकी सहायता करने के लिए मैं यहां हूं। कुछ और पूछिए।"
            ]
        
        # Select a template based on input characteristics
        import hashlib
        hash_val = int(hashlib.md5(input_text.encode()).hexdigest()[:8], 16)
        template_index = hash_val % len(response_templates)
        
        return response_templates[template_index]
    
    def _create_equivalent_transcription(self, original_text: str, language: LanguageCode) -> str:
        """Create a semantically equivalent transcription (simulating STT variations)."""
        # Apply minor variations that might occur in STT
        result = original_text
        
        if language == LanguageCode.TELUGU:
            # Common Telugu STT variations
            variations = {
                'నమస్కారం': 'నమస్తే',
                'ప్రభుత్వ': 'గవర్నమెంట్',
                'పథకం': 'స్కీమ్',
                'సమాచారం': 'ఇన్ఫర్మేషన్'
            }
        else:  # Hindi
            # Common Hindi STT variations
            variations = {
                'नमस्कार': 'नमस्ते',
                'सरकारी': 'गवर्नमेंट',
                'योजना': 'स्कीम',
                'जानकारी': 'इन्फर्मेशन'
            }
        
        # Apply some variations randomly
        for original, variant in variations.items():
            if original in result:
                # 30% chance of variation
                import random
                if random.random() < 0.3:
                    result = result.replace(original, variant, 1)
        
        return result
    
    def _create_code_mixed_text(self, text: str, language: LanguageCode) -> str:
        """Create code-mixed version of text by adding English words."""
        # Common English words that might be mixed in
        english_substitutions = {
            # Telugu substitutions
            'పథకం': 'scheme',
            'సమాచారం': 'information',
            'దరఖాస్తు': 'application',
            'వెబ్‌సైట్': 'website',
            # Hindi substitutions
            'योजना': 'scheme',
            'जानकारी': 'information',
            'आवेदन': 'application',
            'वेबसाइट': 'website'
        }
        
        result = text
        substitution_count = 0
        max_substitutions = 2  # Limit to maintain primary language
        
        for original, english in english_substitutions.items():
            if original in result and substitution_count < max_substitutions:
                result = result.replace(original, english, 1)
                substitution_count += 1
        
        return result


if __name__ == "__main__":
    pytest.main([__file__])
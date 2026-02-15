"""Language detection service implementations with statistical detection and caching."""

import asyncio
import logging
import re
from typing import Dict, List, Optional, Tuple, Set
from collections import Counter, defaultdict
import json
import hashlib

from ..core.interfaces import LanguageDetectionService, CacheService
from ..core.config import get_config
from ..core.exceptions import (
    LanguageDetectionError,
    UnsupportedLanguageError,
    CacheError,
    ConfigurationError
)
from ..models.base import LanguageCode
from ..utils.retry import RetryHandler, SPEECH_SERVICE_RETRY_CONFIG


logger = logging.getLogger(__name__)


class StatisticalLanguageDetector(LanguageDetectionService):
    """Statistical language detection using character n-grams and linguistic patterns."""
    
    def __init__(self, cache_service: Optional[CacheService] = None):
        self.config = get_config()
        self.cache_service = cache_service
        self.retry_handler = RetryHandler()
        self._supported_languages = [LanguageCode.TELUGU, LanguageCode.HINDI]
        
        # Character frequency patterns for Indian languages
        self._language_patterns = self._initialize_language_patterns()
        
        # Common words and phrases for each language
        self._language_keywords = self._initialize_language_keywords()
        
        # Script detection patterns
        self._script_patterns = self._initialize_script_patterns()
        
        # Code-mixing detection patterns
        self._code_mixing_patterns = self._initialize_code_mixing_patterns()
        
        logger.info("Statistical language detector initialized")
    
    def _initialize_language_patterns(self) -> Dict[LanguageCode, Dict[str, float]]:
        """Initialize character n-gram patterns for each language."""
        return {
            LanguageCode.TELUGU: {
                # Telugu character frequency patterns (2-grams and 3-grams)
                'అ': 0.12, 'ా': 0.08, 'ి': 0.09, 'ీ': 0.06, 'ు': 0.07, 'ూ': 0.04,
                'ె': 0.05, 'ే': 0.04, 'ొ': 0.03, 'ో': 0.05, 'ం': 0.08, 'ః': 0.02,
                'క': 0.06, 'గ': 0.04, 'చ': 0.03, 'జ': 0.03, 'ట': 0.04, 'డ': 0.03,
                'త': 0.07, 'ద': 0.05, 'న': 0.08, 'ప': 0.05, 'బ': 0.03, 'మ': 0.06,
                'య': 0.04, 'ర': 0.09, 'ల': 0.07, 'వ': 0.05, 'శ': 0.02, 'ష': 0.02,
                'స': 0.06, 'హ': 0.03, 'ళ': 0.02, 'క్ష': 0.01, 'జ్ఞ': 0.01,
                # Common Telugu bigrams
                'ని': 0.04, 'లు': 0.03, 'కు': 0.03, 'రు': 0.03, 'మి': 0.02,
                'తి': 0.02, 'వు': 0.02, 'లో': 0.02, 'కి': 0.02, 'రి': 0.02
            },
            LanguageCode.HINDI: {
                # Hindi character frequency patterns (Devanagari)
                'अ': 0.10, 'आ': 0.06, 'इ': 0.07, 'ई': 0.04, 'उ': 0.05, 'ऊ': 0.02,
                'ए': 0.04, 'ऐ': 0.01, 'ओ': 0.03, 'औ': 0.01, 'ं': 0.08, 'ः': 0.01,
                'क': 0.06, 'ख': 0.02, 'ग': 0.04, 'घ': 0.01, 'च': 0.03, 'छ': 0.01,
                'ज': 0.04, 'झ': 0.01, 'ट': 0.02, 'ठ': 0.01, 'ड': 0.02, 'ढ': 0.01,
                'त': 0.08, 'थ': 0.02, 'द': 0.05, 'ध': 0.02, 'न': 0.09, 'प': 0.04,
                'फ': 0.02, 'ब': 0.03, 'भ': 0.02, 'म': 0.06, 'य': 0.04, 'र': 0.10,
                'ल': 0.06, 'व': 0.04, 'श': 0.03, 'ष': 0.02, 'स': 0.07, 'ह': 0.05,
                # Common Hindi bigrams
                'ने': 0.04, 'के': 0.04, 'से': 0.03, 'में': 0.03, 'को': 0.03,
                'है': 0.03, 'का': 0.03, 'की': 0.02, 'पर': 0.02, 'और': 0.02
            }
        }
    
    def _initialize_language_keywords(self) -> Dict[LanguageCode, Set[str]]:
        """Initialize common keywords for each language."""
        return {
            LanguageCode.TELUGU: {
                # Common Telugu words
                'అది', 'ఇది', 'ఆ', 'ఈ', 'అవి', 'ఇవి', 'నేను', 'నువ్వు', 'అతను', 'ఆమె',
                'మేము', 'మీరు', 'వారు', 'ఉంది', 'లేదు', 'అవును', 'కాదు', 'ఎక్కడ', 'ఎప్పుడు',
                'ఎలా', 'ఎందుకు', 'ఏమిటి', 'ఎవరు', 'చేయండి', 'వచ్చింది', 'వెళ్ళింది', 'ఇవ్వండి',
                'తీసుకోండి', 'చూడండి', 'వినండి', 'చెప్పండి', 'రండి', 'వెళ్ళండి', 'కూర్చోండి',
                'నిలబడండి', 'తినండి', 'త్రాగండి', 'పని', 'ఇల్లు', 'పాఠశాల', 'ఆసుపత్రి',
                'మార్కెట్', 'రైలు', 'బస్సు', 'కారు', 'బైక్', 'విమానం', 'పుస్తకం', 'కాగితం',
                'పెన్ను', 'కంప్యూటర్', 'ఫోన్', 'టీవీ', 'రేడియో', 'వార్తలు', 'సినిమా', 'పాట',
                'ఆట', 'క్రీడ', 'చదువు', 'పరీక్ష', 'ఉద్యోగం', 'డబ్బు', 'రూపాయలు', 'పైసలు'
            },
            LanguageCode.HINDI: {
                # Common Hindi words
                'यह', 'वह', 'ये', 'वे', 'मैं', 'तू', 'तुम', 'आप', 'वो', 'हम', 'हमारा', 'तुम्हारा',
                'उसका', 'उसकी', 'इसका', 'इसकी', 'है', 'हैं', 'था', 'थी', 'थे', 'होगा', 'होगी',
                'होंगे', 'करना', 'करता', 'करती', 'करते', 'किया', 'कर', 'करो', 'करें', 'जाना',
                'जाता', 'जाती', 'जाते', 'गया', 'गई', 'गए', 'जा', 'जाओ', 'जाएं', 'आना', 'आता',
                'आती', 'आते', 'आया', 'आई', 'आए', 'आ', 'आओ', 'आएं', 'देना', 'देता', 'देती',
                'देते', 'दिया', 'दी', 'दिए', 'दे', 'दो', 'दें', 'लेना', 'लेता', 'लेती', 'लेते',
                'लिया', 'ली', 'लिए', 'ले', 'लो', 'लें', 'कहना', 'कहता', 'कहती', 'कहते', 'कहा',
                'कही', 'कहे', 'कह', 'कहो', 'कहें', 'देखना', 'देखता', 'देखती', 'देखते', 'देखा',
                'देखी', 'देखे', 'देख', 'देखो', 'देखें', 'सुनना', 'सुनता', 'सुनती', 'सुनते',
                'सुना', 'सुनी', 'सुने', 'सुन', 'सुनो', 'सुनें', 'खाना', 'खाता', 'खाती', 'खाते',
                'खाया', 'खाई', 'खाए', 'खा', 'खाओ', 'खाएं', 'पीना', 'पीता', 'पीती', 'पीते',
                'पिया', 'पी', 'पिए', 'पी', 'पियो', 'पिएं', 'काम', 'घर', 'स्कूल', 'अस्पताल',
                'बाजार', 'ट्रेन', 'बस', 'कार', 'बाइक', 'हवाई जहाज', 'किताब', 'कागज', 'पेन',
                'कंप्यूटर', 'फोन', 'टीवी', 'रेडियो', 'समाचार', 'फिल्म', 'गाना', 'खेल', 'पढ़ाई',
                'परीक्षा', 'नौकरी', 'पैसा', 'रुपया', 'पैसे'
            }
        }
    
    def _initialize_script_patterns(self) -> Dict[LanguageCode, Dict[str, str]]:
        """Initialize Unicode script patterns for each language."""
        return {
            LanguageCode.TELUGU: {
                'script_range': r'[\u0C00-\u0C7F]',  # Telugu Unicode range
                'vowels': r'[\u0C05-\u0C14\u0C3E-\u0C4C]',
                'consonants': r'[\u0C15-\u0C39\u0C58-\u0C5A]',
                'digits': r'[\u0C66-\u0C6F]'
            },
            LanguageCode.HINDI: {
                'script_range': r'[\u0900-\u097F]',  # Devanagari Unicode range
                'vowels': r'[\u0905-\u0914\u093E-\u094C]',
                'consonants': r'[\u0915-\u0939\u0958-\u095F]',
                'digits': r'[\u0966-\u096F]'
            }
        }
    
    def _initialize_code_mixing_patterns(self) -> Dict[str, float]:
        """Initialize patterns for detecting code-mixing scenarios."""
        return {
            # English words commonly mixed with Indian languages
            'english_words': 0.3,  # Weight for English word detection
            'numbers': 0.2,        # Weight for number detection
            'punctuation': 0.1,    # Weight for punctuation patterns
            'mixed_script': 0.4    # Weight for mixed script detection
        }
    
    def get_supported_languages(self) -> List[LanguageCode]:
        """Get list of supported languages."""
        return self._supported_languages.copy()
    
    async def detect_language(self, text: str) -> Tuple[LanguageCode, float]:
        """
        Detect language of input text using statistical analysis.
        
        Args:
            text: Input text to analyze
            
        Returns:
            Tuple of (detected_language, confidence_score)
            
        Raises:
            LanguageDetectionError: If detection fails
        """
        try:
            if not text or not text.strip():
                raise LanguageDetectionError("Input text cannot be empty")
            
            cleaned_text = self._preprocess_text(text)
            
            # Check cache first
            cache_key = self._get_cache_key(cleaned_text)
            if self.cache_service:
                try:
                    cached_result = await self.cache_service.get(cache_key)
                    if cached_result:
                        logger.debug(f"Language detection cache hit for text length {len(text)}")
                        return tuple(cached_result)
                except Exception as e:
                    logger.warning(f"Cache lookup failed: {e}, proceeding with detection")
            
            # Perform multi-stage detection
            detection_scores = await self._perform_detection(cleaned_text)
            
            # Determine best language and confidence
            best_language, confidence = self._calculate_final_score(detection_scores)
            
            # Cache the result
            if self.cache_service and confidence > 0.6:  # Only cache confident results
                try:
                    await self.cache_service.set(
                        cache_key, 
                        [best_language, confidence], 
                        ttl=self.config.database.cache_ttl
                    )
                except Exception as e:
                    logger.warning(f"Failed to cache language detection result: {e}")
            
            logger.info(f"Language detected: {best_language} (confidence: {confidence:.3f})")
            return best_language, confidence
            
        except Exception as e:
            if isinstance(e, LanguageDetectionError):
                raise
            logger.error(f"Language detection failed: {e}")
            raise LanguageDetectionError(
                f"Language detection failed: {str(e)}",
                input_text=text[:100] if text else None
            )
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for better detection accuracy."""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Remove URLs and email addresses
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '', text)
        
        # Remove excessive punctuation but keep some for pattern analysis
        text = re.sub(r'[^\w\s\u0900-\u097F\u0C00-\u0C7F.,!?;:]', ' ', text)
        
        return text.strip()
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key for text."""
        text_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
        return f"lang_detect:{text_hash}"
    
    async def _perform_detection(self, text: str) -> Dict[LanguageCode, float]:
        """Perform multi-stage language detection."""
        detection_scores = {lang: 0.0 for lang in self._supported_languages}
        
        # Stage 1: Script-based detection (highest weight)
        script_scores = self._detect_by_script(text)
        for lang, score in script_scores.items():
            detection_scores[lang] += score * 0.4
        
        # Stage 2: Character frequency analysis
        char_scores = self._detect_by_character_frequency(text)
        for lang, score in char_scores.items():
            detection_scores[lang] += score * 0.3
        
        # Stage 3: Keyword matching
        keyword_scores = self._detect_by_keywords(text)
        for lang, score in keyword_scores.items():
            detection_scores[lang] += score * 0.2
        
        # Stage 4: Code-mixing detection
        code_mixing_penalty = self._detect_code_mixing(text)
        for lang in detection_scores:
            detection_scores[lang] *= (1.0 - code_mixing_penalty * 0.1)
        
        return detection_scores
    
    def _detect_by_script(self, text: str) -> Dict[LanguageCode, float]:
        """Detect language based on Unicode script ranges."""
        scores = {lang: 0.0 for lang in self._supported_languages}
        
        total_chars = len([c for c in text if c.isalpha()])
        if total_chars == 0:
            return scores
        
        for language, patterns in self._script_patterns.items():
            script_chars = len(re.findall(patterns['script_range'], text))
            scores[language] = script_chars / total_chars
        
        return scores
    
    def _detect_by_character_frequency(self, text: str) -> Dict[LanguageCode, float]:
        """Detect language based on character frequency patterns."""
        scores = {lang: 0.0 for lang in self._supported_languages}
        
        # Extract character n-grams
        char_counts = Counter()
        
        # Unigrams
        for char in text:
            if char.isalpha():
                char_counts[char] += 1
        
        # Bigrams
        for i in range(len(text) - 1):
            bigram = text[i:i+2]
            if all(c.isalpha() for c in bigram):
                char_counts[bigram] += 1
        
        if not char_counts:
            return scores
        
        # Calculate similarity to language patterns
        for language, patterns in self._language_patterns.items():
            similarity = 0.0
            total_weight = 0.0
            
            for ngram, expected_freq in patterns.items():
                observed_freq = char_counts.get(ngram, 0) / sum(char_counts.values())
                # Use cosine similarity
                similarity += expected_freq * observed_freq
                total_weight += expected_freq * expected_freq
            
            if total_weight > 0:
                scores[language] = similarity / (total_weight ** 0.5)
        
        return scores
    
    def _detect_by_keywords(self, text: str) -> Dict[LanguageCode, float]:
        """Detect language based on common keywords."""
        scores = {lang: 0.0 for lang in self._supported_languages}
        
        # Tokenize text
        words = re.findall(r'\b\w+\b', text.lower())
        if not words:
            return scores
        
        total_words = len(words)
        
        for language, keywords in self._language_keywords.items():
            keyword_matches = sum(1 for word in words if word in keywords)
            scores[language] = keyword_matches / total_words
        
        return scores
    
    def _detect_code_mixing(self, text: str) -> float:
        """Detect code-mixing and return penalty factor."""
        # Count English words
        english_words = len(re.findall(r'\b[a-zA-Z]+\b', text))
        
        # Count numbers
        numbers = len(re.findall(r'\b\d+\b', text))
        
        # Count mixed script patterns
        has_devanagari = bool(re.search(r'[\u0900-\u097F]', text))
        has_telugu = bool(re.search(r'[\u0C00-\u0C7F]', text))
        has_latin = bool(re.search(r'[a-zA-Z]', text))
        
        mixed_scripts = sum([has_devanagari, has_telugu, has_latin])
        
        total_tokens = len(text.split())
        if total_tokens == 0:
            return 0.0
        
        # Calculate code-mixing score
        english_ratio = english_words / total_tokens
        number_ratio = numbers / total_tokens
        script_mixing = (mixed_scripts - 1) / 2.0 if mixed_scripts > 1 else 0.0
        
        code_mixing_score = (
            english_ratio * self._code_mixing_patterns['english_words'] +
            number_ratio * self._code_mixing_patterns['numbers'] +
            script_mixing * self._code_mixing_patterns['mixed_script']
        )
        
        return min(code_mixing_score, 1.0)
    
    def _calculate_final_score(self, detection_scores: Dict[LanguageCode, float]) -> Tuple[LanguageCode, float]:
        """Calculate final language and confidence score."""
        if not detection_scores:
            raise LanguageDetectionError("No detection scores available")
        
        # Find the language with highest score
        best_language = max(detection_scores, key=detection_scores.get)
        best_score = detection_scores[best_language]
        
        # Calculate confidence based on score difference
        sorted_scores = sorted(detection_scores.values(), reverse=True)
        
        if len(sorted_scores) < 2:
            confidence = best_score
        else:
            # Confidence is based on the margin between top two scores
            margin = sorted_scores[0] - sorted_scores[1]
            confidence = min(best_score + margin, 1.0)
        
        # Apply minimum confidence threshold
        if confidence < 0.3:
            # If confidence is too low, default to Hindi (more common)
            logger.warning(f"Low confidence detection ({confidence:.3f}), defaulting to Hindi")
            return LanguageCode.HINDI, 0.5
        
        return best_language, confidence


class LanguageDetectionServiceWithCache(LanguageDetectionService):
    """Language detection service with user preference caching."""
    
    def __init__(self, cache_service: Optional[CacheService] = None):
        self.config = get_config()
        self.cache_service = cache_service
        self.detector = StatisticalLanguageDetector(cache_service)
        self.retry_handler = RetryHandler()
        
        # User preference cache settings
        self.user_preference_ttl = 7 * 24 * 3600  # 7 days
        self.confidence_threshold = 0.7  # Threshold for caching user preferences
        
        logger.info("Language detection service with caching initialized")
    
    def get_supported_languages(self) -> List[LanguageCode]:
        """Get list of supported languages."""
        return self.detector.get_supported_languages()
    
    async def detect_language(self, text: str, user_id: Optional[str] = None) -> Tuple[LanguageCode, float]:
        """
        Detect language with user preference caching.
        
        Args:
            text: Input text to analyze
            user_id: Optional user ID for preference caching
            
        Returns:
            Tuple of (detected_language, confidence_score)
        """
        try:
            # Check user preference cache first
            if user_id and self.cache_service:
                user_preference = await self._get_user_language_preference(user_id)
                if user_preference:
                    # Verify the preference with a quick check
                    detected_lang, confidence = await self.detector.detect_language(text)
                    if detected_lang == user_preference and confidence > 0.5:
                        logger.debug(f"Using cached user preference: {user_preference}")
                        return user_preference, min(confidence + 0.1, 1.0)  # Boost confidence slightly
            
            # Perform detection
            detected_language, confidence = await self.detector.detect_language(text)
            
            # Cache user preference if confidence is high
            if (user_id and self.cache_service and 
                confidence >= self.confidence_threshold):
                await self._cache_user_language_preference(user_id, detected_language)
            
            return detected_language, confidence
            
        except Exception as e:
            if isinstance(e, LanguageDetectionError):
                raise
            logger.error(f"Language detection with caching failed: {e}")
            raise LanguageDetectionError(f"Language detection failed: {str(e)}")
    
    async def _get_user_language_preference(self, user_id: str) -> Optional[LanguageCode]:
        """Get cached user language preference."""
        try:
            cache_key = f"user_lang_pref:{user_id}"
            preference = await self.cache_service.get(cache_key)
            if preference:
                return LanguageCode(preference)
            return None
        except Exception as e:
            logger.warning(f"Failed to get user language preference: {e}")
            return None
    
    async def _cache_user_language_preference(self, user_id: str, language: LanguageCode):
        """Cache user language preference."""
        try:
            cache_key = f"user_lang_pref:{user_id}"
            await self.cache_service.set(cache_key, language.value, ttl=self.user_preference_ttl)
            logger.debug(f"Cached user language preference: {user_id} -> {language}")
        except Exception as e:
            logger.warning(f"Failed to cache user language preference: {e}")
    
    async def set_user_language_preference(self, user_id: str, language: LanguageCode):
        """Manually set user language preference."""
        if language not in self.get_supported_languages():
            raise UnsupportedLanguageError(
                f"Language {language} not supported",
                requested_language=language,
                supported_languages=self.get_supported_languages()
            )
        
        if self.cache_service:
            await self._cache_user_language_preference(user_id, language)
            logger.info(f"Set user language preference: {user_id} -> {language}")
    
    async def get_user_language_preference(self, user_id: str) -> Optional[LanguageCode]:
        """Get user language preference."""
        return await self._get_user_language_preference(user_id)
    
    async def clear_user_language_preference(self, user_id: str):
        """Clear user language preference."""
        if self.cache_service:
            try:
                cache_key = f"user_lang_pref:{user_id}"
                await self.cache_service.delete(cache_key)
                logger.info(f"Cleared user language preference for: {user_id}")
            except Exception as e:
                logger.warning(f"Failed to clear user language preference: {e}")


# Factory function for service creation
def create_language_detection_service(cache_service: Optional[CacheService] = None) -> LanguageDetectionService:
    """Create language detection service instance."""
    config = get_config()
    
    if cache_service:
        logger.info("Creating language detection service with caching")
        return LanguageDetectionServiceWithCache(cache_service)
    else:
        logger.info("Creating basic statistical language detection service")
        return StatisticalLanguageDetector()


# Singleton instance
_language_detection_service: Optional[LanguageDetectionService] = None


def get_language_detection_service() -> LanguageDetectionService:
    """Get singleton language detection service instance."""
    global _language_detection_service
    if _language_detection_service is None:
        _language_detection_service = create_language_detection_service()
    return _language_detection_service

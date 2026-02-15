"""Integration test for language detection service."""

import asyncio
import os
from gramsathi_ai.services.language_detection import create_language_detection_service
from gramsathi_ai.services.cache import create_cache_service
from gramsathi_ai.models.base import LanguageCode

# Set up test environment
os.environ['SECURITY_SECRET_KEY'] = 'test_secret_key_32_characters_long_minimum'
os.environ['APP_ENVIRONMENT'] = 'development'


async def main():
    """Demonstrate language detection service functionality."""
    print("🚀 GramSathi AI Language Detection Service Demo")
    print("=" * 50)
    
    # Create cache service
    cache_service = create_cache_service()
    print(f"✅ Cache service created: {type(cache_service).__name__}")
    
    # Create language detection service with cache
    lang_service = create_language_detection_service(cache_service)
    print(f"✅ Language detection service created: {type(lang_service).__name__}")
    
    # Test cases
    test_cases = [
        ("यह हिंदी वाक्य है। मैं भारत से हूं।", "Hindi"),
        ("ఇది తెలుగు వాక్యం. నేను భారతదేశం నుండి వచ్చాను.", "Telugu"),
        ("मैं school जाता हूं और Telugu भी बोलता हूं।", "Code-mixed (Hindi-English)"),
        ("నేను office వెళ్తాను మరియు Hindi కూడా మాట్లాడతాను.", "Code-mixed (Telugu-English)"),
        ("123 456 789", "Numbers only"),
        ("Hello world this is English", "English (unsupported)"),
    ]
    
    print("\n🔍 Language Detection Results:")
    print("-" * 50)
    
    for i, (text, description) in enumerate(test_cases, 1):
        try:
            language, confidence = await lang_service.detect_language(text)
            
            print(f"\n{i}. {description}")
            print(f"   Text: {text[:50]}{'...' if len(text) > 50 else ''}")
            print(f"   Detected: {language.value.upper()}")
            print(f"   Confidence: {confidence:.3f}")
            
            # Color coding based on confidence
            if confidence > 0.8:
                status = "🟢 High"
            elif confidence > 0.6:
                status = "🟡 Medium"
            else:
                status = "🔴 Low"
            print(f"   Status: {status}")
            
        except Exception as e:
            print(f"\n{i}. {description}")
            print(f"   Text: {text[:50]}{'...' if len(text) > 50 else ''}")
            print(f"   ❌ Error: {e}")
    
    # Test user preference caching
    print("\n👤 User Preference Caching Demo:")
    print("-" * 50)
    
    user_id = "demo_user_123"
    
    # Set user preference
    await lang_service.set_user_language_preference(user_id, LanguageCode.TELUGU)
    print(f"✅ Set user preference: {user_id} -> Telugu")
    
    # Test with ambiguous text
    ambiguous_text = "123 456"
    language, confidence = await lang_service.detect_language(ambiguous_text, user_id)
    print(f"🔍 Ambiguous text detection with user preference:")
    print(f"   Text: {ambiguous_text}")
    print(f"   Detected: {language.value.upper()}")
    print(f"   Confidence: {confidence:.3f} (boosted by user preference)")
    
    # Get cached preference
    cached_pref = await lang_service.get_user_language_preference(user_id)
    print(f"📋 Cached preference: {cached_pref.value.upper() if cached_pref else 'None'}")
    
    # Clear preference
    await lang_service.clear_user_language_preference(user_id)
    print(f"🗑️ Cleared user preference for {user_id}")
    
    print("\n✨ Demo completed successfully!")
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())
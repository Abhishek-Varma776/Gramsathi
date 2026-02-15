# Audio Test Files Guide

This guide explains how to create audio test files for testing the GramSathi AI speech-to-text functionality.

## Overview

Audio test files are needed to validate the speech processing pipeline. Since creating actual audio recordings requires text-to-speech services or native speakers, this guide provides instructions for generating test audio files.

## Directory Structure

```
tests/sample_data/audio/
├── telugu/
│   ├── scheme_query_01.wav
│   ├── scheme_query_02.wav
│   ├── job_query_01.wav
│   ├── job_query_02.wav
│   ├── education_query_01.wav
│   ├── education_query_02.wav
│   ├── skill_query_01.wav
│   ├── skill_query_02.wav
│   └── general_query_01.wav
└── hindi/
    ├── scheme_query_01.wav
    ├── scheme_query_02.wav
    ├── job_query_01.wav
    ├── job_query_02.wav
    ├── education_query_01.wav
    ├── education_query_02.wav
    ├── skill_query_01.wav
    ├── skill_query_02.wav
    └── general_query_01.wav
```

## Audio Specifications

- **Format**: WAV (recommended) or MP3
- **Sample Rate**: 16 kHz or higher (16 kHz is standard for speech recognition)
- **Channels**: Mono (single channel)
- **Bit Depth**: 16-bit
- **Duration**: 5-15 seconds per query
- **Quality**: Clear speech with minimal background noise

## Methods to Create Audio Files

### Method 1: Using Google Cloud Text-to-Speech (Recommended)

Google Cloud TTS provides high-quality neural voices for Telugu and Hindi.

```python
from google.cloud import texttospeech
import os

def create_audio_file(text: str, language_code: str, output_file: str):
    """
    Create audio file using Google Cloud TTS.
    
    Args:
        text: Text to convert to speech
        language_code: Language code (te-IN for Telugu, hi-IN for Hindi)
        output_file: Output file path
    """
    client = texttospeech.TextToSpeechClient()
    
    synthesis_input = texttospeech.SynthesisInput(text=text)
    
    # Select voice
    voice = texttospeech.VoiceSelectionParams(
        language_code=language_code,
        name=f"{language_code}-Standard-A"  # or Neural2 for better quality
    )
    
    # Configure audio
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.LINEAR16,
        sample_rate_hertz=16000
    )
    
    # Generate speech
    response = client.synthesize_speech(
        input=synthesis_input,
        voice=voice,
        audio_config=audio_config
    )
    
    # Save to file
    with open(output_file, "wb") as out:
        out.write(response.audio_content)
    
    print(f"Created: {output_file}")

# Example usage
queries_telugu = [
    "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?",
    "ప్రభుత్వ ఉద్యోగాల కోసం ఎక్కడ దరఖాస్తు చేయాలి?",
    "ITI కోర్సులు ఎలా చేరాలి?",
    "దర్జీ శిక్షణ ఎక్కడ పొందవచ్చు?",
    "మీరు ఎలా సహాయం చేయగలరు?"
]

queries_hindi = [
    "किसानों के लिए कौन सी योजनाएं उपलब्ध हैं?",
    "सरकारी नौकरियों के लिए कहां आवेदन करें?",
    "ITI कोर्स में कैसे शामिल हों?",
    "दर्जी प्रशिक्षण कहां मिल सकता है?",
    "आप कैसे मदद कर सकते हैं?"
]

# Create Telugu audio files
os.makedirs("tests/sample_data/audio/telugu", exist_ok=True)
for i, query in enumerate(queries_telugu, 1):
    create_audio_file(
        query,
        "te-IN",
        f"tests/sample_data/audio/telugu/query_{i:02d}.wav"
    )

# Create Hindi audio files
os.makedirs("tests/sample_data/audio/hindi", exist_ok=True)
for i, query in enumerate(queries_hindi, 1):
    create_audio_file(
        query,
        "hi-IN",
        f"tests/sample_data/audio/hindi/query_{i:02d}.wav"
    )
```

### Method 2: Using Azure Speech Services

```python
import azure.cognitiveservices.speech as speechsdk

def create_audio_azure(text: str, language: str, voice_name: str, output_file: str):
    """
    Create audio file using Azure Speech Services.
    
    Args:
        text: Text to convert to speech
        language: Language code (te-IN or hi-IN)
        voice_name: Voice name (e.g., te-IN-ShrutiNeural, hi-IN-SwaraNeural)
        output_file: Output file path
    """
    speech_config = speechsdk.SpeechConfig(
        subscription="YOUR_AZURE_KEY",
        region="YOUR_REGION"
    )
    
    speech_config.speech_synthesis_voice_name = voice_name
    
    audio_config = speechsdk.audio.AudioOutputConfig(filename=output_file)
    
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=speech_config,
        audio_config=audio_config
    )
    
    result = synthesizer.speak_text_async(text).get()
    
    if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
        print(f"Created: {output_file}")
    else:
        print(f"Error: {result.reason}")

# Example usage
create_audio_azure(
    "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?",
    "te-IN",
    "te-IN-ShrutiNeural",
    "tests/sample_data/audio/telugu/scheme_query_01.wav"
)
```

### Method 3: Using gTTS (Google Text-to-Speech - Free)

```python
from gtts import gTTS
import os

def create_audio_gtts(text: str, lang: str, output_file: str):
    """
    Create audio file using gTTS (free, but lower quality).
    
    Args:
        text: Text to convert to speech
        lang: Language code (te for Telugu, hi for Hindi)
        output_file: Output file path
    """
    tts = gTTS(text=text, lang=lang, slow=False)
    tts.save(output_file)
    print(f"Created: {output_file}")

# Example usage
create_audio_gtts(
    "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?",
    "te",
    "tests/sample_data/audio/telugu/scheme_query_01.mp3"
)
```

### Method 4: Recording Native Speakers

For the most authentic test data:

1. Find native Telugu and Hindi speakers
2. Use a recording app or software (Audacity, Voice Recorder, etc.)
3. Record in a quiet environment
4. Save as WAV format, 16 kHz, mono
5. Ensure clear pronunciation

## Recommended Test Queries for Audio Files

### Telugu Audio Files (Minimum 10 files)

1. **Scheme queries** (2 files):
   - "రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?"
   - "ఆయుష్మాన్ భారత్ కార్డు ఎలా పొందాలి?"

2. **Job queries** (2 files):
   - "ప్రభుత్వ ఉద్యోగాల కోసం ఎక్కడ దరఖాస్తు చేయాలి?"
   - "ఉపాధ్యాయుడి ఉద్యోగానికి అర్హతలు ఏమిటి?"

3. **Education queries** (2 files):
   - "ITI కోర్సులు ఎలా చేరాలి?"
   - "పాలిటెక్నిక్ ప్రవేశానికి అర్హత ఏమిటి?"

4. **Skill queries** (2 files):
   - "దర్జీ శిక్షణ ఎక్కడ పొందవచ్చు?"
   - "కంప్యూటర్ కోర్సు ఉచితంగా ఉందా?"

5. **General queries** (2 files):
   - "మీరు ఎలా సహాయం చేయగలరు?"
   - "ధన్యవాదాలు"

### Hindi Audio Files (Minimum 10 files)

1. **Scheme queries** (2 files):
   - "किसानों के लिए कौन सी योजनाएं उपलब्ध हैं?"
   - "आयुष्मान भारत कार्ड कैसे प्राप्त करें?"

2. **Job queries** (2 files):
   - "सरकारी नौकरियों के लिए कहां आवेदन करें?"
   - "शिक्षक की नौकरी के लिए योग्यता क्या है?"

3. **Education queries** (2 files):
   - "ITI कोर्स में कैसे शामिल हों?"
   - "पॉलिटेक्निक प्रवेश के लिए योग्यता क्या है?"

4. **Skill queries** (2 files):
   - "दर्जी प्रशिक्षण कहां मिल सकता है?"
   - "कंप्यूटर कोर्स मुफ्त है क्या?"

5. **General queries** (2 files):
   - "आप कैसे मदद कर सकते हैं?"
   - "धन्यवाद"

## Audio File Naming Convention

Use descriptive names that indicate:
- Language (telugu/hindi)
- Intent category (scheme/job/education/skill/general)
- Query number

Examples:
- `telugu/scheme_query_01.wav`
- `hindi/job_query_02.wav`
- `telugu/education_query_01.wav`

## Testing Audio Files

Once created, test the audio files:

```python
from gramsathi_ai.services.speech_to_text import SpeechToTextService
import os

def test_audio_file(audio_file: str):
    """Test an audio file with speech-to-text service."""
    stt_service = SpeechToTextService()
    
    with open(audio_file, "rb") as f:
        audio_data = f.read()
    
    result = stt_service.transcribe(audio_data)
    
    print(f"File: {os.path.basename(audio_file)}")
    print(f"Transcription: {result.text}")
    print(f"Language: {result.language}")
    print(f"Confidence: {result.confidence}")
    print()

# Test all Telugu audio files
telugu_dir = "tests/sample_data/audio/telugu"
for filename in os.listdir(telugu_dir):
    if filename.endswith(".wav"):
        test_audio_file(os.path.join(telugu_dir, filename))
```

## Notes

- Audio files are NOT included in the repository due to size
- Generate audio files locally before running speech-to-text tests
- Store audio files in `.gitignore` to avoid committing large files
- For CI/CD, consider storing audio files in cloud storage and downloading during tests

## Quality Checklist

Before using audio files for testing:

- [ ] Audio is clear and understandable
- [ ] No background noise or distortion
- [ ] Correct language (Telugu/Hindi)
- [ ] Proper format (WAV, 16 kHz, mono)
- [ ] Duration is appropriate (5-15 seconds)
- [ ] File size is reasonable (< 500 KB per file)
- [ ] Covers all intent categories
- [ ] Both languages represented equally

## Alternative: Mock Audio Testing

If creating real audio files is not feasible, you can mock the speech-to-text service in tests:

```python
import pytest
from unittest.mock import Mock, patch

@pytest.fixture
def mock_stt_service():
    """Mock speech-to-text service for testing."""
    with patch('gramsathi_ai.services.speech_to_text.SpeechToTextService') as mock:
        mock_instance = Mock()
        mock_instance.transcribe.return_value = Mock(
            text="రైతులకు ఏ పథకాలు అందుబాటులో ఉన్నాయి?",
            language="te",
            confidence=0.95
        )
        mock.return_value = mock_instance
        yield mock_instance

def test_with_mock_audio(mock_stt_service):
    """Test using mocked audio."""
    result = mock_stt_service.transcribe(b"fake_audio_data")
    assert result.text is not None
    assert result.language in ["te", "hi"]
```

This allows testing the system logic without requiring actual audio files.

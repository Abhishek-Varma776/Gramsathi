# Text-Based Fallback Interface

## Overview

The text-based fallback interface provides an alternative interaction method for GramSathi AI when voice processing is unavailable or when users prefer text input. This ensures the system remains accessible and functional even when audio components fail.

## Features

### 1. Text Input Endpoints (Requirement 7.1)

Three endpoints are available for text-based interaction:

#### `/api/v1/voice/text` - Standard Text Query
Processes text input through the complete pipeline including TTS conversion.

**Request:**
```json
{
  "text": "What government schemes are available?",
  "language": "hi",  // optional: "te" or "hi"
  "session_id": "session-123"  // optional
}
```

**Response:**
```json
{
  "query_id": "uuid",
  "transcribed_text": "What government schemes are available?",
  "detected_language": "hi",
  "response_text": "सरकारी योजनाओं के बारे में...",
  "audio_url": "/audio/hi/hash.mp3",
  "audio_duration": 15.5,
  "follow_up_questions": ["Would you like to know about eligibility?"],
  "session_id": "session-123",
  "processing_time": 2.3
}
```

#### `/api/v1/voice/text-only` - Text-Only Mode
Processes text input without audio output, ensuring functionality when TTS is unavailable.

**Request:**
```json
{
  "text": "Tell me about PM-KISAN",
  "language": "te",
  "session_id": "session-456"
}
```

**Response:**
```json
{
  "query_id": "uuid",
  "transcribed_text": "Tell me about PM-KISAN",
  "detected_language": "te",
  "response_text": "PM-KISAN పథకం గురించి...",
  "audio_url": null,  // No audio in text-only mode
  "audio_duration": null,
  "follow_up_questions": ["Would you like application details?"],
  "session_id": "session-456",
  "processing_time": 1.8
}
```

#### `/api/v1/voice/upload` - Voice with Text Fallback
Accepts audio upload with optional fallback text for automatic fallback.

**Request (multipart/form-data):**
```
audio: <audio file>
language: "hi"  // optional
session_id: "session-789"  // optional
fallback_text: "What is PM-KISAN?"  // optional
```

**Behavior:**
- If audio processing succeeds: Returns normal voice response
- If audio processing fails AND fallback_text provided: Automatically processes fallback_text
- If audio processing fails AND no fallback_text: Returns error

### 2. Consistent Processing (Requirement 7.2)

Text queries use the same processing pipeline as voice queries:

1. **Language Detection** - Identifies Telugu or Hindi
2. **Intent Classification** - Categorizes as scheme/job/education/skill/general
3. **AI Reasoning** - Retrieves knowledge and generates response
4. **Response Generation** - Creates conversational response
5. **TTS Conversion** - (Optional) Converts to speech

This ensures equivalent functionality regardless of input mode.

### 3. Automatic Fallback (Requirement 7.4)

The system automatically falls back to text mode when audio components fail:

**Scenario 1: STT Failure**
```python
# Client sends audio with fallback_text
POST /api/v1/voice/upload
- audio: <corrupted audio>
- fallback_text: "What schemes are available?"

# System detects STT failure, uses fallback_text
# Returns successful response using text processing
```

**Scenario 2: TTS Failure**
```python
# Client sends text query
POST /api/v1/voice/text
- text: "Tell me about education"

# System processes query successfully
# If TTS fails, returns response with audio_url=null
# Response text is still available
```

**Scenario 3: Complete Audio Unavailability**
```python
# Client uses text-only endpoint
POST /api/v1/voice/text-only
- text: "What is PM-KISAN?"

# System skips TTS entirely
# Guaranteed to work even if all audio services are down
```

### 4. Language Consistency (Requirement 7.3)

Text responses maintain the same language as input:

- **Telugu Input** → Telugu Response
- **Hindi Input** → Hindi Response
- **Language Hint** → Preferred language used
- **Auto-Detection** → System detects language from text

Example:
```json
// Telugu input
{
  "text": "సర్కారు పథకాలు ఏమిటి?",
  "language": "te"
}

// Telugu response
{
  "detected_language": "te",
  "response_text": "సర్కారు పథకాలు గురించి..."
}
```

### 5. Conversational Style (Requirement 7.5)

Text mode maintains the same conversational style as voice mode:

- **Simple Language** - Non-technical, easy to understand
- **Polite Tone** - Respectful and friendly
- **Follow-up Questions** - Suggests next steps
- **Examples** - Includes relevant examples for complex topics
- **Help Offers** - Ends with offer for additional assistance

## Usage Examples

### Example 1: Basic Text Query

```bash
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "What is PM-KISAN scheme?",
    "language": "hi"
  }'
```

### Example 2: Text-Only Mode

```bash
curl -X POST "http://localhost:8000/api/v1/voice/text-only" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Tell me about skill development programs",
    "language": "te"
  }'
```

### Example 3: Voice with Fallback

```bash
curl -X POST "http://localhost:8000/api/v1/voice/upload" \
  -F "audio=@query.wav" \
  -F "language=hi" \
  -F "fallback_text=What government schemes are available?"
```

### Example 4: Multi-turn Conversation

```bash
# First query
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "What is PM-KISAN?",
    "session_id": "user-session-123"
  }'

# Follow-up query (maintains context)
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "How do I apply?",
    "session_id": "user-session-123"
  }'
```

## Error Handling

### Validation Errors

**Empty Text:**
```json
{
  "detail": [
    {
      "loc": ["body", "text"],
      "msg": "ensure this value has at least 1 characters",
      "type": "value_error.any_str.min_length"
    }
  ]
}
```

**Text Too Long:**
```json
{
  "detail": [
    {
      "loc": ["body", "text"],
      "msg": "ensure this value has at most 5000 characters",
      "type": "value_error.any_str.max_length"
    }
  ]
}
```

### Processing Errors

**Service Unavailable:**
```json
{
  "query_id": "uuid",
  "response_text": "क्षमा करें, सेवा अस्थायी रूप से अनुपलब्ध है। कुछ मिनटों में पुनः प्रयास करें।",
  "detected_language": "hi",
  "audio_url": null,
  "follow_up_questions": [],
  "processing_time": 0.5
}
```

## Implementation Details

### Orchestration Service

The `OrchestrationService` provides three methods:

1. **`process_voice_query(user_query)`** - Full voice pipeline with STT
2. **`process_text_query(user_query)`** - Text pipeline with TTS
3. **`process_text_query_without_audio(user_query)`** - Text pipeline without TTS

### Circuit Breaker Pattern

Each component has a circuit breaker that:
- Tracks failures
- Opens circuit after threshold
- Prevents cascading failures
- Enables graceful degradation

### Graceful Degradation

When components fail:
1. **STT Fails** → Use fallback_text if provided
2. **TTS Fails** → Return text response without audio
3. **Language Detection Fails** → Default to Hindi
4. **Intent Classification Fails** → Default to general intent
5. **AI Service Fails** → Return cached or simplified response

## Testing

Comprehensive tests cover all requirements:

```bash
# Run text fallback tests
pytest tests/test_text_fallback.py -v

# Run all voice API tests
pytest tests/test_voice_api.py -v
```

Test coverage includes:
- Text input endpoints (7.1)
- Consistent processing (7.2)
- Automatic fallback (7.4)
- Language consistency (7.3)
- Conversational style (7.5)
- Edge cases and error conditions

## Performance

Text-only mode is faster than voice mode:

- **Voice Mode**: ~3-5 seconds (includes STT + TTS)
- **Text Mode**: ~2-3 seconds (includes TTS)
- **Text-Only Mode**: ~1-2 seconds (no audio processing)

## Security

All text endpoints:
- Validate input length (max 5000 chars)
- Sanitize special characters
- Enforce rate limiting
- Use HTTPS encryption
- Don't store PII

## Monitoring

Track text fallback usage:
- Text query count vs voice query count
- Fallback activation rate
- TTS failure rate
- Processing time by mode
- Language distribution

## Future Enhancements

Potential improvements:
1. Rich text formatting in responses
2. Markdown support for structured content
3. Image/document attachments
4. Real-time typing indicators
5. Message read receipts
6. Offline text mode with sync

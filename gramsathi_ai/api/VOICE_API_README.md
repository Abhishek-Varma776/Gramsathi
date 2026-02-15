# Voice Interface API

The Voice Interface API provides endpoints for voice and text-based interactions with the GramSathi AI system.

## Endpoints

### 1. Voice Upload - `POST /api/v1/voice/upload`

Upload an audio file containing a user query.

**Request:**
- Content-Type: `multipart/form-data`
- Parameters:
  - `audio` (file, required): Audio file (WAV, MP3, OGG, WebM, FLAC)
  - `language` (form field, optional): Preferred language code (`te` or `hi`)
  - `session_id` (form field, optional): Session ID for conversation context

**Response:**
```json
{
  "query_id": "uuid",
  "transcribed_text": "transcribed user query",
  "detected_language": "te",
  "response_text": "AI response",
  "audio_url": "url to audio response",
  "audio_duration": 5.2,
  "follow_up_questions": ["question 1", "question 2"],
  "session_id": "session-id",
  "processing_time": 2.5
}
```

**Validation:**
- Maximum file size: 10MB
- Maximum audio duration: 60 seconds
- Supported formats: WAV, MP3, OGG, WebM, FLAC

**Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/voice/upload" \
  -F "audio=@query.wav" \
  -F "language=hi" \
  -F "session_id=my-session-123"
```

### 2. Text Query - `POST /api/v1/voice/text`

Submit a text-based query.

**Request:**
- Content-Type: `application/json`
- Body:
```json
{
  "text": "What government schemes are available?",
  "language": "hi",
  "session_id": "my-session-123"
}
```

**Response:**
Same as voice upload endpoint.

**Validation:**
- Text length: 1-5000 characters
- Text cannot be empty or whitespace only

**Example:**
```bash
curl -X POST "http://localhost:8000/api/v1/voice/text" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "सरकारी योजनाओं के बारे में बताएं",
    "language": "hi"
  }'
```

### 3. WebSocket Streaming - `WS /api/v1/voice/stream`

Real-time bidirectional audio streaming.

**Protocol:**

Client sends:
```json
{"type": "audio", "data": "base64_encoded_audio_chunk"}
{"type": "end"}
{"type": "ping"}
```

Server sends:
```json
{"type": "transcription", "text": "...", "is_final": false}
{"type": "response", "text": "...", "audio_url": "..."}
{"type": "error", "message": "..."}
{"type": "pong"}
```

**Example (JavaScript):**
```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/voice/stream');

ws.onopen = () => {
  // Send audio chunks
  const audioChunk = new Uint8Array([...]); // Your audio data
  const base64Audio = btoa(String.fromCharCode(...audioChunk));
  ws.send(JSON.stringify({
    type: 'audio',
    data: base64Audio
  }));
  
  // End stream
  ws.send(JSON.stringify({type: 'end'}));
};

ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  if (message.type === 'transcription') {
    console.log('Transcription:', message.text);
  } else if (message.type === 'response') {
    console.log('Response:', message.text);
  }
};
```

### 4. Health Check - `GET /api/v1/voice/health`

Check voice interface service health.

**Response:**
```json
{
  "status": "healthy",
  "service": "voice_interface",
  "features": {
    "voice_upload": true,
    "text_input": true,
    "websocket_streaming": true
  },
  "limits": {
    "max_audio_size_mb": 10.0,
    "max_audio_duration_seconds": 60,
    "max_text_length": 5000
  }
}
```

## Error Responses

### 400 Bad Request
- Empty audio file
- Invalid language code
- Empty or whitespace-only text

### 413 Request Entity Too Large
- Audio file exceeds 10MB limit

### 415 Unsupported Media Type
- Audio format not supported

### 422 Validation Error
- Missing required fields
- Invalid field values

### 500 Internal Server Error
- Processing failures
- Service unavailable

## Audio Format Support

| Format | MIME Type | Extension |
|--------|-----------|-----------|
| WAV | audio/wav, audio/wave, audio/x-wav | .wav |
| MP3 | audio/mpeg, audio/mp3 | .mp3 |
| OGG | audio/ogg | .ogg |
| WebM | audio/webm | .webm |
| FLAC | audio/flac | .flac |

## Language Support

- Telugu: `te`
- Hindi: `hi`

## Session Management

Session IDs enable conversation context across multiple queries:
1. Client generates or receives a session ID
2. Include session ID in subsequent requests
3. System maintains conversation history and context
4. Follow-up questions reference previous interactions

## Rate Limiting

Default limits (configurable):
- 100 requests per hour per IP
- WebSocket connections: 10 concurrent per IP

## Security

- All endpoints support HTTPS
- CORS enabled for configured origins
- No PII stored in logs
- Audio files processed in memory, not persisted

## Integration Notes

### For Web Applications
- Use FormData for file uploads
- WebSocket for real-time streaming
- Handle reconnection for WebSocket failures

### For Mobile Applications
- Compress audio before upload
- Use appropriate audio codecs (MP3, OGG)
- Implement retry logic for network failures

### For Voice Assistants
- Stream audio chunks via WebSocket
- Process interim transcriptions
- Handle conversation context with session IDs

## Future Enhancements

The current implementation provides placeholder responses. Full orchestration will be implemented in task 9.2, which will:
- Integrate speech-to-text service
- Connect to language detection and intent classification
- Link to AI reasoning and knowledge base
- Generate text-to-speech responses
- Implement complete error handling and fallback mechanisms

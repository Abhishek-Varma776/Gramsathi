"""Voice interface API endpoints for GramSathi AI."""

import logging
from typing import Optional
from fastapi import (
    APIRouter, 
    UploadFile, 
    File, 
    Form, 
    HTTPException, 
    WebSocket,
    WebSocketDisconnect,
    Depends,
    status
)
from pydantic import BaseModel, Field, field_validator

from gramsathi_ai.models.query import UserQuery, UserMetadata
from gramsathi_ai.models.base import LanguageCode
from gramsathi_ai.core.config import get_config
from gramsathi_ai.services.orchestration import get_orchestration_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/voice", tags=["voice"])


# Request/Response Models
class TextQueryRequest(BaseModel):
    """Request model for text-based queries."""
    text: str = Field(..., min_length=1, max_length=5000, description="User query text")
    language: Optional[LanguageCode] = Field(None, description="Preferred language (te or hi)")
    session_id: Optional[str] = Field(None, description="Session ID for conversation context")
    
    @field_validator('text')
    @classmethod
    def validate_text_not_empty(cls, v):
        """Ensure text is not just whitespace."""
        if not v.strip():
            raise ValueError("Text cannot be empty or whitespace only")
        return v.strip()


class VoiceQueryResponse(BaseModel):
    """Response model for voice/text queries."""
    query_id: str
    transcribed_text: Optional[str] = None
    detected_language: LanguageCode
    response_text: str
    audio_url: Optional[str] = None
    audio_duration: Optional[float] = None
    follow_up_questions: list[str] = []
    session_id: str
    processing_time: float


class AudioValidationError(BaseModel):
    """Error response for audio validation failures."""
    error: str
    details: str
    max_size_mb: float
    max_duration_seconds: int


# Audio validation helper
async def validate_audio_file(file: UploadFile) -> bytes:
    """
    Validate uploaded audio file.
    
    Args:
        file: Uploaded audio file
        
    Returns:
        Audio file content as bytes
        
    Raises:
        HTTPException: If validation fails
    """
    config = get_config()
    
    # Check file is provided
    if not file:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No audio file provided"
        )
    
    # Check content type
    allowed_types = [
        "audio/wav",
        "audio/wave", 
        "audio/x-wav",
        "audio/mpeg",
        "audio/mp3",
        "audio/ogg",
        "audio/webm",
        "audio/flac"
    ]
    
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported audio format: {file.content_type}. Supported formats: WAV, MP3, OGG, WebM, FLAC"
        )
    
    # Read file content
    audio_data = await file.read()
    
    # Check file size
    max_size = config.speech.max_audio_size
    if len(audio_data) > max_size:
        max_size_mb = max_size / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Audio file too large. Maximum size: {max_size_mb:.1f}MB"
        )
    
    # Check file is not empty
    if len(audio_data) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Audio file is empty"
        )
    
    logger.info(f"Audio file validated: {file.filename}, size: {len(audio_data)} bytes, type: {file.content_type}")
    return audio_data


# Endpoints
@router.post("/upload", response_model=VoiceQueryResponse, status_code=status.HTTP_200_OK)
async def upload_voice_query(
    audio: UploadFile = File(..., description="Audio file containing user query"),
    language: Optional[str] = Form(None, description="Preferred language (te or hi)"),
    session_id: Optional[str] = Form(None, description="Session ID for conversation context"),
    fallback_text: Optional[str] = Form(None, description="Fallback text if audio processing fails")
):
    """
    Upload voice query for processing.
    
    Accepts audio file upload and processes it through:
    1. Audio validation
    2. Speech-to-text conversion
    3. Language detection
    4. Intent classification
    5. AI reasoning and response generation
    6. Text-to-speech conversion
    
    Automatic fallback to text mode if audio processing fails and fallback_text is provided.
    
    Args:
        audio: Audio file (WAV, MP3, OGG, WebM, FLAC)
        language: Optional preferred language code
        session_id: Optional session ID for conversation context
        fallback_text: Optional text to use if audio processing fails
        
    Returns:
        VoiceQueryResponse with transcribed text, response, and audio URL
        
    Raises:
        HTTPException: For validation errors or processing failures
    """
    try:
        # Validate audio file
        audio_data = await validate_audio_file(audio)
        
        # Parse language if provided
        lang_code = None
        if language:
            try:
                lang_code = LanguageCode(language)
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid language code: {language}. Supported: te, hi"
                )
        
        # Create user query
        user_query = UserQuery(
            audio_data=audio_data,
            language=lang_code,
            session_id=session_id or "",
            metadata=UserMetadata()
        )
        
        # Process query through orchestration service
        orchestrator = get_orchestration_service()
        response = await orchestrator.process_voice_query(user_query)
        
        logger.info(f"Voice query processed: session={user_query.session_id}, language={response.language}")
        
        return VoiceQueryResponse(
            query_id=user_query.id,
            transcribed_text=response.response_text if not hasattr(response, 'transcribed_text') else getattr(response, 'transcribed_text', None),
            detected_language=response.language,
            response_text=response.response_text,
            audio_url=response.audio_url,
            audio_duration=response.audio_duration,
            follow_up_questions=response.follow_up_questions,
            session_id=user_query.session_id,
            processing_time=response.processing_time or 0.0
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing voice query: {str(e)}", exc_info=True)
        
        # Automatic fallback to text mode if fallback_text is provided
        if fallback_text and fallback_text.strip():
            logger.info(f"Audio processing failed, falling back to text mode with provided text")
            try:
                # Create text query from fallback text
                text_query = UserQuery(
                    text_input=fallback_text.strip(),
                    language=lang_code,
                    session_id=session_id or "",
                    metadata=UserMetadata()
                )
                
                # Process as text query
                orchestrator = get_orchestration_service()
                response = await orchestrator.process_text_query(text_query)
                
                logger.info(f"Fallback text query processed successfully: session={text_query.session_id}")
                
                return VoiceQueryResponse(
                    query_id=text_query.id,
                    transcribed_text=fallback_text.strip(),
                    detected_language=response.language,
                    response_text=response.response_text,
                    audio_url=response.audio_url,
                    audio_duration=response.audio_duration,
                    follow_up_questions=response.follow_up_questions,
                    session_id=text_query.session_id,
                    processing_time=response.processing_time or 0.0
                )
            except Exception as fallback_error:
                logger.error(f"Fallback text processing also failed: {str(fallback_error)}", exc_info=True)
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Both audio and text fallback processing failed: {str(fallback_error)}"
                )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process voice query: {str(e)}"
        )


@router.post("/text", response_model=VoiceQueryResponse, status_code=status.HTTP_200_OK)
async def submit_text_query(request: TextQueryRequest):
    """
    Submit text-based query for processing.
    
    Accepts text input and processes it through:
    1. Language detection
    2. Intent classification
    3. AI reasoning and response generation
    4. Text-to-speech conversion
    
    Args:
        request: TextQueryRequest with query text and optional language/session
        
    Returns:
        VoiceQueryResponse with response text and audio URL
        
    Raises:
        HTTPException: For validation errors or processing failures
    """
    try:
        # Create user query
        user_query = UserQuery(
            text_input=request.text,
            language=request.language,
            session_id=request.session_id or "",
            metadata=UserMetadata()
        )
        
        # Process query through orchestration service
        orchestrator = get_orchestration_service()
        response = await orchestrator.process_text_query(user_query)
        
        logger.info(f"Text query processed: session={user_query.session_id}, language={response.language}")
        
        return VoiceQueryResponse(
            query_id=user_query.id,
            transcribed_text=request.text,
            detected_language=response.language,
            response_text=response.response_text,
            audio_url=response.audio_url,
            audio_duration=response.audio_duration,
            follow_up_questions=response.follow_up_questions,
            session_id=user_query.session_id,
            processing_time=response.processing_time or 0.0
        )
        
    except Exception as e:
        logger.error(f"Error processing text query: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process text query: {str(e)}"
        )


@router.post("/text-only", response_model=VoiceQueryResponse, status_code=status.HTTP_200_OK)
async def submit_text_only_query(request: TextQueryRequest):
    """
    Submit text-based query for processing without audio output.
    
    This endpoint is designed for pure text-based interaction when audio
    components are unavailable or not desired. It processes text input
    through the same pipeline as voice queries but skips TTS conversion.
    
    Accepts text input and processes it through:
    1. Language detection
    2. Intent classification
    3. AI reasoning and response generation
    
    Args:
        request: TextQueryRequest with query text and optional language/session
        
    Returns:
        VoiceQueryResponse with response text (audio_url will be None)
        
    Raises:
        HTTPException: For validation errors or processing failures
    """
    try:
        # Create user query
        user_query = UserQuery(
            text_input=request.text,
            language=request.language,
            session_id=request.session_id or "",
            metadata=UserMetadata()
        )
        
        # Process query through orchestration service (text-only mode)
        orchestrator = get_orchestration_service()
        response = await orchestrator.process_text_query_without_audio(user_query)
        
        logger.info(f"Text-only query processed: session={user_query.session_id}, language={response.language}")
        
        return VoiceQueryResponse(
            query_id=user_query.id,
            transcribed_text=request.text,
            detected_language=response.language,
            response_text=response.response_text,
            audio_url=None,  # No audio in text-only mode
            audio_duration=None,
            follow_up_questions=response.follow_up_questions,
            session_id=user_query.session_id,
            processing_time=response.processing_time or 0.0
        )
        
    except Exception as e:
        logger.error(f"Error processing text-only query: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process text-only query: {str(e)}"
        )


@router.websocket("/stream")
async def websocket_voice_stream(websocket: WebSocket):
    """
    WebSocket endpoint for real-time voice streaming.
    
    Supports bidirectional streaming:
    - Client sends audio chunks in real-time
    - Server streams back transcription and responses
    
    Protocol:
    - Client sends: {"type": "audio", "data": base64_audio_chunk}
    - Client sends: {"type": "end"}
    - Server sends: {"type": "transcription", "text": "...", "is_final": false}
    - Server sends: {"type": "response", "text": "...", "audio_url": "..."}
    - Server sends: {"type": "error", "message": "..."}
    """
    await websocket.accept()
    logger.info("WebSocket connection established")
    
    try:
        config = get_config()
        audio_chunks = []
        total_size = 0
        max_size = config.speech.max_audio_size
        
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            message_type = data.get("type")
            
            if message_type == "audio":
                # Receive audio chunk
                import base64
                audio_chunk = base64.b64decode(data.get("data", ""))
                
                # Check total size
                total_size += len(audio_chunk)
                if total_size > max_size:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Audio stream too large. Maximum: {max_size / (1024*1024):.1f}MB"
                    })
                    break
                
                audio_chunks.append(audio_chunk)
                
                # Send interim transcription (placeholder)
                await websocket.send_json({
                    "type": "transcription",
                    "text": f"Received {len(audio_chunks)} chunks...",
                    "is_final": False
                })
                
            elif message_type == "end":
                # Process complete audio
                if not audio_chunks:
                    await websocket.send_json({
                        "type": "error",
                        "message": "No audio data received"
                    })
                    break
                
                audio_data = b"".join(audio_chunks)
                logger.info(f"WebSocket audio stream complete: {len(audio_data)} bytes")
                
                # TODO: Process through orchestration service
                # For now, send placeholder response
                await websocket.send_json({
                    "type": "transcription",
                    "text": "Audio received successfully",
                    "is_final": True
                })
                
                await websocket.send_json({
                    "type": "response",
                    "text": "WebSocket streaming is ready. Full orchestration coming soon.",
                    "audio_url": None
                })
                
                break
                
            elif message_type == "ping":
                # Heartbeat
                await websocket.send_json({"type": "pong"})
                
            else:
                await websocket.send_json({
                    "type": "error",
                    "message": f"Unknown message type: {message_type}"
                })
                
    except WebSocketDisconnect:
        logger.info("WebSocket connection closed by client")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}", exc_info=True)
        try:
            await websocket.send_json({
                "type": "error",
                "message": f"Server error: {str(e)}"
            })
        except:
            pass
    finally:
        try:
            await websocket.close()
        except:
            pass
        logger.info("WebSocket connection closed")


@router.get("/health", status_code=status.HTTP_200_OK)
async def voice_health_check():
    """Health check endpoint for voice interface."""
    config = get_config()
    return {
        "status": "healthy",
        "service": "voice_interface",
        "features": {
            "voice_upload": True,
            "text_input": True,
            "text_only_mode": True,
            "websocket_streaming": True,
            "automatic_fallback": True
        },
        "limits": {
            "max_audio_size_mb": config.speech.max_audio_size / (1024 * 1024),
            "max_audio_duration_seconds": config.speech.max_audio_duration,
            "max_text_length": config.speech.max_text_length
        },
        "endpoints": {
            "voice_upload": "/api/v1/voice/upload",
            "text_query": "/api/v1/voice/text",
            "text_only_query": "/api/v1/voice/text-only",
            "websocket_stream": "/api/v1/voice/stream"
        }
    }

"""
AWS Lambda handler functions for GramSathi AI serverless deployment.
"""

import json
import logging
from typing import Any, Dict

from gramsathi_ai.api.main import app
from gramsathi_ai.core.orchestrator import VoiceOrchestrator
from gramsathi_ai.services.voice_interface import VoiceInterfaceService
from gramsathi_ai.utils.config import get_settings

# Configure logging
logger = logging.getLogger(__name__)
settings = get_settings()

# Initialize services (reused across warm Lambda invocations)
orchestrator = None
voice_service = None


def get_orchestrator() -> VoiceOrchestrator:
    """Get or create orchestrator instance."""
    global orchestrator
    if orchestrator is None:
        orchestrator = VoiceOrchestrator()
    return orchestrator


def get_voice_service() -> VoiceInterfaceService:
    """Get or create voice service instance."""
    global voice_service
    if voice_service is None:
        voice_service = VoiceInterfaceService()
    return voice_service


def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Create standardized Lambda response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body),
    }


def orchestrator_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main orchestration Lambda handler.
    
    Processes voice or text input through the complete pipeline.
    """
    try:
        logger.info("Orchestrator handler invoked", extra={"request_id": context.request_id})
        
        # Parse request body
        body = json.loads(event.get("body", "{}"))
        
        # Get orchestrator and process request
        orch = get_orchestrator()
        result = orch.process_query(
            audio_data=body.get("audio_data"),
            text_input=body.get("text_input"),
            session_id=body.get("session_id"),
            language=body.get("language"),
        )
        
        return create_response(200, {
            "success": True,
            "data": result,
        })
        
    except Exception as e:
        logger.error(f"Orchestrator error: {str(e)}", exc_info=True)
        return create_response(500, {
            "success": False,
            "error": "Internal server error",
            "message": str(e) if settings.app_debug else "An error occurred processing your request",
        })


def voice_processor_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Voice processing Lambda handler.
    
    Handles voice input and audio processing specifically.
    """
    try:
        logger.info("Voice processor handler invoked", extra={"request_id": context.request_id})
        
        # Parse request body
        body = json.loads(event.get("body", "{}"))
        
        # Get voice service and process audio
        voice_svc = get_voice_service()
        result = voice_svc.process_voice_input(
            audio_data=body.get("audio_data"),
            session_id=body.get("session_id"),
        )
        
        return create_response(200, {
            "success": True,
            "data": result,
        })
        
    except Exception as e:
        logger.error(f"Voice processor error: {str(e)}", exc_info=True)
        return create_response(500, {
            "success": False,
            "error": "Voice processing error",
            "message": str(e) if settings.app_debug else "An error occurred processing your voice input",
        })


def text_processor_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Text processing Lambda handler.
    
    Handles text input as fallback mechanism.
    """
    try:
        logger.info("Text processor handler invoked", extra={"request_id": context.request_id})
        
        # Parse request body
        body = json.loads(event.get("body", "{}"))
        
        # Get orchestrator and process text
        orch = get_orchestrator()
        result = orch.process_text_query(
            text_input=body.get("text_input"),
            session_id=body.get("session_id"),
            language=body.get("language"),
        )
        
        return create_response(200, {
            "success": True,
            "data": result,
        })
        
    except Exception as e:
        logger.error(f"Text processor error: {str(e)}", exc_info=True)
        return create_response(500, {
            "success": False,
            "error": "Text processing error",
            "message": str(e) if settings.app_debug else "An error occurred processing your text input",
        })


def health_check_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Health check Lambda handler.
    
    Returns system health status.
    """
    try:
        return create_response(200, {
            "status": "healthy",
            "service": "gramsathi-ai",
            "version": "0.1.0",
            "environment": settings.app_environment,
        })
        
    except Exception as e:
        logger.error(f"Health check error: {str(e)}", exc_info=True)
        return create_response(503, {
            "status": "unhealthy",
            "error": str(e),
        })

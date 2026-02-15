"""
Azure Functions app for GramSathi AI serverless deployment.
"""

import json
import logging
from typing import Any, Dict

import azure.functions as func

from gramsathi_ai.core.orchestrator import VoiceOrchestrator
from gramsathi_ai.services.voice_interface import VoiceInterfaceService
from gramsathi_ai.utils.config import get_settings

# Configure logging
logger = logging.getLogger(__name__)
settings = get_settings()

# Create Azure Functions app
app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)

# Initialize services (reused across warm function invocations)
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


def create_response(status_code: int, body: Dict[str, Any]) -> func.HttpResponse:
    """Create standardized HTTP response."""
    return func.HttpResponse(
        body=json.dumps(body),
        status_code=status_code,
        mimetype="application/json",
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
    )


@app.route(route="process", methods=["POST"])
def orchestrator_function(req: func.HttpRequest) -> func.HttpResponse:
    """
    Main orchestration function.
    
    Processes voice or text input through the complete pipeline.
    """
    try:
        logger.info("Orchestrator function invoked")
        
        # Parse request body
        try:
            body = req.get_json()
        except ValueError:
            return create_response(400, {
                "success": False,
                "error": "Invalid JSON in request body",
            })
        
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


@app.route(route="voice/process", methods=["POST"])
def voice_processor_function(req: func.HttpRequest) -> func.HttpResponse:
    """
    Voice processing function.
    
    Handles voice input and audio processing specifically.
    """
    try:
        logger.info("Voice processor function invoked")
        
        # Parse request body
        try:
            body = req.get_json()
        except ValueError:
            return create_response(400, {
                "success": False,
                "error": "Invalid JSON in request body",
            })
        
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


@app.route(route="text/process", methods=["POST"])
def text_processor_function(req: func.HttpRequest) -> func.HttpResponse:
    """
    Text processing function.
    
    Handles text input as fallback mechanism.
    """
    try:
        logger.info("Text processor function invoked")
        
        # Parse request body
        try:
            body = req.get_json()
        except ValueError:
            return create_response(400, {
                "success": False,
                "error": "Invalid JSON in request body",
            })
        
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


@app.route(route="health", methods=["GET"])
def health_check_function(req: func.HttpRequest) -> func.HttpResponse:
    """
    Health check function.
    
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

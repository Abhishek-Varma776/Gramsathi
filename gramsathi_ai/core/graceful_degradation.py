"""Graceful degradation strategies for GramSathi AI."""

import logging
from typing import Optional, Dict, Any, List, Set
from enum import Enum
from datetime import datetime, timedelta

from ..models.base import LanguageCode


logger = logging.getLogger(__name__)


class ComponentStatus(str, Enum):
    """Status of system components."""
    OPERATIONAL = "operational"
    DEGRADED = "degraded"
    FAILED = "failed"
    UNKNOWN = "unknown"


class FeatureFlag(str, Enum):
    """Feature flags for graceful degradation."""
    VOICE_INPUT = "voice_input"
    VOICE_OUTPUT = "voice_output"
    AI_REASONING = "ai_reasoning"
    KNOWLEDGE_SEARCH = "knowledge_search"
    LANGUAGE_DETECTION = "language_detection"
    INTENT_CLASSIFICATION = "intent_classification"
    CONVERSATION_CONTEXT = "conversation_context"
    CACHING = "caching"


class DegradationLevel(str, Enum):
    """Levels of system degradation."""
    FULL_FUNCTIONALITY = "full_functionality"
    MINOR_DEGRADATION = "minor_degradation"
    MODERATE_DEGRADATION = "moderate_degradation"
    SEVERE_DEGRADATION = "severe_degradation"
    MINIMAL_FUNCTIONALITY = "minimal_functionality"


class ComponentState:
    """State tracking for a system component."""
    
    def __init__(self, name: str):
        self.name = name
        self.status = ComponentStatus.OPERATIONAL
        self.failure_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.last_success_time: Optional[datetime] = None
        self.consecutive_failures = 0
        self.consecutive_successes = 0
    
    def record_success(self):
        """Record a successful operation."""
        self.last_success_time = datetime.utcnow()
        self.consecutive_successes += 1
        self.consecutive_failures = 0
        
        # Recover from degraded state after consecutive successes
        if self.consecutive_successes >= 3 and self.status == ComponentStatus.DEGRADED:
            self.status = ComponentStatus.OPERATIONAL
            logger.info(f"Component {self.name} recovered to operational state")
    
    def record_failure(self):
        """Record a failed operation."""
        self.last_failure_time = datetime.utcnow()
        self.failure_count += 1
        self.consecutive_failures += 1
        self.consecutive_successes = 0
        
        # Update status based on consecutive failures
        if self.consecutive_failures >= 5:
            self.status = ComponentStatus.FAILED
            logger.error(f"Component {self.name} marked as failed")
        elif self.consecutive_failures >= 2:
            self.status = ComponentStatus.DEGRADED
            logger.warning(f"Component {self.name} marked as degraded")
    
    def is_operational(self) -> bool:
        """Check if component is operational."""
        return self.status == ComponentStatus.OPERATIONAL
    
    def is_available(self) -> bool:
        """Check if component is available (operational or degraded)."""
        return self.status in [ComponentStatus.OPERATIONAL, ComponentStatus.DEGRADED]


class GracefulDegradationManager:
    """Manages graceful degradation of system functionality."""
    
    def __init__(self):
        self.components: Dict[str, ComponentState] = {}
        self.disabled_features: Set[FeatureFlag] = set()
        self.degradation_level = DegradationLevel.FULL_FUNCTIONALITY
    
    def register_component(self, name: str) -> ComponentState:
        """Register a component for tracking."""
        if name not in self.components:
            self.components[name] = ComponentState(name)
            logger.info(f"Registered component: {name}")
        return self.components[name]
    
    def get_component(self, name: str) -> Optional[ComponentState]:
        """Get component state."""
        return self.components.get(name)
    
    def record_component_success(self, name: str):
        """Record successful component operation."""
        component = self.get_component(name)
        if component:
            component.record_success()
            self._update_degradation_level()
    
    def record_component_failure(self, name: str):
        """Record failed component operation."""
        component = self.get_component(name)
        if component:
            component.record_failure()
            self._update_degradation_level()
            self._apply_degradation_strategy(name)
    
    def is_feature_enabled(self, feature: FeatureFlag) -> bool:
        """Check if a feature is enabled."""
        return feature not in self.disabled_features
    
    def disable_feature(self, feature: FeatureFlag, reason: str = ""):
        """Disable a feature."""
        if feature not in self.disabled_features:
            self.disabled_features.add(feature)
            logger.warning(f"Disabled feature {feature.value}: {reason}")
            self._update_degradation_level()
    
    def enable_feature(self, feature: FeatureFlag):
        """Enable a feature."""
        if feature in self.disabled_features:
            self.disabled_features.discard(feature)
            logger.info(f"Enabled feature {feature.value}")
            self._update_degradation_level()
    
    def get_degradation_level(self) -> DegradationLevel:
        """Get current system degradation level."""
        return self.degradation_level
    
    def get_available_features(self) -> List[FeatureFlag]:
        """Get list of currently available features."""
        all_features = set(FeatureFlag)
        return list(all_features - self.disabled_features)
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            "degradation_level": self.degradation_level.value,
            "disabled_features": [f.value for f in self.disabled_features],
            "available_features": [f.value for f in self.get_available_features()],
            "components": {
                name: {
                    "status": comp.status.value,
                    "failure_count": comp.failure_count,
                    "consecutive_failures": comp.consecutive_failures,
                    "last_failure": comp.last_failure_time.isoformat() if comp.last_failure_time else None,
                    "last_success": comp.last_success_time.isoformat() if comp.last_success_time else None
                }
                for name, comp in self.components.items()
            }
        }
    
    def _update_degradation_level(self):
        """Update overall system degradation level."""
        # Count component statuses
        total_components = len(self.components)
        if total_components == 0:
            self.degradation_level = DegradationLevel.FULL_FUNCTIONALITY
            return
        
        failed_count = sum(1 for c in self.components.values() if c.status == ComponentStatus.FAILED)
        degraded_count = sum(1 for c in self.components.values() if c.status == ComponentStatus.DEGRADED)
        disabled_features_count = len(self.disabled_features)
        
        # Determine degradation level
        failed_ratio = failed_count / total_components
        degraded_ratio = (failed_count + degraded_count) / total_components
        
        if failed_ratio >= 0.5:
            new_level = DegradationLevel.MINIMAL_FUNCTIONALITY
        elif failed_ratio >= 0.3 or disabled_features_count >= 4:
            new_level = DegradationLevel.SEVERE_DEGRADATION
        elif degraded_ratio >= 0.5 or disabled_features_count >= 2:
            new_level = DegradationLevel.MODERATE_DEGRADATION
        elif degraded_ratio >= 0.2 or disabled_features_count >= 1:
            new_level = DegradationLevel.MINOR_DEGRADATION
        else:
            new_level = DegradationLevel.FULL_FUNCTIONALITY
        
        if new_level != self.degradation_level:
            logger.warning(
                f"System degradation level changed: {self.degradation_level.value} -> {new_level.value}"
            )
            self.degradation_level = new_level
    
    def _apply_degradation_strategy(self, failed_component: str):
        """Apply degradation strategy based on failed component."""
        component = self.get_component(failed_component)
        if not component or component.status != ComponentStatus.FAILED:
            return
        
        # Map components to features and apply degradation
        degradation_map = {
            "speech_to_text": [FeatureFlag.VOICE_INPUT],
            "text_to_speech": [FeatureFlag.VOICE_OUTPUT],
            "ai_service": [FeatureFlag.AI_REASONING],
            "knowledge_base": [FeatureFlag.KNOWLEDGE_SEARCH],
            "language_detector": [FeatureFlag.LANGUAGE_DETECTION],
            "intent_classifier": [FeatureFlag.INTENT_CLASSIFICATION],
            "cache": [FeatureFlag.CACHING]
        }
        
        features_to_disable = degradation_map.get(failed_component, [])
        for feature in features_to_disable:
            self.disable_feature(feature, f"Component {failed_component} failed")
    
    def get_user_message(self, language: LanguageCode) -> Optional[str]:
        """Get user-facing message about current degradation."""
        if self.degradation_level == DegradationLevel.FULL_FUNCTIONALITY:
            return None
        
        messages = {
            DegradationLevel.MINOR_DEGRADATION: {
                LanguageCode.HINDI: "कुछ सुविधाएं अस्थायी रूप से सीमित हैं, लेकिन हम आपकी मदद कर सकते हैं।",
                LanguageCode.TELUGU: "కొన్ని ఫీచర్లు తాత్కాలికంగా పరిమితం చేయబడ్డాయి, కానీ మేము మీకు సహాయం చేయగలము.",
                LanguageCode.ENGLISH: "Some features are temporarily limited, but we can still help you."
            },
            DegradationLevel.MODERATE_DEGRADATION: {
                LanguageCode.HINDI: "कुछ सेवाएं अनुपलब्ध हैं। हम बुनियादी सहायता प्रदान कर सकते हैं।",
                LanguageCode.TELUGU: "కొన్ని సేవలు అందుబాటులో లేవు. మేము ప్రాథమిక సహాయం అందించగలము.",
                LanguageCode.ENGLISH: "Some services are unavailable. We can provide basic assistance."
            },
            DegradationLevel.SEVERE_DEGRADATION: {
                LanguageCode.HINDI: "सिस्टम सीमित मोड में चल रहा है। केवल बुनियादी कार्य उपलब्ध हैं।",
                LanguageCode.TELUGU: "సిస్టమ్ పరిమిత మోడ్‌లో నడుస్తోంది. ప్రాథమిక విధులు మాత్రమే అందుబాటులో ఉన్నాయి.",
                LanguageCode.ENGLISH: "System is running in limited mode. Only basic functions are available."
            },
            DegradationLevel.MINIMAL_FUNCTIONALITY: {
                LanguageCode.HINDI: "सिस्टम में गंभीर समस्याएं हैं। कृपया बाद में कोशिश करें।",
                LanguageCode.TELUGU: "సిస్టమ్‌లో తీవ్రమైన సమస్యలు ఉన్నాయి. దయచేసి తర్వాత ప్రయత్నించండి.",
                LanguageCode.ENGLISH: "System is experiencing severe issues. Please try again later."
            }
        }
        
        level_messages = messages.get(self.degradation_level, {})
        return level_messages.get(language, level_messages.get(LanguageCode.ENGLISH))


# Global graceful degradation manager
_degradation_manager = GracefulDegradationManager()


def get_degradation_manager() -> GracefulDegradationManager:
    """Get the global graceful degradation manager."""
    return _degradation_manager


def initialize_degradation_tracking():
    """Initialize degradation tracking for all components."""
    manager = get_degradation_manager()
    
    # Register all system components
    components = [
        "speech_to_text",
        "text_to_speech",
        "language_detector",
        "intent_classifier",
        "ai_service",
        "knowledge_base",
        "cache",
        "database"
    ]
    
    for component in components:
        manager.register_component(component)
    
    logger.info("Initialized graceful degradation tracking")


def with_degradation_tracking(component_name: str):
    """Decorator to track component success/failure for graceful degradation."""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            manager = get_degradation_manager()
            
            try:
                result = await func(*args, **kwargs)
                manager.record_component_success(component_name)
                return result
            except Exception as e:
                manager.record_component_failure(component_name)
                raise e
        
        return wrapper
    return decorator

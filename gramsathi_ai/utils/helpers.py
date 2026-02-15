"""Utility helper functions for GramSathi AI."""

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
import re
import unicodedata

from ..models.base import LanguageCode


def generate_id() -> str:
    """Generate a unique identifier."""
    return str(uuid.uuid4())


def generate_session_id() -> str:
    """Generate a session identifier."""
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    random_part = str(uuid.uuid4())[:8]
    return f"session_{timestamp}_{random_part}"


def hash_text(text: str) -> str:
    """Generate SHA-256 hash of text."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def normalize_text(text: str) -> str:
    """Normalize text for processing."""
    if not text:
        return ""
    
    # Unicode normalization
    text = unicodedata.normalize('NFKC', text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())
    
    return text


def clean_audio_text(text: str) -> str:
    """Clean text from speech recognition."""
    if not text:
        return ""
    
    # Remove common speech recognition artifacts
    text = re.sub(r'\[.*?\]', '', text)  # Remove bracketed content
    text = re.sub(r'\(.*?\)', '', text)  # Remove parenthetical content
    text = re.sub(r'[^\w\s\u0900-\u097F\u0C00-\u0C7F]', ' ', text)  # Keep only words and Devanagari/Telugu
    
    return normalize_text(text)


def detect_language_simple(text: str) -> Optional[LanguageCode]:
    """Simple language detection based on character sets."""
    if not text:
        return None
    
    # Count characters in different scripts
    devanagari_count = len(re.findall(r'[\u0900-\u097F]', text))
    telugu_count = len(re.findall(r'[\u0C00-\u0C7F]', text))
    latin_count = len(re.findall(r'[a-zA-Z]', text))
    
    total_chars = len(re.findall(r'\w', text))
    if total_chars == 0:
        return None
    
    # Calculate percentages
    devanagari_pct = devanagari_count / total_chars
    telugu_pct = telugu_count / total_chars
    latin_pct = latin_count / total_chars
    
    # Determine language based on script prevalence
    if telugu_pct > 0.3:
        return LanguageCode.TELUGU
    elif devanagari_pct > 0.3:
        return LanguageCode.HINDI
    elif latin_pct > 0.7:
        return LanguageCode.ENGLISH
    
    return None


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to maximum length."""
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def extract_keywords(text: str, max_keywords: int = 10) -> List[str]:
    """Extract keywords from text."""
    if not text:
        return []
    
    # Simple keyword extraction - split on whitespace and punctuation
    words = re.findall(r'\w+', text.lower())
    
    # Filter out common stop words (basic list)
    stop_words = {
        'और', 'का', 'की', 'के', 'में', 'से', 'को', 'है', 'हैं', 'था', 'थे', 'होगा', 'होंगे',
        'మరియు', 'యొక్క', 'లో', 'నుండి', 'కు', 'ఉంది', 'ఉన్నాయి', 'ఉంటుంది', 'ఉంటాయి',
        'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were'
    }
    
    keywords = [word for word in words if word not in stop_words and len(word) > 2]
    
    # Return unique keywords, limited to max_keywords
    return list(dict.fromkeys(keywords))[:max_keywords]


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human-readable string."""
    if seconds < 1:
        return f"{int(seconds * 1000)}ms"
    elif seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = int(seconds % 60)
        return f"{minutes}m {remaining_seconds}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}h {minutes}m"


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe storage."""
    # Remove or replace unsafe characters
    filename = re.sub(r'[^\w\-_\.]', '_', filename)
    # Remove multiple underscores
    filename = re.sub(r'_+', '_', filename)
    # Remove leading/trailing underscores
    filename = filename.strip('_')
    
    return filename or "unnamed_file"


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 100) -> List[str]:
    """Split text into overlapping chunks."""
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        
        # Try to break at word boundary
        if end < len(text):
            # Look for space within the last 100 characters
            space_pos = text.rfind(' ', end - 100, end)
            if space_pos > start:
                end = space_pos
        
        chunks.append(text[start:end].strip())
        start = end - overlap
        
        if start >= len(text):
            break
    
    return chunks


def merge_dicts(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """Merge two dictionaries recursively."""
    result = dict1.copy()
    
    for key, value in dict2.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value)
        else:
            result[key] = value
    
    return result


def validate_audio_format(audio_data: bytes) -> Dict[str, Any]:
    """Validate audio format and extract metadata."""
    if not audio_data:
        return {"valid": False, "error": "Empty audio data"}
    
    # Basic validation - check for common audio file headers
    audio_headers = {
        b'RIFF': 'wav',
        b'ID3': 'mp3',
        b'\xff\xfb': 'mp3',
        b'\xff\xf3': 'mp3',
        b'\xff\xf2': 'mp3',
        b'OggS': 'ogg',
        b'fLaC': 'flac'
    }
    
    detected_format = None
    for header, format_name in audio_headers.items():
        if audio_data.startswith(header):
            detected_format = format_name
            break
    
    if not detected_format:
        return {"valid": False, "error": "Unknown audio format"}
    
    return {
        "valid": True,
        "format": detected_format,
        "size": len(audio_data),
        "size_mb": len(audio_data) / (1024 * 1024)
    }


def estimate_reading_time(text: str, words_per_minute: int = 150) -> float:
    """Estimate reading time in seconds."""
    if not text:
        return 0.0
    
    word_count = len(text.split())
    return (word_count / words_per_minute) * 60


def format_indian_number(number: Union[int, float]) -> str:
    """Format number in Indian numbering system (lakhs, crores)."""
    if number < 1000:
        return str(number)
    elif number < 100000:  # Less than 1 lakh
        return f"{number:,}"
    elif number < 10000000:  # Less than 1 crore
        lakhs = number / 100000
        return f"{lakhs:.1f} lakh" if lakhs != int(lakhs) else f"{int(lakhs)} lakh"
    else:  # 1 crore or more
        crores = number / 10000000
        return f"{crores:.1f} crore" if crores != int(crores) else f"{int(crores)} crore"


def get_age_group(age: int) -> str:
    """Get age group category."""
    if age < 18:
        return "minor"
    elif age < 25:
        return "youth"
    elif age < 35:
        return "young_adult"
    elif age < 50:
        return "adult"
    elif age < 65:
        return "middle_aged"
    else:
        return "senior"


def is_valid_phone_number(phone: str) -> bool:
    """Validate Indian phone number format."""
    # Remove all non-digit characters
    digits = re.sub(r'\D', '', phone)
    
    # Check for valid Indian mobile number patterns
    if len(digits) == 10 and digits[0] in '6789':
        return True
    elif len(digits) == 12 and digits.startswith('91') and digits[2] in '6789':
        return True
    elif len(digits) == 13 and digits.startswith('+91') and digits[3] in '6789':
        return True
    
    return False


def anonymize_text(text: str) -> str:
    """Anonymize sensitive information in text."""
    if not text:
        return text
    
    # Replace phone numbers
    text = re.sub(r'\b\d{10}\b', '[PHONE]', text)
    text = re.sub(r'\b\+91\d{10}\b', '[PHONE]', text)
    
    # Replace email addresses
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', text)
    
    # Replace Aadhaar numbers (12 digits)
    text = re.sub(r'\b\d{4}\s?\d{4}\s?\d{4}\b', '[AADHAAR]', text)
    
    # Replace PAN numbers
    text = re.sub(r'\b[A-Z]{5}\d{4}[A-Z]\b', '[PAN]', text)
    
    return text
import os
import re
from config import MAX_AUDIO_FILE_MB

def validate_audio_file(path: str) -> tuple[bool, str]:
    if not os.path.exists(path):
        return False, "File does not exist."
    if not (path.lower().endswith('.mp3') or path.lower().endswith('.wav')):
        return False, "File must be MP3 or WAV."
    if os.path.getsize(path) > MAX_AUDIO_FILE_MB * 1024 * 1024:
        return False, f"File exceeds maximum size of {MAX_AUDIO_FILE_MB}MB."
    return True, ""

def validate_study_minutes(value) -> tuple[bool, str]:
    try:
        val = int(value)
        if 1 <= val <= 300:
            return True, ""
        return False, "Study minutes must be between 1 and 300."
    except (ValueError, TypeError):
        return False, "Study minutes must be an integer."

def validate_break_minutes(value) -> tuple[bool, str]:
    try:
        val = int(value)
        if 1 <= val <= 60:
            return True, ""
        return False, "Break minutes must be between 1 and 60."
    except (ValueError, TypeError):
        return False, "Break minutes must be an integer."

def validate_api_key(key: str) -> tuple[bool, str]:
    if not key:
        return False, "API key cannot be empty."
    if not key.startswith('AI'):
        return False, "API key must start with 'AI'."
    return True, ""

def sanitize_username(name: str) -> str:
    cleaned = name.replace('_', ' ')
    sanitized = re.sub(r'[^a-zA-Z0-9\s]', '', cleaned).strip()
    # Normalize multiple spaces and title case
    sanitized = ' '.join(sanitized.split()).title()
    return sanitized[:30]

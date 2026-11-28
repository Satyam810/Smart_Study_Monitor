import json
import time
import logging
from pathlib import Path
from typing import Optional, Dict

from .tts_engine import TTSEngine

try:
    import pygame
    HAS_PYGAME = True
except ImportError:
    HAS_PYGAME = False

logger = logging.getLogger(__name__)

# Configurable cooldowns (in seconds)
COOLDOWNS = {
    'face_absent': 5,
    'drowsy_hard': 5,
    'phone': 10,
    'drowsy_soft': 15,
    'head_away': 10,
    'posture': 20,
    'focus_drop': 30,
    'yawn_tired': 60,
    'milestone_25': 0,
    'milestone_60': 0,
    'break_time': 0,
    'session_start': 0,
    'session_end': 0,
    'focus_mode_on': 0,
    'focus_mode_off': 0,
}

PRIORITIES = {
    'face_absent': 5,
    'drowsy_hard': 4,
    'phone': 3,
    'drowsy_soft': 2,
    'head_away': 2,
    'posture': 1,
    'focus_drop': 1,
    'yawn_tired': 0,
    'milestone_25': 0,
    'milestone_60': 0,
    'break_time': 0,
    'session_start': 0,
    'session_end': 0,
    'focus_mode_on': 0,
    'focus_mode_off': 0,
}

class AlarmManager:
    """Priority-based, dual-mode alarm controller.
    
    Modes:
      'tts' - uses TTSEngine for spoken voice alerts
      'fun' - plays MP3 files from user's audio library
    
    Priority levels (highest wins when multiple alerts fire):
      5 = face_absent
      4 = drowsy_hard  
      3 = phone
      2 = drowsy_soft
      2 = head_away
      1 = posture
      1 = focus_drop
      0 = yawn (only when alert_level==2)
      0 = milestone / break_time
    """
    
    def __init__(self, user_name: str = 'Friend'):
        global HAS_PYGAME
        self.user_name = user_name
        self.mode = 'tts'
        self.volume = 1.0

        self._tts = TTSEngine()
        self._tts.configure(rate=150, volume=self.volume, user_name=self.user_name)

        self._fun_assignments: Dict[str, str] = {}
        self._last_played: Dict[str, float] = {}

        if HAS_PYGAME:
            try:
                pygame.mixer.init()
            except Exception as e:
                logger.warning(f"Could not initialize pygame.mixer: {e}")
                HAS_PYGAME = False
                
    def set_mode(self, mode: str) -> None:
        """'tts' or 'fun'"""
        if mode == 'fun' and not HAS_PYGAME:
            logger.warning("pygame is not available. Falling back to TTS mode.")
            self.mode = 'tts'
        else:
            self.mode = mode if mode in ('tts', 'fun') else 'tts'
            
    def get_mode(self) -> str:
        return self.mode
        
    def trigger(self, alert_key: str, force: bool = False) -> bool:
        """Fire an alert if cooldown allows. Returns True if alert fired."""
        now = time.monotonic()
        cooldown = COOLDOWNS.get(alert_key, 10)
        
        if not force:
            last_time = self._last_played.get(alert_key, 0.0)
            if now - last_time < cooldown:
                return False
                
        self._last_played[alert_key] = now
        priority = PRIORITIES.get(alert_key, 0)
        
        if self.mode == 'fun' and alert_key in self._fun_assignments and HAS_PYGAME:
            filepath = self._fun_assignments[alert_key]
            if Path(filepath).exists():
                self._play_fun_audio(filepath)
                return True
            else:
                logger.warning(f"Audio file {filepath} not found. Falling back to TTS.")
                
        # Fallback or primary TTS mode
        # High priority skips queue in TTS engine
        self._tts.speak(alert_key, priority=1 if priority >= 4 else 0)
        return True
        
    def _play_fun_audio(self, filepath: str) -> None:
        if not HAS_PYGAME:
            return
        try:
            pygame.mixer.music.load(filepath)
            pygame.mixer.music.set_volume(self.volume)
            pygame.mixer.music.play()
        except Exception as e:
            logger.error(f"Error playing audio file {filepath}: {e}")
            
    def set_fun_audio(self, alert_key: str, filename: Optional[str]) -> None:
        """Assign a filename from audio/library/ to an alert key."""
        if filename:
            self._fun_assignments[alert_key] = filename
        elif alert_key in self._fun_assignments:
            del self._fun_assignments[alert_key]
            
    def get_fun_audio_assignments(self) -> Dict[str, str]:
        return dict(self._fun_assignments)
        
    def preview_audio(self, filename: str) -> None:
        """Play an audio file once for preview (non-blocking)."""
        self._play_fun_audio(filename)
        
    def stop_all(self) -> None:
        self._tts.stop()
        if HAS_PYGAME and pygame.mixer.get_init():
            pygame.mixer.music.stop()
            
    def set_volume(self, volume: float) -> None:
        """0.0 - 1.0"""
        self.volume = max(0.0, min(1.0, volume))
        self._tts.configure(rate=150, volume=self.volume, user_name=self.user_name)
        if HAS_PYGAME and pygame.mixer.get_init():
            pygame.mixer.music.set_volume(self.volume)
            
    def set_user_name(self, name: str) -> None:
        self.user_name = name
        self._tts.configure(rate=150, volume=self.volume, user_name=self.user_name)
        
    def is_busy(self) -> bool:
        if self._tts.is_speaking():
            return True
        if HAS_PYGAME and pygame.mixer.get_init():
            return pygame.mixer.music.get_busy()
        return False
        
    def save_assignments(self, path: Path) -> None:
        """Persist fun audio assignments to JSON."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self._fun_assignments, f, indent=4)
        except Exception as e:
            logger.error(f"Failed to save assignments to {path}: {e}")
            
    def load_assignments(self, path: Path) -> None:
        """Load persisted assignments from JSON."""
        try:
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    self._fun_assignments = json.load(f)
        except Exception as e:
            logger.error(f"Failed to load assignments from {path}: {e}")

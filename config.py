"""
config.py - Central configuration for Smart Study Monitor
All thresholds, paths, and constants live here.
Modify values here to tune detector sensitivity.
"""
import os
from pathlib import Path

# --- Project Root ---
ROOT_DIR = Path(__file__).parent.resolve()
DATA_DIR = ROOT_DIR / "data"
SESSIONS_DIR = DATA_DIR / "sessions"
AUDIO_LIBRARY_DIR = ROOT_DIR / "audio" / "library"
ASSETS_DIR = ROOT_DIR / "assets"
DB_PATH = DATA_DIR / "study_monitor.db"
USER_CONFIG_PATH = DATA_DIR / "user_config.json"
QUOTES_PATH = ASSETS_DIR / "quotes.txt"

for _d in [DATA_DIR, SESSIONS_DIR, AUDIO_LIBRARY_DIR, ASSETS_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

# --- Camera ---
CAMERA_INDEX: int = 0
CAMERA_WIDTH: int = 640
CAMERA_HEIGHT: int = 480
CAMERA_FPS: int = 30

# --- Drowsiness Detection (Eye Aspect Ratio) ---
EYE_TOP_IDX: int = 159
EYE_BOTTOM_IDX: int = 145
FACE_LEFT_IDX: int = 130
FACE_RIGHT_IDX: int = 243
EAR_THRESHOLD: float = 11.0
SLEEP_FRAMES_SOFT: int = 15
SLEEP_FRAMES_HARD: int = 45
SLEEP_ALERT_COOLDOWN_S: float = 30.0

# --- Yawn Detection (Mouth Aspect Ratio) ---
MOUTH_TOP_IDX: int = 13
MOUTH_BOTTOM_IDX: int = 14
MOUTH_LEFT_IDX: int = 78
MOUTH_RIGHT_IDX: int = 308
MAR_THRESHOLD: float = 0.55
MAR_CONFIRM_FRAMES: int = 4
YAWN_SILENT_BELOW: int = 5
YAWN_HUD_BELOW: int = 7
YAWN_ALERT_FROM: int = 7
YAWN_ALERT_STEP: int = 3
YAWN_FREQUENCY_WINDOW_S: int = 600
YAWN_FREQUENCY_LIMIT: int = 4
YAWN_SOUND_COOLDOWN_S: float = 90.0

# --- Face Absent ---
FACE_ABSENT_FRAMES: int = 20
FACE_ABSENT_COOLDOWN_S: float = 15.0

# --- Phone Detection ---
YOLO_MODEL_PATH: str = "yolov8n.pt"
PHONE_CLASS_NAME: str = "cell phone"
PHONE_CONFIDENCE: float = 0.50
PHONE_ALERT_COOLDOWN_S: float = 20.0

# --- Head Pose ---
HEAD_YAW_LIMIT: float = 30.0
HEAD_PITCH_LIMIT: float = 25.0
HEAD_ALERT_HOLD_S: float = 3.0
HEAD_ALERT_COOLDOWN_S: float = 20.0

# --- Posture ---
POSTURE_LEAN_RATIO: float = 1.4
POSTURE_SLOUCH_PX: int = 30
POSTURE_CALIBRATION_S: int = 3
POSTURE_ALERT_COOLDOWN_S: float = 30.0

# --- Focus Score Weights ---
FOCUS_WEIGHT_DROWSY: float = 40.0
FOCUS_WEIGHT_PHONE: float = 35.0
FOCUS_WEIGHT_AWAY: float = 15.0
FOCUS_WEIGHT_POSTURE: float = 10.0
FOCUS_YAWN_PENALTY: float = 2.0
FOCUS_UPDATE_INTERVAL_S: float = 1.0

# --- Timer Defaults ---
DEFAULT_STUDY_MIN: int = 25
DEFAULT_SHORT_BREAK_MIN: int = 5
DEFAULT_LONG_BREAK_MIN: int = 15
DEFAULT_SESSIONS_BEFORE_LONG: int = 4

# --- Audio ---
AUDIO_MODE_TTS: str = "tts"
AUDIO_MODE_FUN: str = "fun"
DEFAULT_AUDIO_MODE: str = AUDIO_MODE_TTS
TTS_RATE: int = 175
TTS_VOLUME: float = 0.9
MAX_AUDIO_FILE_MB: int = 10

ALERT_DROWSY: str = "drowsy"
ALERT_FACE_ABSENT: str = "face_absent"
ALERT_PHONE: str = "phone"
ALERT_YAWN: str = "yawn"
ALERT_HEAD: str = "head_away"
ALERT_POSTURE: str = "posture"
ALERT_BREAK: str = "break_time"
ALERT_MILESTONE: str = "milestone"
ALERT_FOCUS_DROP: str = "focus_drop"

DEFAULT_FUN_AUDIO: dict = {
    ALERT_DROWSY:      "alarm.mp3",
    ALERT_FACE_ABSENT: "faudio.mp3",
    ALERT_PHONE:       "paudio.mp3",
    ALERT_YAWN:        None,
    ALERT_HEAD:        None,
    ALERT_BREAK:       None,
    ALERT_POSTURE:     None,
    ALERT_MILESTONE:   None,
    ALERT_FOCUS_DROP:  None,
}

# --- UI ---
APP_TITLE: str = "Smart Study Monitor"
APP_WIDTH: int = 1200
APP_HEIGHT: int = 750
APP_MIN_WIDTH: int = 1000
APP_MIN_HEIGHT: int = 650

# --- Analytics ---
FOCUS_SCORE_GOOD: int = 80
FOCUS_SCORE_OK: int = 55
STREAK_RESET_HOUR: int = 4

# --- Production / Logging ---
LOG_LEVEL: str = "INFO"
LOG_DIR = DATA_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
MAX_LOG_FILES: int = 30
GEMINI_MODEL: str = "gemini-1.5-flash"
GEMINI_TIMEOUT_S: int = 15

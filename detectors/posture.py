"""
detectors/posture.py  
Posture detection using MediaPipe Pose landmarks.
Detects forward lean (too close to screen) and shoulder drop (slouching).
"""
from dataclasses import dataclass
import time
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

@dataclass
class PostureResult:
    posture_ok: bool = True
    issue: str = ''         # 'forward_lean' | 'slouching' | ''
    alert_triggered: bool = False
    calibrated: bool = False
    calibration_progress: float = 0.0  # 0.0 to 1.0 during calibration phase

class PostureDetector:
    """
    Detects two posture problems:
    
    1. Forward Lean: face area in frame grows > POSTURE_LEAN_RATIO × baseline
       (student leaning toward screen)
    
    2. Shoulder Drop / Slouch: average shoulder Y-coordinate drops more than
       POSTURE_SLOUCH_PX pixels below calibrated baseline
       (higher Y = lower on screen in image coordinates)
    
    Requires a 3-second calibration at session start.
    MediaPipe Pose landmark indices used:
      - Left shoulder: 11
      - Right shoulder: 12
      - Nose: 0  (for face size proxy)
      - Left ear: 7
      - Right ear: 8
    """
    
    def __init__(self):
        from config import (POSTURE_LEAN_RATIO, POSTURE_SLOUCH_PX,
                            POSTURE_CALIBRATION_S, POSTURE_ALERT_COOLDOWN_S)
        self._lean_ratio = POSTURE_LEAN_RATIO
        self._slouch_px = POSTURE_SLOUCH_PX
        self._calibration_s = POSTURE_CALIBRATION_S
        self._cooldown_s = POSTURE_ALERT_COOLDOWN_S
        
        # Baseline values (set during calibration)
        self._baseline_face_width: Optional[float] = None
        self._baseline_shoulder_y: Optional[float] = None
        
        # Calibration state
        self._calibration_start: Optional[float] = None
        self._calibration_samples_face: list = []
        self._calibration_samples_shoulder: list = []
        self._calibrated = False
        
        self._last_alert_time: float = 0.0
    
    def start_calibration(self):
        """Call this when a session starts to begin the baseline capture."""
        self._calibration_start = time.monotonic()
        self._calibration_samples_face.clear()
        self._calibration_samples_shoulder.clear()
        self._calibrated = False
        self._baseline_face_width = None
        self._baseline_shoulder_y = None
        logger.info('Posture calibration started')
    
    def detect(self, pose_landmarks, face_landmarks, frame_shape: Tuple[int, int]) -> PostureResult:
        """
        Args:
            pose_landmarks: MediaPipe Pose landmark list (33 landmarks) or None
            face_landmarks: MediaPipe Face Mesh landmark list or None (for face width)
            frame_shape: (height, width)
        """
        h, w = frame_shape[:2]
        
        # --- CALIBRATION PHASE ---
        if not self._calibrated:
            if self._calibration_start is None:
                return PostureResult(calibrated=False, calibration_progress=0.0)
            
            elapsed = time.monotonic() - self._calibration_start
            progress = min(elapsed / self._calibration_s, 1.0)
            
            # Collect samples
            if pose_landmarks and face_landmarks:
                # Face width from ear to ear
                left_ear  = face_landmarks[234]  # left ear landmark in face mesh
                right_ear = face_landmarks[454]
                face_width = abs(right_ear.x - left_ear.x) * w
                self._calibration_samples_face.append(face_width)
                
                # Shoulder Y average
                ls = pose_landmarks.landmark[11]
                rs = pose_landmarks.landmark[12]
                shoulder_y = ((ls.y + rs.y) / 2) * h
                self._calibration_samples_shoulder.append(shoulder_y)
            
            if elapsed >= self._calibration_s:
                if self._calibration_samples_face and self._calibration_samples_shoulder:
                    self._baseline_face_width = sum(self._calibration_samples_face) / len(self._calibration_samples_face)
                    self._baseline_shoulder_y = sum(self._calibration_samples_shoulder) / len(self._calibration_samples_shoulder)
                    self._calibrated = True
                    logger.info(f'Posture calibrated: face_w={self._baseline_face_width:.1f}px, shoulder_y={self._baseline_shoulder_y:.1f}px')
                else:
                    # Retry calibration if no data
                    self._calibration_start = time.monotonic()
            
            return PostureResult(calibrated=False, calibration_progress=progress)
        
        # --- DETECTION PHASE ---
        if not pose_landmarks or not face_landmarks:
            return PostureResult(calibrated=True, posture_ok=True)
        
        try:
            issue = ''
            
            # Check forward lean
            left_ear  = face_landmarks[234]
            right_ear = face_landmarks[454]
            current_face_width = abs(right_ear.x - left_ear.x) * w
            if current_face_width > self._baseline_face_width * self._lean_ratio:
                issue = 'forward_lean'
            
            # Check shoulder drop
            if not issue:
                ls = pose_landmarks.landmark[11]
                rs = pose_landmarks.landmark[12]
                current_shoulder_y = ((ls.y + rs.y) / 2) * h
                # In image coords, higher Y = lower on screen = slouching
                drop = current_shoulder_y - self._baseline_shoulder_y
                if drop > self._slouch_px:
                    issue = 'slouching'
            
            posture_ok = (issue == '')
            
            # Alert with cooldown
            now = time.monotonic()
            alert = False
            if not posture_ok and (now - self._last_alert_time >= self._cooldown_s):
                alert = True
                self._last_alert_time = now
            
            return PostureResult(
                posture_ok=posture_ok,
                issue=issue,
                alert_triggered=alert,
                calibrated=True
            )
            
        except Exception as e:
            logger.debug(f'PostureDetector error: {e}')
            return PostureResult(calibrated=True, posture_ok=True)
    
    def reset(self):
        """Reset for a new session (re-calibrates)."""
        self._calibrated = False
        self._calibration_start = None
        self._calibration_samples_face.clear()
        self._calibration_samples_shoulder.clear()
        self._last_alert_time = 0.0
    
    @property
    def is_calibrated(self) -> bool:
        return self._calibrated

import time
import math
from dataclasses import dataclass
import config

@dataclass
class DrowsinessResult:
    is_drowsy: bool
    is_soft_alert: bool
    ear_ratio: float
    closed_frames: int
    alert_level: int
    alert_triggered: bool = False

class DrowsinessDetector:
    def __init__(self, ear_threshold: float | None = None):
        self.closed_frames = 0
        self.last_alert_time = 0.0
        self.ear_threshold = float(ear_threshold) if ear_threshold is not None else config.EAR_THRESHOLD

    def _calculate_ear(self, landmarks) -> float:
        try:
            def dist(p1, p2):
                if hasattr(p1, 'x') and hasattr(p1, 'y'):
                    return math.hypot(p1.x - p2.x, p1.y - p2.y)
                return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

            top = landmarks[config.EYE_TOP_IDX]
            bottom = landmarks[config.EYE_BOTTOM_IDX]
            left = landmarks[config.FACE_LEFT_IDX]
            right = landmarks[config.FACE_RIGHT_IDX]

            eye_height = dist(top, bottom)
            face_width = dist(left, right)
            if face_width == 0:
                return 100.0
            return (eye_height / face_width) * 100.0
        except (IndexError, TypeError):
            return 100.0

    def detect(self, face_landmarks, face_detector=None) -> DrowsinessResult:
        if face_landmarks is None:
            return DrowsinessResult(False, False, 100.0, self.closed_frames, 0, False)

        ear = self._calculate_ear(face_landmarks)

        if ear < self.ear_threshold:
            self.closed_frames += 1
        else:
            self.closed_frames = max(0, self.closed_frames - 1)

        is_soft = self.closed_frames >= config.SLEEP_FRAMES_SOFT
        is_hard = self.closed_frames >= config.SLEEP_FRAMES_HARD

        alert_level = 0
        if is_hard:
            alert_level = 2
        elif is_soft:
            alert_level = 1

        alert_triggered = False
        if alert_level > 0 and self.can_alert():
            alert_triggered = True
            self.mark_alerted()

        return DrowsinessResult(
            is_drowsy=is_hard,
            is_soft_alert=is_soft and not is_hard,
            ear_ratio=ear,
            closed_frames=self.closed_frames,
            alert_level=alert_level,
            alert_triggered=alert_triggered
        )

    def reset(self):
        self.closed_frames = 0

    def can_alert(self) -> bool:
        return (time.monotonic() - self.last_alert_time) >= config.SLEEP_ALERT_COOLDOWN_S

    def mark_alerted(self):
        self.last_alert_time = time.monotonic()

import time
import math
from dataclasses import dataclass
import config

@dataclass
class YawnResult:
    yawn_confirmed: bool
    current_mar: float
    session_yawn_count: int
    alert_level: int
    frequency_alert: bool
    hud_message: str

class YawnDetector:
    def __init__(self):
        self.session_yawn_count = 0
        self.consecutive_frames = 0
        self.in_yawn = False
        self.last_sound_alert_time = 0.0
        self.yawn_timestamps = []

    def _calculate_mar(self, landmarks) -> float:
        try:
            def dist(p1, p2):
                if hasattr(p1, 'x') and hasattr(p1, 'y'):
                    return math.hypot(p1.x - p2.x, p1.y - p2.y)
                return math.hypot(p1[0] - p2[0], p1[1] - p2[1])

            top = landmarks[config.MOUTH_TOP_IDX]
            bottom = landmarks[config.MOUTH_BOTTOM_IDX]
            left = landmarks[config.MOUTH_LEFT_IDX]
            right = landmarks[config.MOUTH_RIGHT_IDX]

            height = dist(top, bottom)
            width = dist(left, right)
            if width == 0:
                return 0.0
            return height / width
        except (IndexError, TypeError):
            return 0.0

    def detect(self, face_landmarks, face_detector=None) -> YawnResult:
        if face_landmarks is None:
            return YawnResult(False, 0.0, self.session_yawn_count, 0, False, "")

        mar = self._calculate_mar(face_landmarks)
        yawn_confirmed = False

        if mar > config.MAR_THRESHOLD:
            self.consecutive_frames += 1
            if self.consecutive_frames >= config.MAR_CONFIRM_FRAMES and not self.in_yawn:
                self.in_yawn = True
                self.session_yawn_count += 1
                yawn_confirmed = True
                self.yawn_timestamps.append(time.monotonic())
        else:
            self.consecutive_frames = 0
            self.in_yawn = False

        current_time = time.monotonic()
        self.yawn_timestamps = [t for t in self.yawn_timestamps if current_time - t <= config.YAWN_FREQUENCY_WINDOW_S]
        freq_alert = False
        if len(self.yawn_timestamps) >= config.YAWN_FREQUENCY_LIMIT and self.session_yawn_count >= 3:
            freq_alert = True

        alert_level = 0
        hud_message = ""

        if self.session_yawn_count < config.YAWN_SILENT_BELOW:
            alert_level = 0
        elif self.session_yawn_count < config.YAWN_HUD_BELOW:
            alert_level = 1
            hud_message = "Feeling a bit tired? 😴"
        else:
            if (self.session_yawn_count - config.YAWN_ALERT_FROM) % config.YAWN_ALERT_STEP == 0:
                alert_level = 2
            else:
                alert_level = 1
                hud_message = "Feeling a bit tired? 😴"

        if freq_alert:
            alert_level = 2

        if alert_level == 2 and not self.can_sound_alert():
            alert_level = 1
            hud_message = "Feeling a bit tired? 😴"

        return YawnResult(
            yawn_confirmed=yawn_confirmed,
            current_mar=mar,
            session_yawn_count=self.session_yawn_count,
            alert_level=alert_level,
            frequency_alert=freq_alert,
            hud_message=hud_message
        )

    def reset_session(self):
        self.session_yawn_count = 0
        self.consecutive_frames = 0
        self.in_yawn = False
        self.yawn_timestamps.clear()

    def can_sound_alert(self) -> bool:
        return (time.monotonic() - self.last_sound_alert_time) >= config.YAWN_SOUND_COOLDOWN_S

    def mark_sound_alerted(self):
        self.last_sound_alert_time = time.monotonic()

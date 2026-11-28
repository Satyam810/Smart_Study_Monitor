import collections

class FocusScoreTracker:
    """Tracks focus score in real time using a rolling window of frame states."""
    
    FOCUS_WEIGHT_DROWSY = 20.0
    FOCUS_WEIGHT_PHONE = 25.0
    FOCUS_WEIGHT_AWAY = 15.0
    FOCUS_WEIGHT_POSTURE = 10.0
    FOCUS_YAWN_PENALTY = 5.0

    def __init__(self):
        self.reset()
        
    def update(self,
        is_drowsy: bool,
        phone_detected: bool,
        is_looking_away: bool,
        posture_ok: bool,
        yawn_count: int,
        elapsed_s: float
    ) -> float:
        """Call every frame. Returns current focus score 0-100."""
        dt = max(0.0, elapsed_s - self._last_elapsed_s)
        self._last_elapsed_s = max(self._last_elapsed_s, elapsed_s)
        self._elapsed_s = elapsed_s
        self._yawn_count = yawn_count
        
        if is_drowsy:
            self._drowsy_s += dt
        if phone_detected:
            self._phone_s += dt
        if is_looking_away:
            self._away_s += dt
        if not posture_ok:
            self._posture_bad_s += dt

        elapsed = max(elapsed_s, 1.0)
        
        score = 100.0
        score -= (self._drowsy_s / elapsed) * self.FOCUS_WEIGHT_DROWSY
        score -= (self._phone_s / elapsed) * self.FOCUS_WEIGHT_PHONE  
        score -= (self._away_s / elapsed) * self.FOCUS_WEIGHT_AWAY
        score -= (self._posture_bad_s / elapsed) * self.FOCUS_WEIGHT_POSTURE
        score -= yawn_count * self.FOCUS_YAWN_PENALTY
        
        self._current_score = max(0.0, min(100.0, score))
        self.history.append(self._current_score)
        
        return self._current_score
    
    def get_score(self) -> float:
        return self._current_score
        
    def get_color(self) -> str:
        if self._current_score >= 80:
            return 'green'
        elif self._current_score >= 50:
            return 'yellow'
        return 'red'
        
    def reset(self):
        self._current_score = 100.0
        self.history = collections.deque(maxlen=300)
        self._drowsy_s = 0.0
        self._phone_s = 0.0
        self._away_s = 0.0
        self._posture_bad_s = 0.0
        self._yawn_count = 0
        self._elapsed_s = 0.0
        self._last_elapsed_s = 0.0
    
    @property
    def drowsy_s(self) -> float:
        return self._drowsy_s
        
    @property  
    def phone_s(self) -> float:
        return self._phone_s
        
    @property
    def away_s(self) -> float:
        return self._away_s
        
    @property
    def posture_bad_s(self) -> float:
        return self._posture_bad_s

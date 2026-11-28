"""
tests/test_core.py - Core logic unit tests for Smart Study Monitor.
"""
import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from analytics.focus_score import FocusScoreTracker
from analytics.session import SessionManager, FrameData
from analytics.consistency import ConsistencyTracker
from detectors.drowsiness import DrowsinessDetector
from detectors.yawn import YawnDetector
from utils.validators import (
    validate_study_minutes, validate_break_minutes,
    sanitize_username, validate_api_key
)


class TestFocusScore(unittest.TestCase):
    def setUp(self):
        self.tracker = FocusScoreTracker()

    def test_initial_score(self):
        self.assertEqual(self.tracker.get_score(), 100.0)
        self.assertEqual(self.tracker.get_color(), 'green')

    def test_focused_session_maintains_100(self):
        for t in range(1, 10):
            score = self.tracker.update(
                is_drowsy=False,
                phone_detected=False,
                is_looking_away=False,
                posture_ok=True,
                yawn_count=0,
                elapsed_s=float(t)
            )
        self.assertEqual(score, 100.0)

    def test_drowsiness_penalty(self):
        # 5 seconds of drowsiness out of 10s elapsed
        for _ in range(5):
            self.tracker.update(
                is_drowsy=True,
                phone_detected=False,
                is_looking_away=False,
                posture_ok=True,
                yawn_count=0,
                elapsed_s=5.0
            )
        score = self.tracker.get_score()
        self.assertLess(score, 100.0)

    def test_score_clamping(self):
        # Huge penalty should clamp to 0.0
        score = self.tracker.update(
            is_drowsy=True,
            phone_detected=True,
            is_looking_away=True,
            posture_ok=False,
            yawn_count=50,
            elapsed_s=1.0
        )
        self.assertEqual(score, 0.0)


class TestValidators(unittest.TestCase):
    def test_study_minutes_valid(self):
        valid, msg = validate_study_minutes(25)
        self.assertTrue(valid)

    def test_study_minutes_invalid(self):
        valid, msg = validate_study_minutes(0)
        self.assertFalse(valid)
        valid, msg = validate_study_minutes(500)
        self.assertFalse(valid)

    def test_break_minutes(self):
        valid, _ = validate_break_minutes(5)
        self.assertTrue(valid)
        valid, _ = validate_break_minutes(100)
        self.assertFalse(valid)

    def test_sanitize_username(self):
        self.assertEqual(sanitize_username('   satyam kumar   '), 'Satyam Kumar')
        self.assertEqual(sanitize_username('john_doe123'), 'John Doe123')


class TestSessionDatabase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / 'test_study.db'
        self.sm = SessionManager(self.db_path)

    def tearDown(self):
        try:
            self.temp_dir.cleanup()
        except Exception:
            pass

    def test_session_lifecycle(self):
        session_id = self.sm.start_session('TestUser', is_focus_mode=False)
        self.assertTrue(len(session_id) > 0)

        # Log some frames
        for i in range(1, 10):
            fd = FrameData(
                timestamp='2026-08-27T10:00:00',
                elapsed_s=float(i),
                focus_score=95.0,
                ear_ratio=14.0,
                is_drowsy=False,
                is_yawning=False,
                yawn_count=0,
                head_yaw=0.0,
                head_pitch=0.0,
                is_looking_away=False,
                phone_detected=False,
                posture_ok=True,
                alert_fired='',
                is_focus_mode=False
            )
            self.sm.log_frame(session_id, fd)

        summary = self.sm.end_session(session_id)
        self.assertIsNotNone(summary)
        self.assertEqual(summary['user_name'], 'TestUser')
        self.assertGreater(summary['duration_s'], 0)

        history = self.sm.get_history(days=7)
        self.assertEqual(len(history), 1)


class TestDetectors(unittest.TestCase):
    def _make_landmarks(self, eye_h: float, face_w: float = 100.0, mouth_h: float = 5.0, mouth_w: float = 50.0):
        pts = [(0.0, 0.0)] * 468
        pts[130] = (0.0, 0.0)
        pts[243] = (face_w, 0.0)
        pts[159] = (50.0, 0.0)
        pts[145] = (50.0, eye_h)
        pts[78] = (0.0, 50.0)
        pts[308] = (mouth_w, 50.0)
        pts[13] = (25.0, 50.0)
        pts[14] = (25.0, 50.0 + mouth_h)
        return pts

    def test_drowsiness_ear_scale_and_alerts(self):
        det = DrowsinessDetector(ear_threshold=11.0)
        open_lms = self._make_landmarks(eye_h=20.0)  # EAR = 20.0 >= 11.0
        res_open = det.detect(open_lms)
        self.assertAlmostEqual(res_open.ear_ratio, 20.0)
        self.assertFalse(res_open.is_drowsy)
        self.assertFalse(res_open.alert_triggered)

        closed_lms = self._make_landmarks(eye_h=5.0)  # EAR = 5.0 < 11.0
        res_closed = None
        for _ in range(15):
            res_closed = det.detect(closed_lms)
        self.assertEqual(res_closed.alert_level, 1)
        self.assertTrue(res_closed.is_soft_alert)
        self.assertTrue(res_closed.alert_triggered)

    def test_yawn_detector(self):
        det = YawnDetector()
        yawn_lms = self._make_landmarks(eye_h=20.0, mouth_h=40.0, mouth_w=50.0)  # MAR = 0.8 > 0.55
        res = None
        for _ in range(4):
            res = det.detect(yawn_lms)
        self.assertTrue(res.yawn_confirmed)
        self.assertEqual(res.session_yawn_count, 1)


if __name__ == '__main__':
    unittest.main()
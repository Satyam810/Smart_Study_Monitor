"""
ui/webcam_panel.py - Live webcam feed panel embedded in the GUI.
Captures frames, runs all detectors, updates the HUD overlay, emits results.
"""
import time
import threading
import logging
from typing import Callable, Optional
import tkinter as tk
import customtkinter as ctk
from PIL import Image, ImageTk
import cv2
import numpy as np

from ui.themes import (
    COLOR_BG_DARK, COLOR_DANGER, COLOR_WARNING, COLOR_SUCCESS,
    COLOR_ACCENT, COLOR_ORANGE, COLOR_TEXT_PRIMARY, FONT_BODY_BOLD
)

logger = logging.getLogger(__name__)


class DetectionResult:
    """Aggregated detection state for one frame."""
    def __init__(self):
        self.is_drowsy: bool = False
        self.drowsy_level: int = 0          # 0=ok, 1=soft, 2=hard
        self.ear_ratio: float = 0.0
        self.face_present: bool = True
        self.is_yawning: bool = False
        self.yawn_count: int = 0
        self.yawn_alert_level: int = 0      # 0=silent,1=hud,2=sound
        self.yawn_hud_msg: str = ''
        self.phone_detected: bool = False
        self.phone_conf: float = 0.0
        self.phone_bbox: Optional[tuple] = None
        self.head_yaw: float = 0.0
        self.head_pitch: float = 0.0
        self.is_looking_away: bool = False
        self.away_direction: str = ''
        self.posture_ok: bool = True
        self.posture_issue: str = ''
        self.posture_calibrated: bool = False
        self.posture_calib_progress: float = 0.0
        self.focus_mode: bool = False
        # Alerts to fire this frame
        self.alerts_to_fire: list[str] = []
        # Status string for UI
        self.status: str = 'FOCUSED'
        self.status_color: str = COLOR_SUCCESS


class WebcamPanel(ctk.CTkFrame):
    """
    Embeds a live webcam feed inside the CustomTkinter dashboard.
    Runs all detectors in a background thread at ~15 FPS to keep UI responsive.
    Calls on_result_callback(DetectionResult) every frame from the main thread.
    HUD overlays are drawn directly onto the OpenCV frame before display.
    In Focus Mode, HUD overlays are hidden from the camera view.
    """

    TARGET_FPS = 15
    FRAME_MS = int(1000 / TARGET_FPS)

    def __init__(self, parent, on_result_callback: Callable,
                 user_config: Optional[dict] = None, **kwargs):
        super().__init__(parent, fg_color=COLOR_BG_DARK,
                         corner_radius=12, **kwargs)
        self._callback = on_result_callback
        self._user_config = dict(user_config) if user_config else {}
        self._running = False
        self._focus_mode = False
        self._paused = False
        self._lock = threading.Lock()
        self._current_frame: Optional[np.ndarray] = None
        self._tk_image = None
        self._face_absent_frames = 0

        # Build camera label
        self._cam_label = tk.Label(self, bg=COLOR_BG_DARK)
        self._cam_label.pack(fill='both', expand=True)

        # Placeholder when camera not running
        self._placeholder_label = ctk.CTkLabel(
            self,
            text='📷  Camera feed will appear here\n\nPress START to begin monitoring',
            font=('Segoe UI', 14),
            text_color='#404060',
            justify='center'
        )
        self._placeholder_label.place(relx=0.5, rely=0.5, anchor='center')

        # Detector instances (lazy-initialized on start)
        self._drowsiness_det = None
        self._yawn_det = None
        self._phone_det = None
        self._head_pose_det = None
        self._posture_det = None
        self._face_detector = None
        self._pose_detector = None
        self._camera = None

        # Background detection thread
        self._thread: Optional[threading.Thread] = None

    # ─── Public API ───────────────────────────────────────────────────────────

    def start(self):
        """Initialize detectors and start the capture loop."""
        if self._running:
            return
        self._init_detectors()
        self._running = True
        self._paused = False
        self._placeholder_label.place_forget()
        self._thread = threading.Thread(target=self._capture_loop,
                                         daemon=True, name='webcam-thread')
        self._thread.start()
        self._schedule_ui_update()
        logger.info('WebcamPanel started')

    def stop(self):
        """Stop capture and release camera."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
        if self._camera:
            self._camera.release()
            self._camera = None
        self._cam_label.configure(image='')
        self._tk_image = None
        self._placeholder_label.place(relx=0.5, rely=0.5, anchor='center')
        logger.info('WebcamPanel stopped')

    def pause(self, paused: bool):
        self._paused = paused

    def set_focus_mode(self, active: bool):
        """In focus mode, suppress HUD overlays on the video feed."""
        self._focus_mode = active

    def trigger_posture_calibration(self):
        if self._posture_det:
            self._posture_det.start_calibration()

    def apply_config(self, user_config: dict):
        """Update detector thresholds dynamically from user_config."""
        self._user_config = dict(user_config)
        if self._drowsiness_det and 'ear_threshold' in user_config:
            self._drowsiness_det.ear_threshold = float(user_config['ear_threshold'])
        if self._phone_det and 'phone_confidence' in user_config:
            self._phone_det.confidence = float(user_config['phone_confidence'])
        if self._head_pose_det and 'head_yaw_limit' in user_config:
            self._head_pose_det._yaw_limit = float(user_config['head_yaw_limit'])

    # ─── Initialization ───────────────────────────────────────────────────────

    def _init_detectors(self):
        try:
            from cvzone.FaceMeshModule import FaceMeshDetector
            self._face_detector = FaceMeshDetector(maxFaces=1)
        except Exception as e:
            logger.error(f'FaceMeshDetector init failed: {e}')

        try:
            import mediapipe as mp
            self._pose_detector = mp.solutions.pose.Pose(
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
        except Exception as e:
            logger.warning(f'Pose detector init failed: {e}')

        try:
            from detectors.drowsiness import DrowsinessDetector
            self._drowsiness_det = DrowsinessDetector(
                ear_threshold=self._user_config.get('ear_threshold')
            )
        except Exception as e:
            logger.error(f'DrowsinessDetector init failed: {e}')

        try:
            from detectors.yawn import YawnDetector
            self._yawn_det = YawnDetector()
        except Exception as e:
            logger.error(f'YawnDetector init failed: {e}')

        try:
            from detectors.phone import PhoneDetector
            self._phone_det = PhoneDetector(
                confidence=self._user_config.get('phone_confidence')
            )
        except Exception as e:
            logger.error(f'PhoneDetector init failed: {e}')

        try:
            from detectors.head_pose import HeadPoseDetector
            self._head_pose_det = HeadPoseDetector(
                yaw_limit=self._user_config.get('head_yaw_limit')
            )
        except Exception as e:
            logger.warning(f'HeadPoseDetector init failed: {e}')

        try:
            from detectors.posture import PostureDetector
            self._posture_det = PostureDetector()
            self._posture_det.start_calibration()
        except Exception as e:
            logger.warning(f'PostureDetector init failed: {e}')

        from config import CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT
        self._camera = cv2.VideoCapture(CAMERA_INDEX)
        self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
        if not self._camera.isOpened():
            logger.error('Failed to open camera')

    # ─── Detection Loop (background thread) ───────────────────────────────────

    def _capture_loop(self):
        while self._running:
            t_start = time.monotonic()

            if self._paused or not self._camera or not self._camera.isOpened():
                time.sleep(0.05)
                continue

            ok, frame = self._camera.read()
            if not ok:
                time.sleep(0.05)
                continue

            result = self._run_detectors(frame)
            annotated = self._draw_hud(frame.copy(), result)

            with self._lock:
                self._current_frame = annotated

            # Emit result to main thread via after()
            self.after(0, lambda r=result: self._callback(r))

            # Maintain target FPS
            elapsed = time.monotonic() - t_start
            sleep_s = max(0.0, (1.0 / self.TARGET_FPS) - elapsed)
            time.sleep(sleep_s)

    def _run_detectors(self, frame: np.ndarray) -> DetectionResult:
        result = DetectionResult()
        result.focus_mode = self._focus_mode
        h, w = frame.shape[:2]

        # 1. Face mesh
        face_landmarks = None
        if self._face_detector:
            try:
                _, faces = self._face_detector.findFaceMesh(frame, draw=False)
                if faces:
                    self._face_absent_frames = 0
                    result.face_present = True
                    face_landmarks = faces[0]

                    # Drowsiness
                    if self._drowsiness_det and self._face_detector:
                        dr = self._drowsiness_det.detect(faces[0], self._face_detector)
                        result.ear_ratio = dr.ear_ratio
                        result.is_drowsy = dr.is_drowsy
                        result.drowsy_level = dr.alert_level
                        if dr.alert_level > 0 and dr.alert_triggered:
                            key = 'drowsy_hard' if dr.alert_level == 2 else 'drowsy_soft'
                            result.alerts_to_fire.append(key)

                    # Yawn
                    if self._yawn_det:
                        yr = self._yawn_det.detect(faces[0], self._face_detector)
                        result.is_yawning = yr.yawn_confirmed
                        result.yawn_count = yr.session_yawn_count
                        result.yawn_alert_level = yr.alert_level
                        result.yawn_hud_msg = yr.hud_message
                        if yr.alert_level == 2 and yr.yawn_confirmed:
                            result.alerts_to_fire.append('yawn_tired')
                else:
                    self._face_absent_frames += 1
                    if self._drowsiness_det:
                        self._drowsiness_det.reset()
                    from config import FACE_ABSENT_FRAMES
                    if self._face_absent_frames >= FACE_ABSENT_FRAMES:
                        result.face_present = False
                        result.alerts_to_fire.append('face_absent')
            except Exception as e:
                logger.debug(f'Face detection error: {e}')

        # 2. Phone detection
        if self._phone_det:
            try:
                pr = self._phone_det.detect(frame)
                result.phone_detected = pr.phone_detected
                result.phone_conf = pr.confidence
                result.phone_bbox = pr.bbox
                if pr.alert_triggered:
                    result.alerts_to_fire.append('phone')
            except Exception as e:
                logger.debug(f'Phone detection error: {e}')

        # 3. Head pose
        if self._head_pose_det and face_landmarks:
            try:
                import cv2 as _cv2
                hr = self._head_pose_det.detect(face_landmarks, (h, w))
                result.head_yaw = hr.yaw
                result.head_pitch = hr.pitch
                result.is_looking_away = hr.is_looking_away
                result.away_direction = hr.away_direction
                if hr.alert_triggered:
                    result.alerts_to_fire.append('head_away')
            except Exception as e:
                logger.debug(f'Head pose error: {e}')

        # 4. Posture
        if self._posture_det:
            try:
                mp_face_lms = None
                if face_landmarks:
                    # Build simple landmark wrapper for posture detector
                    # Using a list of objects with .x, .y, .z attributes
                    class _LM:
                        def __init__(self, x, y, z=0):
                            self.x, self.y, self.z = x, y, z
                    mp_face_lms = [_LM(p[0]/w, p[1]/h) for p in face_landmarks]

                pose_lms = None
                if self._pose_detector:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pose_res = self._pose_detector.process(rgb)
                    pose_lms = pose_res.pose_landmarks

                pr = self._posture_det.detect(pose_lms, mp_face_lms, (h, w))
                result.posture_ok = pr.posture_ok
                result.posture_issue = pr.issue
                result.posture_calibrated = pr.calibrated
                result.posture_calib_progress = pr.calibration_progress
                if pr.alert_triggered:
                    result.alerts_to_fire.append('posture')
            except Exception as e:
                logger.debug(f'Posture error: {e}')

        # Determine overall status
        result.status, result.status_color = self._compute_status(result)
        return result

    def _compute_status(self, r: DetectionResult) -> tuple:
        if not r.face_present:
            return 'FACE ABSENT', COLOR_DANGER
        if r.drowsy_level == 2:
            return 'DROWSY', COLOR_DANGER
        if r.drowsy_level == 1:
            return 'EYES CLOSING', COLOR_WARNING
        if r.phone_detected:
            return 'PHONE ALERT', COLOR_ORANGE
        if r.is_looking_away:
            return f'LOOKING {r.away_direction.upper()}', COLOR_WARNING
        if not r.posture_ok and r.posture_calibrated:
            return 'BAD POSTURE', COLOR_WARNING
        if r.is_yawning:
            return 'YAWNING', COLOR_WARNING
        return 'FOCUSED', COLOR_SUCCESS

    # ─── HUD Drawing ──────────────────────────────────────────────────────────

    def _draw_hud(self, frame: np.ndarray, r: DetectionResult) -> np.ndarray:
        """Draw HUD overlays. In focus mode, overlays are suppressed."""
        h, w = frame.shape[:2]

        if r.focus_mode:
            # Only show a tiny indicator in corner
            cv2.circle(frame, (w - 18, 18), 7, (180, 0, 0), -1)
            cv2.putText(frame, 'FOCUS', (w - 70, 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 0, 0), 1)
            return frame

        # Phone bounding box
        if r.phone_detected and r.phone_bbox:
            x1, y1, x2, y2 = map(int, r.phone_bbox)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 255), 2)
            cv2.putText(frame, f'Phone {int(r.phone_conf*100)}%',
                        (x1, max(y1 - 8, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 255), 2)

        # Alert overlay banner
        if not r.face_present:
            self._draw_banner(frame, 'STAY IN FRAME!', (0, 0, 220), w)
        elif r.drowsy_level == 2:
            self._draw_banner(frame, 'WAKE UP & STUDY!', (0, 0, 220), w)
        elif r.drowsy_level == 1:
            self._draw_banner(frame, 'Eyes closing...', (0, 140, 220), w)
        elif r.phone_detected:
            self._draw_banner(frame, 'PUT THE PHONE AWAY!', (0, 120, 255), w)
        elif r.is_looking_away:
            self._draw_banner(frame, f'LOOK AT SCREEN!', (0, 180, 255), w)
        elif r.yawn_alert_level == 1 and r.yawn_hud_msg:
            self._draw_banner(frame, r.yawn_hud_msg, (30, 150, 200), w)

        # Eye ratio info
        cv2.putText(frame, f'EAR: {r.ear_ratio:.1f}',
                    (10, h - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.42, (160, 160, 160), 1)

        # Posture calibration progress bar
        if not r.posture_calibrated and r.posture_calib_progress > 0:
            bar_w = int(w * r.posture_calib_progress)
            cv2.rectangle(frame, (0, h - 6), (bar_w, h), (0, 212, 255), -1)
            cv2.putText(frame, 'Calibrating posture...',
                        (10, h - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 212, 255), 1)

        return frame

    @staticmethod
    def _draw_banner(frame: np.ndarray, text: str, color: tuple, w: int):
        """Draw a semi-transparent alert banner across the top."""
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 52), color, -1)
        cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
        cv2.putText(frame, text, (16, 36),
                    cv2.FONT_HERSHEY_DUPLEX, 0.9, (255, 255, 255), 2)

    # ─── UI Update Loop (main thread) ─────────────────────────────────────────

    def _schedule_ui_update(self):
        if not self._running:
            return
        with self._lock:
            frame = self._current_frame
        if frame is not None:
            self._display_frame(frame)
        self.after(self.FRAME_MS, self._schedule_ui_update)

    def _display_frame(self, frame: np.ndarray):
        """Convert OpenCV BGR frame to Tkinter image and show it."""
        try:
            lw = self._cam_label.winfo_width()
            lh = self._cam_label.winfo_height()
            if lw < 10 or lh < 10:
                return
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(rgb)
            pil_img = pil_img.resize((lw, lh), Image.LANCZOS)
            tk_img = ImageTk.PhotoImage(pil_img)
            self._cam_label.configure(image=tk_img)
            self._tk_image = tk_img  # keep reference
        except Exception as e:
            logger.debug(f'Frame display error: {e}')

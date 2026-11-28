"""
detectors/head_pose.py
Head pose estimation using cv2.solvePnP with MediaPipe face landmarks.
Detects when user is looking left, right, up, or down away from screen.
"""
from dataclasses import dataclass, field
import time
import logging
import numpy as np
import cv2
from typing import Optional, List, Tuple

logger = logging.getLogger(__name__)

@dataclass
class HeadPoseResult:
    yaw: float = 0.0          # degrees: negative=left, positive=right
    pitch: float = 0.0        # degrees: negative=up, positive=down
    roll: float = 0.0         # degrees: head tilt
    is_looking_away: bool = False
    away_direction: str = ''  # 'left', 'right', 'up', 'down', or ''
    alert_triggered: bool = False
    axis_points: Optional[list] = None  # for drawing 3D axis

class HeadPoseDetector:
    """
    Estimates 3D head orientation using the Perspective-n-Point (PnP) algorithm.
    
    Uses 6 stable MediaPipe face mesh landmarks as 3D reference points:
      - Nose tip (index 1)
      - Chin (index 175)
      - Left eye outer corner (index 33)
      - Right eye outer corner (index 263)
      - Left mouth corner (index 61)
      - Right mouth corner (index 291)
    
    These 6 real-world 3D coordinates (in mm, approximate) are matched
    against their 2D projections in the image using cv2.solvePnP to
    recover the rotation vector, which is then converted to Euler angles.
    """
    
    # 3D reference points in object space (mm)
    _MODEL_POINTS = np.array([
        (0.0,    0.0,    0.0),    # Nose tip
        (0.0,   -330.0, -65.0),   # Chin
        (-225.0, 170.0, -135.0),  # Left eye outer corner
        (225.0,  170.0, -135.0),  # Right eye outer corner
        (-150.0,-150.0, -125.0),  # Left mouth corner
        (150.0, -150.0, -125.0),  # Right mouth corner
    ], dtype=np.float64)
    
    # Landmark indices for the 6 points above
    _LANDMARK_INDICES = [1, 175, 33, 263, 61, 291]
    
    def __init__(self, yaw_limit: float | None = None):
        from config import HEAD_YAW_LIMIT, HEAD_PITCH_LIMIT, HEAD_ALERT_HOLD_S, HEAD_ALERT_COOLDOWN_S
        self._yaw_limit = float(yaw_limit) if yaw_limit is not None else HEAD_YAW_LIMIT
        self._pitch_limit = HEAD_PITCH_LIMIT
        self._alert_hold_s = HEAD_ALERT_HOLD_S
        self._cooldown_s = HEAD_ALERT_COOLDOWN_S
        
        self._away_start: Optional[float] = None
        self._last_alert_time: float = 0.0
        self._last_result = HeadPoseResult()
    
    def detect(self, face_landmarks, frame_shape: Tuple[int, int]) -> HeadPoseResult:
        """
        Args:
            face_landmarks: MediaPipe face mesh landmark list (list of 468 landmarks,
                            each with .x, .y, .z normalized 0-1)
            frame_shape: (height, width) of the video frame
        Returns:
            HeadPoseResult
        """
        if face_landmarks is None:
            return HeadPoseResult()
        
        try:
            h, w = frame_shape[:2]
            
            # Build camera matrix from frame dimensions
            focal_length = w
            center = (w / 2, h / 2)
            camera_matrix = np.array([
                [focal_length, 0,            center[0]],
                [0,            focal_length, center[1]],
                [0,            0,            1        ]
            ], dtype=np.float64)
            dist_coeffs = np.zeros((4, 1), dtype=np.float64)  # assume no lens distortion
            
            # Extract 2D image points for the 6 landmarks
            image_points = []
            for idx in self._LANDMARK_INDICES:
                lm = face_landmarks[idx]
                image_points.append((lm.x * w, lm.y * h))
            image_points = np.array(image_points, dtype=np.float64)
            
            # Solve PnP to get rotation vector
            success, rotation_vec, translation_vec = cv2.solvePnP(
                self._MODEL_POINTS,
                image_points,
                camera_matrix,
                dist_coeffs,
                flags=cv2.SOLVEPNP_ITERATIVE
            )
            
            if not success:
                return self._last_result
            
            # Convert rotation vector to rotation matrix
            rotation_mat, _ = cv2.Rodrigues(rotation_vec)
            
            # Decompose rotation matrix to Euler angles
            pose_mat = cv2.hconcat([rotation_mat, translation_vec])
            _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(pose_mat)
            
            pitch = float(euler_angles[0][0])  # up/down
            yaw   = float(euler_angles[1][0])  # left/right
            roll  = float(euler_angles[2][0])  # tilt
            
            # Determine look direction
            is_away = abs(yaw) > self._yaw_limit or pitch > self._pitch_limit
            direction = ''
            if abs(yaw) > self._yaw_limit:
                direction = 'right' if yaw > 0 else 'left'
            elif pitch > self._pitch_limit:
                direction = 'down'
            elif pitch < -self._pitch_limit:
                direction = 'up'
            
            # Time-gated alert: must be looking away for hold_s seconds continuously
            now = time.monotonic()
            alert = False
            if is_away:
                if self._away_start is None:
                    self._away_start = now
                elif (now - self._away_start >= self._alert_hold_s
                        and now - self._last_alert_time >= self._cooldown_s):
                    alert = True
                    self._last_alert_time = now
            else:
                self._away_start = None
            
            # Compute 3D axis for visualization
            axis_pts, _ = cv2.projectPoints(
                np.float32([[50,0,0],[0,50,0],[0,0,50],[0,0,0]]),
                rotation_vec, translation_vec, camera_matrix, dist_coeffs
            )
            
            result = HeadPoseResult(
                yaw=yaw, pitch=pitch, roll=roll,
                is_looking_away=is_away,
                away_direction=direction,
                alert_triggered=alert,
                axis_points=axis_pts.tolist()
            )
            self._last_result = result
            return result
            
        except Exception as e:
            logger.debug(f'HeadPoseDetector error: {e}')
            return HeadPoseResult()
    
    def reset(self):
        self._away_start = None
        self._last_alert_time = 0.0
        self._last_result = HeadPoseResult()
    
    def can_alert(self) -> bool:
        return time.monotonic() - self._last_alert_time >= self._cooldown_s

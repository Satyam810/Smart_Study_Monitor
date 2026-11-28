import threading
import time
import numpy as np
import cv2
import config
from utils.logger import get_logger

logger = get_logger("study_monitor.camera")

class CameraManager:
    def __init__(self, index=None, width=None, height=None):
        self._index = index if index is not None else config.CAMERA_INDEX
        self._width = width if width is not None else config.CAMERA_WIDTH
        self._height = height if height is not None else config.CAMERA_HEIGHT
        self._cap = None
        self._lock = threading.Lock()

    def open(self) -> bool:
        with self._lock:
            if self._cap is not None and self._cap.isOpened():
                return True
            self._cap = cv2.VideoCapture(self._index)
            if self._cap.isOpened():
                self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
                self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
                logger.info(f"Camera opened on index {self._index}.")
                return True
            logger.error(f"Failed to open camera on index {self._index}.")
            return False

    def read(self) -> tuple[bool, np.ndarray | None]:
        with self._lock:
            if self._cap is None or not self._cap.isOpened():
                logger.error("Camera is not open. Cannot read.")
                return False, None

            for _ in range(3):
                ret, frame = self._cap.read()
                if ret and frame is not None:
                    return True, frame
                time.sleep(0.1)

            logger.error("Failed to read from camera after 3 retries.")
            return False, None

    def release(self):
        with self._lock:
            if self._cap is not None:
                self._cap.release()
                self._cap = None
                logger.info("Camera released.")

    def is_open(self) -> bool:
        with self._lock:
            return self._cap is not None and self._cap.isOpened()

    @property
    def width(self):
        return self._width

    @property
    def height(self):
        return self._height

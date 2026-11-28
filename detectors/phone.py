import time
from dataclasses import dataclass
import numpy as np
import config
from utils.logger import get_logger

logger = get_logger("study_monitor.phone")

@dataclass
class PhoneResult:
    phone_detected: bool
    confidence: float
    bbox: tuple | None
    alert_triggered: bool

class PhoneDetector:
    def __init__(self, confidence: float | None = None):
        self.model = None
        self.last_alert_time = 0.0
        self.model_load_failed = False
        self.confidence = float(confidence) if confidence is not None else config.PHONE_CONFIDENCE

    def _load_model(self):
        if self.model is None and not self.model_load_failed:
            try:
                from ultralytics import YOLO
                self.model = YOLO(config.YOLO_MODEL_PATH)
                logger.info("YOLO model loaded successfully.")
            except Exception as e:
                self.model_load_failed = True
                logger.error(f"Failed to load YOLO model: {e}")

    def detect(self, frame: np.ndarray) -> PhoneResult:
        self._load_model()
        
        if self.model is None:
            return PhoneResult(False, 0.0, None, False)

        try:
            results = self.model.predict(frame, verbose=False)
            
            best_conf = 0.0
            best_bbox = None
            phone_detected = False
            
            for r in results:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    class_name = self.model.names[cls_id]
                    
                    if class_name == config.PHONE_CLASS_NAME:
                        conf = float(box.conf[0])
                        if conf > self.confidence:
                            phone_detected = True
                            if conf > best_conf:
                                best_conf = conf
                                xyxy = box.xyxy[0].tolist()
                                best_bbox = (int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3]))
            
            alert = phone_detected and self.can_alert()
            if alert:
                self.mark_alerted()
            
            return PhoneResult(
                phone_detected=phone_detected,
                confidence=best_conf,
                bbox=best_bbox,
                alert_triggered=alert
            )
        except Exception as e:
            logger.error(f"Error during phone detection: {e}")
            return PhoneResult(False, 0.0, None, False)

    def can_alert(self) -> bool:
        return (time.monotonic() - self.last_alert_time) >= config.PHONE_ALERT_COOLDOWN_S

    def mark_alerted(self):
        self.last_alert_time = time.monotonic()

    def is_loaded(self) -> bool:
        return self.model is not None

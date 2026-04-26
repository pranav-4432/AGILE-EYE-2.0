"""
AGILE-EYE 2.0 — YOLOv11 Inference Engine
==========================================
Real-time anomaly detection. Production: TensorRT on Jetson. Demo: rule-based.
"""

import cv2
import numpy as np
import time
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

logger = logging.getLogger("agile_eye.yolo_inference")

ANOMALY_CLASSES = {0: "crack", 1: "oil_leak", 2: "surface_anomaly", 3: "corrosion", 4: "debris"}


@dataclass
class Detection:
    class_name: str
    confidence: float
    bbox: tuple
    class_id: int = 0
    timestamp: float = 0.0

    def to_dict(self) -> dict:
        return {"class": self.class_name, "confidence": round(self.confidence, 4),
                "bbox": list(self.bbox), "class_id": self.class_id}


@dataclass
class InferenceResult:
    detections: List[Detection] = field(default_factory=list)
    inference_time_ms: float = 0.0
    frame_id: int = 0
    timestamp: float = 0.0

    @property
    def has_anomalies(self) -> bool:
        return len(self.detections) > 0

    def to_dict(self) -> dict:
        return {"frame_id": self.frame_id, "timestamp": self.timestamp,
                "inference_time_ms": round(self.inference_time_ms, 2),
                "detection_count": len(self.detections),
                "detections": [d.to_dict() for d in self.detections]}


class YOLOInferenceEngine:
    def __init__(self, config: dict, demo_mode: bool = True):
        self.config = config.get("inference", {})
        self.confidence_threshold = self.config.get("confidence_threshold", 0.65)
        self.iou_threshold = self.config.get("iou_threshold", 0.45)
        self.input_size = self.config.get("input_size", 640)
        self.demo_mode = demo_mode
        self._frame_count = 0
        self._model = None
        if not demo_mode:
            self._load_model()
        else:
            logger.info("YOLOv11 Engine initialized in DEMO mode")

    def _load_model(self):
        try:
            from ultralytics import YOLO
            model_path = self.config.get("model_path", "models/yolov11_turbine.yaml")
            self._model = YOLO(model_path)
            logger.info(f"YOLOv11 model loaded from {model_path}")
        except Exception as e:
            logger.warning(f"Model load failed ({e}), falling back to demo mode")
            self.demo_mode = True

    def infer(self, frame: np.ndarray) -> InferenceResult:
        start = time.time()
        self._frame_count += 1
        result = self._demo_inference(frame) if self.demo_mode else self._production_inference(frame)
        result.inference_time_ms = (time.time() - start) * 1000
        result.frame_id = self._frame_count
        result.timestamp = time.time()
        return result

    def _production_inference(self, frame: np.ndarray) -> InferenceResult:
        results = self._model(frame, conf=self.confidence_threshold,
                              iou=self.iou_threshold, imgsz=self.input_size, verbose=False)
        detections = []
        for r in results:
            if r.boxes is not None:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    conf = float(box.conf[0])
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    detections.append(Detection(
                        class_name=ANOMALY_CLASSES.get(cls_id, f"class_{cls_id}"),
                        confidence=conf, bbox=(int(x1), int(y1), int(x2), int(y2)),
                        class_id=cls_id, timestamp=time.time()))
        return InferenceResult(detections=detections)

    def _demo_inference(self, frame: np.ndarray) -> InferenceResult:
        detections = []
        h, w = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if len(frame.shape) == 3 else frame

        # Crack detection via edge density
        edges = cv2.Canny(gray, 80, 200)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 50, minLineLength=30, maxLineGap=10)
        if lines is not None and len(lines) > 15:
            pts = lines[:, 0, :]
            cx, cy = int(np.mean(pts[:, [0, 2]])), int(np.mean(pts[:, [1, 3]]))
            conf = min(0.95, 0.5 + len(lines) * 0.01)
            if conf >= self.confidence_threshold:
                detections.append(Detection("crack", conf,
                    (max(0, cx-80), max(0, cy-40), min(w, cx+80), min(h, cy+40)), 0, time.time()))

        # Oil leak detection via dark regions
        dark_mask = (gray < 25).astype(np.uint8)
        if np.sum(dark_mask) > 500:
            contours, _ = cv2.findContours(dark_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for cnt in contours[:3]:
                area = cv2.contourArea(cnt)
                if area > 300:
                    x, y, bw, bh = cv2.boundingRect(cnt)
                    conf = min(0.92, 0.6 + area * 0.0001)
                    if conf >= self.confidence_threshold:
                        detections.append(Detection("oil_leak", conf,
                            (x, y, x+bw, y+bh), 1, time.time()))

        # Periodic corrosion for demo variety
        if self._frame_count % 120 == 0:
            detections.append(Detection("corrosion", 0.78,
                (w//4, h//3, w//4+100, h//3+60), 3, time.time()))

        return InferenceResult(detections=detections)

    def annotate_frame(self, frame: np.ndarray, result: InferenceResult) -> np.ndarray:
        annotated = frame.copy()
        colors = {"crack": (0,0,255), "oil_leak": (0,165,255), "surface_anomaly": (0,255,255),
                  "corrosion": (255,0,255), "debris": (255,255,0)}
        for det in result.detections:
            x1, y1, x2, y2 = det.bbox
            color = colors.get(det.class_name, (0, 255, 0))
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            label = f"{det.class_name} {det.confidence:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(annotated, (x1, y1-th-8), (x1+tw+4, y1), color, -1)
            cv2.putText(annotated, label, (x1+2, y1-4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
        stats = f"YOLO | {result.inference_time_ms:.1f}ms | {len(result.detections)} det"
        cv2.putText(annotated, stats, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
        return annotated

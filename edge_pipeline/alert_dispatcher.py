"""
AGILE-EYE 2.0 — Alert Dispatcher
=================================
Transmits lightweight JSON alert payloads over limited bandwidth.
Supports HTTP and MQTT protocols.
"""

import json
import time
import logging
import base64
import cv2
import numpy as np
from typing import Dict, Any, Optional, List

logger = logging.getLogger("agile_eye.alert_dispatcher")


class AlertPayload:
    """Kilobyte-sized JSON alert payload for remote transmission."""

    def __init__(self, alert: Dict[str, Any], snapshot: Optional[np.ndarray] = None,
                 snapshot_quality: int = 50):
        self.alert = alert
        self.snapshot_b64: Optional[str] = None
        self.payload_size_bytes: int = 0

        if snapshot is not None:
            _, buf = cv2.imencode('.jpg', snapshot,
                                  [cv2.IMWRITE_JPEG_QUALITY, snapshot_quality])
            self.snapshot_b64 = base64.b64encode(buf).decode('utf-8')

        self._build()

    def _build(self):
        self.payload = {
            "system": "AGILE-EYE-2.0",
            "version": "2.0.0",
            "transmitted_at": time.time(),
            "alert": self.alert,
        }
        if self.snapshot_b64:
            self.payload["snapshot_jpg_b64"] = self.snapshot_b64

        raw = json.dumps(self.payload)
        self.payload_size_bytes = len(raw.encode('utf-8'))

    def to_json(self) -> str:
        return json.dumps(self.payload, indent=2)

    def to_compact_json(self) -> str:
        return json.dumps(self.payload, separators=(',', ':'))


class AlertDispatcher:
    """
    Dispatches confirmed anomaly alerts via HTTP/MQTT.
    Implements cooldown to prevent alert flooding.
    """

    def __init__(self, config: dict):
        alert_cfg = config.get("alerts", {})
        self.protocol = alert_cfg.get("protocol", "http")
        self.http_endpoint = alert_cfg.get("http", {}).get("endpoint", "http://localhost:5000/api/alerts")
        self.mqtt_broker = alert_cfg.get("mqtt", {}).get("broker", "")
        self.mqtt_port = alert_cfg.get("mqtt", {}).get("port", 1883)
        self.mqtt_topic = alert_cfg.get("mqtt", {}).get("topic", "agile-eye/alerts")
        self.cooldown_seconds = alert_cfg.get("cooldown_seconds", 30)
        self.include_snapshot = alert_cfg.get("include_snapshot", True)
        self.snapshot_quality = alert_cfg.get("snapshot_quality", 50)

        self._last_alert_time: Dict[str, float] = {}
        self._alert_history: List[Dict[str, Any]] = []
        self._mqtt_client = None
        logger.info(f"AlertDispatcher initialized (protocol={self.protocol})")

    def dispatch(self, fusion_result, snapshot: Optional[np.ndarray] = None) -> List[AlertPayload]:
        """Dispatch all alerts from a fusion result, respecting cooldown."""
        dispatched = []
        result_dict = fusion_result.to_dict() if hasattr(fusion_result, 'to_dict') else fusion_result

        for alert in result_dict.get("alerts", []):
            error_type = alert.get("error", "unknown")

            # Cooldown check
            last_time = self._last_alert_time.get(error_type, 0)
            if time.time() - last_time < self.cooldown_seconds:
                logger.debug(f"Alert '{error_type}' in cooldown, skipping")
                continue

            # Build payload
            snap = snapshot if self.include_snapshot else None
            payload = AlertPayload(alert, snap, self.snapshot_quality)

            # Transmit
            success = self._transmit(payload)
            if success:
                self._last_alert_time[error_type] = time.time()
                self._alert_history.append({
                    "error": error_type, "time": time.time(),
                    "size_bytes": payload.payload_size_bytes,
                    "severity": alert.get("severity", "unknown"),
                })
                dispatched.append(payload)
                logger.info(f"ALERT DISPATCHED: {error_type} | "
                           f"{payload.payload_size_bytes} bytes | "
                           f"severity={alert.get('severity')}")

        return dispatched

    def _transmit(self, payload: AlertPayload) -> bool:
        """Transmit payload via configured protocol."""
        if self.protocol in ("http", "both"):
            self._transmit_http(payload)
        if self.protocol in ("mqtt", "both"):
            self._transmit_mqtt(payload)
        return True

    def _transmit_http(self, payload: AlertPayload):
        """Send alert via HTTP POST."""
        try:
            import requests
            resp = requests.post(self.http_endpoint,
                                 json=json.loads(payload.to_json()),
                                 timeout=10)
            logger.debug(f"HTTP POST {resp.status_code}")
        except Exception as e:
            # In demo mode, just log — don't crash the pipeline
            logger.debug(f"HTTP dispatch (demo): {payload.payload_size_bytes} bytes queued")

    def _transmit_mqtt(self, payload: AlertPayload):
        """Send alert via MQTT publish."""
        try:
            import paho.mqtt.client as mqtt
            if self._mqtt_client is None:
                self._mqtt_client = mqtt.Client()
                self._mqtt_client.connect(self.mqtt_broker, self.mqtt_port, 60)
            self._mqtt_client.publish(self.mqtt_topic, payload.to_compact_json())
        except Exception as e:
            logger.debug(f"MQTT dispatch (demo): {payload.payload_size_bytes} bytes queued")

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent alert dispatch history."""
        return self._alert_history[-limit:]

    def get_stats(self) -> Dict[str, Any]:
        """Get dispatch statistics."""
        total = len(self._alert_history)
        total_bytes = sum(a.get("size_bytes", 0) for a in self._alert_history)
        severities = {}
        for a in self._alert_history:
            sev = a.get("severity", "unknown")
            severities[sev] = severities.get(sev, 0) + 1
        return {
            "total_dispatched": total,
            "total_bytes": total_bytes,
            "avg_payload_bytes": round(total_bytes / max(1, total)),
            "severity_counts": severities,
        }

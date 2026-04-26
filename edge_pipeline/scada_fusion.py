"""
AGILE-EYE 2.0 — SCADA Data Fusion Module
==========================================
Cross-references AI detections with live SCADA telemetry for
context-aware anomaly detection. Prevents false positives by
understanding operating conditions.
"""

import time
import logging
import numpy as np
from typing import Dict, Any, List, Optional

logger = logging.getLogger("agile_eye.scada_fusion")


class SCADAState:
    """Current turbine operating state from SCADA telemetry."""

    def __init__(self, data: Dict[str, Any]):
        self.timestamp = data.get("timestamp", time.time())
        self.wind_speed = data.get("wind_speed", 0.0)          # m/s
        self.rotor_rpm = data.get("rotor_rpm", 0.0)
        self.power_output = data.get("power_output", 0.0)      # kW
        self.rated_power = data.get("rated_power", 2500.0)      # kW
        self.ambient_temp = data.get("ambient_temp", 20.0)      # °C
        self.nacelle_temp = data.get("nacelle_temp", 35.0)      # °C
        self.bearing_temp = data.get("bearing_temp", 55.0)      # °C
        self.gearbox_temp = data.get("gearbox_temp", 60.0)      # °C
        self.generator_temp = data.get("generator_temp", 50.0)  # °C
        self.vibration_rms = data.get("vibration_rms", 1.5)     # mm/s
        self.yaw_angle = data.get("yaw_angle", 0.0)             # degrees
        self.pitch_angle = data.get("pitch_angle", 5.0)         # degrees
        self.status = data.get("status", "operating")

    @property
    def load_fraction(self) -> float:
        return min(1.0, self.power_output / max(1.0, self.rated_power))

    @property
    def load_category(self) -> str:
        lf = self.load_fraction
        if lf < 0.3:
            return "low_load"
        elif lf < 0.7:
            return "mid_load"
        return "high_load"

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp, "wind_speed": self.wind_speed,
            "rotor_rpm": self.rotor_rpm, "power_output": self.power_output,
            "load_fraction": round(self.load_fraction, 3),
            "load_category": self.load_category,
            "bearing_temp": self.bearing_temp, "gearbox_temp": self.gearbox_temp,
            "generator_temp": self.generator_temp, "vibration_rms": self.vibration_rms,
            "ambient_temp": self.ambient_temp, "status": self.status,
        }


class FusionResult:
    """Result of sensor-SCADA fusion analysis."""

    def __init__(self):
        self.alerts: List[Dict[str, Any]] = []
        self.health_score: float = 100.0
        self.context: Dict[str, Any] = {}
        self.timestamp: float = time.time()

    def add_alert(self, error_type: str, severity: str, confidence: float,
                  details: Dict[str, Any]):
        self.alerts.append({
            "error": error_type, "severity": severity,
            "confidence": round(confidence, 4), "timestamp": self.timestamp,
            **details
        })

    @property
    def has_alerts(self) -> bool:
        return len(self.alerts) > 0

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp, "health_score": round(self.health_score, 1),
            "alert_count": len(self.alerts), "alerts": self.alerts,
            "context": self.context,
        }


class SCADAFusionEngine:
    """
    Context-aware anomaly detection engine.
    Fuses AI vision detections with SCADA telemetry to distinguish
    true anomalies from normal operating conditions.
    """

    def __init__(self, config: dict):
        thresholds = config.get("scada", {}).get("thresholds", {})
        self.bearing_thresholds = thresholds.get("bearing_temp",
            {"low_load": 55, "mid_load": 75, "high_load": 90})
        self.gearbox_thresholds = thresholds.get("gearbox_temp",
            {"low_load": 50, "mid_load": 70, "high_load": 85})
        self.vibration_thresholds = thresholds.get("vibration_rms",
            {"normal": 2.5, "warning": 5.0, "critical": 8.0})
        self._history: List[FusionResult] = []
        logger.info("SCADA Fusion Engine initialized")

    def fuse(self, scada: SCADAState, detections: list,
             thermal_temps: Optional[Dict[str, float]] = None) -> FusionResult:
        """
        Perform context-aware fusion of all sensor data.
        
        Args:
            scada: Current SCADA telemetry state
            detections: List of Detection objects from YOLO
            thermal_temps: Optional thermal camera temperature readings
        """
        result = FusionResult()
        result.context = {"scada": scada.to_dict(), "detection_count": len(detections)}
        health = 100.0

        # --- Context-Aware Thermal Analysis ---
        if thermal_temps:
            health -= self._analyze_thermal(result, scada, thermal_temps)

        # --- Vibration Analysis ---
        health -= self._analyze_vibration(result, scada)

        # --- Vision Detection Correlation ---
        health -= self._analyze_detections(result, scada, detections)

        # --- Compound Risk Assessment ---
        if len(result.alerts) >= 2:
            health -= 10  # Multiple simultaneous issues compound risk
            result.add_alert("compound_risk", "warning", 0.85,
                {"message": f"{len(result.alerts)} simultaneous anomalies detected",
                 "wind_speed": scada.wind_speed})

        result.health_score = max(0.0, health)
        self._history.append(result)
        if len(self._history) > 1000:
            self._history = self._history[-500:]

        return result

    def _analyze_thermal(self, result: FusionResult, scada: SCADAState,
                         temps: Dict[str, float]) -> float:
        """Context-aware thermal analysis. Returns health penalty."""
        penalty = 0.0
        load_cat = scada.load_category

        # Main bearing temperature check
        bearing_limit = self.bearing_thresholds.get(load_cat, 75)
        bearing_temp = temps.get("main_bearing", scada.bearing_temp)
        if bearing_temp > bearing_limit:
            severity = "critical" if bearing_temp > bearing_limit + 15 else "warning"
            excess = bearing_temp - bearing_limit
            confidence = min(0.98, 0.7 + excess * 0.02)
            result.add_alert("main_bearing_overheating", severity, confidence, {
                "bearing_temp": bearing_temp, "threshold": bearing_limit,
                "load_category": load_cat, "wind_speed": scada.wind_speed,
                "message": f"Bearing at {bearing_temp}°C exceeds {load_cat} limit of {bearing_limit}°C"
            })
            penalty += 15 if severity == "warning" else 30

        # Gearbox temperature check
        gearbox_limit = self.gearbox_thresholds.get(load_cat, 70)
        gearbox_temp = temps.get("gearbox", scada.gearbox_temp)
        if gearbox_temp > gearbox_limit:
            severity = "critical" if gearbox_temp > gearbox_limit + 15 else "warning"
            excess = gearbox_temp - gearbox_limit
            confidence = min(0.97, 0.65 + excess * 0.025)
            result.add_alert("gearbox_overheating", severity, confidence, {
                "gearbox_temp": gearbox_temp, "threshold": gearbox_limit,
                "load_category": load_cat, "wind_speed": scada.wind_speed,
            })
            penalty += 15 if severity == "warning" else 30

        return penalty

    def _analyze_vibration(self, result: FusionResult, scada: SCADAState) -> float:
        """Vibration analysis with load context. Returns health penalty."""
        vib = scada.vibration_rms
        if vib > self.vibration_thresholds["critical"]:
            result.add_alert("excessive_vibration", "critical", 0.95, {
                "vibration_rms": vib, "threshold": self.vibration_thresholds["critical"],
                "wind_speed": scada.wind_speed, "rotor_rpm": scada.rotor_rpm,
            })
            return 25
        elif vib > self.vibration_thresholds["warning"]:
            result.add_alert("elevated_vibration", "warning", 0.80, {
                "vibration_rms": vib, "threshold": self.vibration_thresholds["warning"],
                "wind_speed": scada.wind_speed, "rotor_rpm": scada.rotor_rpm,
            })
            return 10
        return 0

    def _analyze_detections(self, result: FusionResult, scada: SCADAState,
                            detections: list) -> float:
        """Correlate vision detections with operating state. Returns health penalty."""
        penalty = 0.0
        for det in detections:
            det_dict = det.to_dict() if hasattr(det, 'to_dict') else det
            cls = det_dict.get("class", "unknown")
            conf = det_dict.get("confidence", 0)

            if cls == "crack":
                result.add_alert("structural_crack_detected", "critical", conf, {
                    "detection": det_dict, "wind_speed": scada.wind_speed,
                    "message": "Visual crack detected — schedule immediate inspection"
                })
                penalty += 20
            elif cls == "oil_leak":
                if scada.load_fraction > 0.5:
                    result.add_alert("oil_leak_under_load", "critical", conf, {
                        "detection": det_dict, "load_fraction": scada.load_fraction,
                        "message": "Oil leak detected during high-load operation"
                    })
                    penalty += 25
                else:
                    result.add_alert("oil_leak_detected", "warning", conf * 0.9, {
                        "detection": det_dict, "load_fraction": scada.load_fraction,
                    })
                    penalty += 10
            elif cls == "corrosion":
                result.add_alert("corrosion_detected", "info", conf, {
                    "detection": det_dict,
                    "message": "Surface corrosion — schedule routine maintenance"
                })
                penalty += 5

        return penalty

    def get_trend(self, window: int = 60) -> Dict[str, Any]:
        """Get health trend over recent history."""
        recent = self._history[-window:] if self._history else []
        if not recent:
            return {"avg_health": 100.0, "min_health": 100.0, "alert_rate": 0.0}
        scores = [r.health_score for r in recent]
        alerts = sum(1 for r in recent if r.has_alerts)
        return {
            "avg_health": round(np.mean(scores), 1),
            "min_health": round(min(scores), 1),
            "alert_rate": round(alerts / len(recent), 3),
            "samples": len(recent),
        }

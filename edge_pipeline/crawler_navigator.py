"""
AGILE-EYE 2.0 — Crawler Navigator (Pillar 3)
==============================================
Vacuum-adhesion robotic crawler for internal blade inspection.
Uses IMU odometry + ultrasonic testing for navigation and
defect detection in featureless fiberglass interiors.
"""

import numpy as np
import time
import logging
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass, field

logger = logging.getLogger("agile_eye.crawler_navigator")


@dataclass
class UTReading:
    """Single Ultrasonic Testing reading."""
    position: Tuple[float, float, float]  # (x, y, z) in blade frame
    thickness_mm: float
    signal_loss_db: float
    delamination_detected: bool
    timestamp: float = 0.0

    def to_dict(self) -> dict:
        return {
            "position": [round(p, 3) for p in self.position],
            "thickness_mm": round(self.thickness_mm, 2),
            "signal_loss_db": round(self.signal_loss_db, 2),
            "delamination": self.delamination_detected,
        }


@dataclass
class CrawlerState:
    """Current state of the blade crawler."""
    position: np.ndarray = field(default_factory=lambda: np.zeros(3))
    orientation: np.ndarray = field(default_factory=lambda: np.zeros(3))  # roll, pitch, yaw
    velocity: float = 0.0
    suction_pressure_kpa: float = -40.0  # Negative = suction
    battery_pct: float = 100.0
    distance_traveled_m: float = 0.0
    ut_readings: List[UTReading] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "position": [round(float(p), 3) for p in self.position],
            "orientation_deg": [round(float(o), 1) for o in np.degrees(self.orientation)],
            "velocity_m_s": round(self.velocity, 3),
            "suction_kpa": round(self.suction_pressure_kpa, 1),
            "battery_pct": round(self.battery_pct, 1),
            "distance_m": round(self.distance_traveled_m, 2),
            "ut_reading_count": len(self.ut_readings),
        }


class CrawlerNavigator:
    """
    Simulates the vacuum-adhesion blade crawler with IMU odometry
    and ultrasonic testing capability.
    """

    def __init__(self, config: dict):
        crawler_cfg = config.get("crawler", {})
        self.speed = crawler_cfg.get("speed", 0.1)  # m/s
        ut_cfg = crawler_cfg.get("ut_probe", {})
        self.ut_frequency_mhz = ut_cfg.get("frequency", 5.0)
        self.delamination_threshold = ut_cfg.get("delamination_threshold", 0.3)
        self.thickness_range = ut_cfg.get("thickness_range", [2, 50])

        self._state = CrawlerState()
        self._blade_length_m = 50.0  # Typical blade length
        self._scan_resolution_m = 0.05  # UT reading every 5cm
        self._defect_map: List[Dict[str, Any]] = []
        self._imu_drift = np.zeros(3)  # Accumulated IMU drift

        logger.info("CrawlerNavigator initialized (simulation mode)")

    def start_inspection(self, blade_id: str = "BLADE-A") -> Dict[str, Any]:
        """Initialize a new blade inspection run."""
        self._state = CrawlerState()
        self._defect_map = []
        self._imu_drift = np.zeros(3)
        logger.info(f"Starting inspection of {blade_id}")
        return {"blade_id": blade_id, "status": "inspection_started",
                "blade_length_m": self._blade_length_m}

    def advance(self, distance_m: float = 0.05) -> CrawlerState:
        """Advance crawler along blade interior and take UT reading."""
        # IMU odometry update (with realistic drift)
        self._imu_drift += np.random.normal(0, 0.001, 3)
        heading = self._state.orientation[2]
        dx = distance_m * np.cos(heading) + self._imu_drift[0] * 0.01
        dy = distance_m * np.sin(heading) + self._imu_drift[1] * 0.01
        dz = self._imu_drift[2] * 0.005

        self._state.position += np.array([dx, dy, dz])
        self._state.distance_traveled_m += distance_m
        self._state.velocity = self.speed
        self._state.battery_pct = max(0, 100 - self._state.distance_traveled_m * 0.8)

        # Suction pressure variation (wind gusts affect adhesion)
        self._state.suction_pressure_kpa = -40 + np.random.normal(0, 2)

        # Take UT reading at this position
        ut = self._take_ut_reading()
        self._state.ut_readings.append(ut)

        if ut.delamination_detected:
            self._defect_map.append({
                "position": ut.to_dict()["position"],
                "type": "delamination",
                "thickness_mm": ut.thickness_mm,
                "signal_loss_db": ut.signal_loss_db,
            })

        return self._state

    def _take_ut_reading(self) -> UTReading:
        """Simulate an ultrasonic testing probe reading."""
        # Base fiberglass thickness (tapers along blade)
        progress = self._state.distance_traveled_m / self._blade_length_m
        base_thickness = 25.0 * (1.0 - 0.6 * progress)  # Thinner toward tip

        # Normal variation
        thickness = base_thickness + np.random.normal(0, 0.5)

        # Signal loss (increases with delamination)
        base_loss = 0.1 + np.random.exponential(0.05)

        # Inject realistic defects at specific blade sections
        delamination = False
        if 0.3 < progress < 0.35 or 0.65 < progress < 0.68:
            # Known defect zones
            base_loss += 0.3 + np.random.exponential(0.1)
            thickness -= np.random.uniform(1, 3)
            delamination = base_loss > self.delamination_threshold

        return UTReading(
            position=tuple(self._state.position.tolist()),
            thickness_mm=max(1.0, thickness),
            signal_loss_db=base_loss,
            delamination_detected=delamination,
            timestamp=time.time(),
        )

    def run_full_scan(self, steps: int = 100) -> Dict[str, Any]:
        """Run a complete blade scan simulation."""
        self.start_inspection()
        step_size = self._blade_length_m / steps

        for _ in range(steps):
            self.advance(step_size)

        return self.get_inspection_report()

    def get_inspection_report(self) -> Dict[str, Any]:
        """Generate final inspection report."""
        readings = self._state.ut_readings
        defect_count = len(self._defect_map)
        thicknesses = [r.thickness_mm for r in readings]

        return {
            "timestamp": time.time(),
            "blade_length_m": self._blade_length_m,
            "distance_scanned_m": round(self._state.distance_traveled_m, 2),
            "coverage_pct": round(self._state.distance_traveled_m / self._blade_length_m * 100, 1),
            "total_ut_readings": len(readings),
            "defects_found": defect_count,
            "defect_map": self._defect_map,
            "thickness_stats": {
                "min_mm": round(min(thicknesses), 1) if thicknesses else 0,
                "max_mm": round(max(thicknesses), 1) if thicknesses else 0,
                "mean_mm": round(float(np.mean(thicknesses)), 1) if thicknesses else 0,
            },
            "crawler_state": self._state.to_dict(),
            "health_assessment": "DEFECTS_FOUND" if defect_count > 0 else "HEALTHY",
        }

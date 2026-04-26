"""
AGILE-EYE 2.0 — Sensor Acquisition Module
==========================================
Handles capture from all sensor feeds:
  - Optical cameras (nacelle-mounted)
  - Thermal cameras (FLIR / Seek)
  - LDV signal input (via DAQ)

In demo mode, generates synthetic frames for testing.
"""

import cv2
import numpy as np
import time
import logging
from typing import Optional, Tuple, Generator, Dict, Any

logger = logging.getLogger("agile_eye.sensor_acquisition")


class SensorFrame:
    """Container for a single timestamped sensor frame."""

    def __init__(self, frame: np.ndarray, source: str, timestamp: float,
                 metadata: Optional[Dict[str, Any]] = None):
        self.frame = frame
        self.source = source
        self.timestamp = timestamp
        self.metadata = metadata or {}
        self.width = frame.shape[1]
        self.height = frame.shape[0]

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "timestamp": self.timestamp,
            "resolution": f"{self.width}x{self.height}",
            "metadata": self.metadata,
        }


class ThermalSynthesizer:
    """Generates synthetic thermal camera frames for demo/testing."""

    def __init__(self, width: int = 640, height: int = 480):
        self.width = width
        self.height = height
        self._frame_count = 0
        self._hotspot_phase = 0.0

    def generate(self) -> np.ndarray:
        """Generate a synthetic thermal frame with realistic heat patterns."""
        # Base temperature field (ambient ~30°C mapped to grayscale)
        base = np.full((self.height, self.width), 75, dtype=np.uint8)

        # Gearbox region (center-right) — main heat source
        gx, gy = int(self.width * 0.65), int(self.height * 0.45)
        gearbox_temp = 120 + 30 * np.sin(self._hotspot_phase * 0.02)
        cv2.circle(base, (gx, gy), 60, int(gearbox_temp), -1)
        base = cv2.GaussianBlur(base, (31, 31), 15)

        # Main bearing (center-left)
        bx, by = int(self.width * 0.35), int(self.height * 0.50)
        bearing_temp = 100 + 20 * np.sin(self._hotspot_phase * 0.015 + 1.0)
        cv2.circle(base, (bx, by), 45, int(bearing_temp), -1)
        base = cv2.GaussianBlur(base, (21, 21), 10)

        # Generator region (right side)
        genx, geny = int(self.width * 0.82), int(self.height * 0.55)
        gen_temp = 90 + 15 * np.sin(self._hotspot_phase * 0.01 + 2.0)
        cv2.ellipse(base, (genx, geny), (40, 30), 0, 0, 360, int(gen_temp), -1)
        base = cv2.GaussianBlur(base, (15, 15), 8)

        # Add sensor noise
        noise = np.random.normal(0, 3, base.shape).astype(np.int16)
        base = np.clip(base.astype(np.int16) + noise, 0, 255).astype(np.uint8)

        # Apply thermal colormap (INFERNO for realistic thermal look)
        thermal = cv2.applyColorMap(base, cv2.COLORMAP_INFERNO)

        # Add component labels
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(thermal, "GEARBOX", (gx - 45, gy - 70), font, 0.5, (255, 255, 255), 1)
        cv2.putText(thermal, "BEARING", (bx - 45, by - 55), font, 0.5, (255, 255, 255), 1)
        cv2.putText(thermal, "GEN", (genx - 20, geny - 40), font, 0.5, (255, 255, 255), 1)

        # Temperature scale bar
        scale_x = self.width - 30
        for i in range(256):
            y = self.height - 10 - i
            if 0 <= y < self.height:
                color_pixel = cv2.applyColorMap(
                    np.array([[i]], dtype=np.uint8), cv2.COLORMAP_INFERNO
                )
                thermal[y, scale_x:scale_x + 20] = color_pixel[0, 0]

        cv2.putText(thermal, "150C", (scale_x - 10, 15), font, 0.35, (255, 255, 255), 1)
        cv2.putText(thermal, "0C", (scale_x - 5, self.height - 5), font, 0.35, (255, 255, 255), 1)

        self._hotspot_phase += 1.0
        self._frame_count += 1

        return thermal

    def get_temperatures(self) -> Dict[str, float]:
        """Get current simulated component temperatures in °C."""
        return {
            "gearbox": round(65 + 20 * np.sin(self._hotspot_phase * 0.02), 1),
            "main_bearing": round(55 + 15 * np.sin(self._hotspot_phase * 0.015 + 1.0), 1),
            "generator": round(50 + 10 * np.sin(self._hotspot_phase * 0.01 + 2.0), 1),
        }


class OpticalSynthesizer:
    """Generates synthetic optical camera frames simulating nacelle interior."""

    def __init__(self, width: int = 1920, height: int = 1080):
        self.width = width
        self.height = height
        self._frame_count = 0

    def generate(self) -> np.ndarray:
        """Generate a synthetic optical frame of nacelle interior."""
        # Dark industrial interior
        frame = np.full((self.height, self.width, 3), (35, 30, 28), dtype=np.uint8)

        # Metallic structures
        cv2.rectangle(frame, (100, 200), (600, 800), (60, 55, 50), -1)
        cv2.rectangle(frame, (100, 200), (600, 800), (80, 75, 70), 3)

        # Gearbox housing
        cv2.ellipse(frame, (900, 500), (200, 150), 0, 0, 360, (70, 65, 60), -1)
        cv2.ellipse(frame, (900, 500), (200, 150), 0, 0, 360, (90, 85, 80), 2)

        # Pipes and conduits
        for y_offset in range(3):
            y = 150 + y_offset * 100
            cv2.line(frame, (0, y), (self.width, y + 30), (55, 50, 48), 8)

        # Simulate occasional oil leak (every 200 frames)
        if self._frame_count % 200 > 150:
            leak_x = 850 + int(20 * np.sin(self._frame_count * 0.1))
            leak_y = 650
            # Dark oil puddle
            pts = np.array([
                [leak_x, leak_y],
                [leak_x + 40, leak_y + 30],
                [leak_x + 10, leak_y + 50],
                [leak_x - 30, leak_y + 35],
            ])
            cv2.fillPoly(frame, [pts], (15, 10, 8))
            # Oil sheen highlight
            cv2.ellipse(frame, (leak_x + 5, leak_y + 25), (25, 15), 30, 0, 360, (40, 35, 30), -1)

        # Add noise for realism
        noise = np.random.normal(0, 5, frame.shape).astype(np.int16)
        frame = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)

        self._frame_count += 1
        return frame


class SensorAcquisition:
    """
    Main sensor acquisition controller.
    Manages all camera feeds and LDV input.
    """

    def __init__(self, config: dict):
        self.config = config
        self._thermal_synth = ThermalSynthesizer(
            config.get("sensors", {}).get("thermal_camera", {}).get("resolution", [640, 480])[0],
            config.get("sensors", {}).get("thermal_camera", {}).get("resolution", [640, 480])[1],
        )
        self._optical_synth = OpticalSynthesizer()
        self._running = False
        logger.info("SensorAcquisition initialized (demo mode)")

    def capture_thermal(self) -> SensorFrame:
        """Capture one thermal camera frame."""
        frame = self._thermal_synth.generate()
        temps = self._thermal_synth.get_temperatures()
        return SensorFrame(
            frame=frame,
            source="thermal_camera",
            timestamp=time.time(),
            metadata={"temperatures": temps},
        )

    def capture_optical(self) -> SensorFrame:
        """Capture one optical camera frame."""
        frame = self._optical_synth.generate()
        return SensorFrame(
            frame=frame,
            source="optical_camera",
            timestamp=time.time(),
        )

    def stream_frames(self, source: str = "thermal") -> Generator[SensorFrame, None, None]:
        """Continuously yield sensor frames."""
        self._running = True
        while self._running:
            if source == "thermal":
                yield self.capture_thermal()
            elif source == "optical":
                yield self.capture_optical()
            time.sleep(1.0 / 15)  # 15 FPS

    def stop(self):
        """Stop all sensor streams."""
        self._running = False
        logger.info("Sensor streams stopped")

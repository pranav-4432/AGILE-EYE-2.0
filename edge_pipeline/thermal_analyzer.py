"""
AGILE-EYE 2.0 — Thermal Analyzer (Pillar 2)
=============================================
Context-aware thermal camera analysis module.
Extracts temperature maps and identifies hotspots
relative to current operating conditions.
"""

import cv2
import numpy as np
import time
import logging
from typing import Dict, Any, List, Tuple

logger = logging.getLogger("agile_eye.thermal_analyzer")


class ThermalHotspot:
    def __init__(self, location: Tuple[int, int], temperature: float,
                 region: str, area_pixels: int):
        self.location = location
        self.temperature = temperature
        self.region = region
        self.area_pixels = area_pixels

    def to_dict(self) -> dict:
        return {"location": list(self.location), "temperature": round(self.temperature, 1),
                "region": self.region, "area_pixels": self.area_pixels}


class ThermalAnalyzer:
    """
    Analyzes thermal camera frames to extract temperature maps,
    identify hotspots, and correlate with turbine component locations.
    """

    def __init__(self, config: dict):
        cam_cfg = config.get("sensors", {}).get("thermal_camera", {})
        self.temp_range = cam_cfg.get("temperature_range", [0, 150])
        self._component_regions = {
            "gearbox": {"center": (0.65, 0.45), "radius": 0.1},
            "main_bearing": {"center": (0.35, 0.50), "radius": 0.08},
            "generator": {"center": (0.82, 0.55), "radius": 0.07},
        }
        logger.info("ThermalAnalyzer initialized")

    def analyze_frame(self, thermal_frame: np.ndarray) -> Dict[str, Any]:
        """Analyze a thermal frame and return temperature analysis."""
        h, w = thermal_frame.shape[:2]

        # Convert from colormap back to temperature approximation
        gray = cv2.cvtColor(thermal_frame, cv2.COLOR_BGR2GRAY) if len(thermal_frame.shape) == 3 else thermal_frame
        temp_map = self._pixel_to_temp(gray)

        # Extract component temperatures
        component_temps = {}
        for name, region in self._component_regions.items():
            cx = int(region["center"][0] * w)
            cy = int(region["center"][1] * h)
            r = int(region["radius"] * min(w, h))
            mask = np.zeros_like(gray)
            cv2.circle(mask, (cx, cy), r, 255, -1)
            component_temps[name] = round(float(np.mean(temp_map[mask > 0])), 1)

        # Find hotspots
        hotspots = self._find_hotspots(temp_map, w, h)

        # Overall statistics
        return {
            "timestamp": time.time(),
            "component_temperatures": component_temps,
            "hotspot_count": len(hotspots),
            "hotspots": [hs.to_dict() for hs in hotspots],
            "frame_stats": {
                "min_temp": round(float(np.min(temp_map)), 1),
                "max_temp": round(float(np.max(temp_map)), 1),
                "mean_temp": round(float(np.mean(temp_map)), 1),
            }
        }

    def _pixel_to_temp(self, gray: np.ndarray) -> np.ndarray:
        """Convert grayscale pixel values to temperature in °C."""
        t_min, t_max = self.temp_range
        return gray.astype(np.float64) / 255.0 * (t_max - t_min) + t_min

    def _find_hotspots(self, temp_map: np.ndarray, w: int, h: int,
                       threshold_percentile: float = 95) -> List[ThermalHotspot]:
        """Find significant hotspots in the temperature map."""
        threshold = np.percentile(temp_map, threshold_percentile)
        hot_mask = (temp_map > threshold).astype(np.uint8)
        contours, _ = cv2.findContours(hot_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        hotspots = []
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area < 50:
                continue
            M = cv2.moments(cnt)
            if M["m00"] == 0:
                continue
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])

            mask = np.zeros_like(hot_mask)
            cv2.drawContours(mask, [cnt], 0, 1, -1)
            temp = float(np.mean(temp_map[mask > 0]))

            region = self._identify_region(cx / w, cy / h)
            hotspots.append(ThermalHotspot((cx, cy), temp, region, int(area)))

        return sorted(hotspots, key=lambda x: x.temperature, reverse=True)[:10]

    def _identify_region(self, nx: float, ny: float) -> str:
        """Identify which component region a normalized coordinate belongs to."""
        for name, region in self._component_regions.items():
            cx, cy = region["center"]
            r = region["radius"]
            if (nx - cx) ** 2 + (ny - cy) ** 2 < r ** 2:
                return name
        return "unclassified"

"""
AGILE-EYE 2.0 — SCADA Telemetry Simulator
==========================================
Generates realistic wind turbine SCADA data streams
with correlated parameters (wind → power → temperatures).
"""

import numpy as np
import time
import logging
from typing import Dict, Any, Generator

logger = logging.getLogger("agile_eye.simulate_scada")


class SCADASimulator:
    """
    Generates realistic, correlated SCADA telemetry data.
    Models the physical relationships between wind speed,
    rotor RPM, power output, and component temperatures.
    """

    def __init__(self, rated_power_kw: float = 2500.0):
        self.rated_power = rated_power_kw
        self.cut_in_speed = 3.0    # m/s
        self.rated_speed = 12.0    # m/s
        self.cut_out_speed = 25.0  # m/s
        self._time_step = 0
        self._wind_base = 8.0
        self._wind_trend = 0.0

        # Thermal inertia accumulators
        self._bearing_temp = 45.0
        self._gearbox_temp = 50.0
        self._gen_temp = 42.0

    def generate(self) -> Dict[str, Any]:
        """Generate one SCADA telemetry sample."""
        self._time_step += 1

        # Wind model: slow trend + turbulence
        self._wind_trend += np.random.normal(0, 0.05)
        self._wind_trend = np.clip(self._wind_trend, -3, 3)
        wind_speed = max(0, self._wind_base + self._wind_trend +
                         np.random.normal(0, 1.5) +
                         2.0 * np.sin(self._time_step * 0.01))  # Diurnal-like

        # Power curve model
        if wind_speed < self.cut_in_speed:
            power = 0
            rotor_rpm = 0
        elif wind_speed > self.cut_out_speed:
            power = 0  # Emergency shutdown
            rotor_rpm = 0
        elif wind_speed >= self.rated_speed:
            power = self.rated_power
            rotor_rpm = 15.0  # Rated RPM
        else:
            # Cubic power curve
            fraction = ((wind_speed - self.cut_in_speed) /
                        (self.rated_speed - self.cut_in_speed)) ** 3
            power = fraction * self.rated_power
            rotor_rpm = 6.0 + fraction * 9.0

        power += np.random.normal(0, power * 0.02) if power > 0 else 0
        power = max(0, power)

        # Temperature models with thermal inertia
        load_frac = power / self.rated_power
        ambient = 20 + 5 * np.sin(self._time_step * 0.005)

        target_bearing = ambient + 15 + 30 * load_frac
        target_gearbox = ambient + 20 + 35 * load_frac
        target_gen = ambient + 12 + 25 * load_frac

        # Slow thermal response (tau ≈ 100 steps)
        tau = 0.01
        self._bearing_temp += tau * (target_bearing - self._bearing_temp) + np.random.normal(0, 0.3)
        self._gearbox_temp += tau * (target_gearbox - self._gearbox_temp) + np.random.normal(0, 0.3)
        self._gen_temp += tau * (target_gen - self._gen_temp) + np.random.normal(0, 0.2)

        # Vibration correlated with RPM
        base_vib = 0.5 + 0.15 * rotor_rpm
        vibration = base_vib + np.random.exponential(0.2)

        # Inject anomaly scenario every ~500 steps
        if self._time_step % 500 > 470:
            self._bearing_temp += 15  # Sudden bearing heating
            vibration += 3.0

        return {
            "timestamp": time.time(),
            "wind_speed": round(wind_speed, 2),
            "rotor_rpm": round(rotor_rpm, 2),
            "power_output": round(power, 1),
            "rated_power": self.rated_power,
            "ambient_temp": round(ambient, 1),
            "nacelle_temp": round(ambient + 10 + 5 * load_frac, 1),
            "bearing_temp": round(self._bearing_temp, 1),
            "gearbox_temp": round(self._gearbox_temp, 1),
            "generator_temp": round(self._gen_temp, 1),
            "vibration_rms": round(vibration, 2),
            "yaw_angle": round(np.random.uniform(0, 360), 1),
            "pitch_angle": round(5 + 10 * max(0, load_frac - 0.8), 1),
            "status": "operating" if power > 0 else "idle",
        }

    def stream(self, interval: float = 1.0) -> Generator[Dict[str, Any], None, None]:
        """Continuously yield SCADA samples."""
        while True:
            yield self.generate()
            time.sleep(interval)

"""
AGILE-EYE 2.0 — LDV Processor (Pillar 1)
==========================================
Laser Doppler Vibrometry signal processing.
Performs FFT analysis to extract vibration signatures
and detect structural anomalies in tower frequency response.
"""

import numpy as np
from scipy import signal
import time
import logging
from typing import Dict, Any, List, Tuple

logger = logging.getLogger("agile_eye.ldv_processor")


class LDVReading:
    """Single LDV measurement result."""
    def __init__(self, frequencies: np.ndarray, magnitudes: np.ndarray,
                 dominant_freq: float, rms_velocity: float,
                 anomalies: List[Dict[str, Any]]):
        self.frequencies = frequencies
        self.magnitudes = magnitudes
        self.dominant_freq = dominant_freq
        self.rms_velocity = rms_velocity
        self.anomalies = anomalies
        self.timestamp = time.time()

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "dominant_frequency_hz": round(self.dominant_freq, 3),
            "rms_velocity_mm_s": round(self.rms_velocity, 4),
            "anomaly_count": len(self.anomalies),
            "anomalies": self.anomalies,
            "spectrum_peaks": self._get_peaks(),
        }

    def _get_peaks(self, n: int = 5) -> list:
        idx = np.argsort(self.magnitudes)[-n:][::-1]
        return [{"freq_hz": round(float(self.frequencies[i]), 2),
                 "magnitude": round(float(self.magnitudes[i]), 4)} for i in idx]


class LDVProcessor:
    """
    Processes Laser Doppler Vibrometry signals.
    In demo mode, generates synthetic tower vibration data
    with realistic natural frequencies and occasional anomalies.
    """

    def __init__(self, config: dict):
        ldv_cfg = config.get("sensors", {}).get("ldv", {})
        self.sample_rate = ldv_cfg.get("sample_rate", 10000)
        self.freq_range = ldv_cfg.get("frequency_range", [0.1, 500])
        self._baseline_freqs = [0.35, 1.1, 3.2, 7.8, 15.4]  # Tower natural frequencies (Hz)
        self._anomaly_counter = 0
        logger.info("LDV Processor initialized (demo mode)")

    def generate_signal(self, duration: float = 1.0,
                        inject_anomaly: bool = False) -> np.ndarray:
        """Generate synthetic LDV time-domain signal."""
        t = np.linspace(0, duration, int(self.sample_rate * duration))
        sig = np.zeros_like(t)

        # Natural tower frequencies with realistic amplitudes
        amplitudes = [0.5, 0.3, 0.15, 0.08, 0.04]
        for freq, amp in zip(self._baseline_freqs, amplitudes):
            phase = np.random.uniform(0, 2 * np.pi)
            sig += amp * np.sin(2 * np.pi * freq * t + phase)

        # Wind-induced broadband noise
        sig += 0.05 * np.random.randn(len(t))

        # Inject anomaly: bolt looseness creates harmonic at non-standard frequency
        if inject_anomaly:
            anomaly_freq = 4.7  # Not a natural frequency
            sig += 0.25 * np.sin(2 * np.pi * anomaly_freq * t)
            # Also add sidebands (characteristic of mechanical looseness)
            sig += 0.1 * np.sin(2 * np.pi * (anomaly_freq + 1.1) * t)
            sig += 0.1 * np.sin(2 * np.pi * (anomaly_freq - 1.1) * t)

        return sig

    def analyze(self, sig: np.ndarray) -> LDVReading:
        """Perform FFT analysis on LDV signal and detect anomalies."""
        # Windowed FFT
        window = signal.windows.hann(len(sig))
        windowed = sig * window
        fft_vals = np.fft.rfft(windowed)
        freqs = np.fft.rfftfreq(len(sig), 1.0 / self.sample_rate)
        magnitudes = np.abs(fft_vals) / len(sig)

        # Frequency band filter
        mask = (freqs >= self.freq_range[0]) & (freqs <= self.freq_range[1])
        freqs_filtered = freqs[mask]
        mags_filtered = magnitudes[mask]

        # Dominant frequency
        dom_idx = np.argmax(mags_filtered)
        dominant_freq = float(freqs_filtered[dom_idx])

        # RMS velocity
        rms_velocity = float(np.sqrt(np.mean(sig ** 2)))

        # Anomaly detection: check for unexpected frequency peaks
        anomalies = self._detect_frequency_anomalies(freqs_filtered, mags_filtered)

        return LDVReading(freqs_filtered, mags_filtered, dominant_freq,
                          rms_velocity, anomalies)

    def _detect_frequency_anomalies(self, freqs: np.ndarray,
                                     mags: np.ndarray) -> List[Dict[str, Any]]:
        """Detect peaks at non-standard frequencies."""
        anomalies = []
        peaks, props = signal.find_peaks(mags, height=0.05, distance=10)

        for peak in peaks:
            freq = float(freqs[peak])
            mag = float(mags[peak])

            # Check if this peak is near a known natural frequency
            is_natural = any(abs(freq - nf) < 0.3 for nf in self._baseline_freqs)

            if not is_natural and mag > 0.08:
                anomalies.append({
                    "type": "unexpected_frequency_peak",
                    "frequency_hz": round(freq, 2),
                    "magnitude": round(mag, 4),
                    "possible_cause": self._diagnose_frequency(freq),
                    "severity": "warning" if mag < 0.15 else "critical",
                })

        return anomalies

    def _diagnose_frequency(self, freq: float) -> str:
        """Suggest possible cause based on frequency."""
        if 3.5 < freq < 6.0:
            return "Possible bolt looseness or structural joint degradation"
        elif 8.0 < freq < 12.0:
            return "Possible blade mass imbalance"
        elif 15.0 < freq < 25.0:
            return "Possible gearbox mesh frequency anomaly"
        return "Uncharacterized structural resonance — investigate"

    def process_cycle(self) -> LDVReading:
        """Run one complete LDV measurement cycle."""
        self._anomaly_counter += 1
        inject = (self._anomaly_counter % 30 == 0)  # Anomaly every 30 cycles
        sig = self.generate_signal(duration=1.0, inject_anomaly=inject)
        return self.analyze(sig)

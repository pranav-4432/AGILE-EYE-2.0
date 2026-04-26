"""
AGILE-EYE 2.0 — Fusion Engine Tests
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from edge_pipeline.scada_fusion import SCADAFusionEngine, SCADAState
from edge_pipeline.yolo_inference import Detection


def test_normal_operating_conditions():
    """No alerts should fire under normal conditions."""
    config = {"scada": {"thresholds": {
        "bearing_temp": {"low_load": 55, "mid_load": 75, "high_load": 90},
        "gearbox_temp": {"low_load": 50, "mid_load": 70, "high_load": 85},
        "vibration_rms": {"normal": 2.5, "warning": 5.0, "critical": 8.0},
    }}}
    engine = SCADAFusionEngine(config)
    scada = SCADAState({
        "wind_speed": 10, "power_output": 1500, "rated_power": 2500,
        "bearing_temp": 60, "gearbox_temp": 55, "vibration_rms": 1.5,
    })
    result = engine.fuse(scada, [], {"main_bearing": 60, "gearbox": 55})
    assert result.health_score > 80, f"Expected healthy, got {result.health_score}"
    print("✓ test_normal_operating_conditions PASSED")


def test_bearing_overheating_at_low_load():
    """Bearing at 70°C should alert when load is low (threshold=55°C)."""
    config = {"scada": {"thresholds": {
        "bearing_temp": {"low_load": 55, "mid_load": 75, "high_load": 90},
        "gearbox_temp": {"low_load": 50, "mid_load": 70, "high_load": 85},
        "vibration_rms": {"normal": 2.5, "warning": 5.0, "critical": 8.0},
    }}}
    engine = SCADAFusionEngine(config)
    scada = SCADAState({
        "wind_speed": 5, "power_output": 400, "rated_power": 2500,
        "bearing_temp": 70, "gearbox_temp": 40, "vibration_rms": 1.0,
    })
    result = engine.fuse(scada, [], {"main_bearing": 70, "gearbox": 40})
    has_bearing_alert = any(a["error"] == "main_bearing_overheating" for a in result.alerts)
    assert has_bearing_alert, "Expected bearing overheating alert"
    print("✓ test_bearing_overheating_at_low_load PASSED")


def test_no_false_alarm_at_high_load():
    """Bearing at 80°C should NOT alert when load is high (threshold=90°C)."""
    config = {"scada": {"thresholds": {
        "bearing_temp": {"low_load": 55, "mid_load": 75, "high_load": 90},
        "gearbox_temp": {"low_load": 50, "mid_load": 70, "high_load": 85},
        "vibration_rms": {"normal": 2.5, "warning": 5.0, "critical": 8.0},
    }}}
    engine = SCADAFusionEngine(config)
    scada = SCADAState({
        "wind_speed": 14, "power_output": 2200, "rated_power": 2500,
        "bearing_temp": 80, "gearbox_temp": 75, "vibration_rms": 2.0,
    })
    result = engine.fuse(scada, [], {"main_bearing": 80, "gearbox": 75})
    has_bearing_alert = any(a["error"] == "main_bearing_overheating" for a in result.alerts)
    assert not has_bearing_alert, "False alarm! Bearing temp is normal for high load"
    print("✓ test_no_false_alarm_at_high_load PASSED")


def test_crack_detection_triggers_critical():
    """A crack detection should always trigger critical alert."""
    config = {"scada": {"thresholds": {
        "bearing_temp": {"low_load": 55, "mid_load": 75, "high_load": 90},
        "gearbox_temp": {"low_load": 50, "mid_load": 70, "high_load": 85},
        "vibration_rms": {"normal": 2.5, "warning": 5.0, "critical": 8.0},
    }}}
    engine = SCADAFusionEngine(config)
    scada = SCADAState({"wind_speed": 10, "power_output": 1500, "rated_power": 2500,
                         "bearing_temp": 50, "vibration_rms": 1.0})
    det = Detection("crack", 0.89, (100, 100, 200, 200), 0)
    result = engine.fuse(scada, [det])
    has_crack = any(a["error"] == "structural_crack_detected" for a in result.alerts)
    assert has_crack, "Expected crack alert"
    assert any(a["severity"] == "critical" for a in result.alerts), "Crack should be critical"
    print("✓ test_crack_detection_triggers_critical PASSED")


def test_compound_risk():
    """Multiple simultaneous issues should trigger compound risk."""
    config = {"scada": {"thresholds": {
        "bearing_temp": {"low_load": 55, "mid_load": 75, "high_load": 90},
        "gearbox_temp": {"low_load": 50, "mid_load": 70, "high_load": 85},
        "vibration_rms": {"normal": 2.5, "warning": 5.0, "critical": 8.0},
    }}}
    engine = SCADAFusionEngine(config)
    scada = SCADAState({
        "wind_speed": 5, "power_output": 400, "rated_power": 2500,
        "bearing_temp": 80, "gearbox_temp": 70, "vibration_rms": 6.0,
    })
    result = engine.fuse(scada, [], {"main_bearing": 80, "gearbox": 70})
    has_compound = any(a["error"] == "compound_risk" for a in result.alerts)
    assert has_compound, "Expected compound risk alert"
    print("✓ test_compound_risk PASSED")


if __name__ == "__main__":
    print("\n=== AGILE-EYE 2.0 Fusion Engine Tests ===\n")
    test_normal_operating_conditions()
    test_bearing_overheating_at_low_load()
    test_no_false_alarm_at_high_load()
    test_crack_detection_triggers_critical()
    test_compound_risk()
    print("\n✅ ALL TESTS PASSED\n")

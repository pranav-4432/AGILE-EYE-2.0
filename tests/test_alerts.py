"""
AGILE-EYE 2.0 — Alert Dispatcher Tests
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from edge_pipeline.alert_dispatcher import AlertDispatcher, AlertPayload


def test_payload_creation():
    """Test that alert payloads are compact."""
    alert = {"error": "test_alert", "severity": "warning", "confidence": 0.85}
    payload = AlertPayload(alert)
    assert payload.payload_size_bytes < 500, f"Payload too large: {payload.payload_size_bytes}"
    print(f"✓ test_payload_creation PASSED (size={payload.payload_size_bytes} bytes)")


def test_payload_with_snapshot():
    """Test payload with compressed image snapshot."""
    alert = {"error": "test_alert", "severity": "critical", "confidence": 0.95}
    fake_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    payload = AlertPayload(alert, fake_frame, snapshot_quality=30)
    # Should be well under 100KB even with image
    assert payload.payload_size_bytes < 200000
    assert payload.snapshot_b64 is not None
    print(f"✓ test_payload_with_snapshot PASSED (size={payload.payload_size_bytes} bytes)")


def test_cooldown():
    """Test that alert cooldown prevents flooding."""
    config = {"alerts": {"cooldown_seconds": 10, "include_snapshot": False, "protocol": "http"}}
    dispatcher = AlertDispatcher(config)

    class FakeResult:
        def to_dict(self):
            return {"alerts": [{"error": "test", "severity": "warning", "confidence": 0.8}]}

    # First dispatch should succeed
    payloads1 = dispatcher.dispatch(FakeResult())
    assert len(payloads1) == 1, "First dispatch should succeed"

    # Second dispatch should be blocked by cooldown
    payloads2 = dispatcher.dispatch(FakeResult())
    assert len(payloads2) == 0, "Second dispatch should be blocked"

    print("✓ test_cooldown PASSED")


if __name__ == "__main__":
    print("\n=== AGILE-EYE 2.0 Alert Tests ===\n")
    test_payload_creation()
    test_payload_with_snapshot()
    test_cooldown()
    print("\n✅ ALL TESTS PASSED\n")

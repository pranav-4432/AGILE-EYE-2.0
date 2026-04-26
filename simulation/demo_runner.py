"""
AGILE-EYE 2.0 — Demo Runner
==============================
Runs the full edge pipeline in simulation mode.
Integrates all three pillars and the data fusion engine.
Outputs live JSON alerts and system status to console.
"""

import sys
import os
import time
import json
import logging
import yaml
import numpy as np

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from edge_pipeline.sensor_acquisition import SensorAcquisition
from edge_pipeline.yolo_inference import YOLOInferenceEngine
from edge_pipeline.scada_fusion import SCADAFusionEngine, SCADAState, FusionResult
from edge_pipeline.alert_dispatcher import AlertDispatcher
from edge_pipeline.ldv_processor import LDVProcessor
from edge_pipeline.thermal_analyzer import ThermalAnalyzer
from edge_pipeline.crawler_navigator import CrawlerNavigator
from simulation.simulate_scada import SCADASimulator

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("agile_eye.demo")


def load_config() -> dict:
    config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.yaml")
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    logger.warning("config.yaml not found, using defaults")
    return {}


def print_banner():
    banner = """
╔══════════════════════════════════════════════════════════════════╗
║                                                                  ║
║     █████╗  ██████╗ ██╗██╗     ███████╗    ███████╗██╗   ██╗    ║
║    ██╔══██╗██╔════╝ ██║██║     ██╔════╝    ██╔════╝╚██╗ ██╔╝    ║
║    ███████║██║  ███╗██║██║     █████╗      █████╗   ╚████╔╝     ║
║    ██╔══██║██║   ██║██║██║     ██╔══╝      ██╔══╝    ╚██╔╝      ║
║    ██║  ██║╚██████╔╝██║███████╗███████╗    ███████╗   ██║       ║
║    ╚═╝  ╚═╝ ╚═════╝ ╚═╝╚══════╝╚══════╝    ╚══════╝   ╚═╝       ║
║                                                                  ║
║              ── Edge-Computed Turbine Health Monitor ──           ║
║                         Version 2.0.0                            ║
║                                                                  ║
╚══════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def run_demo(cycles: int = 50):
    """Run the full AGILE-EYE demo pipeline."""
    print_banner()

    config = load_config()
    logger.info("Initializing AGILE-EYE 2.0 Edge Pipeline...")

    # Initialize all subsystems
    sensors = SensorAcquisition(config)
    yolo = YOLOInferenceEngine(config, demo_mode=True)
    fusion = SCADAFusionEngine(config)
    dispatcher = AlertDispatcher(config)
    ldv = LDVProcessor(config)
    thermal = ThermalAnalyzer(config)
    crawler = CrawlerNavigator(config)
    scada_sim = SCADASimulator()

    logger.info("All subsystems initialized ✓")
    logger.info(f"Running {cycles} monitoring cycles...\n")

    # ─── Phase 1: Blade Crawler Pre-Scan ───
    logger.info("=" * 60)
    logger.info("PHASE 1: Blade Crawler Ultrasonic Inspection")
    logger.info("=" * 60)
    report = crawler.run_full_scan(steps=100)
    logger.info(f"  Coverage: {report['coverage_pct']}%")
    logger.info(f"  UT Readings: {report['total_ut_readings']}")
    logger.info(f"  Defects Found: {report['defects_found']}")
    logger.info(f"  Health: {report['health_assessment']}")
    if report['defects_found'] > 0:
        for d in report['defect_map']:
            logger.warning(f"  DEFECT @ position {d['position']}: "
                          f"thickness={d['thickness_mm']:.1f}mm, "
                          f"signal_loss={d['signal_loss_db']:.2f}dB")
    print()

    # ─── Phase 2: Continuous Monitoring Loop ───
    logger.info("=" * 60)
    logger.info("PHASE 2: Continuous Multi-Modal Monitoring")
    logger.info("=" * 60)

    total_alerts = 0
    total_bytes = 0

    for cycle in range(1, cycles + 1):
        # 1. SCADA telemetry
        scada_data = scada_sim.generate()
        scada_state = SCADAState(scada_data)

        # 2. Sensor capture
        thermal_frame = sensors.capture_thermal()

        # 3. YOLO inference on thermal feed
        inference = yolo.infer(thermal_frame.frame)

        # 4. Thermal analysis
        thermal_analysis = thermal.analyze_frame(thermal_frame.frame)
        component_temps = thermal_analysis.get("component_temperatures", {})

        # 5. LDV measurement
        ldv_reading = ldv.process_cycle()

        # 6. SCADA fusion (the core intelligence)
        fusion_result = fusion.fuse(
            scada=scada_state,
            detections=inference.detections,
            thermal_temps=component_temps,
        )

        # 7. Dispatch alerts (if any)
        if fusion_result.has_alerts:
            payloads = dispatcher.dispatch(fusion_result, thermal_frame.frame)
            for p in payloads:
                total_alerts += 1
                total_bytes += p.payload_size_bytes

        # Status output
        health = fusion_result.health_score
        wind = scada_state.wind_speed
        power = scada_state.power_output
        status_icon = "🟢" if health > 80 else "🟡" if health > 50 else "🔴"

        print(f"  [{cycle:3d}/{cycles}] {status_icon} "
              f"Health={health:5.1f}% | "
              f"Wind={wind:5.1f}m/s | "
              f"Power={power:7.1f}kW | "
              f"Detections={len(inference.detections):d} | "
              f"Alerts={len(fusion_result.alerts)}", end="")

        if ldv_reading.anomalies:
            print(f" | LDV⚠ {len(ldv_reading.anomalies)}", end="")

        print()

        # Show alert details
        for alert in fusion_result.alerts:
            severity = alert.get("severity", "?")
            error = alert.get("error", "?")
            conf = alert.get("confidence", 0)
            icon = "🔴" if severity == "critical" else "🟡"
            print(f"         {icon} ALERT: {error} (conf={conf:.2f}, sev={severity})")

        time.sleep(0.1)  # Speed up for demo

    # ─── Summary ───
    print()
    logger.info("=" * 60)
    logger.info("DEMO COMPLETE — Summary")
    logger.info("=" * 60)

    trend = fusion.get_trend()
    stats = dispatcher.get_stats()

    logger.info(f"  Monitoring Cycles: {cycles}")
    logger.info(f"  Average Health Score: {trend['avg_health']}%")
    logger.info(f"  Minimum Health Score: {trend['min_health']}%")
    logger.info(f"  Alert Rate: {trend['alert_rate']*100:.1f}%")
    logger.info(f"  Total Alerts Dispatched: {stats['total_dispatched']}")
    logger.info(f"  Total Data Transmitted: {stats['total_bytes']} bytes "
                f"({stats['total_bytes']/1024:.1f} KB)")
    logger.info(f"  Avg Payload Size: {stats['avg_payload_bytes']} bytes")
    logger.info(f"  Blade Defects: {report['defects_found']}")

    # Output sample JSON payload
    print("\n" + "=" * 60)
    print("SAMPLE JSON ALERT PAYLOAD:")
    print("=" * 60)
    sample = {
        "system": "AGILE-EYE-2.0",
        "site_id": config.get("system", {}).get("site_id", "WF-ALPHA-07"),
        "turbine_id": config.get("system", {}).get("turbine_id", "WT-042"),
        "alert": {
            "error": "main_bearing_overheating",
            "severity": "warning",
            "confidence": 0.96,
            "bearing_temp": scada_state.bearing_temp,
            "threshold": 75,
            "wind_speed": scada_state.wind_speed,
            "load_category": scada_state.load_category,
        }
    }
    print(json.dumps(sample, indent=2))


if __name__ == "__main__":
    cycles = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    run_demo(cycles)

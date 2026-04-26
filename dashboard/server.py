"""
AGILE-EYE 2.0 — Dashboard Backend API
=======================================
Flask server providing real-time SCADA, sensor, and alert data
to the monitoring dashboard via REST + Server-Sent Events.
"""

import sys
import os
import json
import time
import threading
import logging
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, jsonify, send_from_directory, Response
from flask_cors import CORS

from edge_pipeline.sensor_acquisition import SensorAcquisition
from edge_pipeline.yolo_inference import YOLOInferenceEngine
from edge_pipeline.scada_fusion import SCADAFusionEngine, SCADAState
from edge_pipeline.alert_dispatcher import AlertDispatcher
from edge_pipeline.ldv_processor import LDVProcessor
from edge_pipeline.thermal_analyzer import ThermalAnalyzer
from edge_pipeline.crawler_navigator import CrawlerNavigator
from simulation.simulate_scada import SCADASimulator

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s | %(name)-25s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S")
logger = logging.getLogger("agile_eye.server")

# ─── Load Config ───
config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.yaml")
config = {}
if os.path.exists(config_path):
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

# ─── Initialize subsystems ───
sensors = SensorAcquisition(config)
yolo = YOLOInferenceEngine(config, demo_mode=True)
fusion_engine = SCADAFusionEngine(config)
dispatcher = AlertDispatcher(config)
ldv = LDVProcessor(config)
thermal = ThermalAnalyzer(config)
crawler = CrawlerNavigator(config)
scada_sim = SCADASimulator()

# ─── Shared state ───
latest_state = {
    "scada": {}, "fusion": {}, "ldv": {}, "thermal": {},
    "inference": {}, "alerts": [], "health_history": [],
    "crawler_report": None
}
state_lock = threading.Lock()

# ─── Background monitoring thread ───
def monitoring_loop():
    """Continuous edge pipeline loop."""
    cycle = 0
    while True:
        cycle += 1
        try:
            scada_data = scada_sim.generate()
            scada_state = SCADAState(scada_data)
            tf = sensors.capture_thermal()
            inf = yolo.infer(tf.frame)
            ta = thermal.analyze_frame(tf.frame)
            component_temps = ta.get("component_temperatures", {})
            ldv_reading = ldv.process_cycle()
            fusion_result = fusion_engine.fuse(scada_state, inf.detections, component_temps)

            if fusion_result.has_alerts:
                dispatcher.dispatch(fusion_result, tf.frame)

            with state_lock:
                latest_state["scada"] = scada_data
                latest_state["fusion"] = fusion_result.to_dict()
                latest_state["ldv"] = ldv_reading.to_dict()
                latest_state["thermal"] = ta
                latest_state["inference"] = inf.to_dict()
                latest_state["alerts"] = dispatcher.get_history(20)
                latest_state["health_history"].append({
                    "time": time.time(), "score": fusion_result.health_score,
                    "wind": scada_data["wind_speed"], "power": scada_data["power_output"]
                })
                if len(latest_state["health_history"]) > 300:
                    latest_state["health_history"] = latest_state["health_history"][-200:]
        except Exception as e:
            logger.error(f"Monitoring error: {e}")

        time.sleep(1.0)


# ─── Run blade scan once at startup ───
def initial_blade_scan():
    report = crawler.run_full_scan(100)
    with state_lock:
        latest_state["crawler_report"] = report
    logger.info(f"Blade scan complete: {report['defects_found']} defects")

threading.Thread(target=initial_blade_scan, daemon=True).start()
threading.Thread(target=monitoring_loop, daemon=True).start()

# ─── Flask App ───
app = Flask(__name__, static_folder='.', static_url_path='')
CORS(app)


@app.route('/')
def serve_dashboard():
    return send_from_directory('.', 'index.html')


@app.route('/api/status')
def get_status():
    with state_lock:
        return jsonify(latest_state)


@app.route('/api/scada')
def get_scada():
    with state_lock:
        return jsonify(latest_state["scada"])


@app.route('/api/alerts')
def get_alerts():
    with state_lock:
        return jsonify(latest_state["alerts"])


@app.route('/api/health')
def get_health():
    with state_lock:
        return jsonify({
            "current": latest_state["fusion"].get("health_score", 100),
            "history": latest_state["health_history"][-60:],
            "trend": fusion_engine.get_trend(),
        })


@app.route('/api/ldv')
def get_ldv():
    with state_lock:
        return jsonify(latest_state["ldv"])


@app.route('/api/crawler')
def get_crawler():
    with state_lock:
        return jsonify(latest_state.get("crawler_report", {}))


@app.route('/api/alerts', methods=['POST'])
def receive_alert():
    """Endpoint for alert dispatcher (self-post in demo)."""
    return jsonify({"status": "received"}), 200


@app.route('/api/stream')
def event_stream():
    """Server-Sent Events stream for real-time updates."""
    def generate():
        while True:
            with state_lock:
                data = json.dumps({
                    "scada": latest_state["scada"],
                    "health": latest_state["fusion"].get("health_score", 100),
                    "alerts": len(latest_state.get("alerts", [])),
                    "detections": latest_state["inference"].get("detection_count", 0),
                })
            yield f"data: {data}\n\n"
            time.sleep(1)
    return Response(generate(), mimetype='text/event-stream')


if __name__ == '__main__':
    port = config.get("dashboard", {}).get("port", 5000)
    logger.info(f"Starting AGILE-EYE Dashboard on http://localhost:{port}")
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)

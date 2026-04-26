# AGILE-EYE 2.0 — Autonomous Grid-Integrated Lifecycle Evaluation

> **Edge-Computed Multi-Modal Wind Turbine Health Monitoring System**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)
![YOLO](https://img.shields.io/badge/YOLOv11-Ultralytics-00FFFF?style=for-the-badge)
![Edge AI](https://img.shields.io/badge/Edge_AI-NVIDIA_Jetson-76B900?style=for-the-badge&logo=nvidia&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## Overview

AGILE-EYE 2.0 is a unified, edge-computed **Computer Vision and Sensor Fusion** system designed to monitor a wind turbine's structural and mechanical health — inside and out. It addresses real-world constraints of remote bandwidth, harsh environments, and complex composite materials.

The system fuses **Laser Doppler Vibrometry**, **Context-Aware Thermal AI**, and **Ultrasonic Crawler Inspection** into a single edge pipeline that runs entirely on-site, transmitting only kilobyte-sized JSON alerts over limited bandwidth.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                    AGILE-EYE 2.0 EDGE NODE                       │
│                  (NVIDIA Jetson Orin / x86)                       │
│                                                                   │
│  ┌─────────────┐  ┌──────────────┐  ┌──────────────────────┐    │
│  │  LDV Sensor  │  │ Thermal Cam  │  │  Crawler UT Probe    │    │
│  │  (Pillar 1)  │  │ (Pillar 2)   │  │  (Pillar 3)          │    │
│  └──────┬───────┘  └──────┬───────┘  └──────────┬───────────┘    │
│         │                  │                      │               │
│         ▼                  ▼                      ▼               │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │              OpenCV Sensor Acquisition Layer             │     │
│  └─────────────────────┬───────────────────────────────────┘     │
│                        │                                          │
│                        ▼                                          │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │         YOLOv11 Inference Engine (TensorRT)             │     │
│  │    Detects: Cracks | Oil Leaks | Surface Anomalies      │     │
│  └─────────────────────┬───────────────────────────────────┘     │
│                        │                                          │
│                        ▼                                          │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │           SCADA Data Fusion & Anomaly Logic             │     │
│  │     Cross-references AI detections with live SCADA      │     │
│  │      telemetry (wind speed, load, RPM, temps)           │     │
│  └─────────────────────┬───────────────────────────────────┘     │
│                        │                                          │
│                        ▼                                          │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │              Alert Dispatcher (MQTT/HTTP)               │     │
│  │       Sends JSON alerts + compressed snapshots          │     │
│  └─────────────────────────────────────────────────────────┘     │
│                                                                   │
└──────────────────────────────────────────────────────────────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │   AGILE-EYE Dashboard  │
              │  (Web Monitoring UI)   │
              └─────────────────────┘
```

---

## Project Structure

```
agile-eye/
├── README.md                      # This file
├── requirements.txt               # Python dependencies
├── config.yaml                    # System configuration
│
├── edge_pipeline/                 # Core edge computing pipeline
│   ├── __init__.py
│   ├── sensor_acquisition.py      # OpenCV sensor feed capture
│   ├── yolo_inference.py          # YOLOv11 anomaly detection
│   ├── scada_fusion.py            # SCADA data fusion & context logic
│   ├── alert_dispatcher.py        # JSON alert transmission
│   ├── ldv_processor.py           # Laser Doppler Vibrometry processing
│   ├── thermal_analyzer.py        # Thermal camera analysis
│   └── crawler_navigator.py       # Blade crawler navigation & UT
│
├── dashboard/                     # Real-time monitoring web dashboard
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── assets/
│
├── simulation/                    # Demo simulation & data generators
│   ├── simulate_scada.py          # Generates realistic SCADA telemetry
│   ├── simulate_sensors.py        # Generates synthetic sensor data
│   └── demo_runner.py             # Runs the full demo pipeline
│
├── models/                        # Model configs & weights placeholder
│   └── yolov11_turbine.yaml       # YOLO model configuration
│
└── tests/                         # Unit & integration tests
    ├── test_fusion.py
    └── test_alerts.py
```

---

## Quick Start

### 1. Install Dependencies
```bash
cd agile-eye
pip install -r requirements.txt
```

### 2. Run the Simulation Demo
```bash
python -m simulation.demo_runner
```
This launches the edge pipeline with simulated SCADA and sensor data, producing live JSON alerts.

### 3. Launch the Dashboards

AGILE-EYE 2.0 comes with two distinct UI experiences:

**Option A: The Live Data App (Streamlit)**
Runs the real-time Python/Plotly telemetry dashboard.
```bash
python -m streamlit run streamlit_app.py --server.port 8501
```
Then visit `http://localhost:8501`.

**Option B: The Premium Landing Pages (HTML/JS)**
Runs the high-end promotional landing pages featuring the Dogger Bank crossfade effects and Deep-Tech glassmorphism.
```bash
python -m http.server 8080 --directory dashboard
```
Then visit:
- **`http://localhost:8080/tech_scroll_hero.html`** (Deep-Tech Scrolling Background)
- **`http://localhost:8080/hero.html`** (Dogger Bank Photo-Background)
- **`http://localhost:8080/tech_hero.html`** (Deep-Tech Terminal/HUD Overlay)

---

## The Three Technical Pillars

| Pillar | Location | Technology | Problem Solved |
|--------|----------|------------|----------------|
| **Tower Health** | Ground / Drone | Laser Doppler Vibrometry | Bypasses atmospheric visual distortion |
| **Nacelle Safety** | Inside Nacelle | Context-Aware Thermal AI | Fuses heat data with SCADA to prevent false alarms |
| **Blade Integrity** | Inside Blade | Vacuum Crawler + Ultrasonic | Solves non-magnetic fiberglass inspection |
| **Data Pipeline** | Inside Turbine | Edge Computing (Jetson Orin) | Solves remote bandwidth bottleneck |

---

## License

MIT License — See [LICENSE](LICENSE) for details.

---

## Author

Built as a portfolio demonstration of industrial-grade edge AI, computer vision, and sensor fusion architecture for predictive wind turbine maintenance.

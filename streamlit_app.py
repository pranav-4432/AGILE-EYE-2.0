import streamlit as st
import pandas as pd
import numpy as np
import time
import plotly.graph_objects as go
import sys
import os

# Add parent dir to path so we can import our simulation
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from simulation.simulate_scada import SCADASimulator
except ImportError:
    # Dummy simulator if not found
    class SCADASimulator:
        def __init__(self):
            self.wind = 10.0
            self.power = 1500.0
            self.rpm = 12.0
        def generate(self):
            self.wind += np.random.normal(0, 0.5)
            self.power = max(0, min(2500, self.power + np.random.normal(0, 50)))
            self.rpm = max(0, min(20, self.rpm + np.random.normal(0, 0.2)))
            return {
                "wind_speed": self.wind,
                "power_output": self.power,
                "rotor_rpm": self.rpm,
                "bearing_temp": 55 + np.random.normal(0, 2),
                "gearbox_temp": 60 + np.random.normal(0, 2),
                "vibration_rms": 1.5 + np.random.normal(0, 0.1),
                "status": "operating"
            }

# Configure the Streamlit page
st.set_page_config(
    page_title="AGILE-EYE 2.0 | Dashboard",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- Premium UI CSS ---
# Glassmorphism, Animated Gradients, Apple-level aesthetics
st.markdown("""
<style>
/* Base Dark Theme Overrides */
[data-testid="stAppViewContainer"] {
    background-color: #000000;
    background-image: 
        radial-gradient(circle at 15% 50%, rgba(20, 184, 166, 0.08), transparent 25%),
        radial-gradient(circle at 85% 30%, rgba(59, 130, 246, 0.08), transparent 25%);
    color: #e2e8f0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}

[data-testid="stHeader"] {
    background: transparent;
}

/* Hide top padding */
.block-container {
    padding-top: 2rem !important;
}

/* Glassmorphism Cards */
.glass-card {
    background: rgba(25, 30, 40, 0.4);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
    padding: 24px;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
    transition: transform 0.3s cubic-bezier(0.25, 0.8, 0.25, 1), box-shadow 0.3s ease;
    margin-bottom: 20px;
    overflow: hidden;
    position: relative;
}

.glass-card:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 40px 0 rgba(0, 0, 0, 0.5), 0 0 20px 0 rgba(59, 130, 246, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.15);
}

/* Animated Gradient Border for Critical Elements */
.glass-card.critical::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #ef4444, #f97316, #ef4444);
    background-size: 200% auto;
    animation: gradient-flow 3s linear infinite;
}

/* Animated Gradient Border for Healthy Elements */
.glass-card.healthy::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #14b8a6, #3b82f6, #14b8a6);
    background-size: 200% auto;
    animation: gradient-flow 3s linear infinite;
}

@keyframes gradient-flow {
    0% { background-position: 0% 50%; }
    100% { background-position: 200% 50%; }
}

/* Metric Typography */
.metric-title {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: #94a3b8;
    margin-bottom: 8px;
    font-weight: 600;
}

.metric-value {
    font-size: 2.5rem;
    font-weight: 700;
    color: #f8fafc;
    line-height: 1.1;
    font-family: "SF Pro Display", -apple-system, sans-serif;
    letter-spacing: -1px;
}

.metric-unit {
    font-size: 1rem;
    color: #64748b;
    font-weight: 500;
    margin-left: 4px;
}

.metric-delta {
    font-size: 0.85rem;
    font-weight: 600;
    margin-top: 8px;
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 12px;
}

.delta-positive { background: rgba(20, 184, 166, 0.15); color: #2dd4bf; }
.delta-negative { background: rgba(239, 68, 68, 0.15); color: #f87171; }

/* Status Badge */
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 14px;
    background: rgba(20, 184, 166, 0.1);
    border: 1px solid rgba(20, 184, 166, 0.3);
    border-radius: 20px;
    color: #2dd4bf;
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.5px;
}

.status-dot {
    width: 8px;
    height: 8px;
    background-color: #2dd4bf;
    border-radius: 50%;
    box-shadow: 0 0 10px #2dd4bf;
    animation: pulse 2s infinite;
}

@keyframes pulse {
    0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(45, 212, 191, 0.7); }
    70% { transform: scale(1); box-shadow: 0 0 0 6px rgba(45, 212, 191, 0); }
    100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(45, 212, 191, 0); }
}

/* Hide Streamlit components */
footer {visibility: hidden;}
.st-emotion-cache-1y4p8pa {padding-top: 0;}
</style>
""", unsafe_allow_html=True)

# --- Header ---
col1, col2 = st.columns([1, 1])
with col1:
    st.markdown("""
        <div style="display: flex; align-items: center; gap: 16px; margin-bottom: 30px;">
            <div style="width: 48px; height: 48px; background: linear-gradient(135deg, #3b82f6, #06b6d4); border-radius: 12px; display: flex; align-items: center; justify-content: center; font-size: 24px; box-shadow: 0 0 20px rgba(59, 130, 246, 0.3);">⚡</div>
            <div>
                <h1 style="margin: 0; padding: 0; font-size: 1.8rem; font-weight: 800; letter-spacing: -0.5px; background: linear-gradient(90deg, #fff, #94a3b8); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">AGILE-EYE 2.0</h1>
                <p style="margin: 0; padding: 0; color: #64748b; font-size: 0.85rem; font-weight: 500; text-transform: uppercase; letter-spacing: 1px;">Edge-Computed Turbine Monitor</p>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
        <div style="display: flex; justify-content: flex-end; align-items: center; height: 100%; margin-bottom: 30px;">
            <div class="status-badge">
                <div class="status-dot"></div>
                SYSTEM ONLINE
            </div>
        </div>
    """, unsafe_allow_html=True)


# --- Simulation Setup ---
if 'simulator' not in st.session_state:
    st.session_state.simulator = SCADASimulator()
if 'history' not in st.session_state:
    st.session_state.history = {
        'time': [], 'wind': [], 'power': [], 'vibration': []
    }

# --- Auto-refresh ---
# Create an empty placeholder that we will update in a loop
dashboard_placeholder = st.empty()

# Helper for metric cards
def create_metric_card(title, value, unit, status="healthy", delta=None, delta_is_good=True):
    delta_html = ""
    if delta is not None:
        delta_class = "delta-positive" if delta_is_good else "delta-negative"
        sign = "+" if delta > 0 else ""
        delta_html = f'<div class="metric-delta {delta_class}">{sign}{delta} {unit}</div>'
    
    return f"""
    <div class="glass-card {status}">
        <div class="metric-title">{title}</div>
        <div class="metric-value">{value}<span class="metric-unit">{unit}</span></div>
        {delta_html}
    </div>
    """

# --- Main Loop ---
for _ in range(100): # Run for 100 iterations (approx 100 seconds)
    # Generate data
    data = st.session_state.simulator.generate()
    
    # Update history
    st.session_state.history['time'].append(time.strftime('%H:%M:%S'))
    st.session_state.history['wind'].append(data['wind_speed'])
    st.session_state.history['power'].append(data['power_output'])
    st.session_state.history['vibration'].append(data['vibration_rms'])
    
    # Keep last 50 points
    if len(st.session_state.history['time']) > 50:
        for k in st.session_state.history:
            st.session_state.history[k] = st.session_state.history[k][-50:]
            
    with dashboard_placeholder.container():
        # --- Top Metrics Row ---
        c1, c2, c3, c4 = st.columns(4)
        
        with c1:
            st.markdown(create_metric_card(
                "Wind Speed", 
                f"{data['wind_speed']:.1f}", 
                "m/s", 
                "healthy"
            ), unsafe_allow_html=True)
            
        with c2:
            st.markdown(create_metric_card(
                "Power Output", 
                f"{data['power_output']:.0f}", 
                "kW", 
                "healthy"
            ), unsafe_allow_html=True)
            
        with c3:
            vib_status = "critical" if data['vibration_rms'] > 5.0 else "healthy"
            st.markdown(create_metric_card(
                "Vibration RMS", 
                f"{data['vibration_rms']:.2f}", 
                "mm/s", 
                vib_status
            ), unsafe_allow_html=True)
            
        with c4:
            st.markdown(create_metric_card(
                "Bearing Temp", 
                f"{data['bearing_temp']:.1f}", 
                "°C", 
                "healthy"
            ), unsafe_allow_html=True)

        # --- Charts Row ---
        c_left, c_right = st.columns([2, 1])
        
        with c_left:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="metric-title" style="margin-bottom: 16px;">Power Generation Trend</div>', unsafe_allow_html=True)
            
            fig = go.Figure()
            # Power area chart
            fig.add_trace(go.Scatter(
                x=st.session_state.history['time'],
                y=st.session_state.history['power'],
                fill='tozeroy',
                mode='lines',
                line=dict(color='#14b8a6', width=3),
                fillcolor='rgba(20, 184, 166, 0.1)',
                name='Power (kW)'
            ))
            
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                margin=dict(l=0, r=0, t=0, b=0),
                height=300,
                xaxis=dict(showgrid=False, showticklabels=False),
                yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.05)', zeroline=False),
                font=dict(color='#94a3b8')
            )
            st.plotly_chart(fig, width='stretch', config={'displayModeBar': False}, key=f"power_chart_{_}")
            st.markdown('</div>', unsafe_allow_html=True)
            
        with c_right:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.markdown('<div class="metric-title" style="margin-bottom: 16px;">System Health Overview</div>', unsafe_allow_html=True)
            
            # Simple radial gauge using Plotly
            health_score = max(0, min(100, 100 - (data['vibration_rms']*2) - max(0, data['bearing_temp']-70)))
            
            fig2 = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = health_score,
                domain = {'x': [0, 1], 'y': [0, 1]},
                gauge = {
                    'axis': {'range': [0, 100], 'visible': False},
                    'bar': {'color': "#3b82f6", 'thickness': 0.15},
                    'bgcolor': "rgba(255,255,255,0.05)",
                    'steps': [
                        {'range': [0, 50], 'color': "rgba(239, 68, 68, 0.2)"},
                        {'range': [50, 80], 'color': "rgba(249, 115, 22, 0.2)"},
                        {'range': [80, 100], 'color': "rgba(34, 197, 94, 0.2)"}
                    ]
                },
                number = {'suffix': "%", 'font': {'color': '#f8fafc', 'size': 50, 'family': 'SF Pro Display'}}
            ))
            fig2.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                height=300,
                margin=dict(l=20, r=20, t=20, b=20)
            )
            st.plotly_chart(fig2, width='stretch', config={'displayModeBar': False}, key=f"health_gauge_{_}")
            st.markdown('</div>', unsafe_allow_html=True)

        # --- Subsystems Row ---
        c_sub1, c_sub2, c_sub3 = st.columns(3)
        
        with c_sub1:
            st.markdown(f"""
            <div class="glass-card">
                <div class="metric-title">⚙️ Gearbox Status</div>
                <div style="margin-top: 16px; display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: #94a3b8;">Temperature</span>
                    <span style="font-weight: 600; color: {'#ef4444' if data['gearbox_temp'] > 80 else '#2dd4bf'};">{data['gearbox_temp']:.1f}°C</span>
                </div>
                <div style="margin-top: 12px; display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: #94a3b8;">Lubrication P</span>
                    <span style="font-weight: 600; color: #2dd4bf;">Normal</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with c_sub2:
            st.markdown(f"""
            <div class="glass-card">
                <div class="metric-title">🤖 AI Vision (Pillar 2)</div>
                <div style="margin-top: 16px; display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: #94a3b8;">Status</span>
                    <span style="font-weight: 600; color: #3b82f6;">Active</span>
                </div>
                <div style="margin-top: 12px; display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: #94a3b8;">Anomalies Detected</span>
                    <span style="font-weight: 600; color: #f8fafc;">0</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
        with c_sub3:
            st.markdown(f"""
            <div class="glass-card">
                <div class="metric-title">📡 LDV Sensor (Pillar 1)</div>
                <div style="margin-top: 16px; display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: #94a3b8;">Signal Quality</span>
                    <span style="font-weight: 600; color: #2dd4bf;">98%</span>
                </div>
                <div style="margin-top: 12px; display: flex; justify-content: space-between; align-items: center;">
                    <span style="color: #94a3b8;">Dominant Freq</span>
                    <span style="font-weight: 600; color: #f8fafc;">1.2 Hz</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
    time.sleep(1.0) # Refresh rate

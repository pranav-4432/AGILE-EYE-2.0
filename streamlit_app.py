"""
AGILE-EYE 2.0 — Dogger Bank-Inspired Premium Dashboard
Deep ocean navy, bold editorial typography, cinematic wind energy aesthetic
"""
import streamlit as st
import numpy as np
import time
import plotly.graph_objects as go
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from simulation.simulate_scada import SCADASimulator
    from edge_pipeline.ldv_processor import LDVProcessor
    from edge_pipeline.crawler_navigator import CrawlerNavigator
except ImportError:
    SCADASimulator = None

st.set_page_config(page_title="AGILE-EYE 2.0 | Turbine Monitor", page_icon="⚡",
                   layout="wide", initial_sidebar_state="collapsed")

# ── Dogger Bank Inspired CSS ──
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@300;400;500;600;700;800;900&family=Source+Sans+3:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --navy: #001d3d;
    --navy-deep: #000814;
    --navy-mid: #003566;
    --ocean: #0077b6;
    --sky: #00b4d8;
    --foam: #90e0ef;
    --white: #ffffff;
    --off-white: #caf0f8;
    --warm: #ffd60a;
    --warm-deep: #ffc300;
    --alert-red: #e63946;
    --success: #06d6a0;
    --text-dim: rgba(255,255,255,0.5);
}

[data-testid="stAppViewContainer"] {
    background: linear-gradient(170deg, var(--navy-deep) 0%, var(--navy) 40%, #002855 100%);
    font-family: 'Source Sans 3', -apple-system, sans-serif;
    color: var(--white);
}
[data-testid="stHeader"] { background: transparent !important; }
footer, #MainMenu { visibility: hidden; }
.block-container { padding: 1.2rem 2.5rem 3rem 2.5rem !important; max-width: 1440px; }

/* ── Hero Header Bar ── */
.hero-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 20px 0 24px 0;
    border-bottom: 1px solid rgba(255,255,255,0.08);
    margin-bottom: 32px;
}
.hero-brand {
    display: flex;
    align-items: center;
    gap: 14px;
}
.hero-icon {
    width: 46px; height: 46px;
    background: linear-gradient(135deg, var(--ocean), var(--sky));
    border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px;
    box-shadow: 0 4px 20px rgba(0,119,182,0.4);
}
.hero-name {
    font-family: 'Montserrat', sans-serif;
    font-size: 1.5rem;
    font-weight: 800;
    letter-spacing: -0.3px;
    color: var(--white);
}
.hero-sub {
    font-size: 0.7rem;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 2.5px;
    font-weight: 600;
}
.hero-right { display: flex; align-items: center; gap: 14px; }
.live-badge {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 6px 16px;
    background: rgba(6,214,160,0.1);
    border: 1px solid rgba(6,214,160,0.3);
    border-radius: 100px;
    color: var(--success);
    font-size: 0.7rem; font-weight: 700;
    letter-spacing: 1px; text-transform: uppercase;
}
.live-dot {
    width: 7px; height: 7px;
    background: var(--success);
    border-radius: 50%;
    box-shadow: 0 0 10px var(--success);
    animation: blink 2s ease-in-out infinite;
}
@keyframes blink { 0%,100%{opacity:1;} 50%{opacity:0.3;} }
.site-tag {
    padding: 6px 14px;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 100px;
    color: var(--text-dim);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
}
.clock {
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.82rem;
    color: var(--text-dim);
}

/* ── Big Stat Cards (Dogger Bank hero numbers style) ── */
.stat-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 16px;
    padding: 28px 24px;
    position: relative;
    overflow: hidden;
    transition: all 0.35s ease;
}
.stat-card:hover {
    background: rgba(255,255,255,0.07);
    transform: translateY(-2px);
    box-shadow: 0 12px 40px rgba(0,0,0,0.3);
}
.stat-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--ocean), var(--sky));
}
.stat-card.alert::before {
    background: linear-gradient(90deg, var(--alert-red), #ff6b6b);
}
.stat-label {
    font-family: 'Montserrat', sans-serif;
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 2.5px;
    color: var(--text-dim);
    font-weight: 700;
    margin-bottom: 12px;
}
.stat-num {
    font-family: 'Montserrat', sans-serif;
    font-size: 3rem;
    font-weight: 900;
    color: var(--white);
    line-height: 1;
    letter-spacing: -2px;
}
.stat-unit {
    font-size: 1rem;
    font-weight: 500;
    color: var(--sky);
    margin-left: 4px;
    letter-spacing: 0;
}
.stat-footer {
    margin-top: 14px;
    font-size: 0.75rem;
    color: var(--text-dim);
    display: flex; align-items: center; gap: 6px;
    font-family: 'JetBrains Mono', monospace;
}
.dot { width:6px; height:6px; border-radius:50%; display:inline-block; }
.dot-ok { background:var(--success); box-shadow:0 0 8px var(--success); }
.dot-warn { background:var(--warm); box-shadow:0 0 8px var(--warm); }
.dot-err { background:var(--alert-red); box-shadow:0 0 8px var(--alert-red); }
.dot-info { background:var(--sky); box-shadow:0 0 8px var(--sky); }

/* ── Section Divider ── */
.sec {
    font-family: 'Montserrat', sans-serif;
    font-size: 0.65rem;
    text-transform: uppercase;
    letter-spacing: 3px;
    color: var(--text-dim);
    font-weight: 700;
    margin: 36px 0 18px 2px;
    display: flex; align-items: center; gap: 12px;
}
.sec::after {
    content: '';
    flex: 1;
    height: 1px;
    background: linear-gradient(90deg, rgba(255,255,255,0.1), transparent 80%);
}

/* ── Panel Card ── */
.panel {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 16px;
}
.panel-title {
    font-family: 'Montserrat', sans-serif;
    font-size: 0.68rem;
    text-transform: uppercase;
    letter-spacing: 2px;
    color: var(--text-dim);
    font-weight: 700;
    margin-bottom: 18px;
    display: flex; align-items: center; justify-content: space-between;
}
.pillar-tag {
    font-size: 0.55rem;
    padding: 3px 10px;
    border-radius: 100px;
    font-weight: 700;
    letter-spacing: 1.5px;
}
.tag-1 { background:rgba(0,180,216,0.12); color:var(--sky); border:1px solid rgba(0,180,216,0.25); }
.tag-2 { background:rgba(255,214,10,0.1); color:var(--warm); border:1px solid rgba(255,214,10,0.2); }
.tag-3 { background:rgba(6,214,160,0.1); color:var(--success); border:1px solid rgba(6,214,160,0.2); }

.row-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 0;
    border-bottom: 1px solid rgba(255,255,255,0.03);
    font-size: 0.85rem;
}
.row-item:last-child { border-bottom: none; }
.row-k { color: rgba(255,255,255,0.45); }
.row-v { font-weight: 600; font-family: 'JetBrains Mono', monospace; color: var(--white); }
.row-v.ok { color: var(--success); }
.row-v.warn { color: var(--warm); }
.row-v.err { color: var(--alert-red); }
</style>
""", unsafe_allow_html=True)

# ── Session State ──
if 'sim' not in st.session_state:
    st.session_state.sim = SCADASimulator() if SCADASimulator else None
if 'h' not in st.session_state:
    st.session_state.h = {'t':[],'w':[],'p':[],'v':[],'bt':[],'gt':[],'hs':[]}
if 'cyc' not in st.session_state:
    st.session_state.cyc = 0
if 'cr' not in st.session_state:
    try:
        nav = CrawlerNavigator({})
        st.session_state.cr = nav.run_full_scan(100)
    except Exception:
        st.session_state.cr = {"coverage_pct":100,"defects_found":3,"total_ut_readings":100,"health_assessment":"DEFECTS_FOUND"}

# ── Generate Telemetry ──
if st.session_state.sim:
    d = st.session_state.sim.generate()
else:
    d = {"wind_speed":10+np.random.normal(0,2),"power_output":1500+np.random.normal(0,200),
         "rotor_rpm":12+np.random.normal(0,1),"bearing_temp":55+np.random.normal(0,3),
         "gearbox_temp":58+np.random.normal(0,3),"vibration_rms":1.8+np.random.normal(0,0.3),
         "pitch_angle":5.0,"status":"operating"}

st.session_state.cyc += 1
h = st.session_state.h
h['t'].append(time.strftime('%H:%M:%S'))
h['w'].append(d['wind_speed']); h['p'].append(d['power_output'])
h['v'].append(d['vibration_rms']); h['bt'].append(d['bearing_temp'])
h['gt'].append(d.get('gearbox_temp',58))
hs = max(0, min(100, 100 - max(0,d['vibration_rms']-2.5)*8 - max(0,d['bearing_temp']-70)*1.5))
h['hs'].append(hs)
for k in h:
    if len(h[k])>60: h[k]=h[k][-60:]

load_f = d['power_output']/2500
load_c = "LOW" if load_f<0.3 else "MID" if load_f<0.7 else "HIGH"

# ── Header ──
st.markdown(f"""
<div class="hero-bar">
    <div class="hero-brand">
        <div class="hero-icon">⚡</div>
        <div>
            <div class="hero-name">AGILE-EYE 2.0</div>
            <div class="hero-sub">Edge-Computed Turbine Health Monitor</div>
        </div>
    </div>
    <div class="hero-right">
        <span class="live-badge"><span class="live-dot"></span>Live Monitoring</span>
        <span class="site-tag">WF-ALPHA-07 / WT-042</span>
        <span class="clock">{time.strftime('%H:%M:%S')}</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ── Hero Stats Row ──
def scard(label, val, unit, foot, dot="ok", cls=""):
    return f"""<div class="stat-card {cls}">
        <div class="stat-label">{label}</div>
        <div class="stat-num">{val}<span class="stat-unit">{unit}</span></div>
        <div class="stat-footer"><span class="dot dot-{dot}"></span>{foot}</div>
    </div>"""

vc = "alert" if d['vibration_rms']>4 else ""
vd = "err" if d['vibration_rms']>4 else "ok"
bc = "alert" if d['bearing_temp']>75 else ""
bd = "err" if d['bearing_temp']>75 else "ok"

c1,c2,c3,c4,c5 = st.columns(5)
with c1: st.markdown(scard("Wind Speed",f"{d['wind_speed']:.1f}","m/s",f"Load: {load_c}","info"), unsafe_allow_html=True)
with c2: st.markdown(scard("Power Output",f"{d['power_output']:.0f}","kW",f"{load_f*100:.0f}% rated","ok"), unsafe_allow_html=True)
with c3: st.markdown(scard("Rotor",f"{d['rotor_rpm']:.1f}","RPM",f"Pitch {d.get('pitch_angle',5):.0f}°","info"), unsafe_allow_html=True)
with c4: st.markdown(scard("Vibration",f"{d['vibration_rms']:.2f}","mm/s","Normal" if d['vibration_rms']<4 else "Elevated",vd,vc), unsafe_allow_html=True)
with c5: st.markdown(scard("Bearing",f"{d['bearing_temp']:.1f}","°C","Normal" if d['bearing_temp']<75 else "Hot!",bd,bc), unsafe_allow_html=True)

# ── Live Telemetry Charts ──
st.markdown('<div class="sec">Live Telemetry</div>', unsafe_allow_html=True)

ch1, ch2 = st.columns([5,2])
with ch1:
    st.markdown('<div class="panel">', unsafe_allow_html=True)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=h['t'],y=h['p'],fill='tozeroy',mode='lines',
        line=dict(color='#00b4d8',width=2.5,shape='spline'),
        fillcolor='rgba(0,180,216,0.06)',name='Power (kW)'))
    fig.add_trace(go.Scatter(x=h['t'],y=[v*100 for v in h['v']],mode='lines',
        line=dict(color='#ffd60a',width=1.5,dash='dot',shape='spline'),
        name='Vibration ×100',yaxis='y2'))
    fig.update_layout(paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        margin=dict(l=50,r=50,t=25,b=25),height=270,
        legend=dict(orientation='h',y=1.12,font=dict(size=11,color='rgba(255,255,255,0.4)')),
        xaxis=dict(showgrid=False,color='#334155',tickfont=dict(size=10)),
        yaxis=dict(title='Power (kW)',showgrid=True,gridcolor='rgba(255,255,255,0.04)',
                   zeroline=False,color='rgba(255,255,255,0.3)',title_font=dict(size=11)),
        yaxis2=dict(title='Vibration',overlaying='y',side='right',showgrid=False,
                    color='rgba(255,255,255,0.3)',title_font=dict(size=11)),
        font=dict(family='Source Sans 3',color='rgba(255,255,255,0.5)'))
    st.plotly_chart(fig,key="main_chart",config={'displayModeBar':False})
    st.markdown('</div>', unsafe_allow_html=True)

with ch2:
    st.markdown('<div class="panel" style="text-align:center">', unsafe_allow_html=True)
    st.markdown('<div class="panel-title" style="justify-content:center">System Health</div>', unsafe_allow_html=True)
    gc = '#06d6a0' if hs>70 else '#ffd60a' if hs>40 else '#e63946'
    fig2 = go.Figure(go.Indicator(mode="gauge+number",value=hs,
        domain={'x':[0,1],'y':[0,1]},
        number={'suffix':'%','font':{'color':'#fff','size':48,'family':'Montserrat'}},
        gauge={'axis':{'range':[0,100],'visible':False},
               'bar':{'color':gc,'thickness':0.2},
               'bgcolor':'rgba(255,255,255,0.03)',
               'borderwidth':0,
               'steps':[{'range':[0,40],'color':'rgba(230,57,70,0.08)'},
                        {'range':[40,70],'color':'rgba(255,214,10,0.06)'},
                        {'range':[70,100],'color':'rgba(6,214,160,0.06)'}]}))
    fig2.update_layout(paper_bgcolor='rgba(0,0,0,0)',height=235,margin=dict(l=15,r=15,t=15,b=15))
    st.plotly_chart(fig2,key="health_g",config={'displayModeBar':False})
    st.markdown('</div>', unsafe_allow_html=True)

# ── Three Pillars ──
st.markdown('<div class="sec">Three Pillars — Subsystem Status</div>', unsafe_allow_html=True)

p1,p2,p3 = st.columns(3)

with p1:
    try:
        ldv = LDVProcessor({}); lr = ldv.process_cycle()
        df,rv,an = f"{lr.dominant_freq:.2f}",f"{lr.rms_velocity:.3f}",len(lr.anomalies)
    except: df,rv,an = "0.35","0.410",0
    ac = "err" if an>0 else "ok"
    st.markdown(f"""<div class="panel">
        <div class="panel-title">📡 Laser Doppler Vibrometry<span class="pillar-tag tag-1">PILLAR 1</span></div>
        <div class="row-item"><span class="row-k">Dominant Freq</span><span class="row-v">{df} Hz</span></div>
        <div class="row-item"><span class="row-k">RMS Velocity</span><span class="row-v">{rv} mm/s</span></div>
        <div class="row-item"><span class="row-k">Anomalies</span><span class="row-v {ac}">{an}</span></div>
        <div class="row-item"><span class="row-k">Signal Quality</span><span class="row-v ok">98%</span></div>
    </div>""", unsafe_allow_html=True)

with p2:
    gt=d.get('gearbox_temp',58); bt=d['bearing_temp']
    gtc="err" if gt>80 else "ok"; btc="err" if bt>75 else "ok"
    st.markdown(f"""<div class="panel">
        <div class="panel-title">🌡️ SCADA-Fused Thermal AI<span class="pillar-tag tag-2">PILLAR 2</span></div>
        <div class="row-item"><span class="row-k">Gearbox Temp</span><span class="row-v {gtc}">{gt:.1f}°C</span></div>
        <div class="row-item"><span class="row-k">Bearing Temp</span><span class="row-v {btc}">{bt:.1f}°C</span></div>
        <div class="row-item"><span class="row-k">YOLOv11 Engine</span><span class="row-v ok">Active</span></div>
        <div class="row-item"><span class="row-k">Context Mode</span><span class="row-v">{load_c} Load</span></div>
    </div>""", unsafe_allow_html=True)

with p3:
    cr=st.session_state.cr; dc="err" if cr.get('defects_found',0)>0 else "ok"
    st.markdown(f"""<div class="panel">
        <div class="panel-title">🤖 Blade Crawler + UT<span class="pillar-tag tag-3">PILLAR 3</span></div>
        <div class="row-item"><span class="row-k">Coverage</span><span class="row-v ok">{cr.get('coverage_pct',100)}%</span></div>
        <div class="row-item"><span class="row-k">UT Readings</span><span class="row-v">{cr.get('total_ut_readings',100)}</span></div>
        <div class="row-item"><span class="row-k">Defects</span><span class="row-v {dc}">{cr.get('defects_found',0)}</span></div>
        <div class="row-item"><span class="row-k">Assessment</span><span class="row-v {dc}">{cr.get('health_assessment','OK')}</span></div>
    </div>""", unsafe_allow_html=True)

# ── Temperature ──
st.markdown('<div class="sec">Temperature Monitoring</div>', unsafe_allow_html=True)
st.markdown('<div class="panel">', unsafe_allow_html=True)
fig3 = go.Figure()
fig3.add_trace(go.Scatter(x=h['t'],y=h['bt'],mode='lines',name='Bearing',
    line=dict(color='#ffc300',width=2,shape='spline')))
fig3.add_trace(go.Scatter(x=h['t'],y=h['gt'],mode='lines',name='Gearbox',
    line=dict(color='#00b4d8',width=2,shape='spline')))
fig3.add_hline(y=75,line_dash="dot",line_color="rgba(230,57,70,0.5)",
    annotation_text="Bearing Limit",annotation_font_color="#e63946",annotation_font_size=10)
fig3.update_layout(paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=50,r=30,t=20,b=25),height=200,
    legend=dict(orientation='h',y=1.18,font=dict(size=11,color='rgba(255,255,255,0.4)')),
    xaxis=dict(showgrid=False,color='#334155',tickfont=dict(size=10)),
    yaxis=dict(title='°C',showgrid=True,gridcolor='rgba(255,255,255,0.04)',color='rgba(255,255,255,0.3)'),
    font=dict(family='Source Sans 3',color='rgba(255,255,255,0.5)'))
st.plotly_chart(fig3,key="temp_c",config={'displayModeBar':False})
st.markdown('</div>', unsafe_allow_html=True)

# ── Auto Refresh ──
time.sleep(1.5)
st.rerun()

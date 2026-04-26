/**
 * AGILE-EYE 2.0 — Dashboard Application
 * Real-time monitoring UI with live data visualization
 */

const API_BASE = window.location.origin;
const POLL_INTERVAL = 1500;
let healthHistory = [];
let ldvData = { freqs: [], mags: [] };

// ── Clock ──
function updateClock() {
    const now = new Date();
    document.getElementById('clock').textContent = now.toLocaleTimeString('en-US', { hour12: false });
}
setInterval(updateClock, 1000);
updateClock();

// ── Data Fetching ──
async function fetchData(endpoint) {
    try {
        const res = await fetch(`${API_BASE}/api/${endpoint}`);
        if (!res.ok) throw new Error(res.statusText);
        return await res.json();
    } catch (e) {
        return null;
    }
}

// ── SCADA Gauges ──
function updateSCADA(scada) {
    if (!scada || !scada.wind_speed) return;
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.innerHTML = val; };
    const bar = (id, pct) => { const el = document.getElementById(id); if (el) el.style.width = Math.min(100, pct) + '%'; };

    set('g-wind', `${scada.wind_speed.toFixed(1)} <span class="gauge-unit">m/s</span>`);
    set('g-power', `${Math.round(scada.power_output)} <span class="gauge-unit">kW</span>`);
    set('g-rpm', scada.rotor_rpm.toFixed(1));
    set('g-vib', `${scada.vibration_rms.toFixed(2)} <span class="gauge-unit">mm/s</span>`);
    set('g-ambient', `${scada.ambient_temp.toFixed(0)} <span class="gauge-unit">°C</span>`);
    set('g-pitch', `${scada.pitch_angle.toFixed(1)} <span class="gauge-unit">°</span>`);

    bar('gb-wind', (scada.wind_speed / 25) * 100);
    bar('gb-power', (scada.power_output / 2500) * 100);
    bar('gb-rpm', (scada.rotor_rpm / 15) * 100);
    bar('gb-vib', (scada.vibration_rms / 10) * 100);
    bar('gb-ambient', ((scada.ambient_temp + 10) / 50) * 100);
    bar('gb-pitch', (scada.pitch_angle / 25) * 100);

    // Header metrics
    set('hm-wind', `${scada.wind_speed.toFixed(1)} <span class="health-metric-unit">m/s</span>`);
    set('hm-power', `${Math.round(scada.power_output)} <span class="health-metric-unit">kW</span>`);
    set('hm-rpm', scada.rotor_rpm.toFixed(1));

    const loadFrac = scada.power_output / 2500;
    set('hm-load', loadFrac < 0.3 ? 'LOW' : loadFrac < 0.7 ? 'MID' : 'HIGH');
}

// ── Health Score ──
function updateHealth(fusion) {
    if (!fusion) return;
    const score = fusion.health_score ?? 100;
    const el = document.getElementById('health-score');
    const bar = document.getElementById('health-bar');
    if (el) {
        el.textContent = Math.round(score);
        el.className = 'health-score-value' + (score < 50 ? ' critical' : score < 80 ? ' warning' : '');
    }
    if (bar) {
        bar.className = 'health-bar' + (score < 50 ? ' critical' : score < 80 ? ' warning' : '');
    }
    healthHistory.push(score);
    if (healthHistory.length > 60) healthHistory.shift();
    drawHealthChart();
}

// ── Thermal Canvas ──
function drawThermal(thermalData) {
    const canvas = document.getElementById('thermal-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width = canvas.offsetWidth;
    const h = canvas.height = canvas.offsetHeight;

    // Background
    ctx.fillStyle = '#0d0d0d';
    ctx.fillRect(0, 0, w, h);

    const temps = thermalData?.component_temperatures || {};
    const t = Date.now() * 0.001;

    // Draw heat regions
    const regions = [
        { name: 'Gearbox', x: 0.65, y: 0.45, r: 55, temp: temps.gearbox || 60 },
        { name: 'Bearing', x: 0.35, y: 0.50, r: 45, temp: temps.main_bearing || 55 },
        { name: 'Generator', x: 0.82, y: 0.55, r: 35, temp: temps.generator || 50 },
    ];

    regions.forEach(reg => {
        const cx = reg.x * w, cy = reg.y * h;
        const intensity = Math.min(1, (reg.temp - 30) / 80);
        const pulse = 1 + 0.05 * Math.sin(t * 2 + reg.x * 10);
        const r = reg.r * pulse;

        const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
        const r_c = Math.round(255 * intensity);
        const g_c = Math.round(120 * (1 - intensity * 0.5));
        const b_c = Math.round(40 * (1 - intensity));
        grad.addColorStop(0, `rgba(${r_c},${g_c},${b_c},0.9)`);
        grad.addColorStop(0.5, `rgba(${r_c},${Math.round(g_c*0.5)},${b_c},0.4)`);
        grad.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, w, h);

        // Label
        ctx.fillStyle = '#fff';
        ctx.font = '10px Inter';
        ctx.textAlign = 'center';
        ctx.fillText(reg.name.toUpperCase(), cx, cy - r - 5);
        ctx.font = 'bold 13px JetBrains Mono';
        ctx.fillText(`${reg.temp.toFixed(0)}°C`, cx, cy + 5);
    });

    // Color scale
    for (let i = 0; i < h - 20; i++) {
        const ratio = i / (h - 20);
        const r = Math.round(255 * (1 - ratio));
        const g = Math.round(80 * ratio);
        const b = Math.round(200 * ratio);
        ctx.fillStyle = `rgb(${r},${g},${b})`;
        ctx.fillRect(w - 20, 10 + i, 12, 1);
    }
    ctx.fillStyle = '#888';
    ctx.font = '9px JetBrains Mono';
    ctx.textAlign = 'right';
    ctx.fillText('150°C', w - 24, 18);
    ctx.fillText('0°C', w - 24, h - 8);

    // Update readout elements
    const tempClass = (t) => t > 80 ? 'hot' : t > 60 ? 'warm' : 'normal';
    ['gearbox', 'bearing', 'generator'].forEach(key => {
        const mapKey = key === 'bearing' ? 'main_bearing' : key;
        const val = temps[mapKey] || 0;
        const el = document.getElementById(`t-${key}`);
        if (el) {
            el.textContent = `${val.toFixed(0)}°C`;
            el.className = `temp-value ${tempClass(val)}`;
        }
    });
}

// ── LDV Spectrum ──
function drawLDV(ldvReading) {
    const canvas = document.getElementById('ldv-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width = canvas.offsetWidth;
    const h = canvas.height = canvas.offsetHeight;

    ctx.fillStyle = 'rgba(0,0,0,0.2)';
    ctx.fillRect(0, 0, w, h);

    // Draw grid
    ctx.strokeStyle = 'rgba(99,179,237,0.08)';
    ctx.lineWidth = 0.5;
    for (let i = 0; i < 5; i++) {
        const y = (i / 4) * h;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    }
    for (let i = 0; i < 10; i++) {
        const x = (i / 9) * w;
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
    }

    const peaks = ldvReading?.spectrum_peaks || [];
    if (peaks.length === 0) {
        // Generate demo spectrum
        const numBars = 80;
        const barW = w / numBars - 1;
        for (let i = 0; i < numBars; i++) {
            const mag = Math.random() * 0.3 + 0.05 * Math.sin(i * 0.5);
            const barH = mag * h * 0.8;
            const gradient = ctx.createLinearGradient(0, h - barH, 0, h);
            gradient.addColorStop(0, 'rgba(6,182,212,0.8)');
            gradient.addColorStop(1, 'rgba(59,130,246,0.3)');
            ctx.fillStyle = gradient;
            ctx.fillRect(i * (barW + 1) + 5, h - barH, barW, barH);
        }
    } else {
        const maxMag = Math.max(...peaks.map(p => p.magnitude), 0.1);
        const barW = Math.max(8, (w - 20) / peaks.length - 2);
        peaks.forEach((peak, i) => {
            const x = 10 + i * (barW + 2);
            const barH = (peak.magnitude / maxMag) * h * 0.75;
            const gradient = ctx.createLinearGradient(0, h - barH, 0, h);
            gradient.addColorStop(0, 'rgba(6,182,212,0.9)');
            gradient.addColorStop(1, 'rgba(59,130,246,0.3)');
            ctx.fillStyle = gradient;
            ctx.fillRect(x, h - barH - 10, barW, barH);

            ctx.fillStyle = '#64748b';
            ctx.font = '8px JetBrains Mono';
            ctx.textAlign = 'center';
            ctx.fillText(`${peak.freq_hz}`, x + barW / 2, h - 2);
        });
    }

    // Axis labels
    ctx.fillStyle = '#64748b';
    ctx.font = '9px Inter';
    ctx.textAlign = 'left';
    ctx.fillText('Frequency (Hz)', 5, 12);
    ctx.textAlign = 'right';
    ctx.fillText('Magnitude', w - 5, 12);

    // Stats
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('ldv-dominant', `${(ldvReading?.dominant_frequency_hz || 0).toFixed(2)} Hz`);
    set('ldv-rms', `${(ldvReading?.rms_velocity_mm_s || 0).toFixed(3)} mm/s`);
    set('ldv-anomalies', ldvReading?.anomaly_count || 0);
}

// ── Health Chart ──
function drawHealthChart() {
    const canvas = document.getElementById('health-chart');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width = canvas.offsetWidth;
    const h = canvas.height = canvas.offsetHeight;

    ctx.clearRect(0, 0, w, h);

    // Grid
    ctx.strokeStyle = 'rgba(99,179,237,0.06)';
    ctx.lineWidth = 0.5;
    [0.25, 0.5, 0.75].forEach(f => {
        const y = f * h;
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke();
    });

    // Threshold lines
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = 'rgba(234,179,8,0.3)';
    ctx.beginPath();
    const y80 = h - (80 / 100) * h;
    ctx.moveTo(0, y80); ctx.lineTo(w, y80); ctx.stroke();
    ctx.strokeStyle = 'rgba(239,68,68,0.3)';
    const y50 = h - (50 / 100) * h;
    ctx.beginPath(); ctx.moveTo(0, y50); ctx.lineTo(w, y50); ctx.stroke();
    ctx.setLineDash([]);

    if (healthHistory.length < 2) return;
    const points = healthHistory.map((v, i) => ({
        x: (i / (healthHistory.length - 1)) * w,
        y: h - (v / 100) * h * 0.9 - h * 0.05
    }));

    // Area fill
    const grad = ctx.createLinearGradient(0, 0, 0, h);
    grad.addColorStop(0, 'rgba(34,197,94,0.15)');
    grad.addColorStop(1, 'rgba(34,197,94,0)');
    ctx.fillStyle = grad;
    ctx.beginPath();
    ctx.moveTo(points[0].x, h);
    points.forEach(p => ctx.lineTo(p.x, p.y));
    ctx.lineTo(points[points.length - 1].x, h);
    ctx.fill();

    // Line
    ctx.strokeStyle = '#22c55e';
    ctx.lineWidth = 2;
    ctx.lineJoin = 'round';
    ctx.beginPath();
    points.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
    ctx.stroke();

    // Current value dot
    const last = points[points.length - 1];
    ctx.fillStyle = '#22c55e';
    ctx.beginPath();
    ctx.arc(last.x, last.y, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(last.x, last.y, 2, 0, Math.PI * 2);
    ctx.fill();
}

// ── Alerts ──
function updateAlerts(alerts) {
    const feed = document.getElementById('alert-feed');
    if (!feed || !alerts) return;

    if (alerts.length === 0) {
        feed.innerHTML = '<div class="no-data">No alerts — system nominal</div>';
        return;
    }

    const html = alerts.slice().reverse().slice(0, 15).map(a => {
        const sev = a.severity || 'info';
        const icon = sev === 'critical' ? '🔴' : sev === 'warning' ? '🟡' : '🔵';
        const time = new Date(a.time * 1000).toLocaleTimeString('en-US', { hour12: false });
        const name = (a.error || 'unknown').replace(/_/g, ' ');
        return `<div class="alert-item ${sev}">
            <span class="alert-icon">${icon}</span>
            <div class="alert-content">
                <div class="alert-title">${name}</div>
                <div class="alert-detail">${a.size_bytes || 0} bytes transmitted</div>
            </div>
            <span class="alert-time">${time}</span>
        </div>`;
    }).join('');
    feed.innerHTML = html;

    document.getElementById('hm-alerts').textContent = alerts.length;
}

// ── Detections ──
function updateDetections(inference) {
    const list = document.getElementById('detection-list');
    if (!list || !inference) return;

    const dets = inference.detections || [];
    document.getElementById('hm-detections').textContent = dets.length;

    if (dets.length === 0) {
        list.innerHTML = '<div class="no-data">No anomalies detected</div>';
        return;
    }

    list.innerHTML = dets.map(d => {
        const cls = d.class || 'unknown';
        return `<div class="detection-item">
            <span class="detection-class ${cls}">${cls}</span>
            <span class="detection-conf">conf: ${(d.confidence * 100).toFixed(1)}%</span>
            <span class="detection-conf">bbox: [${d.bbox.join(',')}]</span>
        </div>`;
    }).join('');
}

// ── Crawler ──
function updateCrawler(report) {
    if (!report || !report.coverage_pct) return;
    const set = (id, val) => { const el = document.getElementById(id); if (el) el.textContent = val; };
    set('cw-coverage', `${report.coverage_pct}%`);
    set('cw-defects', report.defects_found);
    set('cw-health', report.health_assessment || '--');

    const dot = document.getElementById('crawler-dot');
    if (dot) dot.style.left = `${5 + report.coverage_pct * 0.9}%`;

    // Draw defect markers
    const viz = document.getElementById('crawler-viz');
    viz.querySelectorAll('.defect-marker').forEach(m => m.remove());
    (report.defect_map || []).forEach(d => {
        const pos = d.position || [0, 0, 0];
        const pct = (pos[0] / 50) * 90 + 5;
        const marker = document.createElement('div');
        marker.className = 'defect-marker';
        marker.style.left = `${Math.max(5, Math.min(95, pct))}%`;
        marker.title = `Delamination: ${d.thickness_mm}mm`;
        viz.appendChild(marker);
    });
}

// ── Main Update Loop ──
async function updateDashboard() {
    const data = await fetchData('status');
    if (!data) return;

    updateSCADA(data.scada);
    updateHealth(data.fusion);
    drawThermal(data.thermal);
    drawLDV(data.ldv);
    updateAlerts(data.alerts);
    updateDetections(data.inference);
    updateCrawler(data.crawler_report);
}

// ── Simulation Mode (no backend) ──
let simStep = 0;
function simulateData() {
    simStep++;
    const t = simStep * 0.05;
    const wind = 8 + 4 * Math.sin(t * 0.3) + (Math.random() - 0.5) * 3;
    const power = Math.max(0, Math.min(2500, ((wind - 3) / 9) ** 3 * 2500));
    const load = power / 2500;

    const scada = {
        wind_speed: wind, power_output: power,
        rotor_rpm: 6 + load * 9, vibration_rms: 0.5 + load * 2 + Math.random() * 0.5,
        ambient_temp: 20 + 3 * Math.sin(t * 0.1), pitch_angle: 5 + Math.max(0, load - 0.8) * 10,
        bearing_temp: 45 + load * 30 + Math.random() * 5,
        gearbox_temp: 50 + load * 25 + Math.random() * 5,
        generator_temp: 42 + load * 20 + Math.random() * 3,
    };

    const health = Math.max(0, 100 - (scada.vibration_rms > 5 ? 30 : 0) - (scada.bearing_temp > 75 ? 20 : 0));
    const fusion = { health_score: health, alerts: [] };

    const thermal = {
        component_temperatures: {
            gearbox: scada.gearbox_temp, main_bearing: scada.bearing_temp, generator: scada.generator_temp
        }
    };

    const ldv = {
        dominant_frequency_hz: 0.35 + Math.random() * 0.05,
        rms_velocity_mm_s: 0.3 + Math.random() * 0.2,
        anomaly_count: simStep % 30 === 0 ? 1 : 0,
        spectrum_peaks: Array.from({ length: 5 }, (_, i) => ({
            freq_hz: [0.35, 1.1, 3.2, 7.8, 15.4][i],
            magnitude: [0.5, 0.3, 0.15, 0.08, 0.04][i] * (0.8 + Math.random() * 0.4)
        }))
    };

    const inference = { detections: [], detection_count: 0 };
    if (simStep % 40 > 35) {
        inference.detections.push({ class: 'oil_leak', confidence: 0.78, bbox: [100, 200, 180, 260] });
        inference.detection_count = 1;
    }

    updateSCADA(scada);
    updateHealth(fusion);
    drawThermal(thermal);
    drawLDV(ldv);
    updateDetections(inference);

    if (simStep === 1) {
        updateCrawler({
            coverage_pct: 100, defects_found: 2, health_assessment: 'DEFECTS_FOUND',
            defect_map: [
                { position: [16, 0, 0], thickness_mm: 18.5, signal_loss_db: 0.42 },
                { position: [33, 0, 0], thickness_mm: 15.2, signal_loss_db: 0.55 },
            ]
        });
    }

    // Simulated alerts
    if (simStep % 50 === 0) {
        const alerts = [{ error: 'elevated_vibration', severity: 'warning', time: Date.now() / 1000, size_bytes: 342 }];
        updateAlerts(alerts);
    }
}

// ── Init ──
async function init() {
    // Try connecting to backend
    const test = await fetchData('status');
    if (test && test.scada && Object.keys(test.scada).length > 0) {
        console.log('AGILE-EYE: Connected to backend API');
        setInterval(updateDashboard, POLL_INTERVAL);
        updateDashboard();
    } else {
        console.log('AGILE-EYE: Running in standalone simulation mode');
        setInterval(simulateData, POLL_INTERVAL);
        simulateData();
    }
}

window.addEventListener('DOMContentLoaded', init);
window.addEventListener('resize', () => { drawHealthChart(); });

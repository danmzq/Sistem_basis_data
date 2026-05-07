// ── CONFIG ────────────────────────────────────────────────────────────────────
// Area produksi didapat dinamis dari /api/data, tapi icon di-map di sini
const AREA_ICONS = {
  'Tangki Susu Utama':  'fa-database',
  'Jalur Pasteurisasi': 'fa-fire',
  'Ruang Pendingin':    'fa-snowflake',
};
const DEFAULT_ICON = 'fa-industry';

// Sensor definitions — keys must match MongoDB document fields
const SENSORS = [
  { key: 'suhu',     label: 'Suhu',     unit: '°C',  icon: 'fa-thermometer-half', min: 0,  max: 100, warn: 65, danger: 72, color: 'rgba(0,200,255,0.85)' },
  { key: 'pressure', label: 'Tekanan',  unit: 'bar', icon: 'fa-compress-alt',     min: 0,  max: 6,   warn: 3.5, danger: 4.5, color: 'rgba(160,100,255,0.85)' },
  { key: 'level',    label: 'Level',    unit: '%',   icon: 'fa-tint',             min: 0,  max: 100, warn: 85, danger: 95, color: 'rgba(0,255,180,0.85)' },
  { key: 'ph',       label: 'pH',       unit: '',    icon: 'fa-flask',            min: 5,  max: 9,   warn: 6.3, danger: 5.8, color: 'rgba(255,160,50,0.85)' },
];

const API_BASE   = 'http://127.0.0.1:5000';
const MAX_HIST   = 30;
const LS_KEY     = 'nexus_alert_log_v2';
const MAX_LOG    = 500;
const FETCH_MS   = 2000;   // poll interval

let areas        = [];     // dynamic list of area names from /api/data
let state        = {};     // { "Tangki Susu Utama": { online, sensors, timestamp } }
let roomHistory  = {};     // { "Tangki Susu Utama": { suhu: [], ... } }
let sensorCharts = {};
let mainChartObj = null;
let currentChartMetric = 'suhu';
let currentFilter      = 'all';
let prevLevels         = {};

// ── UTILS ─────────────────────────────────────────────────────────────────────
function areaKey(area) { return area.replace(/\s+/g, '_'); }

function getLevel(val, s) {
  // pH: danger if BELOW threshold
  if (s.key === 'ph') {
    if (val <= s.danger) return 'danger';
    if (val <= s.warn)   return 'warning';
    return 'normal';
  }
  if (val >= s.danger) return 'danger';
  if (val >= s.warn)   return 'warning';
  return 'normal';
}

// ── INIT HISTORY ──────────────────────────────────────────────────────────────
function initRoomHistory(areaName) {
  if (roomHistory[areaName]) return;          // already initialised
  roomHistory[areaName] = {};
  SENSORS.forEach(s => {
    roomHistory[areaName][s.key] = Array(MAX_HIST).fill(null);
  });
}

// ── BUILD CARDS ───────────────────────────────────────────────────────────────
function buildCards() {
  const grid = document.getElementById('locationsGrid');
  grid.innerHTML = '';
  areas.forEach(area => {
    const k    = areaKey(area);
    const icon = AREA_ICONS[area] || DEFAULT_ICON;
    const card = document.createElement('div');
    card.className = 'loc-card';
    card.id = `card-${k}`;
    card.setAttribute('data-name', area.toLowerCase());
    card.innerHTML = `
      <div class="loc-header">
        <div>
          <div class="loc-name"><i class="fas ${icon}" style="margin-right:6px;color:var(--cyan);font-size:11px"></i>${area}</div>
          <div class="loc-id">${k}</div>
        </div>
        <div class="loc-status-badge online" id="badge-${k}"><i class="fas fa-circle"></i> ONLINE</div>
      </div>
      <div class="sensor-rows">
        ${SENSORS.map(s => `
        <div class="sensor-row" id="sr-${k}-${s.key}">
          <div class="sr-icon normal" id="sicon-${k}-${s.key}"><i class="fas ${s.icon}"></i></div>
          <div>
            <div class="sr-label">${s.label.toUpperCase()}</div>
            <div class="sr-value normal" id="sv-${k}-${s.key}">--<span class="sr-unit">${s.unit}</span></div>
          </div>
          <div class="sr-chart-wrap"><canvas id="sc-${k}-${s.key}"></canvas></div>
          <div class="sr-bar-col">
            <div class="sr-bar"><div class="sr-bar-fill normal" id="sb-${k}-${s.key}" style="width:0%"></div></div>
            <div class="sr-pct" id="sp-${k}-${s.key}">0%</div>
          </div>
        </div>`).join('')}
      </div>
      <div class="loc-footer">
        <div class="loc-timestamp" id="ts-${k}"><i class="fas fa-clock"></i> --:--:--</div>
        <div class="alert-dots" id="ai-${k}"></div>
      </div>
    `;
    grid.appendChild(card);
  });
}

// ── INIT PER-SENSOR MINI CHARTS ───────────────────────────────────────────────
function initSensorCharts() {
  areas.forEach(area => {
    const k = areaKey(area);
    SENSORS.forEach(s => {
      const canvas = document.getElementById(`sc-${k}-${s.key}`);
      if (!canvas) return;
      const chartKey = `${k}_${s.key}`;
      const data     = roomHistory[area][s.key].slice(-20);
      sensorCharts[chartKey] = new Chart(canvas.getContext('2d'), {
        type: 'line',
        data: {
          labels:   data.map((_, i) => i),
          datasets: [{
            data:            [...data],
            borderColor:     s.color,
            backgroundColor: s.color.replace('0.85', '0.07'),
            borderWidth:     1.5,
            pointRadius:     0,
            tension:         0.4,
            fill:            true,
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          animation:  { duration: 350 },
          plugins:    { legend: { display: false }, tooltip: { enabled: false } },
          scales:     { x: { display: false }, y: { display: false, grace: '12%' } }
        }
      });
    });
  });
}

// ── INIT MAIN CHART ───────────────────────────────────────────────────────────
const CHART_COLORS = [
  'rgba(0,200,255,0.9)', 'rgba(0,255,180,0.9)', 'rgba(100,140,255,0.9)',
  'rgba(255,200,0,0.9)', 'rgba(255,100,200,0.9)'
];

function initMainChart() {
  const ctx = document.getElementById('mainChart').getContext('2d');
  mainChartObj = new Chart(ctx, {
    type: 'line',
    data: {
      labels:   Array.from({ length: MAX_HIST }, (_, i) => i === MAX_HIST - 1 ? 'NOW' : `-${MAX_HIST - 1 - i}s`),
      datasets: areas.map((area, i) => ({
        label:           area,
        data:            [...roomHistory[area][currentChartMetric]],
        borderColor:     CHART_COLORS[i % CHART_COLORS.length],
        backgroundColor: CHART_COLORS[i % CHART_COLORS.length].replace('0.9', '0.04'),
        borderWidth: 1.5, pointRadius: 0, tension: 0.4, fill: false,
      }))
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      animation:  { duration: 300 },
      plugins: {
        legend: { display: true, labels: { color: 'rgba(180,210,225,0.8)', font: { family: 'Share Tech Mono', size: 10 }, boxWidth: 12, padding: 16 } },
        tooltip: { backgroundColor: 'rgba(8,14,21,0.95)', borderColor: 'rgba(0,200,255,0.3)', borderWidth: 1, titleColor: '#00c8ff', bodyColor: '#e8f4f8', titleFont: { family: 'Share Tech Mono' } }
      },
      scales: {
        x: { ticks: { color: 'rgba(100,150,170,0.7)', font: { family: 'Share Tech Mono', size: 9 }, maxTicksLimit: 8 }, grid: { color: 'rgba(0,200,255,0.05)' }, border: { color: 'rgba(0,200,255,0.1)' } },
        y: { ticks: { color: 'rgba(100,150,170,0.7)', font: { family: 'Share Tech Mono', size: 9 } },                   grid: { color: 'rgba(0,200,255,0.05)' }, border: { color: 'rgba(0,200,255,0.1)' } }
      }
    }
  });
}

function switchChart(metric, btn) {
  currentChartMetric = metric;
  document.querySelectorAll('.chart-tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  const sd = SENSORS.find(s => s.key === metric);
  document.querySelector('.chart-section-title').textContent = `Tren ${sd.label} Semua Area`;
  mainChartObj.data.datasets.forEach((ds, i) => {
    ds.data = [...roomHistory[areas[i]][metric]];
  });
  mainChartObj.update();
}

function updateMainChart() {
  if (!mainChartObj) return;
  areas.forEach((area, i) => {
    mainChartObj.data.datasets[i].data = [...roomHistory[area][currentChartMetric]];
  });
  mainChartObj.data.labels = Array.from({ length: MAX_HIST }, (_, i) =>
    i === MAX_HIST - 1 ? 'NOW' : `-${MAX_HIST - 1 - i}s`
  );
  mainChartObj.update('none');
}

// ── ALERT LOG (localStorage) ──────────────────────────────────────────────────
function loadLog() {
  try { const r = localStorage.getItem(LS_KEY); return r ? JSON.parse(r) : []; }
  catch { return []; }
}

function saveLog(entries) {
  try { localStorage.setItem(LS_KEY, JSON.stringify(entries.slice(-MAX_LOG))); }
  catch (e) { console.warn('localStorage write failed', e); }
}

function addLogEntry(area, jenis_alert, nilai, status, pesan, timestamp) {
  const entries = loadLog();
  entries.push({
    id: Date.now() + Math.random(),
    time:        timestamp ? new Date(timestamp).toLocaleTimeString('id-ID') : new Date().toLocaleTimeString('id-ID'),
    date:        timestamp ? new Date(timestamp).toLocaleDateString('id-ID') : new Date().toLocaleDateString('id-ID'),
    locName:     area,
    sensorKey:   jenis_alert,
    sensorLabel: jenis_alert.toUpperCase(),
    level:       status.toLowerCase() === 'bahaya' ? 'danger' : 'warning',
    value:       nilai,
    unit:        SENSORS.find(s => s.key === jenis_alert)?.unit ?? '',
    pesan,
  });
  saveLog(entries);
}

function clearLog() {
  if (!confirm('Hapus semua log peringatan dari localStorage?')) return;
  localStorage.removeItem(LS_KEY);
  renderLog();
}

function setFilter(f, btn) {
  currentFilter = f;
  document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  renderLog();
}

function renderLog() {
  const entries  = loadLog();
  const filtered = currentFilter === 'all' ? entries : entries.filter(e => e.level === currentFilter);
  const wCount   = entries.filter(e => e.level === 'warning').length;
  const dCount   = entries.filter(e => e.level === 'danger').length;

  const countEl = document.getElementById('logTotalCount');
  countEl.textContent = entries.length;
  countEl.className   = 'alert-log-count' + (entries.length === 0 ? ' zero' : '');
  document.getElementById('logWarnCount').textContent   = wCount;
  document.getElementById('logDangerCount').textContent = dCount;

  const body = document.getElementById('alertLogBody');
  if (filtered.length === 0) {
    body.innerHTML = `<div class="log-empty"><i class="fas fa-shield-alt"></i>${entries.length > 0 ? 'Tidak ada entri untuk filter ini' : 'Belum ada peringatan tercatat'}</div>`;
    return;
  }

  const show = [...filtered].reverse().slice(0, 120);
  body.innerHTML = show.map(e => {
    const sensorDef = SENSORS.find(s => s.key === e.sensorKey);
    const icon      = sensorDef ? sensorDef.icon : 'fa-circle';
    const msg       = e.pesan || (e.level === 'danger' ? '🔴 Melebihi batas bahaya' : '⚠ Mendekati batas bahaya');
    return `
      <div class="log-entry level-${e.level}">
        <div class="log-time">${e.date} ${e.time}</div>
        <div class="log-level-badge">${e.level === 'danger' ? 'BAHAYA' : 'WARN'}</div>
        <div class="log-location"><i class="fas fa-map-marker-alt" style="margin-right:4px;opacity:0.6"></i>${e.locName}</div>
        <div class="log-sensor"><i class="fas ${icon}" style="margin-right:4px;opacity:0.6"></i>${e.sensorLabel}</div>
        <div class="log-message">${msg}</div>
        <div class="log-value-badge">${e.value} ${e.unit}</div>
      </div>`;
  }).join('');
}

// ── FETCH REALTIME DATA ───────────────────────────────────────────────────────
let _firstFetch    = true;
let _lastAlertTime = 0;

async function fetchRealtimeData() {
  // ── Monitoring data ──────────────────────────────────────────────────────
  try {
    const res = await fetch(`${API_BASE}/api/data`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    if (_firstFetch) {
      // Discover areas from first successful response
      areas = Object.keys(data);
      areas.forEach(area => initRoomHistory(area));
      buildCards();
      initSensorCharts();
      initMainChart();
      _firstFetch = false;
    }

    // Merge incoming state
    for (const [area, payload] of Object.entries(data)) {
      if (!roomHistory[area]) initRoomHistory(area);   // handle new areas

      state[area] = {
        online:    payload.online,
        timestamp: payload.timestamp,
        sensors:   payload.sensors || {},
      };

      // Push sensor values into history
      if (payload.online && payload.sensors) {
        for (const [key, val] of Object.entries(payload.sensors)) {
          if (!roomHistory[area][key]) roomHistory[area][key] = Array(MAX_HIST).fill(null);
          roomHistory[area][key].push(val);
          if (roomHistory[area][key].length > MAX_HIST) roomHistory[area][key].shift();
        }
      }
    }

    updateData();
  } catch (err) {
    console.error('[fetchRealtimeData] /api/data error:', err);
  }

  // ── Alert data (every 6 s to reduce load) ────────────────────────────────
  const now = Date.now();
  if (now - _lastAlertTime > 6000) {
    _lastAlertTime = now;
    try {
      const res = await fetch(`${API_BASE}/api/alerts?limit=50`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const alertList = await res.json();
      syncAlertsToLog(alertList);
    } catch (err) {
      console.error('[fetchRealtimeData] /api/alerts error:', err);
    }
  }
}

// ── Sync backend alerts into localStorage log ──────────────────────────────
let _seenAlertTimestamps = new Set();

function syncAlertsToLog(alertList) {
  let added = false;
  alertList.forEach(a => {
    const key = `${a.area}|${a.jenis_alert}|${a.timestamp}`;
    if (_seenAlertTimestamps.has(key)) return;
    _seenAlertTimestamps.add(key);
    addLogEntry(a.area, a.jenis_alert, a.nilai, a.status, a.pesan, a.timestamp);
    added = true;
  });
  if (added) renderLog();
}

// ── UPDATE UI ─────────────────────────────────────────────────────────────────
let newAlertsThisCycle = false;

function updateData() {
  let totalWarn = 0, totalAlarm = 0, totalOnline = 0;
  newAlertsThisCycle = false;

  areas.forEach(area => {
    const s = state[area];
    if (!s) return;

    if (s.online) totalOnline++;

    let locWarn = 0, locAlarm = 0;
    SENSORS.forEach(sens => {
      const val = s.sensors[sens.key];
      if (val === undefined || val === null) return;

      const lv      = getLevel(val, sens);
      const prevKey = `${area}__${sens.key}`;
      const prevLv  = prevLevels[prevKey] || 'normal';

      if (lv === 'warning') { totalWarn++; locWarn++; }
      if (lv === 'danger')  { totalAlarm++; locAlarm++; }

      prevLevels[prevKey] = lv;
    });

    renderCard(area, s, locWarn, locAlarm);
  });

  // Summary cards
  document.getElementById('sumOnline').textContent  = totalOnline;
  document.getElementById('sumWarn').textContent    = totalWarn;
  document.getElementById('sumAlarm').textContent   = totalAlarm;
  document.getElementById('sumSensor').textContent  = totalOnline * SENSORS.length;
  document.getElementById('locCount').textContent   = `${totalOnline} / ${areas.length} ONLINE`;
  document.getElementById('sideAlarmBadge').textContent = totalAlarm;

  // Alert banner
  const banner = document.getElementById('alertBanner');
  if (totalAlarm > 0) {
    banner.classList.add('show');
    document.getElementById('alertText').textContent = `⚠ ${totalAlarm} sensor dalam kondisi BAHAYA — periksa segera!`;
  } else {
    banner.classList.remove('show');
  }

  updateMainChart();
}

function renderCard(area, s, locWarn, locAlarm) {
  const k    = areaKey(area);
  const card = document.getElementById(`card-${k}`);
  if (!card) return;

  const badge = document.getElementById(`badge-${k}`);
  if (s.online) {
    badge.className = 'loc-status-badge online';
    badge.innerHTML = '<i class="fas fa-circle"></i> ONLINE';
    card.classList.remove('offline-card');
  } else {
    badge.className = 'loc-status-badge offline';
    badge.innerHTML = '<i class="fas fa-circle"></i> OFFLINE';
    card.classList.add('offline-card');
  }

  SENSORS.forEach(sens => {
    const val = s.sensors[sens.key];
    if (val === undefined || val === null) return;

    const lv  = getLevel(val, sens);
    const pct = Math.min(100, Math.max(0, ((val - sens.min) / (sens.max - sens.min)) * 100)).toFixed(0);
    const hk  = `${k}_${sens.key}`;

    const svEl  = document.getElementById(`sv-${k}-${sens.key}`);
    const siEl  = document.getElementById(`sicon-${k}-${sens.key}`);
    const sbEl  = document.getElementById(`sb-${k}-${sens.key}`);
    const spEl  = document.getElementById(`sp-${k}-${sens.key}`);
    const rowEl = document.getElementById(`sr-${k}-${sens.key}`);

    if (svEl)  { svEl.className = `sr-value ${lv}`; svEl.innerHTML = `${val}<span class="sr-unit">${sens.unit}</span>`; }
    if (siEl)  { siEl.className = `sr-icon ${lv}`; }
    if (sbEl)  { sbEl.style.width = `${pct}%`; sbEl.className = `sr-bar-fill ${lv}`; }
    if (spEl)  { spEl.textContent = `${pct}%`; }
    if (rowEl) { rowEl.classList.remove('flash'); void rowEl.offsetWidth; rowEl.classList.add('flash'); }

    // Mini chart update
    const ch = sensorCharts[hk];
    if (ch) {
      const histData = roomHistory[area][sens.key].slice(-20);
      ch.data.datasets[0].data = histData;
      ch.data.labels = histData.map((_, i) => i);
      const lineColor = lv === 'danger'  ? 'rgba(255,61,90,0.9)'
                      : lv === 'warning' ? 'rgba(255,204,0,0.9)'
                      : sens.color;
      ch.data.datasets[0].borderColor     = lineColor;
      ch.data.datasets[0].backgroundColor = lineColor.replace(/[\d.]+\)$/, '0.07)');
      ch.update('none');
    }
  });

  // Timestamp
  const ts = document.getElementById(`ts-${k}`);
  if (ts && s.online && s.timestamp) {
    const d = new Date(s.timestamp);
    ts.innerHTML = `<i class="fas fa-clock"></i> ${isNaN(d) ? s.timestamp : d.toLocaleTimeString('id-ID')}`;
  }

  // Alert dots
  const ai = document.getElementById(`ai-${k}`);
  if (ai) {
    if (locAlarm > 0)     ai.innerHTML = `<div class="alert-dot alarm"><i class="fas fa-times"></i></div>`;
    else if (locWarn > 0) ai.innerHTML = `<div class="alert-dot warn"><i class="fas fa-exclamation"></i></div>`;
    else                  ai.innerHTML = `<div class="alert-dot ok"><i class="fas fa-check"></i></div>`;
  }
}

// ── CLOCK ─────────────────────────────────────────────────────────────────────
function updateClock() {
  const now = new Date();
  document.getElementById('clockTime').textContent = now.toLocaleTimeString('id-ID');
  document.getElementById('clockDate').textContent =
    now.toLocaleDateString('id-ID', { weekday: 'short', day: '2-digit', month: 'short', year: 'numeric' }).toUpperCase();
}

// ── SEARCH ────────────────────────────────────────────────────────────────────
document.getElementById('searchInput').addEventListener('input', function () {
  const q = this.value.toLowerCase().trim();
  areas.forEach(area => {
    const card = document.getElementById(`card-${areaKey(area)}`);
    if (card) card.classList.toggle('hidden', q !== '' && !area.toLowerCase().includes(q));
  });
});

// ── REFRESH ───────────────────────────────────────────────────────────────────
function triggerRefresh() {
  const btn = document.getElementById('refreshBtn');
  btn.classList.add('spinning');
  fetchRealtimeData();
  setTimeout(() => btn.classList.remove('spinning'), 800);
}

// ── SIDEBAR NAV ───────────────────────────────────────────────────────────────
document.querySelectorAll('.nav-item').forEach(item => {
  item.addEventListener('click', function () {
    document.querySelectorAll('.nav-item').forEach(i => i.classList.remove('active'));
    this.classList.add('active');
  });
});

// ── BOOT ──────────────────────────────────────────────────────────────────────
// Cards, charts, & history are built lazily on first successful API response.
// Only start clock and polling here.
renderLog();
updateClock();
fetchRealtimeData();   // first fetch → triggers buildCards + initCharts

setInterval(fetchRealtimeData, FETCH_MS);
setInterval(updateClock, 1000);

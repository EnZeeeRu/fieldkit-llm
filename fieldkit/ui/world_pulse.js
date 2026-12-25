/* fieldkit/ui/world_pulse.js — Windshield World Pulse: 0%-Idle-CPU 2D Leaflet + Optional 3D Globe OSINT View (v10.0.0 Ether) */
(function () {
  "use strict";


  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  const _esc = function (v) {
    return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
    });
  };

  const _state = {
    active: false,
    mode: "2d",          // "2d" (Leaflet Lite default) | "3d" (Zero-dep Orthographic Globe Canvas)
    lat: -27.3671,       // Defaults to User Card pin once loaded
    lon: -55.8961,
    radiusKm: 250,
    layers: { quakes: true, satellites: true, flights: true, mil_flights: true, hazards: true, events: true, weather: true },
    data: { quakes: [], satellites: [], flights: [], events: [], weather: [] },
    credits: [],
    map: null,
    layerGroup: null,
    globeRotLon: -55.9,
    globeRotLat: -27.4,
    globeDragging: false,
    globeLastX: 0,
    globeLastY: 0,
    globePoints: [],
    globeZoom: 1.0,
    globePinchDist: 0,
    globeShowTerminator: true,
    pinLoaded: false,
  };

  const _LAYER_COLORS = {
    quakes: "#f97316",
    satellites: "#38bdf8",
    flights: "#a78bfa",
    weather: "#34d399",
    events: "#facc15",
  };

  const _LAYER_ICONS = {
    quakes: "🌋",
    satellites: "🛰️",
    flights: "✈️",
    weather: "🌦️",
    events: "🌍",
  };

  async function _loadDefaultPinOnce() {
    if (_state.pinLoaded) return;
    _state.pinLoaded = true;
    try {
      const r = await fetch("/status");
      const d = await _safeJson(r);
      const card = (d && d.user_profile_card) || {};
      if (card.latitude != null && card.longitude != null && !isNaN(Number(card.latitude)) && !isNaN(Number(card.longitude))) {
        _state.lat = Number(card.latitude);
        _state.lon = Number(card.longitude);
        _state.globeRotLat = _state.lat;
        _state.globeRotLon = _state.lon;
      }
    } catch (_) {}
  }

  function _ensureLeafletMap() {
    const el = document.getElementById("wp-map-2d");
    if (!el || typeof window.L === "undefined") return false;
    if (!_state.map) {
      _state.map = window.L.map(el, { zoomControl: true, preferCanvas: true }).setView([_state.lat, _state.lon], 5);
      window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(_state.map);
      _state.layerGroup = window.L.layerGroup().addTo(_state.map);
      _state.map.on("click", function (ev) {
        if (!ev || !ev.latlng) return;
        _state.lat = Number(ev.latlng.lat.toFixed(4));
        _state.lon = Number(ev.latlng.lng.toFixed(4));
        _updateCoordPill();
      });
    }
    setTimeout(function () {
      try { if (_state.map) _state.map.invalidateSize(); } catch (_) {}
    }, 80);
    return true;
  }

  function _updateCoordPill() {
    const pill = document.getElementById("wp-coords-pill");
    if (pill) {
      pill.innerText = "📍 " + _state.lat.toFixed(3) + ", " + _state.lon.toFixed(3) + " (" + _state.radiusKm + " km)";
    }
  }

  function _renderCreditsBar() {
    const bar = document.getElementById("wp-credits-bar");
    if (!bar) return;
    if (!_state.credits.length) {
      bar.innerHTML = "<span>Sources: USGS · CelesTrak · adsb.fi · GDELT Project · Open-Meteo · OpenStreetMap / Leaflet</span>";
      return;
    }
    bar.innerHTML = "<span>Public Telemetry Credits: </span>" + _state.credits.map(function (c) {
      return "<a href='" + _esc(c.url) + "' target='_blank' rel='noopener' title='" + _esc(c.license || "") + "'>" + _esc(c.name) + "</a>";
    }).join(" · ");
  }

  function _renderInspector(item, layerId) {
    const box = document.getElementById("wp-inspector-body");
    if (!box) return;
    if (!item) {
      box.innerHTML = "<div style='font-size:0.73rem;color:#94a3b8;'>Click any quake, satellite, aircraft, or weather marker on the map/globe to inspect telemetry.</div>";
      return;
    }
    const rows = Object.keys(item).filter(function (k) {
      return k !== "url" && item[k] != null && item[k] !== "";
    }).map(function (k) {
      return "<div class='wp-kv-row'><span>" + _esc(k) + "</span><b>" + _esc(String(item[k])) + "</b></div>";
    }).join("");
    const linkBtn = item.url
      ? "<a href='" + _esc(item.url) + "' target='_blank' rel='noopener'><button class='secondary small-btn' style='margin-top:6px;'>🔗 Open Official Source</button></a>"
      : "";
    box.innerHTML = "<div style='font-weight:700;font-size:0.8rem;margin-bottom:5px;'>" + _esc(_LAYER_ICONS[layerId] || "📍") + " " + _esc(item.title || item.id || "Entity") + "</div>"
      + "<div class='wp-kv-list'>" + rows + "</div>"
      + linkBtn;
  }

  function _renderEventsList() {
    const box = document.getElementById("wp-events-list");
    if (!box) return;
    const evs = _state.data.events || [];
    if (!_state.layers.events) {
      box.innerHTML = "<div style='font-size:0.72rem;color:#94a3b8;'>Events layer toggled OFF.</div>";
      return;
    }
    if (!evs.length) {
      box.innerHTML = "<div style='font-size:0.72rem;color:#94a3b8;'>No recent GDELT events loaded (click Refresh or check Online mode).</div>";
      return;
    }
    box.innerHTML = evs.slice(0, 12).map(function (ev) {
      const u = _esc(ev.url || "");
      return "<div class='wp-event-row'>"
        + "<div style='font-size:0.74rem;font-weight:600;'>" + _esc(ev.title || "Event") + "</div>"
        + "<div style='font-size:0.68rem;color:#94a3b8;display:flex;justify-content:space-between;gap:6px;'>"
        + "<span>" + _esc(ev.domain || "") + (ev.country ? (" · " + _esc(ev.country)) : "") + "</span>"
        + (u ? "<a href='" + u + "' target='_blank' rel='noopener'>Read ↗</a>" : "")
        + "</div></div>";
    }).join("");
  }

  function _render2DMarkers() {
    if (!_state.map || !_state.layerGroup || typeof window.L === "undefined") return;
    _state.layerGroup.clearLayers();
    /* Center pin ring */
    window.L.circle([_state.lat, _state.lon], {
      radius: _state.radiusKm * 1000,
      color: "#38bdf8",
      weight: 1,
      fillOpacity: 0.05,
    }).addTo(_state.layerGroup);

    ["quakes", "satellites", "flights", "mil_flights", "hazards", "weather"].forEach(function (lid) {
      if (!_state.layers[lid]) return;
      const col = _LAYER_COLORS[lid] || "#38bdf8";
      (_state.data[lid] || []).forEach(function (it) {
        if (it.lat == null || it.lon == null) return;
        const rad = lid === "quakes" ? Math.max(5, Math.min(14, Number(it.mag || 3) * 2.1)) : 6;
        const m = window.L.circleMarker([Number(it.lat), Number(it.lon)], {
          radius: rad,
          color: col,
          fillColor: col,
          fillOpacity: 0.72,
          weight: 1.5,
        });
        m.bindTooltip(_LAYER_ICONS[lid] + " " + String(it.title || lid));
        m.on("click", function () { _renderInspector(it, lid); });
        m.addTo(_state.layerGroup);
      });
    });
  }

  /* ==========================================================================
   * v11.0.0 Granite: Zero-Dependency Offline 3D Vector Earth Globe Canvas
   * - 20 closed continent & island polygons with smooth horizon-arc clipping
   * - Real-time UTC Solar Day/Night Terminator & night-side city light clusters
   * - Atmospheric rim glow, deterministic starfield, HiDPI (DPR) rendering
   * - Mouse drag, mouse-wheel zoom, 1-finger touch drag & 2-finger pinch zoom
   * - Strictly 0% idle CPU (zero rAF loop; redraws ONLY on input/data/resize)
   * ========================================================================== */
  const _WORLD_LAND_POLYS = [
    [[-166,60],[-162,66],[-156,71],[-140,70],[-125,70],[-110,68],[-95,69],[-85,66],[-80,62],[-78,55],[-65,58],[-55,52],[-60,46],[-67,45],[-70,42],[-75,36],[-80,32],[-80,25],[-83,29],[-90,29],[-97,26],[-97,20],[-90,21],[-87,21],[-88,16],[-83,15],[-83,10],[-78,8],[-80,9],[-85,10],[-92,15],[-100,17],[-105,20],[-110,24],[-114,31],[-117,33],[-121,35],[-124,42],[-124,48],[-130,54],[-138,59],[-148,60],[-155,57],[-162,55],[-166,60]],
    [[-52,60],[-44,60],[-35,66],[-22,70],[-18,77],[-25,82],[-45,83],[-62,80],[-72,77],[-58,72],[-53,66],[-52,60]],
    [[-78,72],[-68,70],[-64,65],[-72,63],[-82,66],[-84,71],[-78,72]],
    [[-84,22],[-78,22],[-74,20],[-80,20],[-84,22]],
    [[-78,9],[-72,12],[-62,10],[-52,5],[-49,0],[-39,-3],[-35,-6],[-35,-10],[-39,-15],[-41,-22],[-48,-26],[-53,-34],[-58,-38],[-65,-42],[-67,-50],[-68,-55],[-74,-52],[-74,-44],[-72,-35],[-71,-23],[-71,-18],[-77,-12],[-81,-5],[-80,1],[-77,7],[-78,9]],
    [[-24,64],[-18,66],[-14,65],[-16,63],[-22,63],[-24,64]],
    [[-6,50],[-1,51],[1,53],[-2,56],[-5,58],[-7,57],[-5,54],[-6,50]],
    [[-10,52],[-7,52],[-6,55],[-9,55],[-10,52]],
    [[-9,37],[-9,43],[-2,43],[-5,48],[2,51],[6,53],[9,55],[11,54],[14,54],[20,55],[24,57],[28,60],[22,60],[20,64],[25,65],[20,63],[17,59],[13,56],[10,59],[5,60],[6,63],[14,68],[24,71],[32,70],[40,67],[45,67],[55,69],[68,72],[80,73],[102,77],[120,73],[140,73],[165,69],[178,66],[170,60],[162,59],[157,51],[154,59],[142,59],[138,54],[141,50],[135,44],[130,42],[129,35],[126,35],[126,39],[121,40],[118,39],[122,37],[120,34],[122,31],[120,25],[114,22],[108,21],[109,13],[105,9],[100,13],[103,2],[100,5],[97,16],[92,22],[88,22],[80,15],[77,8],[73,19],[67,25],[60,25],[56,27],[50,30],[52,25],[59,22],[54,17],[44,13],[39,21],[35,28],[32,31],[36,36],[27,37],[26,41],[22,37],[20,40],[14,45],[16,40],[13,41],[9,44],[4,43],[0,39],[-5,36],[-9,37]],
    [[-17,15],[-16,21],[-10,31],[-6,36],[3,37],[10,37],[12,33],[20,32],[25,31],[32,31],[36,24],[43,12],[51,12],[48,4],[41,-2],[40,-10],[40,-16],[35,-24],[31,-30],[25,-34],[18,-34],[15,-26],[12,-17],[12,-6],[9,4],[2,6],[-8,5],[-15,11],[-17,15]],
    [[44,-25],[47,-25],[50,-15],[49,-12],[46,-16],[44,-21],[44,-25]],
    [[130,31],[133,34],[137,35],[141,38],[145,44],[141,45],[139,40],[136,37],[131,34],[130,31]],
    [[120,18],[123,14],[126,7],[122,7],[120,14],[120,18]],
    [[109,1],[115,6],[119,1],[115,-3],[110,-3],[109,1]],
    [[95,5],[100,2],[105,-6],[103,-6],[98,1],[95,5]],
    [[106,-6],[114,-8],[114,-9],[106,-7],[106,-6]],
    [[132,-2],[141,-3],[150,-10],[146,-10],[138,-8],[132,-2]],
    [[114,-22],[122,-18],[130,-12],[136,-12],[136,-15],[141,-17],[143,-11],[146,-19],[153,-27],[150,-37],[145,-39],[138,-35],[131,-32],[122,-34],[115,-34],[113,-26],[114,-22]],
    [[167,-46],[172,-43],[178,-37],[174,-35],[172,-40],[168,-44],[167,-46]],
    [[-180,-72],[-150,-74],[-120,-73],[-90,-72],[-62,-64],[-55,-65],[-40,-75],[-10,-71],[20,-70],[60,-68],[90,-67],[120,-67],[150,-68],[170,-72],[180,-72],[180,-88],[-180,-88],[-180,-72]]
  ];

  /* Major metro clusters for subtle night-side city lights (lon, lat) */
  const _NIGHT_CITY_LIGHTS = [
    [-74,40.7],[-87.6,41.9],[-118.2,34],[-122.4,37.8],[-99.1,19.4],[-46.6,-23.5],[-58.4,-34.6],[-55.9,-27.4],
    [-70.6,-33.4],[-77,-12],[-0.1,51.5],[2.3,48.9],[13.4,52.5],[-3.7,40.4],[12.5,41.9],[37.6,55.8],[29,41],
    [31.2,30],[3.4,6.5],[28,-26.2],[55.3,25.2],[72.8,19.1],[77.2,28.6],[100.5,13.7],[103.8,1.3],[116.4,39.9],
    [121.5,31.2],[114.2,22.3],[127,37.5],[139.7,35.7],[135.5,34.7],[151.2,-33.9],[144.9,-37.8],[174.8,-36.8]
  ];

  function _globeVec(latDeg, lonDeg) {
    const phi = (latDeg * Math.PI) / 180;
    const lam = (lonDeg * Math.PI) / 180;
    const phi0 = (_state.globeRotLat * Math.PI) / 180;
    const lam0 = (_state.globeRotLon * Math.PI) / 180;
    const dLam = lam - lam0;
    const cosPhi = Math.cos(phi);
    const sinPhi = Math.sin(phi);
    const x = cosPhi * Math.sin(dLam);
    const y = Math.cos(phi0) * sinPhi - Math.sin(phi0) * cosPhi * Math.cos(dLam);
    const z = Math.sin(phi0) * sinPhi + Math.cos(phi0) * cosPhi * Math.cos(dLam);
    return { x: x, y: y, z: z };
  }

  function _project3D(latDeg, lonDeg, cx, cy, r) {
    const v = _globeVec(latDeg, lonDeg);
    if (v.z < 0) return null;
    return { x: cx + r * v.x, y: cy - r * v.y, z: v.z };
  }

  function _computeSubsolarLatLon(nowDate) {
    const d = nowDate || new Date();
    const start = Date.UTC(d.getUTCFullYear(), 0, 0);
    const dayOfYear = (d.getTime() - start) / 86400000;
    const sunLat = -23.44 * Math.cos((2 * Math.PI / 365) * (dayOfYear + 10));
    const utcHours = d.getUTCHours() + d.getUTCMinutes() / 60 + d.getUTCSeconds() / 3600;
    const sunLon = ((12 - utcHours) * 15 + 540) % 360 - 180;
    return { lat: sunLat, lon: sunLon };
  }

  function _sunDot(latDeg, lonDeg, sunLatDeg, sunLonDeg) {
    const p1 = (latDeg * Math.PI) / 180;
    const p2 = (sunLatDeg * Math.PI) / 180;
    const dl = ((lonDeg - sunLonDeg) * Math.PI) / 180;
    return Math.sin(p1) * Math.sin(p2) + Math.cos(p1) * Math.cos(p2) * Math.cos(dl);
  }

  function _subdivideRing(poly) {
    const out = [];
    for (let i = 0; i < poly.length - 1; i++) {
      const a = poly[i], b = poly[i + 1];
      const dLon = b[0] - a[0], dLat = b[1] - a[1];
      const dist = Math.hypot(dLon, dLat);
      const steps = Math.max(1, Math.min(12, Math.ceil(dist / 6)));
      for (let s = 0; s < steps; s++) {
        const t = s / steps;
        out.push([a[0] + dLon * t, a[1] + dLat * t]);
      }
    }
    return out;
  }

  function _drawLandPolygon3D(ctx, poly, cx, cy, r) {
    const ring = _subdivideRing(poly);
    const vecs = ring.map(function (pt) { return _globeVec(pt[1], pt[0]); });
    let anyFront = false;
    for (let i = 0; i < vecs.length; i++) {
      if (vecs[i].z > 0.002) { anyFront = true; break; }
    }
    if (!anyFront) return;

    /* Clip polygon cleanly against the visible hemisphere (z >= 0) with limb-arc stitching */
    const clipped = [];
    const n = vecs.length;
    function _horizonPt(v1, v2) {
      const t = v1.z / (v1.z - v2.z);
      let hx = v1.x + (v2.x - v1.x) * t;
      let hy = v1.y + (v2.y - v1.y) * t;
      const len = Math.hypot(hx, hy) || 1;
      return { x: hx / len, y: hy / len, z: 0, limb: true };
    }
    for (let i = 0; i < n; i++) {
      const a = vecs[i];
      const b = vecs[(i + 1) % n];
      const aIn = a.z >= 0;
      const bIn = b.z >= 0;
      if (aIn && bIn) {
        clipped.push(a);
      } else if (aIn && !bIn) {
        clipped.push(a);
        clipped.push(_horizonPt(a, b));
      } else if (!aIn && bIn) {
        const enter = _horizonPt(a, b);
        if (clipped.length > 0 && clipped[clipped.length - 1].limb) {
          const prev = clipped[clipped.length - 1];
          let a1 = Math.atan2(prev.y, prev.x);
          let a2 = Math.atan2(enter.y, enter.x);
          let da = a2 - a1;
          while (da > Math.PI) da -= Math.PI * 2;
          while (da < -Math.PI) da += Math.PI * 2;
          const arcSteps = Math.max(2, Math.ceil(Math.abs(da) / 0.14));
          for (let k = 1; k < arcSteps; k++) {
            const ang = a1 + (da * k) / arcSteps;
            clipped.push({ x: Math.cos(ang), y: Math.sin(ang), z: 0, limb: true });
          }
        }
        clipped.push(enter);
      }
    }
    if (clipped.length < 3) return;

    /* Fill landmass */
    ctx.beginPath();
    for (let i = 0; i < clipped.length; i++) {
      const px = cx + r * clipped[i].x;
      const py = cy - r * clipped[i].y;
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fill();

    /* Stroke ONLY true visible coastlines (skipping limb-arc edges) */
    ctx.beginPath();
    let penDown = false;
    for (let i = 0; i < n; i++) {
      const a = vecs[i];
      if (a.z >= 0) {
        const px = cx + r * a.x;
        const py = cy - r * a.y;
        if (!penDown) { ctx.moveTo(px, py); penDown = true; }
        else ctx.lineTo(px, py);
      } else {
        penDown = false;
      }
    }
    ctx.stroke();
  }

  function _draw3DGlobe() {
    const cvs = document.getElementById("wp-globe-3d");
    if (!cvs || _state.mode !== "3d") return;
    const rect = cvs.getBoundingClientRect();
    const w = Math.max(300, Math.floor(rect.width || 560));
    const h = Math.max(280, Math.floor(rect.height || 420));
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const pw = Math.floor(w * dpr);
    const ph = Math.floor(h * dpr);
    if (cvs.width !== pw || cvs.height !== ph) {
      cvs.width = pw;
      cvs.height = ph;
    }
    const ctx = cvs.getContext("2d");
    if (!ctx) return;
    ctx.save();
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, w, h);

    const cx = w / 2;
    const cy = h / 2;
    const zoom = Math.max(0.75, Math.min(2.4, Number(_state.globeZoom || 1.0)));
    const r = Math.min(w, h) * 0.41 * zoom;
    const sun = _computeSubsolarLatLon(new Date());

    /* 1. Deep space backdrop + deterministic subtle starfield (0 flicker) */
    const bgGrad = ctx.createRadialGradient(cx, cy, r * 0.6, cx, cy, Math.max(w, h) * 0.78);
    bgGrad.addColorStop(0, "#091324");
    bgGrad.addColorStop(0.65, "#050914");
    bgGrad.addColorStop(1, "#02040a");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    for (let s = 0; s < 58; s++) {
      const sx = ((s * 137.508 + 19.3) % 100) / 100 * w;
      const sy = ((s * 293.17 + 41.7) % 100) / 100 * h;
      const dist2 = (sx - cx) * (sx - cx) + (sy - cy) * (sy - cy);
      if (dist2 < (r + 10) * (r + 10)) continue;
      const sr = (s % 5 === 0) ? 1.4 : 0.85;
      ctx.fillStyle = (s % 7 === 0) ? "rgba(125,211,252,0.55)" : "rgba(226,232,240,0.34)";
      ctx.beginPath();
      ctx.arc(sx, sy, sr, 0, Math.PI * 2);
      ctx.fill();
    }

    /* 2. Outer atmospheric halo */
    const halo = ctx.createRadialGradient(cx, cy, r * 0.94, cx, cy, r * 1.13);
    halo.addColorStop(0, "rgba(56, 189, 248, 0.32)");
    halo.addColorStop(0.55, "rgba(99, 102, 241, 0.12)");
    halo.addColorStop(1, "rgba(56, 189, 248, 0)");
    ctx.beginPath();
    ctx.arc(cx, cy, r * 1.13, 0, Math.PI * 2);
    ctx.fillStyle = halo;
    ctx.fill();

    /* 3. Clipped Earth Sphere */
    ctx.save();
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.clip();

    /* Ocean bathymetry sphere gradient shifted subtly toward subsolar highlight */
    const sunV = _globeVec(sun.lat, sun.lon);
    const hlX = cx + r * (sunV.z > -0.2 ? sunV.x * 0.42 : -0.3);
    const hlY = cy - r * (sunV.z > -0.2 ? sunV.y * 0.42 : 0.3);
    const oceanGrad = ctx.createRadialGradient(hlX, hlY, r * 0.08, cx, cy, r * 1.05);
    oceanGrad.addColorStop(0, "#153d68");
    oceanGrad.addColorStop(0.55, "#0b223d");
    oceanGrad.addColorStop(1, "#040d1a");
    ctx.fillStyle = oceanGrad;
    ctx.fillRect(cx - r, cy - r, r * 2, r * 2);

    /* Lat/Lon graticule lines (subtle) + Equator highlight */
    for (let lat = -60; lat <= 60; lat += 30) {
      ctx.strokeStyle = (lat === 0) ? "rgba(56, 189, 248, 0.24)" : "rgba(148, 163, 184, 0.11)";
      ctx.lineWidth = (lat === 0) ? 1.1 : 0.75;
      ctx.beginPath();
      let started = false;
      for (let lon = -180; lon <= 180; lon += 8) {
        const pt = _project3D(lat, lon, cx, cy, r);
        if (!pt) { started = false; continue; }
        if (!started) { ctx.moveTo(pt.x, pt.y); started = true; } else { ctx.lineTo(pt.x, pt.y); }
      }
      ctx.stroke();
    }
    for (let lon = -180; lon < 180; lon += 30) {
      ctx.strokeStyle = "rgba(148, 163, 184, 0.11)";
      ctx.lineWidth = 0.75;
      ctx.beginPath();
      let started = false;
      for (let lat = -85; lat <= 85; lat += 8) {
        const pt = _project3D(lat, lon, cx, cy, r);
        if (!pt) { started = false; continue; }
        if (!started) { ctx.moveTo(pt.x, pt.y); started = true; } else { ctx.lineTo(pt.x, pt.y); }
      }
      ctx.stroke();
    }

    /* 4. Offline Vector Continents & Islands */
    const landGrad = ctx.createRadialGradient(hlX, hlY, r * 0.1, cx, cy, r * 1.1);
    landGrad.addColorStop(0, "#1f594d");
    landGrad.addColorStop(0.55, "#153d3b");
    landGrad.addColorStop(1, "#0c2329");
    ctx.fillStyle = landGrad;
    ctx.strokeStyle = "rgba(52, 211, 153, 0.52)";
    ctx.lineWidth = Math.max(0.85, Math.min(1.5, 1.05 * zoom));
    for (let p = 0; p < _WORLD_LAND_POLYS.length; p++) {
      _drawLandPolygon3D(ctx, _WORLD_LAND_POLYS[p], cx, cy, r);
    }

    /* 5. Real-time UTC Solar Night-Side Shadow & City Lights */
    if (_state.globeShowTerminator) {
      /* Draw subtle night-hemisphere twilight tint using spherical sampling grid */
      const step = 12;
      for (let lat = -84; lat <= 84; lat += step) {
        for (let lon = -180; lon < 180; lon += step) {
          const sd = _sunDot(lat, lon, sun.lat, sun.lon);
          if (sd >= 0.08) continue;
          const pt = _project3D(lat, lon, cx, cy, r);
          if (!pt) continue;
          const dark = Math.min(0.46, (0.08 - sd) * 0.65);
          const patchR = Math.max(6, (r * step * Math.PI) / 170);
          ctx.fillStyle = "rgba(2, 6, 18, " + dark.toFixed(3) + ")";
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, patchR, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      /* Glowing golden city clusters on the night hemisphere */
      for (let c = 0; c < _NIGHT_CITY_LIGHTS.length; c++) {
        const cl = _NIGHT_CITY_LIGHTS[c];
        if (_sunDot(cl[1], cl[0], sun.lat, sun.lon) > 0.02) continue;
        const pt = _project3D(cl[1], cl[0], cx, cy, r);
        if (!pt) continue;
        ctx.fillStyle = "rgba(251, 191, 36, 0.72)";
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, 1.8 * Math.min(1.4, zoom), 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "rgba(253, 224, 71, 0.22)";
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, 4.4 * Math.min(1.4, zoom), 0, Math.PI * 2);
        ctx.fill();
      }
    }

    /* Inner limb vignette for crisp 3D depth */
    const limb = ctx.createRadialGradient(cx, cy, r * 0.78, cx, cy, r);
    limb.addColorStop(0, "rgba(0,0,0,0)");
    limb.addColorStop(1, "rgba(2, 8, 23, 0.48)");
    ctx.fillStyle = limb;
    ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
    ctx.restore();

    /* Crisp atmospheric limb stroke */
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(56, 189, 248, 0.65)";
    ctx.lineWidth = 1.4;
    ctx.stroke();

    /* 6. Focus User Pin Crosshair */
    const focusPt = _project3D(_state.lat, _state.lon, cx, cy, r);
    if (focusPt) {
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(focusPt.x, focusPt.y, 7, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(focusPt.x - 11, focusPt.y); ctx.lineTo(focusPt.x - 4, focusPt.y);
      ctx.moveTo(focusPt.x + 4, focusPt.y); ctx.lineTo(focusPt.x + 11, focusPt.y);
      ctx.moveTo(focusPt.x, focusPt.y - 11); ctx.lineTo(focusPt.x, focusPt.y - 4);
      ctx.moveTo(focusPt.x, focusPt.y + 4); ctx.lineTo(focusPt.x, focusPt.y + 11);
      ctx.stroke();
    }

    /* 7. Plot Live Telemetry Markers with Layer-Specific Silhouettes */
    _state.globePoints = [];
    ["quakes", "satellites", "flights", "mil_flights", "hazards", "weather"].forEach(function (lid) {
      if (!_state.layers[lid]) return;
      const col = _LAYER_COLORS[lid] || "#38bdf8";
      (_state.data[lid] || []).forEach(function (it) {
        if (it.lat == null || it.lon == null) return;
        const pt = _project3D(Number(it.lat), Number(it.lon), cx, cy, r);
        if (!pt) return;
        const rad = lid === "quakes" ? Math.max(4, Math.min(9.5, Number(it.mag || 3) * 1.45)) : 4.5;
        if (lid === "quakes") {
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, rad + 4, 0, Math.PI * 2);
          ctx.strokeStyle = "rgba(239, 68, 68, 0.45)";
          ctx.lineWidth = 1.2;
          ctx.stroke();
        } else if (lid === "satellites") {
          ctx.beginPath();
          ctx.arc(pt.x, pt.y, rad + 3, 0, Math.PI * 2);
          ctx.strokeStyle = "rgba(167, 139, 250, 0.5)";
          ctx.lineWidth = 1.1;
          ctx.stroke();
        }
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, rad, 0, Math.PI * 2);
        ctx.fillStyle = col;
        ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.65)";
        ctx.lineWidth = 0.8;
        ctx.stroke();
        _state.globePoints.push({ x: pt.x, y: pt.y, r: rad + 6, item: it, layer: lid });
      });
    });

    /* 8. Subtle HUD Legend & Zoom Readout */
    ctx.fillStyle = "rgba(148, 163, 184, 0.9)";
    ctx.font = "11px ui-monospace, Consolas, sans-serif";
    ctx.fillText(
      "Drag/Touch to rotate · Wheel/Pinch zoom (" + zoom.toFixed(1) + "x) · UTC Solar Day/Night · 0% idle CPU",
      12,
      h - 10
    );
    ctx.restore();
  }

  function _bindGlobeEventsOnce() {
    const cvs = document.getElementById("wp-globe-3d");
    if (!cvs || cvs.getAttribute("data-wp-bound") === "1") return;
    cvs.setAttribute("data-wp-bound", "1");
    cvs.style.touchAction = "none";

    cvs.addEventListener("mousedown", function (e) {
      _state.globeDragging = true;
      _state.globeLastX = e.clientX;
      _state.globeLastY = e.clientY;
    });
    window.addEventListener("mouseup", function () { _state.globeDragging = false; });
    window.addEventListener("mousemove", function (e) {
      if (!_state.globeDragging || _state.mode !== "3d") return;
      const dx = e.clientX - _state.globeLastX;
      const dy = e.clientY - _state.globeLastY;
      _state.globeLastX = e.clientX;
      _state.globeLastY = e.clientY;
      const sens = 0.45 / Math.max(0.75, _state.globeZoom || 1.0);
      _state.globeRotLon = ((_state.globeRotLon - dx * sens + 540) % 360) - 180;
      _state.globeRotLat = Math.max(-82, Math.min(82, _state.globeRotLat + dy * sens));
      _draw3DGlobe();
    });
    cvs.addEventListener("wheel", function (e) {
      if (_state.mode !== "3d") return;
      e.preventDefault();
      const delta = e.deltaY < 0 ? 0.14 : -0.14;
      _state.globeZoom = Math.max(0.75, Math.min(2.4, Number(_state.globeZoom || 1.0) + delta));
      _draw3DGlobe();
    }, { passive: false });

    /* Mobile 1-finger rotate & 2-finger pinch-zoom */
    cvs.addEventListener("touchstart", function (e) {
      if (_state.mode !== "3d") return;
      if (e.touches.length === 1) {
        _state.globeDragging = true;
        _state.globeLastX = e.touches[0].clientX;
        _state.globeLastY = e.touches[0].clientY;
      } else if (e.touches.length === 2) {
        _state.globeDragging = false;
        _state.globePinchDist = Math.hypot(
          e.touches[0].clientX - e.touches[1].clientX,
          e.touches[0].clientY - e.touches[1].clientY
        );
      }
    }, { passive: true });
    cvs.addEventListener("touchmove", function (e) {
      if (_state.mode !== "3d") return;
      if (e.touches.length === 1 && _state.globeDragging) {
        const dx = e.touches[0].clientX - _state.globeLastX;
        const dy = e.touches[0].clientY - _state.globeLastY;
        _state.globeLastX = e.touches[0].clientX;
        _state.globeLastY = e.touches[0].clientY;
        const sens = 0.5 / Math.max(0.75, _state.globeZoom || 1.0);
        _state.globeRotLon = ((_state.globeRotLon - dx * sens + 540) % 360) - 180;
        _state.globeRotLat = Math.max(-82, Math.min(82, _state.globeRotLat + dy * sens));
        _draw3DGlobe();
      } else if (e.touches.length === 2 && _state.globePinchDist > 0) {
        const cur = Math.hypot(
          e.touches[0].clientX - e.touches[1].clientX,
          e.touches[0].clientY - e.touches[1].clientY
        );
        const ratio = cur / _state.globePinchDist;
        _state.globePinchDist = cur;
        _state.globeZoom = Math.max(0.75, Math.min(2.4, Number(_state.globeZoom || 1.0) * ratio));
        _draw3DGlobe();
      }
    }, { passive: true });
    cvs.addEventListener("touchend", function () {
      _state.globeDragging = false;
      _state.globePinchDist = 0;
    });

    cvs.addEventListener("click", function (e) {
      const rect = cvs.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      for (let i = _state.globePoints.length - 1; i >= 0; i--) {
        const gp = _state.globePoints[i];
        const d2 = (mx - gp.x) * (mx - gp.x) + (my - gp.y) * (my - gp.y);
        if (d2 <= gp.r * gp.r) {
          _renderInspector(gp.item, gp.layer);
          break;
        }
      }
    });
  }
  window.toggleWorldPulseMode = function (mode) {
    _state.mode = mode === "3d" ? "3d" : "2d";
    const m2 = document.getElementById("wp-map-2d");
    const m3 = document.getElementById("wp-globe-3d");
    const b2 = document.getElementById("wp-mode-2d-btn");
    const b3 = document.getElementById("wp-mode-3d-btn");
    if (m2) m2.style.display = _state.mode === "2d" ? "block" : "none";
    if (m3) m3.style.display = _state.mode === "3d" ? "block" : "none";
    if (b2) b2.classList.toggle("active", _state.mode === "2d");
    if (b3) b3.classList.toggle("active", _state.mode === "3d");
    if (_state.mode === "2d") {
      if (typeof window.L !== "undefined") {
        _ensureLeafletMap();
        _render2DMarkers();
      } else if (typeof window.ensureLeafletLoaded === "function") {
        window.ensureLeafletLoaded().then(function (ok) {
          if (ok && _state.mode === "2d") {
            _ensureLeafletMap();
            _render2DMarkers();
          } else if (_state.mode === "2d") {
            window.toggleWorldPulseMode("3d");
          }
        });
      } else {
        window.toggleWorldPulseMode("3d");
      }
    } else {
      _bindGlobeEventsOnce();
      _draw3DGlobe();
    }
  };

  window.toggleWorldPulseLayer = function (layerId, checked) {
    if (!Object.prototype.hasOwnProperty.call(_state.layers, layerId)) return;
    _state.layers[layerId] = Boolean(checked);
    _render2DMarkers();
    _draw3DGlobe();
    _renderEventsList();
  };

  window.refreshWorldPulseFeeds = async function (forceRefresh) {
    if (!_state.active) return;
    const statusPill = document.getElementById("wp-status-pill");
    const radSel = document.getElementById("wp-radius-select");
    const qInp = document.getElementById("wp-events-query");
    if (radSel) _state.radiusKm = Number(radSel.value || 250);
    const evQuery = qInp ? qInp.value.trim() : "";
    _updateCoordPill();
    if (statusPill) { statusPill.className = "avs-pill-amber"; statusPill.innerText = "⏳ Syncing public feeds..."; }

    try {
      const cr = await fetch("/api/world/credits");
      const cd = await _safeJson(cr);
      if (cd && Array.isArray(cd.credits)) {
        _state.credits = cd.credits;
        _renderCreditsBar();
      }
    } catch (_) {}

    const activeLayers = Object.keys(_state.layers).filter(function (k) { return _state.layers[k]; });
    let totalItems = 0;
    let offlineHit = false;
    await Promise.all(activeLayers.map(async function (lid) {
      try {
        const qs = new URLSearchParams({
          lat: String(_state.lat),
          lon: String(_state.lon),
          radius_km: String(_state.radiusKm),
          query: evQuery,
          limit: "40",
          force_refresh: forceRefresh ? "true" : "false",
        });
        const r = await fetch("/api/world/feed/" + encodeURIComponent(lid) + "?" + qs.toString());
        const d = await _safeJson(r);
        if (d.offline) offlineHit = true;
        _state.data[lid] = Array.isArray(d.items) ? d.items : [];
        totalItems += _state.data[lid].length;
      } catch (_) {
        _state.data[lid] = [];
      }
    }));

    if (statusPill) {
      statusPill.className = offlineHit ? "avs-pill-amber" : "avs-pill-green";
      statusPill.innerText = offlineHit
        ? ("✈️ Offline (" + totalItems + " cached)")
        : ("🟢 " + totalItems + " live entities");
    }
    _render2DMarkers();
    _draw3DGlobe();
    _renderEventsList();
  };

  window.centerWorldPulseOnUserPin = async function () {
    _state.pinLoaded = false;
    await _loadDefaultPinOnce();
    _updateCoordPill();
    if (_state.map) _state.map.setView([_state.lat, _state.lon], 6);
    _draw3DGlobe();
    await window.refreshWorldPulseFeeds(false);
  };

  window.askAiToBriefWorldRegion = async function () {
    const activeLayers = Object.keys(_state.layers).filter(function (k) { return _state.layers[k]; });
    let summaryText = "";
    try {
      const r = await fetch("/api/world/briefing", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lat: _state.lat,
          lon: _state.lon,
          radius_km: _state.radiusKm,
          layers: activeLayers,
          query: document.getElementById("wp-events-query") ? document.getElementById("wp-events-query").value.trim() : "",
        }),
      });
      const d = await _safeJson(r);
      summaryText = (d && d.summary) ? d.summary : "";
    } catch (_) {}

    const promptText = summaryText
      ? ("Give me a concise situational briefing based on this live World Pulse public OSINT snapshot:\n\n" + summaryText)
      : ("Use toolbox.search.world(lat=" + _state.lat + ", lon=" + _state.lon + ", radius_km=" + _state.radiusKm + ") to brief me on earthquakes, flights, satellites, weather, and major events near this region.");

    if (typeof window.switchMainView === "function") window.switchMainView("chat");
    const inp = document.getElementById("user-input");
    if (inp) {
      inp.value = promptText;
      inp.focus();
      inp.dispatchEvent(new Event("input", { bubbles: true }));
    }
    if (typeof window.showToast === "function") window.showToast("🌍 World Pulse briefing loaded into Chat — press Enter to analyze!");
  };

  window.openWorldPulseView = async function () {
    _state.active = true;
    await _loadDefaultPinOnce();
    _updateCoordPill();
    _renderCreditsBar();
    window.toggleWorldPulseMode(_state.mode);
    await window.refreshWorldPulseFeeds(false);
  };

  window.pauseWorldPulseView = function () {
    _state.active = false;
    _state.globeDragging = false;
  };

  window.addEventListener("avs:pin-updated", function (ev) {
    const det = (ev && ev.detail) || {};
    if (det.latitude != null && det.longitude != null && !isNaN(Number(det.latitude)) && !isNaN(Number(det.longitude))) {
      _state.lat = Number(det.latitude);
      _state.lon = Number(det.longitude);
      _state.globeRotLat = _state.lat;
      _state.globeRotLon = _state.lon;
      _state.pinLoaded = true;
      _updateCoordPill();
      if (_state.map) _state.map.setView([_state.lat, _state.lon], 6);
      if (_state.active) window.refreshWorldPulseFeeds(false);
    }
  });

  async function _enrichFlightInspector(item, layer) {
    const box = document.getElementById("wp-inspector-body");
    if (!box || !item) return;
    const ident = String(item.hex || item.callsign || item.id || item.title || "").trim();
    if (!ident) return;
    const cs = String(item.callsign || "").trim();
    const hdr = document.createElement("div");
    hdr.style.cssText = "margin-top:6px;padding-top:6px;border-top:1px solid rgba(56,189,248,0.28);font-size:0.74rem;color:#7dd3fc;";
    hdr.textContent = "⏳ Fetching live airline, route & aircraft registry...";
    box.appendChild(hdr);
    try {
      const q = encodeURIComponent(ident) + (cs ? ("?callsign=" + encodeURIComponent(cs)) : "");
      const res = await fetch("/api/world/flight/" + q);
      const d = await _safeJson(res);
      if (!d || !d.ok) { hdr.textContent = "ℹ️ Live registry returned no extra route metadata."; return; }
      const parts = [];
      if (d.airline) parts.push("<b>Airline:</b> " + _esc(d.airline));
      if (d.aircraft_model) parts.push("<b>Aircraft:</b> " + _esc(d.aircraft_model));
      if (d.owner) parts.push("<b>Owner:</b> " + _esc(d.owner) + (d.country ? " (" + _esc(d.country) + ")" : ""));
      if (d.route && (d.route.origin_iata || d.route.dest_iata)) {
        parts.push("<b>Route:</b> <span style='color:#38bdf8;font-weight:700;'>" + _esc(d.route.origin_iata || "?") + " ➔ " + _esc(d.route.dest_iata || "?") + "</span>" + (d.route.origin_city ? " (" + _esc(d.route.origin_city) + " → " + _esc(d.route.dest_city) + ")" : ""));
      }
      if (d.photo_url) parts.push("<img src='" + _esc(d.photo_url) + "' alt='Aircraft' style='width:100%;max-height:130px;object-fit:cover;border-radius:7px;margin-top:5px;'>");
      hdr.innerHTML = parts.length ? parts.join("<br>") : "ℹ️ No extra route/registry record for this transponder.";
    } catch (_) {
      hdr.textContent = "ℹ️ Offline or registry unreachable.";
    }
  }

  window.searchWorldEyeGlobal = async function (rawQuery) {
    const inp = document.getElementById("wp-global-search");
    const q = String(rawQuery !== undefined ? rawQuery : (inp ? inp.value : "")).trim();
    if (!q) return;
    const st = document.getElementById("wp-status-pill");
    if (st) st.textContent = "🔎 Searching World Eye...";
    try {
      const d = await (await fetch("/api/world/search?q=" + encodeURIComponent(q))).json();
      if (d && d.flight && d.flight.live) {
        _state.lat = Number(d.flight.live.lat);
        _state.lon = Number(d.flight.live.lon);
        _state.globeRotLat = _state.lat;
        _state.globeRotLon = _state.lon;
        if (_state.map) _state.map.setView([_state.lat, _state.lon], 7);
        await window.refreshWorldPulseFeeds(false);
        _renderInspector(d.flight.live, d.flight.live.military ? "mil_flights" : "flights");
        return;
      }
      if (d && Array.isArray(d.places) && d.places.length) {
        _state.lat = Number(d.places[0].lat);
        _state.lon = Number(d.places[0].lon);
        _state.globeRotLat = _state.lat;
        _state.globeRotLon = _state.lon;
        if (_state.map) _state.map.setView([_state.lat, _state.lon], 6);
        await window.refreshWorldPulseFeeds(true);
      } else if (st) {
        st.textContent = "No location/flight found";
      }
    } catch (_) {}
  };

})();

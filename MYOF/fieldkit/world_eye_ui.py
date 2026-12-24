"""
fieldkit/world_eye_ui.py — Standalone Modular World Eye v2.0.0 OSINT & Aviation Radar Dashboard.
100% Python Standard Library · NASA/JPL Power-of-10 Compliant · 0% Idle CPU.

Launch completely standalone with zero FastAPI or LLM runtime:
  python -m fieldkit.world_eye_ui --port 8091 --open
Or mount inside Fieldkit LLM / any MYOF fork at `/worldeye` + `/api/world/*`.
"""
from __future__ import annotations

import argparse
import json
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional

from fieldkit import world_feeds as avs_wf

WORLD_EYE_VERSION = avs_wf.WORLD_EYE_VERSION

WORLD_EYE_V2_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>World Eye v2.0.0 :: Modular OSINT &amp; Aviation Radar</title>
<style>
  :root { --bg:#050914; --panel:#0d1526; --border:#1e2d4a; --accent:#38bdf8; --emerald:#10b981; --amber:#f59e0b; --rose:#f43f5e; --text:#e2e8f0; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); display:flex; flex-direction:column; height:100vh; height:100dvh; }
  header { padding:10px 16px; background:var(--panel); border-bottom:1px solid var(--border); display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; }
  .brand { font-weight:800; letter-spacing:0.3px; display:flex; align-items:center; gap:8px; }
  .pill { font-size:0.72rem; padding:3px 9px; border-radius:999px; border:1px solid var(--border); background:#081020; font-family:ui-monospace,Consolas,monospace; }
  .controls { display:flex; gap:6px; align-items:center; flex-wrap:wrap; }
  input, select, button { font-family:inherit; font-size:0.78rem; border-radius:8px; border:1px solid var(--border); background:#081020; color:var(--text); padding:6px 10px; }
  button { cursor:pointer; font-weight:600; }
  button.primary { background:#0284c7; border-color:#38bdf8; color:#fff; }
  .bar { padding:7px 16px; background:#091121; border-bottom:1px solid var(--border); display:flex; gap:10px; align-items:center; flex-wrap:wrap; font-size:0.75rem; }
  .bar label { display:inline-flex; align-items:center; gap:4px; cursor:pointer; }
  .stage { flex:1; display:grid; grid-template-columns:1fr 340px; min-height:0; }
  @media (max-width:860px) { .stage { grid-template-columns:1fr; grid-template-rows:55% 45%; } }
  .globe-wrap { position:relative; background:#02050d; min-height:260px; }
  #we-globe { width:100%; height:100%; display:block; cursor:grab; touch-action:none; }
  .side { background:var(--panel); border-left:1px solid var(--border); overflow-y:auto; padding:12px; display:flex; flex-direction:column; gap:10px; }
  .card { background:#081020; border:1px solid var(--border); border-radius:10px; padding:10px 12px; font-size:0.77rem; line-height:1.45; }
  .card h4 { margin:0 0 6px 0; font-size:0.74rem; text-transform:uppercase; letter-spacing:0.6px; color:var(--accent); }
  .route-box { display:flex; align-items:center; justify-content:space-between; gap:8px; padding:8px; border-radius:8px; background:#0d1a30; border:1px solid #26406b; margin:6px 0; font-family:ui-monospace,Consolas,monospace; }
  .item-btn { width:100%; text-align:left; margin-top:4px; padding:6px 8px; border-radius:7px; background:#0b1426; border:1px solid var(--border); color:var(--text); }
  .item-btn:hover { border-color:var(--accent); }
  img.ac-photo { width:100%; max-height:140px; object-fit:cover; border-radius:8px; margin-top:6px; border:1px solid var(--border); }
</style>
</head>
<body>
  <header>
    <div class="brand">
      <span>🌍 World Eye v2.0.0</span>
      <span class="pill" id="we-coord">-27.37, -55.90</span>
      <span class="pill" id="we-status">Idle (0% CPU)</span>
    </div>
    <div class="controls">
      <input id="we-search" placeholder="Search city, flight (AAL123) or ICAO hex..." style="width:240px;" onkeydown="if(event.key==='Enter') runGlobalSearch()">
      <button class="primary" onclick="runGlobalSearch()">🔎 Fly / Lookup</button>
      <select id="we-radius" onchange="syncFeeds(true)">
        <option value="150">150 km</option>
        <option value="300" selected>300 km</option>
        <option value="500">500 km</option>
      </select>
      <button onclick="syncFeeds(true)">🔄 Scan Zone</button>
    </div>
  </header>
  <div class="bar">
    <label><input type="checkbox" id="ly-flights" checked onchange="syncFeeds(false)"> ✈️ Flights</label>
    <label><input type="checkbox" id="ly-mil_flights" checked onchange="syncFeeds(false)"> 🛩️ Military</label>
    <label><input type="checkbox" id="ly-quakes" checked onchange="syncFeeds(false)"> 🌋 Quakes</label>
    <label><input type="checkbox" id="ly-hazards" checked onchange="syncFeeds(false)"> 🔥 NASA Hazards</label>
    <label><input type="checkbox" id="ly-satellites" checked onchange="syncFeeds(false)"> 🛰️ Satellites</label>
    <label><input type="checkbox" id="ly-weather" checked onchange="syncFeeds(false)"> 🌦️ Weather</label>
    <span style="margin-left:auto; opacity:0.75;">Shift+Click globe to scan any point · Click any flight for live route &amp; aircraft DB</span>
  </div>
  <div class="stage">
    <div class="globe-wrap"><canvas id="we-globe"></canvas></div>
    <aside class="side">
      <div class="card">
        <h4>🔎 Live Entity &amp; Flight Inspector</h4>
        <div id="we-inspector">Click any aircraft, military jet, hazard, satellite, or quake on the 3D globe — or search any city/callsign above.</div>
      </div>
      <div class="card">
        <h4>📡 Active Contacts (<span id="we-cnt">0</span>)</h4>
        <div id="we-list" style="max-height:360px; overflow-y:auto;"></div>
      </div>
    </aside>
  </div>
<script>
(function(){
  const LAND = [
    [[-166,60],[-156,71],[-125,70],[-95,69],[-78,55],[-55,52],[-70,42],[-80,25],[-97,26],[-88,16],[-78,8],[-92,15],[-110,24],[-124,42],[-138,59],[-166,60]],
    [[-52,60],[-22,70],[-25,82],[-62,80],[-53,66],[-52,60]],
    [[-78,9],[-62,10],[-49,0],[-35,-6],[-41,-22],[-58,-38],[-68,-55],[-74,-44],[-71,-18],[-81,-5],[-78,9]],
    [[-9,37],[-5,48],[9,55],[24,57],[24,71],[68,72],[120,73],[178,66],[157,51],[135,44],[122,31],[109,13],[103,2],[80,15],[67,25],[50,30],[44,13],[32,31],[14,45],[4,43],[-9,37]],
    [[-17,15],[-10,31],[10,37],[32,31],[43,12],[51,12],[40,-16],[25,-34],[15,-26],[9,4],[-15,11],[-17,15]],
    [[114,-22],[130,-12],[143,-11],[153,-27],[145,-39],[122,-34],[114,-22]],
    [[130,31],[141,38],[145,44],[136,37],[130,31]]
  ];
  const COLORS = { flights:"#38bdf8", mil_flights:"#f43f5e", quakes:"#ef4444", hazards:"#fb923c", satellites:"#a78bfa", weather:"#10b981" };
  const S = { lat:-27.37, lon:-55.90, rotLat:-27.37, rotLon:-55.90, zoom:1.0, drag:false, lx:0, ly:0, data:{}, pts:[] };
  const cvs = document.getElementById("we-globe");

  function vec(lat, lon) {
    const p=lat*Math.PI/180, l=lon*Math.PI/180, p0=S.rotLat*Math.PI/180, l0=S.rotLon*Math.PI/180, dl=l-l0;
    return { x:Math.cos(p)*Math.sin(dl), y:Math.cos(p0)*Math.sin(p)-Math.sin(p0)*Math.cos(p)*Math.cos(dl), z:Math.sin(p0)*Math.sin(p)+Math.cos(p0)*Math.cos(p)*Math.cos(dl) };
  }
  function invProj(mx, my, cx, cy, r) {
    const x=(mx-cx)/r, y=(cy-my)/r, rho=Math.hypot(x, y);
    if (rho > 1) return null;
    const c=Math.asin(rho), p0=S.rotLat*Math.PI/180, l0=S.rotLon*Math.PI/180;
    if (rho < 1e-6) return { lat:S.rotLat, lon:S.rotLon };
    const lat=Math.asin(Math.cos(c)*Math.sin(p0) + (y*Math.sin(c)*Math.cos(p0))/rho);
    const lon=l0 + Math.atan2(x*Math.sin(c), rho*Math.cos(p0)*Math.cos(c) - y*Math.sin(p0)*Math.sin(c));
    return { lat: +(lat*180/Math.PI).toFixed(3), lon: +((((lon*180/Math.PI)+540)%360)-180).toFixed(3) };
  }
  function draw() {
    const rect=cvs.getBoundingClientRect(), w=Math.max(300, Math.floor(rect.width)), h=Math.max(260, Math.floor(rect.height));
    const dpr=Math.min(2, window.devicePixelRatio||1);
    if (cvs.width!==Math.floor(w*dpr) || cvs.height!==Math.floor(h*dpr)) { cvs.width=Math.floor(w*dpr); cvs.height=Math.floor(h*dpr); }
    const ctx=cvs.getContext("2d"); ctx.save(); ctx.scale(dpr, dpr); ctx.clearRect(0,0,w,h);
    const cx=w/2, cy=h/2, r=Math.min(w,h)*0.42*S.zoom;
    const og=ctx.createRadialGradient(cx-r*0.25,cy-r*0.25,r*0.1,cx,cy,r);
    og.addColorStop(0,"#153d68"); og.addColorStop(0.6,"#0b223d"); og.addColorStop(1,"#040d1a");
    ctx.beginPath(); ctx.arc(cx,cy,r,0,Math.PI*2); ctx.fillStyle=og; ctx.fill();
    ctx.strokeStyle="rgba(56,189,248,0.65)"; ctx.lineWidth=1.4; ctx.stroke();
    ctx.save(); ctx.beginPath(); ctx.arc(cx,cy,r,0,Math.PI*2); ctx.clip();
    ctx.fillStyle="#16423d"; ctx.strokeStyle="rgba(52,211,153,0.55)"; ctx.lineWidth=1.0;
    LAND.forEach(poly => {
      ctx.beginPath(); let ok=false;
      poly.forEach(([lo,la]) => {
        const v=vec(la,lo); if (v.z>=0) { const px=cx+r*v.x, py=cy-r*v.y; if (!ok) { ctx.moveTo(px,py); ok=true; } else ctx.lineTo(px,py); }
      });
      if (ok) { ctx.closePath(); ctx.fill(); ctx.stroke(); }
    });
    ctx.restore();
    const fv=vec(S.lat, S.lon);
    if (fv.z>=0) { ctx.strokeStyle="#38bdf8"; ctx.lineWidth=1.8; ctx.beginPath(); ctx.arc(cx+r*fv.x, cy-r*fv.y, 7, 0, Math.PI*2); ctx.stroke(); }
    S.pts=[];
    Object.keys(COLORS).forEach(lid => {
      const cb=document.getElementById("ly-"+lid); if (cb && !cb.checked) return;
      (S.data[lid]||[]).forEach(it => {
        if (it.lat==null || it.lon==null) return;
        const v=vec(Number(it.lat), Number(it.lon)); if (v.z<0) return;
        const px=cx+r*v.x, py=cy-r*v.y, rad=(lid==="quakes"?6:4.5);
        ctx.beginPath(); ctx.arc(px,py,rad,0,Math.PI*2); ctx.fillStyle=COLORS[lid]; ctx.fill();
        S.pts.push({ x:px, y:py, r:rad+6, it, lid });
      });
    });
    ctx.restore();
  }
  function esc(s){ return String(s||"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }
  async function inspectItem(it, lid) {
    const box=document.getElementById("we-inspector");
    if (lid==="flights" || lid==="mil_flights") {
      box.innerHTML = `<b>✈️ ${esc(it.title)}</b> (${esc(it.aircraft_type||"ICAO")} · ${esc(it.hex||"")})<br>Alt: ${esc(it.alt_ft)} ft · Speed: ${esc(it.speed_kt)} kt · HDG: ${esc(it.heading_deg)}° · Squawk: ${esc(it.squawk||"—")}<div style="margin-top:6px;color:#38bdf8;">⏳ Enriching live route, airline &amp; aircraft DB...</div>`;
      try {
        const q = encodeURIComponent(it.hex || it.callsign || it.title) + (it.callsign ? ("?callsign=" + encodeURIComponent(it.callsign)) : "");
        const r = await fetch("/api/world/flight/" + q);
        const d = await r.json();
        const rt = d.route ? `<div class="route-box"><b>${esc(d.route.origin_iata||"?")}</b><span>✈️ ➔</span><b>${esc(d.route.dest_iata||"?")}</b></div><div style="font-size:0.71rem;opacity:0.85;">${esc(d.route.origin_city)} → ${esc(d.route.dest_city)}</div>` : "";
        const ph = d.photo_url ? `<img class="ac-photo" src="${esc(d.photo_url)}" alt="Aircraft photo">` : "";
        box.innerHTML = `<b>${it.military?"🛩️":"✈️"} ${esc(d.callsign||it.title)}</b> · <code>${esc(d.hex||it.hex)}</code><br>${d.airline?("<b>Airline:</b> "+esc(d.airline)+"<br>"):""}${d.aircraft_model?("<b>Aircraft:</b> "+esc(d.aircraft_model)+"<br>"):""}${d.owner?("<b>Owner:</b> "+esc(d.owner)+(d.country?" ("+esc(d.country)+")":"")+"<br>"):""}<b>Reg:</b> ${esc(d.registration||it.registration||"—")} · <b>Alt:</b> ${esc(it.alt_ft)} ft · <b>Speed:</b> ${esc(it.speed_kt)} kt${rt}${ph}`;
      } catch(e) { box.innerHTML += `<div style="color:#f87171;">Enrichment failed: ${esc(e)}</div>`; }
      return;
    }
    box.innerHTML = `<b>${esc(it.title)}</b> <span class="pill">${esc(lid)}</span><br><pre style="white-space:pre-wrap;font-size:0.71rem;margin:6px 0 0 0;">${esc(JSON.stringify(it, null, 2))}</pre>`;
  }
  async function syncFeeds(force) {
    const st=document.getElementById("we-status"), rad=Number(document.getElementById("we-radius").value||300);
    document.getElementById("we-coord").textContent = `${S.lat.toFixed(2)}, ${S.lon.toFixed(2)}`;
    st.textContent = "⏳ Scanning...";
    const active = Object.keys(COLORS).filter(k => document.getElementById("ly-"+k)?.checked);
    await Promise.all(active.map(async lid => {
      try {
        const u = `/api/world/feed/${lid}?lat=${S.lat}&lon=${S.lon}&radius_km=${rad}&limit=45&force_refresh=${force?1:0}`;
        const d = await (await fetch(u)).json();
        S.data[lid] = d.ok ? (d.items||[]) : [];
      } catch(_) { S.data[lid] = []; }
    }));
    const list=document.getElementById("we-list"); list.innerHTML="";
    let total=0;
    active.forEach(lid => (S.data[lid]||[]).slice(0,12).forEach(it => {
      total++;
      const b=document.createElement("button"); b.className="item-btn";
      b.textContent = `[${lid}] ${it.title}` + (it.distance_km!=null ? ` (${it.distance_km} km)` : "");
      b.onclick = () => { if (it.lat!=null) { S.rotLat=Number(it.lat); S.rotLon=Number(it.lon); draw(); } inspectItem(it, lid); };
      list.appendChild(b);
    }));
    document.getElementById("we-cnt").textContent = String(total);
    st.textContent = `Live (${total} contacts)`;
    draw();
  }
  window.syncFeeds = syncFeeds;
  window.runGlobalSearch = async function() {
    const q = (document.getElementById("we-search").value||"").trim();
    if (!q) return;
    document.getElementById("we-status").textContent = "🔎 Searching...";
    const d = await (await fetch("/api/world/search?q=" + encodeURIComponent(q))).json();
    if (d.flight && d.flight.live) {
      S.lat=S.rotLat=d.flight.live.lat; S.lon=S.rotLon=d.flight.live.lon;
      await syncFeeds(false);
      inspectItem(d.flight.live, d.flight.live.military ? "mil_flights" : "flights");
      return;
    }
    if (d.places && d.places.length) {
      S.lat=S.rotLat=d.places[0].lat; S.lon=S.rotLon=d.places[0].lon;
      document.getElementById("we-inspector").innerHTML = `<b>📍 Flew to ${esc(d.places[0].name)}, ${esc(d.places[0].country)}</b><br>Scanning live flights, weather, quakes &amp; hazards...`;
      await syncFeeds(true);
    } else {
      document.getElementById("we-status").textContent = "No match";
    }
  };
  cvs.addEventListener("mousedown", e => { S.drag=true; S.lx=e.clientX; S.ly=e.clientY; });
  window.addEventListener("mouseup", () => { S.drag=false; });
  window.addEventListener("mousemove", e => {
    if (!S.drag) return;
    S.rotLon = ((S.rotLon - (e.clientX-S.lx)*0.45/S.zoom + 540)%360)-180;
    S.rotLat = Math.max(-82, Math.min(82, S.rotLat + (e.clientY-S.ly)*0.45/S.zoom));
    S.lx=e.clientX; S.ly=e.clientY; draw();
  });
  cvs.addEventListener("wheel", e => { e.preventDefault(); S.zoom=Math.max(0.75, Math.min(2.4, S.zoom+(e.deltaY<0?0.14:-0.14))); draw(); }, { passive:false });
  cvs.addEventListener("click", e => {
    const rect=cvs.getBoundingClientRect(), mx=e.clientX-rect.left, my=e.clientY-rect.top;
    if (e.shiftKey) {
      const ll = invProj(mx, my, rect.width/2, rect.height/2, Math.min(rect.width,rect.height)*0.42*S.zoom);
      if (ll) { S.lat=ll.lat; S.lon=ll.lon; syncFeeds(true); }
      return;
    }
    for (let i=S.pts.length-1; i>=0; i--) {
      const p=S.pts[i];
      if ((mx-p.x)**2 + (my-p.y)**2 <= p.r*p.r) { inspectItem(p.it, p.lid); return; }
    }
  });
  window.addEventListener("resize", draw);
  draw();
  syncFeeds(false);
})();
</script>
</body>
</html>
"""


def _parse_float(raw: str) -> Optional[float]:
    try:
        return float(raw) if raw not in ("", None) else None
    except ValueError:
        return None


def _build_standalone_handler(wf: avs_wf.WorldFeedsManager) -> type:
    class _WorldEyeHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A002
            return

        def _send(self, raw: bytes, ctype: str, code: int = 200) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _json(self, obj: Dict[str, Any], code: int = 200) -> None:
            self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", code)

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path, qs = parsed.path, urllib.parse.parse_qs(parsed.query)
            if path in ("/", "/worldeye"):
                self._send(WORLD_EYE_V2_HTML.encode("utf-8"), "text/html; charset=utf-8", 200)
            elif path == "/health":
                self._json({"ok": True, "module": "WorldEye", "version": WORLD_EYE_VERSION, "mode": "standalone"})
            elif path == "/api/world/layers":
                self._json({"ok": True, "offline": False, "layers": wf.list_layers(), "credits": wf.list_credits()})
            elif path == "/api/world/credits":
                self._json({"ok": True, "credits": wf.list_credits()})
            elif path == "/api/world/search":
                self._json(wf.search_global((qs.get("q") or [""])[0]))
            elif path.startswith("/api/world/flight/"):
                ident = urllib.parse.unquote(path[len("/api/world/flight/"):])
                self._json(wf.enrich_flight(ident, callsign=(qs.get("callsign") or [""])[0]))
            elif path.startswith("/api/world/feed/"):
                layer = path[len("/api/world/feed/"):].strip("/")
                self._json(wf.fetch_layer(
                    layer,
                    lat=_parse_float((qs.get("lat") or [""])[0]),
                    lon=_parse_float((qs.get("lon") or [""])[0]),
                    radius_km=float((qs.get("radius_km") or ["250"])[0] or 250),
                    query=(qs.get("query") or [""])[0],
                    limit=int((qs.get("limit") or ["40"])[0] or 40),
                    force_refresh=(qs.get("force_refresh") or ["0"])[0] in ("1", "true", "True"),
                ))
            else:
                self._json({"ok": False, "error": f"Unknown path: {path}"}, 404)

    return _WorldEyeHandler


def run_standalone_world_eye(host: str = "127.0.0.1", port: int = 8091, open_browser: bool = False) -> None:
    wf = avs_wf.WorldFeedsManager()
    srv = ThreadingHTTPServer((host, int(port)), _build_standalone_handler(wf))
    url = f"http://{host}:{srv.server_address[1]}/worldeye"
    print(f"[WORLD EYE v{WORLD_EYE_VERSION}] Standalone OSINT & Aviation Radar online at {url} (Ctrl+C to stop)", flush=True)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


def main() -> int:
    ap = argparse.ArgumentParser(description=f"World Eye v{WORLD_EYE_VERSION} Standalone OSINT & Aviation Radar")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ns = ap.parse_args()
    if ns.self_test:
        assert "<canvas" in WORLD_EYE_V2_HTML and WORLD_EYE_VERSION == "2.0.0"
        assert avs_wf.run_self_test() == "WORLD_FEEDS_SELFTEST_OK"
        print(f"WORLD_EYE_STANDALONE_SELFTEST_OK (v{WORLD_EYE_VERSION})")
        return 0
    run_standalone_world_eye(host=ns.host, port=ns.port, open_browser=ns.open)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

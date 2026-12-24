"""
fieldkit/world_feeds.py — World Eye v2.0.0 Modular Keyless Public OSINT & Aviation Radar Engine.
100% Python Standard Library · NASA/JPL Power-of-10 Compliant · 0% Idle CPU (strictly on-demand TTL cache).

Public, Zero-API-Key Data Feeds:
  - `quakes`      : USGS Earthquake Hazards GeoJSON (past 24h)
  - `satellites`  : CelesTrak Active Stations GP JSON (ISS, Tiangong, etc.)
  - `flights`     : adsb.fi Open ADS-B v3 (with v2 fallback) within radius of lat/lon
  - `mil_flights` : adsb.fi Global Public Military Transponder Feed (/api/v2/mil)
  - `hazards`     : NASA EONET v3 Global Open Natural Hazards (wildfires, storms, volcanoes, floods)
  - `events`      : GDELT Project 2.0 Global News Doc API
  - `weather`     : Open-Meteo Live Current Weather + Geocoding Search
  - On-Click Flight Enrichment: adsb.fi (/v2/hex, /v2/callsign) + adsbdb.com (route/airline/photo) + hexdb.io
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

WORLD_EYE_VERSION = "2.0.0"
MAX_CACHE_ENTRIES = 128
MAX_LIMIT = 120
MAX_RADIUS_KM = 5000.0
MIN_RADIUS_KM = 10.0

FEED_CREDITS: List[Dict[str, str]] = [
    {"id": "usgs", "name": "USGS Earthquake Hazards Program", "layer": "quakes", "url": "https://earthquake.usgs.gov/", "license": "Public Domain (US Government)"},
    {"id": "celestrak", "name": "CelesTrak (Dr. T.S. Kelso)", "layer": "satellites", "url": "https://celestrak.org/", "license": "Public Orbital Data (Credit CelesTrak)"},
    {"id": "adsbfi", "name": "adsb.fi Open ADS-B Network", "layer": "flights", "url": "https://adsb.fi/", "license": "Open Public ADS-B Telemetry"},
    {"id": "adsbdb", "name": "adsbdb.com & hexdb.io Aviation DB", "layer": "flights", "url": "https://www.adsbdb.com/", "license": "Public Open Aviation Metadata"},
    {"id": "eonet", "name": "NASA EONET v3 Natural Events", "layer": "hazards", "url": "https://eonet.gsfc.nasa.gov/", "license": "Public Domain (NASA Earth Observatory)"},
    {"id": "gdelt", "name": "GDELT Project 2.0", "layer": "events", "url": "https://www.gdeltproject.org/", "license": "Open Global Event & News Index"},
    {"id": "openmeteo", "name": "Open-Meteo Weather & Geocoding", "layer": "weather", "url": "https://open-meteo.com/", "license": "CC BY 4.0 (Non-Commercial Free Tier)"},
]

LAYER_SPECS: Dict[str, Dict[str, Any]] = {
    "quakes": {"id": "quakes", "name": "Earthquakes (USGS 24h)", "icon": "🌋", "color": "#ef4444", "ttl_sec": 300, "source": "USGS"},
    "satellites": {"id": "satellites", "name": "Orbital Stations (CelesTrak)", "icon": "🛰️", "color": "#a78bfa", "ttl_sec": 300, "source": "CelesTrak"},
    "flights": {"id": "flights", "name": "Live Aircraft (adsb.fi v3)", "icon": "✈️", "color": "#38bdf8", "ttl_sec": 60, "source": "adsb.fi"},
    "mil_flights": {"id": "mil_flights", "name": "Global Military Radar (adsb.fi)", "icon": "🛩️", "color": "#f43f5e", "ttl_sec": 90, "source": "adsb.fi"},
    "hazards": {"id": "hazards", "name": "Global Hazards (NASA EONET)", "icon": "🔥", "color": "#fb923c", "ttl_sec": 600, "source": "NASA EONET"},
    "events": {"id": "events", "name": "World News Events (GDELT 2.0)", "icon": "📰", "color": "#f59e0b", "ttl_sec": 300, "source": "GDELT Project"},
    "weather": {"id": "weather", "name": "Live Weather (Open-Meteo)", "icon": "🌦️", "color": "#10b981", "ttl_sec": 600, "source": "Open-Meteo"},
}


def clamp_lat(val: Optional[float]) -> Optional[float]:
    if val is None:
        return None
    return max(-90.0, min(90.0, float(val)))


def clamp_lon(val: Optional[float]) -> Optional[float]:
    if val is None:
        return None
    return max(-180.0, min(180.0, float(val)))


def clamp_radius(val: float) -> float:
    return max(MIN_RADIUS_KM, min(MAX_RADIUS_KM, float(val or 250.0)))


def clamp_limit(val: int) -> int:
    return max(1, min(MAX_LIMIT, int(val or 40)))


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def _default_get_json(url: str, timeout: float = 12.0) -> Dict[str, Any]:
    from fieldkit import project_meta as _pm
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": f"Fieldkit-WorldEye/{WORLD_EYE_VERSION} (+https://github.com/{_pm.get_github_repo()})",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(4 * 1024 * 1024).decode("utf-8", errors="replace")
            return {"ok": True, "status": int(getattr(resp, "status", 200)), "data": json.loads(raw)}
    except Exception as exc:
        return {"ok": False, "status": 0, "error": str(exc), "data": None}


def _parse_aircraft_row(ac: Dict[str, Any], ref_lat: Optional[float], ref_lon: Optional[float], is_mil: bool = False) -> Optional[Dict[str, Any]]:
    alat, alon = ac.get("lat"), ac.get("lon")
    if alat is None or alon is None:
        return None
    hex_id = str(ac.get("hex") or "").strip().lower()
    callsign = str(ac.get("flight") or ac.get("r") or hex_id or "AIRCRAFT").strip()
    dist = round(haversine_km(ref_lat, ref_lon, float(alat), float(alon)), 1) if (ref_lat is not None and ref_lon is not None) else None
    alt_raw = ac.get("alt_baro") if ac.get("alt_baro") is not None else ac.get("alt_geom")
    on_ground = str(alt_raw).lower() == "ground"
    alt_ft = 0 if on_ground else alt_raw
    return {
        "id": hex_id or callsign,
        "hex": hex_id,
        "type": "mil_flight" if is_mil else "flight",
        "title": callsign,
        "callsign": str(ac.get("flight") or "").strip(),
        "registration": str(ac.get("r") or "").strip(),
        "aircraft_type": str(ac.get("t") or "").strip(),
        "description": str(ac.get("desc") or "").strip(),
        "lat": float(alat),
        "lon": float(alon),
        "alt_ft": alt_ft,
        "on_ground": on_ground,
        "speed_kt": ac.get("gs"),
        "heading_deg": ac.get("track"),
        "vertical_rate_fpm": ac.get("baro_rate") if ac.get("baro_rate") is not None else ac.get("geom_rate"),
        "squawk": str(ac.get("squawk") or "").strip(),
        "category": str(ac.get("category") or "").strip(),
        "emergency": str(ac.get("emergency") or "none").strip(),
        "military": bool(is_mil or (int(ac.get("dbFlags") or 0) & 1)),
        "distance_km": dist,
    }


def _extract_eonet_coords(ev: Dict[str, Any]) -> Optional[tuple[float, float]]:
    geoms = ev.get("geometry") or []
    if not isinstance(geoms, list) or not geoms:
        return None
    latest = geoms[-1] if isinstance(geoms[-1], dict) else {}
    coords = latest.get("coordinates")
    if isinstance(coords, list) and len(coords) >= 2 and isinstance(coords[0], (int, float)):
        return float(coords[1]), float(coords[0])
    if isinstance(coords, list) and coords and isinstance(coords[0], list) and coords[0]:
        pt = coords[0][0] if isinstance(coords[0][0], list) else coords[0]
        if isinstance(pt, list) and len(pt) >= 2 and isinstance(pt[0], (int, float)):
            return float(pt[1]), float(pt[0])
    return None


class WorldFeedsManager:
    """0%-idle-CPU, TTL-cached, Power-of-10 bounded manager for World Eye v2.0.0."""

    def __init__(
        self,
        *,
        http_get_json: Optional[Callable[[str, float], Dict[str, Any]]] = None,
        offline_getter: Optional[Callable[[], bool]] = None,
        offline_mode_provider: Optional[Callable[[], bool]] = None,
    ) -> None:
        self._get_json = http_get_json or _default_get_json
        self._offline_getter = offline_mode_provider or offline_getter or (lambda: False)
        self._lock = threading.RLock()
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _is_offline(self) -> bool:
        try:
            return bool(self._offline_getter())
        except Exception:
            return False

    def _cache_get(self, key: str, ttl_sec: float) -> Optional[Dict[str, Any]]:
        now = time.time()
        with self._lock:
            hit = self._cache.get(key)
            if hit and (now - float(hit.get("ts") or 0.0)) < ttl_sec:
                out = dict(hit["payload"])
                out["cached"] = True
                return out
        return None

    def _cache_put(self, key: str, payload: Dict[str, Any]) -> None:
        with self._lock:
            if len(self._cache) >= MAX_CACHE_ENTRIES and key not in self._cache:
                oldest = min(self._cache.items(), key=lambda kv: float(kv[1].get("ts") or 0.0))[0]
                self._cache.pop(oldest, None)
            self._cache[key] = {"ts": time.time(), "payload": dict(payload)}

    def list_layers(self) -> List[Dict[str, Any]]:
        return [dict(v) for v in LAYER_SPECS.values()]

    def list_credits(self) -> List[Dict[str, str]]:
        return [dict(c) for c in FEED_CREDITS]

    def clear_cache(self) -> None:
        with self._lock:
            self._cache.clear()

    def fetch_layer(
        self,
        layer: str,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        radius_km: float = 250.0,
        query: str = "",
        limit: int = 40,
        force_refresh: bool = False,
    ) -> Dict[str, Any]:
        lid = str(layer or "").strip().lower()
        spec = LAYER_SPECS.get(lid)
        if not spec:
            return {"ok": False, "layer": lid, "items": [], "error": f"Unknown World Eye layer '{layer}'."}
        clat, clon = clamp_lat(lat), clamp_lon(lon)
        crad, clim = clamp_radius(radius_km), clamp_limit(limit)
        cache_key = f"layer:{lid}:{round(clat or 0, 2)}:{round(clon or 0, 2)}:{int(crad)}:{str(query or '').strip().lower()[:60]}:{clim}"
        if self._is_offline():
            with self._lock:
                stale = self._cache.get(cache_key)
            if stale and isinstance(stale.get("payload"), dict):
                out_off = dict(stale["payload"])
                out_off["cached"] = True
                out_off["offline_fallback"] = True
                return out_off
            return {"ok": False, "layer": lid, "offline": True, "items": [], "error": "Offline Mode is ON — disable Offline Mode to fetch live OSINT feeds."}

        if not force_refresh:
            cached = self._cache_get(cache_key, float(spec["ttl_sec"]))
            if cached is not None:
                return cached

        dispatch = {
            "quakes": lambda: self._fetch_quakes(lat=clat, lon=clon, radius_km=crad, limit=clim),
            "satellites": lambda: self._fetch_satellites(limit=clim),
            "flights": lambda: self._fetch_flights(lat=clat, lon=clon, radius_km=crad, limit=clim),
            "mil_flights": lambda: self._fetch_mil_flights(lat=clat, lon=clon, limit=clim),
            "hazards": lambda: self._fetch_hazards(lat=clat, lon=clon, limit=clim),
            "events": lambda: self._fetch_events(query=query, limit=clim),
            "weather": lambda: self._fetch_weather(lat=clat, lon=clon),
        }
        payload = dispatch[lid]()
        payload["cached"] = False
        payload["fetched_at"] = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
        if payload.get("ok"):
            self._cache_put(cache_key, payload)
        return payload

    def _fetch_quakes(self, *, lat: Optional[float], lon: Optional[float], radius_km: float, limit: int) -> Dict[str, Any]:
        url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
        r = self._get_json(url, 12.0)
        if not r.get("ok") or not isinstance(r.get("data"), dict):
            return {"ok": False, "layer": "quakes", "source": "USGS", "items": [], "error": r.get("error") or "USGS feed unavailable."}
        items: List[Dict[str, Any]] = []
        for feat in (r["data"].get("features") or [])[:400]:
            props = feat.get("properties") or {}
            coords = (feat.get("geometry") or {}).get("coordinates") or []
            if len(coords) < 2:
                continue
            qlon, qlat = float(coords[0]), float(coords[1])
            qdepth = float(coords[2]) if len(coords) > 2 and coords[2] is not None else 0.0
            dist = haversine_km(lat, lon, qlat, qlon) if (lat is not None and lon is not None) else None
            if dist is not None and radius_km > 0 and dist > max(radius_km, 1500.0):
                continue
            items.append({
                "id": str(feat.get("id") or f"eq_{len(items)}"),
                "type": "quake",
                "title": str(props.get("title") or "Earthquake"),
                "place": str(props.get("place") or ""),
                "mag": float(props.get("mag") or 0.0),
                "depth_km": round(qdepth, 1),
                "lat": qlat,
                "lon": qlon,
                "distance_km": round(dist, 1) if dist is not None else None,
                "time_ms": props.get("time"),
                "url": str(props.get("url") or ""),
            })
        items.sort(key=lambda x: (-float(x.get("mag") or 0.0), float(x.get("distance_km") or 99999.0)))
        return {"ok": True, "layer": "quakes", "source": "USGS", "count": len(items[:limit]), "items": items[:limit]}

    def _fetch_satellites(self, *, limit: int) -> Dict[str, Any]:
        url = "https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=json"
        r = self._get_json(url, 12.0)
        if not r.get("ok") or not isinstance(r.get("data"), list):
            return {"ok": False, "layer": "satellites", "source": "CelesTrak", "items": [], "error": r.get("error") or "CelesTrak feed unavailable."}
        items: List[Dict[str, Any]] = []
        now_s = time.time()
        for sat in r["data"][:limit]:
            name = str(sat.get("OBJECT_NAME") or "SAT").strip()
            norad = str(sat.get("NORAD_CAT_ID") or "")
            incl = float(sat.get("INCLINATION") or 51.6)
            raan = float(sat.get("RA_OF_ASC_NODE") or 0.0)
            mm = float(sat.get("MEAN_MOTION") or 15.5)
            phase = ((now_s / 86400.0) * mm * 360.0 + float(sat.get("MEAN_ANOMALY") or 0.0)) % 360.0
            est_lat = round(incl * math.sin(math.radians(phase)), 3)
            est_lon = round(((raan + phase - (now_s / 240.0)) % 360.0) - 180.0, 3)
            items.append({
                "id": norad or name,
                "type": "satellite",
                "title": name,
                "norad_id": norad,
                "lat": max(-89.0, min(89.0, est_lat)),
                "lon": max(-180.0, min(180.0, est_lon)),
                "inclination_deg": round(incl, 2),
                "orbits_per_day": round(mm, 2),
                "epoch": str(sat.get("EPOCH") or ""),
            })
        return {"ok": True, "layer": "satellites", "source": "CelesTrak", "count": len(items), "items": items}

    def _fetch_flights(self, *, lat: Optional[float], lon: Optional[float], radius_km: float, limit: int) -> Dict[str, Any]:
        if lat is None or lon is None:
            return {"ok": False, "layer": "flights", "source": "adsb.fi", "items": [], "error": "Flights layer requires lat & lon coordinates."}
        nm = max(5, min(250, int(round(radius_km / 1.852))))
        r = self._get_json(f"https://opendata.adsb.fi/api/v3/lat/{lat:.4f}/lon/{lon:.4f}/dist/{nm}", 12.0)
        if not r.get("ok") or not isinstance(r.get("data"), dict):
            r = self._get_json(f"https://opendata.adsb.fi/api/v2/lat/{lat:.4f}/lon/{lon:.4f}/dist/{nm}", 12.0)
        if not r.get("ok") or not isinstance(r.get("data"), dict):
            return {"ok": False, "layer": "flights", "source": "adsb.fi", "items": [], "error": r.get("error") or "adsb.fi feed unavailable."}
        ac_list = (r["data"].get("aircraft") or r["data"].get("ac") or [])[:500]
        items = [row for ac in ac_list if (row := _parse_aircraft_row(ac, lat, lon, is_mil=False)) is not None]
        items.sort(key=lambda x: float(x.get("distance_km") if x.get("distance_km") is not None else 99999.0))
        return {"ok": True, "layer": "flights", "source": "adsb.fi v3", "count": len(items[:limit]), "items": items[:limit]}

    def _fetch_mil_flights(self, *, lat: Optional[float], lon: Optional[float], limit: int) -> Dict[str, Any]:
        r = self._get_json("https://opendata.adsb.fi/api/v2/mil", 12.0)
        if not r.get("ok") or not isinstance(r.get("data"), dict):
            return {"ok": False, "layer": "mil_flights", "source": "adsb.fi", "items": [], "error": r.get("error") or "adsb.fi military feed unavailable."}
        ac_list = (r["data"].get("ac") or r["data"].get("aircraft") or [])[:400]
        items = [row for ac in ac_list if (row := _parse_aircraft_row(ac, lat, lon, is_mil=True)) is not None]
        if lat is not None and lon is not None:
            items.sort(key=lambda x: float(x.get("distance_km") if x.get("distance_km") is not None else 99999.0))
        return {"ok": True, "layer": "mil_flights", "source": "adsb.fi Military", "count": len(items[:limit]), "items": items[:limit]}

    def _fetch_hazards(self, *, lat: Optional[float], lon: Optional[float], limit: int) -> Dict[str, Any]:
        url = f"https://eonet.gsfc.nasa.gov/api/v3/events?status=open&limit={min(limit, 80)}"
        r = self._get_json(url, 12.0)
        if not r.get("ok") or not isinstance(r.get("data"), dict):
            return {"ok": False, "layer": "hazards", "source": "NASA EONET", "items": [], "error": r.get("error") or "NASA EONET unavailable."}
        items: List[Dict[str, Any]] = []
        for ev in (r["data"].get("events") or [])[:limit]:
            coords = _extract_eonet_coords(ev)
            if coords is None:
                continue
            hlat, hlon = coords
            cats = [str(c.get("title") or "") for c in (ev.get("categories") or []) if isinstance(c, dict)]
            dist = round(haversine_km(lat, lon, hlat, hlon), 1) if (lat is not None and lon is not None) else None
            geoms = ev.get("geometry") or []
            last_date = str(geoms[-1].get("date") or "") if (isinstance(geoms, list) and geoms and isinstance(geoms[-1], dict)) else ""
            items.append({
                "id": str(ev.get("id") or f"eonet_{len(items)}"),
                "type": "hazard",
                "title": str(ev.get("title") or "Natural Hazard")[:160],
                "category": cats[0] if cats else "Hazard",
                "lat": hlat,
                "lon": hlon,
                "distance_km": dist,
                "date": last_date,
                "url": str(ev.get("link") or ""),
            })
        return {"ok": True, "layer": "hazards", "source": "NASA EONET v3", "count": len(items), "items": items}

    def _fetch_events(self, *, query: str, limit: int) -> Dict[str, Any]:
        q = urllib.parse.quote(str(query or "world OR breaking OR weather OR technology").strip()[:120])
        url = f"https://api.gdeltproject.org/api/v2/doc/doc?query={q}&mode=ArtList&maxrecords={min(limit, 30)}&format=json"
        r = self._get_json(url, 12.0)
        if not r.get("ok") or not isinstance(r.get("data"), dict):
            return {"ok": False, "layer": "events", "source": "GDELT Project", "items": [], "error": r.get("error") or "GDELT feed unavailable."}
        items: List[Dict[str, Any]] = []
        for idx, a in enumerate((r["data"].get("articles") or [])[:limit]):
            items.append({
                "id": f"gdelt_{idx}",
                "type": "event",
                "title": str(a.get("title") or "Global Event").strip()[:180],
                "domain": str(a.get("domain") or ""),
                "country": str(a.get("sourcecountry") or ""),
                "language": str(a.get("language") or ""),
                "seendate": str(a.get("seendate") or ""),
                "url": str(a.get("url") or ""),
            })
        return {"ok": True, "layer": "events", "source": "GDELT Project 2.0", "count": len(items), "items": items}

    def _fetch_weather(self, *, lat: Optional[float], lon: Optional[float]) -> Dict[str, Any]:
        if lat is None or lon is None:
            return {"ok": False, "layer": "weather", "source": "Open-Meteo", "items": [], "error": "Weather layer requires lat & lon coordinates."}
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat:.4f}&longitude={lon:.4f}&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code&timezone=auto"
        r = self._get_json(url, 10.0)
        if not r.get("ok") or not isinstance(r.get("data"), dict):
            return {"ok": False, "layer": "weather", "source": "Open-Meteo", "items": [], "error": r.get("error") or "Open-Meteo unavailable."}
        cur = r["data"].get("current") or {}
        item = {
            "id": f"wx_{lat:.2f}_{lon:.2f}",
            "type": "weather",
            "title": f"{cur.get('temperature_2m', '?')}°C · Wind {cur.get('wind_speed_10m', '?')} km/h",
            "lat": float(lat),
            "lon": float(lon),
            "temp_c": cur.get("temperature_2m"),
            "humidity_pct": cur.get("relative_humidity_2m"),
            "wind_kmh": cur.get("wind_speed_10m"),
            "weather_code": cur.get("weather_code"),
        }
        return {"ok": True, "layer": "weather", "source": "Open-Meteo", "count": 1, "items": [item]}

    def _merge_adsbdb_info(self, out: Dict[str, Any], hex_c: str, callsign: str) -> None:
        if hex_c:
            r_ac = self._get_json(f"https://api.adsbdb.com/v0/aircraft/{hex_c}", 8.0)
            ac_d = ((r_ac.get("data") or {}).get("response") or {}).get("aircraft") if r_ac.get("ok") and isinstance(r_ac.get("data"), dict) else None
            if isinstance(ac_d, dict):
                out["aircraft_model"] = str(ac_d.get("type") or out.get("aircraft_model") or "")
                out["manufacturer"] = str(ac_d.get("manufacturer") or "")
                out["registration"] = str(ac_d.get("registration") or out.get("registration") or "")
                out["owner"] = str(ac_d.get("registered_owner") or "")
                out["country"] = str(ac_d.get("registered_owner_country_name") or "")
                out["photo_url"] = str(ac_d.get("url_photo") or "")
                out["sources"].append("adsbdb.com")
        if callsign:
            r_rt = self._get_json(f"https://api.adsbdb.com/v0/callsign/{urllib.parse.quote(callsign)}", 8.0)
            rt_d = ((r_rt.get("data") or {}).get("response") or {}).get("flightroute") if r_rt.get("ok") and isinstance(r_rt.get("data"), dict) else None
            if isinstance(rt_d, dict):
                al = rt_d.get("airline") or {}
                orig = rt_d.get("origin") or {}
                dest = rt_d.get("destination") or {}
                out["airline"] = str(al.get("name") or out.get("airline") or "")
                if orig or dest:
                    out["route"] = {
                        "origin_iata": str(orig.get("iata_code") or orig.get("icao_code") or ""),
                        "origin_name": str(orig.get("name") or ""),
                        "origin_city": str(orig.get("municipality") or ""),
                        "dest_iata": str(dest.get("iata_code") or dest.get("icao_code") or ""),
                        "dest_name": str(dest.get("name") or ""),
                        "dest_city": str(dest.get("municipality") or ""),
                    }
                if "adsbdb.com" not in out["sources"]:
                    out["sources"].append("adsbdb.com")

    def enrich_flight(self, ident: str, *, callsign: str = "") -> Dict[str, Any]:
        """On-click keyless flight enrichment (adsb.fi live state + adsbdb route/airline/photo + hexdb fallback)."""
        if self._is_offline():
            return {"ok": False, "offline": True, "error": "Offline Mode is ON."}
        clean_id = re.sub(r"[^A-Za-z0-9_-]", "", str(ident or "").strip()).upper()
        clean_cs = re.sub(r"[^A-Za-z0-9]", "", str(callsign or "").strip()).upper()
        if not clean_id and not clean_cs:
            return {"ok": False, "error": "Provide a 6-character Mode-S hex or flight callsign."}

        is_hex = bool(re.fullmatch(r"[0-9A-F]{6}", clean_id))
        hex_c = clean_id.lower() if is_hex else ""
        cs_c = clean_cs or ("" if is_hex else clean_id)
        ckey = f"enrich:{hex_c}:{cs_c}"
        cached = self._cache_get(ckey, 300.0)
        if cached is not None:
            return cached

        out: Dict[str, Any] = {
            "ok": True, "hex": hex_c, "callsign": cs_c, "registration": "", "aircraft_type": "",
            "aircraft_model": "", "manufacturer": "", "owner": "", "country": "", "airline": "",
            "route": None, "photo_url": "", "live": None, "sources": [],
        }
        live_url = f"https://opendata.adsb.fi/api/v2/hex/{hex_c}" if hex_c else f"https://opendata.adsb.fi/api/v2/callsign/{urllib.parse.quote(cs_c)}"
        r_live = self._get_json(live_url, 10.0)
        if r_live.get("ok") and isinstance(r_live.get("data"), dict):
            ac_arr = r_live["data"].get("ac") or r_live["data"].get("aircraft") or []
            if ac_arr and isinstance(ac_arr[0], dict):
                row = _parse_aircraft_row(ac_arr[0], None, None)
                if row:
                    out["live"] = row
                    hex_c = hex_c or row["hex"]
                    cs_c = cs_c or row["callsign"]
                    out["hex"], out["callsign"] = hex_c, cs_c
                    out["registration"] = row["registration"]
                    out["aircraft_type"] = row["aircraft_type"]
                    out["aircraft_model"] = row["description"]
                    out["sources"].append("adsb.fi")

        self._merge_adsbdb_info(out, hex_c, cs_c)

        if hex_c and (not out["aircraft_model"] or not out["owner"]):
            r_hx = self._get_json(f"https://hexdb.io/api/v1/aircraft/{hex_c}", 8.0)
            hx_d = r_hx.get("data") if r_hx.get("ok") and isinstance(r_hx.get("data"), dict) else None
            if hx_d and not hx_d.get("error"):
                out["aircraft_model"] = out["aircraft_model"] or str(hx_d.get("Type") or "")
                out["manufacturer"] = out["manufacturer"] or str(hx_d.get("Manufacturer") or "")
                out["registration"] = out["registration"] or str(hx_d.get("Registration") or "")
                out["owner"] = out["owner"] or str(hx_d.get("RegisteredOwners") or "")
                out["sources"].append("hexdb.io")

        self._cache_put(ckey, out)
        return out

    def search_global(self, query: str) -> Dict[str, Any]:
        """Searches globally for a city/place (Open-Meteo Geocoding) OR a live aircraft callsign/hex."""
        if self._is_offline():
            return {"ok": False, "offline": True, "places": [], "flight": None, "error": "Offline Mode is ON."}
        q = str(query or "").strip()[:80]
        if not q:
            return {"ok": False, "places": [], "flight": None, "error": "Enter a city name, flight callsign, or 6-char ICAO hex."}
        compact = re.sub(r"\s+", "", q).upper()
        flight_hit = None
        if re.fullmatch(r"[0-9A-F]{6}", compact) or re.fullmatch(r"[A-Z]{2,4}[0-9]{1,4}[A-Z]?", compact):
            cand = self.enrich_flight(compact)
            if cand.get("ok") and (cand.get("live") or cand.get("airline") or cand.get("aircraft_model")):
                flight_hit = cand

        places: List[Dict[str, Any]] = []
        gurl = "https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": q, "count": "6", "language": "en"})
        r_geo = self._get_json(gurl, 8.0)
        if r_geo.get("ok") and isinstance(r_geo.get("data"), dict):
            for res in (r_geo["data"].get("results") or [])[:6]:
                places.append({
                    "name": str(res.get("name") or ""),
                    "admin1": str(res.get("admin1") or ""),
                    "country": str(res.get("country") or ""),
                    "lat": float(res.get("latitude") or 0.0),
                    "lon": float(res.get("longitude") or 0.0),
                })
        return {"ok": True, "query": q, "places": places, "flight": flight_hit}

    def build_regional_briefing(
        self,
        *,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        radius_km: float = 250.0,
        layers: Optional[List[str]] = None,
        query: str = "",
    ) -> Dict[str, Any]:
        chosen = [str(x).lower() for x in (layers or ["quakes", "flights", "hazards", "weather", "events"]) if str(x).lower() in LAYER_SPECS]
        results: Dict[str, Any] = {}
        lines: List[str] = [f"World Eye v{WORLD_EYE_VERSION} OSINT Briefing (lat={lat}, lon={lon}, radius={int(clamp_radius(radius_km))} km)"]
        for lid in chosen[:7]:
            res = self.fetch_layer(lid, lat=lat, lon=lon, radius_km=radius_km, query=query, limit=15)
            results[lid] = res
            if res.get("ok"):
                top = [str(it.get("title") or "") for it in (res.get("items") or [])[:3]]
                lines.append(f"- {LAYER_SPECS[lid]['name']}: {res.get('count', 0)} item(s)" + (f" | Top: {'; '.join(top)}" if top else ""))
            else:
                lines.append(f"- {LAYER_SPECS[lid]['name']}: unavailable ({res.get('error', 'error')})")
        return {"ok": True, "version": WORLD_EYE_VERSION, "summary": "\n".join(lines), "layers": results, "credits": self.list_credits()}


def run_self_test() -> str:
    def _mock(url: str, timeout: float = 10.0) -> Dict[str, Any]:
        if "usgs.gov" in url:
            return {"ok": True, "data": {"features": [{"id": "eq1", "properties": {"title": "M 4.5 Test Quake", "mag": 4.5, "place": "Test"}, "geometry": {"coordinates": [-55.9, -27.4, 10.0]}}]}}
        if "celestrak.org" in url:
            return {"ok": True, "data": [{"OBJECT_NAME": "ISS (ZARYA)", "NORAD_CAT_ID": 25544, "INCLINATION": 51.6, "RA_OF_ASC_NODE": 120.0, "MEAN_MOTION": 15.5, "MEAN_ANOMALY": 45.0}]}
        if "adsb.fi/api/v3/lat/" in url:
            return {"ok": True, "data": {"aircraft": [{"hex": "a1b2c3", "flight": "ARG1234 ", "r": "LV-TEST", "t": "B738", "desc": "Boeing 737-800", "lat": -27.38, "lon": -55.95, "alt_baro": 32000, "gs": 440, "track": 185, "squawk": "2241"}]}}
        if "adsb.fi/api/v2/mil" in url:
            return {"ok": True, "data": {"ac": [{"hex": "ae0001", "flight": "RCH01 ", "r": "01-0001", "t": "C17", "lat": 38.9, "lon": -77.0, "alt_baro": 28000, "gs": 410, "track": 90}]}}
        if "adsb.fi/api/v2/hex/" in url:
            return {"ok": True, "data": {"ac": [{"hex": "a1b2c3", "flight": "ARG1234 ", "r": "LV-TEST", "t": "B738", "desc": "Boeing 737-800", "lat": -27.38, "lon": -55.95, "alt_baro": 32000, "gs": 440, "track": 185}]}}
        if "adsbdb.com/v0/aircraft/" in url:
            return {"ok": True, "data": {"response": {"aircraft": {"type": "Boeing 737-800", "manufacturer": "Boeing", "registration": "LV-TEST", "registered_owner": "Aerolineas Argentinas", "registered_owner_country_name": "Argentina", "url_photo": "https://example.invalid/plane.jpg"}}}}
        if "adsbdb.com/v0/callsign/" in url:
            return {"ok": True, "data": {"response": {"flightroute": {"airline": {"name": "Aerolineas Argentinas"}, "origin": {"iata_code": "AEP", "name": "Aeroparque", "municipality": "Buenos Aires"}, "destination": {"iata_code": "PSS", "name": "Posadas", "municipality": "Posadas"}}}}}
        if "eonet.gsfc.nasa.gov" in url:
            return {"ok": True, "data": {"events": [{"id": "EONET_1", "title": "Test Wildfire", "categories": [{"title": "Wildfires"}], "geometry": [{"date": "2026-12-12T00:00:00Z", "coordinates": [-60.0, -25.0]}]}]}}
        if "geocoding-api.open-meteo.com" in url:
            return {"ok": True, "data": {"results": [{"name": "Tokyo", "country": "Japan", "latitude": 35.68, "longitude": 139.69}]}}
        if "open-meteo.com" in url:
            return {"ok": True, "data": {"current": {"temperature_2m": 28.5, "relative_humidity_2m": 62, "wind_speed_10m": 12.0, "weather_code": 1}}}
        return {"ok": True, "data": {"articles": [{"title": "Open Source AI Update", "domain": "example.org", "sourcecountry": "US"}]}}

    wf = WorldFeedsManager(http_get_json=_mock, offline_mode_provider=lambda: False)
    assert wf.fetch_layer("flights", lat=-27.4, lon=-55.9)["items"][0]["hex"] == "a1b2c3"
    assert wf.fetch_layer("mil_flights")["items"][0]["military"] is True
    assert wf.fetch_layer("hazards")["items"][0]["category"] == "Wildfires"
    enr = wf.enrich_flight("a1b2c3", callsign="ARG1234")
    assert enr["ok"] and enr["airline"] == "Aerolineas Argentinas" and enr["route"]["origin_iata"] == "AEP" and enr["route"]["dest_iata"] == "PSS"
    srch = wf.search_global("Tokyo")
    assert srch["ok"] and srch["places"][0]["name"] == "Tokyo"
    br = wf.build_regional_briefing(lat=-27.4, lon=-55.9)
    assert br["ok"] and "World Eye v2.0.0" in br["summary"]
    return "WORLD_FEEDS_SELFTEST_OK"

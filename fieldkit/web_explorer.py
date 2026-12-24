"""
fieldkit/web_explorer.py — Multi-Engine Web Search (Google, DuckDuckGo, Bing, Yahoo, Brave, Wikipedia),
AI Overview & SSRF-Safe Contained Mini-Browser Engine (v7.15 Lamppost).
"""
from __future__ import annotations

import html
import importlib.metadata
import re
from pathlib import Path
import urllib.parse
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None  # type: ignore[assignment]

from fieldkit import security as avs_security

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

DDGS = None
DDGS_IS_MODERN = False
DDGS_VERSION = ""
try:
    from ddgs import DDGS as _MODERN_DDGS
    DDGS = _MODERN_DDGS
    DDGS_IS_MODERN = True
    try:
        DDGS_VERSION = importlib.metadata.version("ddgs")
    except Exception:
        DDGS_VERSION = "installed"
except ImportError:
    try:
        from duckduckgo_search import DDGS as _LEGACY_DDGS
        DDGS = _LEGACY_DDGS
        DDGS_VERSION = "legacy-duckduckgo-search"
    except ImportError:
        DDGS = None

SUPPORTED_ENGINES = {
    "auto": {"label": "Auto (Best Multi-Engine)", "ddgs_backend": "auto"},
    "google": {"label": "Google", "ddgs_backend": "google"},
    "duckduckgo": {"label": "DuckDuckGo", "ddgs_backend": "duckduckgo"},
    "bing": {"label": "Bing", "ddgs_backend": "bing"},
    "yahoo": {"label": "Yahoo", "ddgs_backend": "yahoo"},
    "brave": {"label": "Brave Search", "ddgs_backend": "brave"},
    "wikipedia": {"label": "Wikipedia", "ddgs_backend": "wikipedia"},
}

UA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9,es;q=0.8",
}


def get_search_engine_status() -> Dict[str, Any]:
    return {
        "ddgs_installed": DDGS is not None,
        "ddgs_modern": DDGS_IS_MODERN,
        "ddgs_version": DDGS_VERSION or "not installed",
        "bs4_installed": BeautifulSoup is not None,
        "engines": [{"id": k, "label": v["label"]} for k, v in SUPPORTED_ENGINES.items()],
    }


def _extract_domain(url: str) -> str:
    try:
        host = urllib.parse.urlparse(url).netloc.lower()
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def _favicon_for(domain: str) -> str:
    # Manifesto Directives #1 & #2: never leak user search domains to third-party favicon trackers.
    _ = domain
    return ""


def _clean_redirect(href: str) -> str:
    u = (href or "").strip()
    if not u:
        return ""
    if u.startswith("//"):
        u = "https:" + u
    if "duckduckgo.com/l/?" in u or "uddg=" in u:
        try:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
            if "uddg" in qs and qs["uddg"]:
                return qs["uddg"][0]
        except Exception:
            pass
    if "r.search.yahoo.com" in u and "/RU=" in u:
        m = re.search(r"/RU=([^/]+)/", u)
        if m:
            try:
                return urllib.parse.unquote(m.group(1))
            except Exception:
                pass
    return u


def _normalize_results(raw_items: List[Dict[str, Any]], max_results: int = 10, mode: str = "web") -> List[Dict[str, Any]]:
    seen_urls = set()
    out: List[Dict[str, Any]] = []
    for it in raw_items:
        if not isinstance(it, dict):
            continue
        url = _clean_redirect(str(it.get("url") or it.get("href") or it.get("content") or it.get("link") or ""))
        title = re.sub(r"\s+", " ", str(it.get("title") or "")).strip()
        snippet = re.sub(r"\s+", " ", str(it.get("snippet") or it.get("body") or it.get("description") or "")).strip()
        thumb = str(it.get("thumbnail") or it.get("image") or "").strip()
        if not thumb and isinstance(it.get("images"), dict):
            thumb = str(it["images"].get("medium") or it["images"].get("small") or "")
        if not url or not re.match(r"^https?://", url, flags=re.IGNORECASE):
            continue
        norm_u = url.rstrip("/").lower()
        if norm_u in seen_urls:
            continue
        seen_urls.add(norm_u)
        dom = _extract_domain(url)
        out.append({
            "index": len(out) + 1,
            "title": title[:160] or dom or url[:80],
            "url": url,
            "domain": dom,
            "favicon": _favicon_for(dom),
            "snippet": snippet[:340],
            "thumbnail": thumb if thumb.startswith(("http://", "https://")) else "",
            "source": str(it.get("source") or it.get("publisher") or dom)[:60],
            "date": str(it.get("date") or it.get("published") or "")[:24],
            "duration": str(it.get("duration") or "")[:16],
            "mode": mode,
        })
        if len(out) >= max_results:
            break
    return out


def _search_searxng(searxng_url: str, query: str, mode: str, max_results: int) -> List[Dict[str, Any]]:
    base = (searxng_url or "").strip().rstrip("/")
    if not base:
        return []
    cat_map = {"web": "general", "news": "news", "images": "images", "videos": "videos"}
    r = requests.get(
        f"{base}/search",
        params={"q": query, "format": "json", "categories": cat_map.get(mode, "general")},
        headers=UA_HEADERS,
        timeout=10,
    )
    r.raise_for_status()
    items = (r.json() or {}).get("results") or []
    return [
        {
            "title": it.get("title"),
            "url": it.get("url"),
            "snippet": it.get("content"),
            "thumbnail": it.get("img_src") or it.get("thumbnail_src") or it.get("thumbnail"),
            "source": ", ".join(it.get("engines") or []) if isinstance(it.get("engines"), list) else "SearXNG",
            "date": it.get("publishedDate") or "",
        }
        for it in items[:max_results]
    ]


def _search_brave_api(api_key: str, query: str, mode: str, max_results: int) -> List[Dict[str, Any]]:
    key = (api_key or "").strip()
    if not key:
        return []
    ep = "news" if mode == "news" else ("images" if mode == "images" else ("videos" if mode == "videos" else "web"))
    r = requests.get(
        f"https://api.search.brave.com/res/v1/{ep}/search",
        params={"q": query, "count": min(20, max_results)},
        headers={"Accept": "application/json", "X-Subscription-Token": key},
        timeout=10,
    )
    r.raise_for_status()
    data = r.json() or {}
    if ep == "web":
        rows = ((data.get("web") or {}).get("results")) or []
    else:
        rows = data.get("results") or []
    out = []
    for it in rows[:max_results]:
        th = it.get("thumbnail")
        th_u = th.get("src") if isinstance(th, dict) else (str(th) if th else "")
        out.append({
            "title": it.get("title"),
            "url": it.get("url"),
            "snippet": it.get("description"),
            "thumbnail": th_u,
            "source": "Brave API",
            "date": it.get("age") or "",
        })
    return out


def _search_google_news_rss(query: str, max_results: int = 8) -> List[Dict[str, Any]]:
    url = f"https://news.google.com/rss/search?q={urllib.parse.quote(query)}&hl=en-US&gl=US&ceid=US:en"
    r = requests.get(url, headers={"User-Agent": "AetherVaultStudio/7.15"}, timeout=9)
    if r.status_code != 200 or not r.content:
        return []
    root = ET.fromstring(r.content)
    out = []
    for item in root.findall(".//item")[:max_results]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = (item.findtext("pubDate") or "").strip()[:16]
        src_el = item.find("source")
        src_name = (src_el.text or "").strip() if src_el is not None and src_el.text else ""
        desc = re.sub(r"<[^>]+>", " ", (item.findtext("description") or "")).strip()
        if title and link:
            out.append({"title": title, "url": link, "snippet": desc[:260], "source": src_name, "date": pub})
    return out


def _search_wikipedia_api(query: str, max_results: int = 6) -> List[Dict[str, Any]]:
    wk = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={"action": "query", "list": "search", "srsearch": query, "srlimit": max_results, "utf8": 1, "format": "json"},
        headers={"User-Agent": "AetherVaultStudio/7.15"},
        timeout=8,
    )
    if wk.status_code != 200:
        return []
    out = []
    for h in ((wk.json().get("query") or {}).get("search") or []):
        t = str(h.get("title") or "").strip()
        if t:
            out.append({
                "title": f"{t} — Wikipedia",
                "url": f"https://en.wikipedia.org/wiki/{urllib.parse.quote(t.replace(' ', '_'))}",
                "snippet": re.sub(r"<[^>]+>", "", h.get("snippet") or "").strip(),
                "source": "Wikipedia",
            })
    return out


def _scrape_html_fallback(query: str, engine: str, max_results: int = 8) -> List[Dict[str, Any]]:
    if BeautifulSoup is None:
        return []
    found: List[Dict[str, Any]] = []

    if engine in ("bing", "auto"):
        try:
            r = requests.get("https://www.bing.com/search", params={"q": query, "count": max_results}, headers=UA_HEADERS, timeout=9)
            if r.status_code == 200 and r.text:
                soup = BeautifulSoup(r.text, "html.parser")
                for li in soup.select("li.b_algo")[:max_results]:
                    a = li.select_one("h2 a")
                    p = li.select_one(".b_caption p") or li.select_one("p")
                    if a and a.get("href"):
                        found.append({"title": a.get_text(" ", strip=True), "url": a.get("href"), "snippet": p.get_text(" ", strip=True) if p else "", "source": "Bing"})
                if found:
                    return found
        except Exception:
            pass

    if engine in ("yahoo", "auto"):
        try:
            r = requests.get("https://search.yahoo.com/search", params={"p": query}, headers=UA_HEADERS, timeout=9)
            if r.status_code == 200 and r.text:
                soup = BeautifulSoup(r.text, "html.parser")
                for card in soup.select("div.algo")[:max_results]:
                    a = card.select_one("h3 a") or card.select_one("a")
                    p = card.select_one(".compText") or card.select_one("p")
                    if a and a.get("href"):
                        found.append({"title": a.get_text(" ", strip=True), "url": a.get("href"), "snippet": p.get_text(" ", strip=True) if p else "", "source": "Yahoo"})
                if found:
                    return found
        except Exception:
            pass

    for ep_url, is_lite in (("https://lite.duckduckgo.com/lite/", True), ("https://html.duckduckgo.com/html/", False)):
        try:
            r = requests.post(ep_url, data={"q": query}, headers={**UA_HEADERS, "Referer": ep_url, "Content-Type": "application/x-www-form-urlencoded"}, timeout=9)
            if r.status_code == 200 and r.text:
                soup = BeautifulSoup(r.text, "html.parser")
                if is_lite:
                    links = soup.select("a.result-link")
                    snips = soup.select("td.result-snippet")
                    for i, lk in enumerate(links[:max_results]):
                        sn = snips[i].get_text(" ", strip=True) if i < len(snips) else ""
                        found.append({"title": lk.get_text(" ", strip=True), "url": lk.get("href") or "", "snippet": sn, "source": "DuckDuckGo"})
                else:
                    for card in soup.select(".result__body")[:max_results]:
                        a = card.select_one("a.result__a")
                        sn = card.select_one(".result__snippet")
                        if a:
                            found.append({"title": a.get_text(" ", strip=True), "url": a.get("href") or "", "snippet": sn.get_text(" ", strip=True) if sn else "", "source": "DuckDuckGo"})
                if found:
                    return found
        except Exception:
            continue
    return found


def search_web_structured(
    query: str,
    max_results: int = 10,
    mode: str = "web",
    engine: str = "auto",
    offline_mode: bool = False,
    searxng_url: str = "",
    brave_api_key: str = "",
) -> Dict[str, Any]:
    """
    Multi-Engine Structured Web Search (Google, DuckDuckGo, Bing, Yahoo, Brave, Wikipedia, Auto + SearXNG/Brave API).
    Always returns honest diagnostics if an engine fails or rate-limits.
    """
    q = (query or "").strip()
    eng = (engine or "auto").strip().lower()
    if eng not in SUPPORTED_ENGINES:
        eng = "auto"
    m = (mode or "web").strip().lower()
    if m not in ("web", "news", "images", "videos"):
        m = "web"

    if not q:
        return {"ok": False, "query": q, "engine": eng, "mode": m, "results": [], "error": "Enter a search query first."}
    if offline_mode:
        return {"ok": False, "query": q, "engine": eng, "mode": m, "results": [], "error": "Offline Mode is ON — disable Offline Mode to search the web."}

    collected: List[Dict[str, Any]] = []
    errors_log: List[str] = []
    used_label = ""

    # 0. Optional BYOK Power Backends (SearXNG or Brave Search API)
    if searxng_url and eng in ("auto", "searxng"):
        try:
            sx = _search_searxng(searxng_url, q, m, max_results)
            if sx:
                collected.extend(sx)
                used_label = "SearXNG"
        except Exception as e:
            errors_log.append(f"SearXNG: {type(e).__name__}: {e}")

    if not collected and brave_api_key and eng in ("auto", "brave"):
        try:
            br = _search_brave_api(brave_api_key, q, m, max_results)
            if br:
                collected.extend(br)
                used_label = "Brave Search API"
        except Exception as e:
            errors_log.append(f"Brave API: {type(e).__name__}: {e}")

    # 1. Explicit Wikipedia fast path
    if not collected and eng == "wikipedia" and m == "web":
        try:
            wk = _search_wikipedia_api(q, max_results=max_results)
            if wk:
                collected.extend(wk)
                used_label = "Wikipedia API"
        except Exception as e:
            errors_log.append(f"Wikipedia: {e}")

    # 2. Modern `ddgs` Metasearch (supports google, duckduckgo, bing, yahoo, brave, wikipedia, auto!)
    if not collected and DDGS is not None:
        ddgs_backend = SUPPORTED_ENGINES[eng]["ddgs_backend"]
        try_backends = [ddgs_backend] if ddgs_backend == "auto" else [ddgs_backend, "auto"]
        for bk in try_backends:
            try:
                if DDGS_IS_MODERN:
                    client = DDGS(timeout=10)
                    if m == "news":
                        nb = bk if bk in ("auto", "bing", "duckduckgo", "yahoo") else "auto"
                        hits = list(client.news(q, max_results=max_results, backend=nb) or [])
                    elif m == "images":
                        ib = bk if bk in ("auto", "bing", "duckduckgo") else "auto"
                        hits = list(client.images(q, max_results=max_results, backend=ib) or [])
                    elif m == "videos":
                        hits = list(client.videos(q, max_results=max_results, backend="duckduckgo") or [])
                    else:
                        hits = list(client.text(q, max_results=max_results, backend=bk) or [])
                else:
                    with DDGS() as client:
                        if m == "news":
                            hits = list(client.news(q, max_results=max_results) or [])
                        elif m == "images":
                            hits = list(client.images(q, max_results=max_results) or [])
                        elif m == "videos":
                            hits = list(client.videos(q, max_results=max_results) or [])
                        else:
                            hits = list(client.text(q, max_results=max_results) or [])
                if hits:
                    collected.extend(hits)
                    used_label = f"DDGS ({SUPPORTED_ENGINES.get(bk, {}).get('label', bk)})"
                    if bk != ddgs_backend:
                        errors_log.append(f"'{eng}' rate-limited -> failed over cleanly to Auto")
                    break
            except Exception as e:
                errors_log.append(f"ddgs({bk}): {type(e).__name__}: {str(e)[:120]}")
    elif DDGS is None:
        errors_log.append("Python package 'ddgs' is not installed in .venv yet (install/upgrade 'ddgs' for Google/Bing/Yahoo/Brave/DDG).")

    # 3. Direct News RSS fallback for news mode
    if not collected and m == "news":
        try:
            gn = _search_google_news_rss(q, max_results=max_results)
            if gn:
                collected.extend(gn)
                used_label = "Google News RSS"
        except Exception as e:
            errors_log.append(f"News RSS: {e}")

    # 4. HTML multi-engine fallback (Bing / Yahoo / DuckDuckGo Lite)
    if not collected and m == "web":
        fb = _scrape_html_fallback(q, eng, max_results=max_results)
        if fb:
            collected.extend(fb)
            used_label = f"Direct HTML ({eng.title()})"

    # 5. Final Wikipedia API safety net
    if not collected and m == "web":
        try:
            wk = _search_wikipedia_api(q, max_results=min(6, max_results))
            if wk:
                collected.extend(wk)
                used_label = "Wikipedia Fallback"
        except Exception as e:
            errors_log.append(f"Wikipedia: {e}")

    results = _normalize_results(collected, max_results=max_results, mode=m)
    needs_ddgs_upgrade = (DDGS is None) or (not DDGS_IS_MODERN)
    return {
        "ok": True if results else False,
        "query": q,
        "mode": m,
        "engine_requested": eng,
        "engine": used_label or "Unavailable",
        "results": results,
        "count": len(results),
        "diagnostics": errors_log[:4],
        "needs_ddgs_upgrade": needs_ddgs_upgrade,
        "error": "" if results else (
            "No live search results returned. "
            + ("Click '⬆️ Upgrade ddgs' above to install the modern multi-engine search package, or switch engines!" if needs_ddgs_upgrade else "Try switching engines (Google / Bing / Yahoo / DuckDuckGo) or check your internet connection.")
        ),
    }


def build_extractive_overview(query: str, results: List[Dict[str, Any]]) -> str:
    if not results:
        return f"No live web results were returned for '{query}'."
    lines = [f"**Quick Web Summary for \"{query}\":**", ""]
    for r in results[:5]:
        sn = (r.get("snippet") or r.get("title") or "").strip()
        lines.append(f"- **{r.get('title', 'Result')}** [{r['index']}]: {sn[:220]}")
    lines.append("\n*Tip: Load a local GGUF model or Smart API key for full AI-synthesized overviews.*")
    return "\n".join(lines)


def fetch_clean_page_html(url: str, offline_mode: bool = False) -> Dict[str, Any]:
    """
    SSRF-protected clean interactive mini-browser renderer:
    - Hard-blocks localhost/private LAN/metadata targets via `fieldkit.security.is_safe_public_url()`
    - Strips scripts, trackers & ads while resolving relative links & images
    - Intercepts link clicks via postMessage so you can surf cleanly inside AVS even on X-Frame-Options sites!
    """
    if offline_mode:
        return {"ok": False, "error": "Offline Mode is ON."}
    u = (url or "").strip()
    if not u:
        return {"ok": False, "error": "URL is required."}
    if not re.match(r"^https?://", u, flags=re.IGNORECASE):
        u = "https://" + u

    safe_ok, safe_err = avs_security.is_safe_public_url(u)
    if not safe_ok:
        return {"ok": False, "url": u, "error": safe_err}

    try:
        r = requests.get(u, headers=UA_HEADERS, timeout=14, allow_redirects=True)
        final_url = str(r.url or u)
        safe_fin, safe_fin_err = avs_security.is_safe_public_url(final_url)
        if not safe_fin:
            return {"ok": False, "url": u, "error": safe_fin_err}
        ctype = (r.headers.get("Content-Type") or "").lower()
        if "pdf" in ctype:
            return {
                "ok": True, "url": u, "final_url": final_url, "title": final_url.rsplit("/", 1)[-1] or "PDF Document",
                "domain": _extract_domain(final_url), "is_pdf": True,
                "clean_html": f"<div style='padding:24px;color:#e5e7eb;font-family:system-ui;'><h3>📕 PDF Document</h3><p>{html.escape(final_url)}</p><p>Click <b>↗️ Default Browser</b> above to view this PDF.</p></div>",
                "plain_text": f"[PDF URL: {final_url}]",
            }
        raw_html = r.text or ""
        title = _extract_domain(final_url) or final_url
        plain_text = ""
        body_inner = ""

        extracted_media: List[Dict[str, str]] = []
        seen_media_urls = set()

        def _push_media(m_url: str, m_kind: str, m_title: str = ""):
            if not m_url:
                return
            abs_u = urllib.parse.urljoin(final_url, m_url.strip())
            if not abs_u.startswith(("http://", "https://")) or abs_u in seen_media_urls:
                return
            if any(skip in abs_u.lower() for skip in ("data:image", "1x1", "spacer.gif", "pixel.", "doubleclick", "google-analytics")):
                return
            seen_media_urls.add(abs_u)
            fname = urllib.parse.unquote(urllib.parse.urlparse(abs_u).path.rsplit("/", 1)[-1] or "")
            extracted_media.append({"url": abs_u, "kind": m_kind, "title": (m_title or fname or m_kind)[:90], "domain": _extract_domain(abs_u)})

        if BeautifulSoup is not None:
            soup = BeautifulSoup(raw_html, "html.parser")
            if soup.title and soup.title.string:
                title = re.sub(r"\s+", " ", soup.title.string).strip()[:140]
            for meta in soup.find_all("meta"):
                prop = (meta.get("property") or meta.get("name") or "").lower()
                if prop in ("og:image", "twitter:image", "og:video", "og:audio") and meta.get("content"):
                    _push_media(meta["content"], "video" if "video" in prop else ("audio" if "audio" in prop else "image"), title)
            for vtag in soup.find_all("video"):
                if vtag.get("src"): _push_media(vtag["src"], "video", vtag.get("title") or title)
                for src_t in vtag.find_all("source"):
                    if src_t.get("src"): _push_media(src_t["src"], "video", title)
            for atag in soup.find_all("audio"):
                if atag.get("src"): _push_media(atag["src"], "audio", atag.get("title") or title)
                for src_t in atag.find_all("source"):
                    if src_t.get("src"): _push_media(src_t["src"], "audio", title)
            for img_t in soup.find_all("img"):
                src_u = img_t.get("src") or img_t.get("data-src") or ""
                if src_u: _push_media(src_u, "image", img_t.get("alt") or "")
            for lk in soup.find_all("a", href=True):
                h_low = lk["href"].split("?", 1)[0].lower()
                if h_low.endswith((".mp4", ".webm", ".mov", ".mkv")): _push_media(lk["href"], "video", lk.get_text(" ", strip=True))
                elif h_low.endswith((".mp3", ".wav", ".ogg", ".flac", ".m4a")): _push_media(lk["href"], "audio", lk.get_text(" ", strip=True))
                elif h_low.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif")): _push_media(lk["href"], "image", lk.get_text(" ", strip=True))
            for bad in soup(["script", "style", "noscript", "iframe", "object", "embed", "svg", "canvas", "form", "nav", "footer", "aside"]):
                bad.decompose()
            for a in soup.find_all("a", href=True):
                abs_h = urllib.parse.urljoin(final_url, a["href"])
                if abs_h.startswith(("http://", "https://")):
                    a["href"] = abs_h
                    a["data-avs-href"] = abs_h
                else:
                    a["href"] = "#"
            for img in soup.find_all("img"):
                src = img.get("src") or img.get("data-src") or ""
                if src:
                    img["src"] = urllib.parse.urljoin(final_url, src)
                    img["loading"] = "lazy"
                    for attr in ("srcset", "sizes", "width", "height"):
                        img.attrs.pop(attr, None)
            main_el = soup.find("article") or soup.find("main") or soup.body or soup
            if main_el and len(main_el.get_text(" ", strip=True)) < 180 and soup.body:
                main_el = soup.body
            plain_text = re.sub(r"\s+", " ", main_el.get_text(" ", strip=True)).strip()
            body_inner = str(main_el)[:180000]
        else:
            plain_text = re.sub(r"<[^>]+>", " ", raw_html)
            plain_text = re.sub(r"\s+", " ", plain_text).strip()
            body_inner = f"<p>{html.escape(plain_text[:25000])}</p>"

        contained_doc = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><base href="{html.escape(final_url)}">
<style>
  :root {{ color-scheme: dark; }}
  body {{ margin:0; padding:18px 22px; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:#0b0e17; color:#e5e7eb; line-height:1.62; font-size:15px; word-wrap:break-word; }}
  a {{ color:#38bdf8; text-decoration:underline; cursor:pointer; }}
  a:hover {{ color:#a78bfa; }}
  img {{ max-width:100%; height:auto; border-radius:8px; margin:10px 0; }}
  h1,h2,h3,h4 {{ color:#fff; line-height:1.3; margin-top:1.1em; }}
  pre,code {{ background:#111626; color:#a7f3d0; padding:2px 6px; border-radius:6px; overflow-x:auto; }}
  pre {{ padding:12px; border:1px solid #26304a; }}
  blockquote {{ border-left:3px solid #7c3aed; margin:12px 0; padding:6px 14px; background:rgba(124,58,237,0.1); border-radius:0 8px 8px 0; }}
  table {{ border-collapse:collapse; width:100%; margin:12px 0; font-size:13.5px; }}
  th,td {{ border:1px solid #2b3248; padding:6px 9px; text-align:left; }}
  th {{ background:#141a2e; }}
</style>
</head><body>
<div style="font-size:12px;color:#94a3b8;margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid #232a3e;">
  🌐 <b>{html.escape(_extract_domain(final_url))}</b> • {html.escape(title)}
</div>
{body_inner}
<script>
document.addEventListener('click', function(e) {{
  var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
  if (!a) return;
  var href = a.getAttribute('data-avs-href') || a.href || '';
  if (href && /^https?:\\/\\//i.test(href)) {{
    e.preventDefault();
    window.parent.postMessage({{ type: 'avs_mini_nav', url: href }}, '*');
  }}
}});
</script>
</body></html>"""

        return {
            "ok": True,
            "url": u,
            "final_url": final_url,
            "title": title,
            "domain": _extract_domain(final_url),
            "clean_html": contained_doc,
            "plain_text": plain_text[:20000],
            "word_count": len(plain_text.split()),
            "media": extracted_media[:36],
        }
    except Exception as e:
        return {"ok": False, "url": u, "error": f"Could not load page: {type(e).__name__}: {e}"}
def fetch_page_summary_text(url: str, max_chars: int = 2200, offline_mode: bool = False) -> str:
    if offline_mode or not url:
        return ""
    ok_u, _ = avs_security.is_safe_public_url(url)
    if not ok_u:
        return ""
    try:
        r = requests.get(url, headers=UA_HEADERS, timeout=5.5, allow_redirects=True)
        if r.status_code != 200 or "html" not in (r.headers.get("Content-Type") or "").lower():
            return ""
        ok_f, _ = avs_security.is_safe_public_url(str(r.url or url))
        if not ok_f:
            return ""
        if BeautifulSoup is not None:
            soup = BeautifulSoup(r.text[:250000], "html.parser")
            for bad in soup(["script", "style", "noscript", "nav", "footer", "aside", "header", "form"]):
                bad.decompose()
            main_el = soup.find("article") or soup.find("main") or soup.body or soup
            txt = re.sub(r"\s+", " ", main_el.get_text(" ", strip=True)).strip()
        else:
            txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text[:120000])).strip()
        return txt[:max_chars]
    except Exception:
        return ""


def download_media_to_vault(url: str, dest_dir: Path, filename: str = "", offline_mode: bool = False, max_bytes: int = 100 * 1024 * 1024) -> Dict[str, Any]:
    if offline_mode:
        return {"ok": False, "error": "Offline Mode is ON."}
    raw_u = (url or "").strip()
    if not raw_u:
        return {"ok": False, "error": "Missing media URL."}
    if not re.match(r"^https?://", raw_u, flags=re.IGNORECASE):
        raw_u = "https://" + raw_u
    ok_u, err_u = avs_security.is_safe_public_url(raw_u)
    if not ok_u:
        return {"ok": False, "error": err_u}
    dest_dir.mkdir(parents=True, exist_ok=True)
    try:
        with requests.get(raw_u, headers=UA_HEADERS, timeout=25, stream=True, allow_redirects=True) as r:
            r.raise_for_status()
            final_u = str(r.url or raw_u)
            ok_f, err_f = avs_security.is_safe_public_url(final_u)
            if not ok_f:
                return {"ok": False, "error": err_f}
            ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            ext_map = {
                "image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif", "image/svg+xml": ".svg",
                "video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov",
                "audio/mpeg": ".mp3", "audio/wav": ".wav", "audio/ogg": ".ogg", "audio/mp4": ".m4a", "audio/flac": ".flac",
                "application/pdf": ".pdf",
            }
            url_name = urllib.parse.unquote(urllib.parse.urlparse(final_u).path.rsplit("/", 1)[-1] or "")
            base_name = re.sub(r"[^a-zA-Z0-9._\- ]+", "_", (filename or url_name or "media_download").strip()).strip(" ._")[:80] or "media_download"
            if "." not in base_name or len(Path(base_name).suffix) > 6:
                base_name += ext_map.get(ctype, ".bin")
            out_path = dest_dir / base_name
            if out_path.exists():
                stem, suf = out_path.stem, out_path.suffix
                idx = 1
                while (dest_dir / f"{stem}_{idx}{suf}").exists():
                    idx += 1
                out_path = dest_dir / f"{stem}_{idx}{suf}"
            total = 0
            chunks = []
            for ch in r.iter_content(chunk_size=65536):
                if not ch:
                    continue
                total += len(ch)
                if total > max_bytes:
                    return {"ok": False, "error": f"File exceeds {max_bytes // (1024*1024)} MB safety limit."}
                chunks.append(ch)
            out_path.write_bytes(b"".join(chunks))
        ext = out_path.suffix.lower()
        kind = "image" if ext in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".bmp", ".avif"} else (
            "video" if ext in {".mp4", ".webm", ".mov", ".mkv", ".m4v", ".avi"} else (
                "audio" if ext in {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".opus"} else "doc"
            )
        )
        return {
            "ok": True, "filename": out_path.name, "rel_path": out_path.name, "root_id": "downloaded_media",
            "abs_path": str(out_path.resolve()), "size": total, "kind": kind,
            "stream_url": f"/cloud/stream/downloaded_media/{urllib.parse.quote(out_path.name)}",
            "message": f"Saved '{out_path.name}' ({total:,} bytes) to Downloaded Media!",
        }
    except Exception as e:
        return {"ok": False, "error": f"Download failed: {type(e).__name__}: {e}"}
def fetch_proxied_page_html(url: str, offline_mode: bool = False) -> Dict[str, Any]:
    """
    SSRF-protected Live Mini-Browser Proxy Renderer:
    Fetches real styled web pages server-side (bypassing X-Frame-Options / frame-ancestors blocks
    that cause 'refused to connect' inside iframes), injects <base href> & a safe link/form
    navigation bridge via postMessage, and is rendered inside a locked sandbox WITHOUT allow-same-origin
    so external scripts run in an isolated opaque origin with zero access to AetherVault!
    """
    if offline_mode:
        return {"ok": False, "error": "Offline Mode is ON."}
    u = (url or "").strip()
    if not u:
        return {"ok": False, "error": "URL is required."}
    if not re.match(r"^https?://", u, flags=re.IGNORECASE):
        u = "https://" + u

    ok_u, err_u = avs_security.is_safe_public_url(u)
    if not ok_u:
        return {"ok": False, "url": u, "error": err_u}

    try:
        r = requests.get(u, headers=UA_HEADERS, timeout=14, allow_redirects=True)
        final_url = str(r.url or u)
        ok_f, err_f = avs_security.is_safe_public_url(final_url)
        if not ok_f:
            return {"ok": False, "url": u, "error": err_f}

        ctype = (r.headers.get("Content-Type") or "").lower()
        if "pdf" in ctype or "image/" in ctype or "video/" in ctype or "audio/" in ctype:
            if "image/" in ctype:
                body = f"<html><body style='margin:0;background:#0b0e17;display:flex;align-items:center;justify-content:center;min-height:100vh;'><img src='{html.escape(final_url)}' style='max-width:100%;max-height:100vh;'></body></html>"
            else:
                body = f"<html><body style='padding:24px;background:#0b0e17;color:#e5e7eb;font-family:system-ui;'><h3>Media / Document</h3><p>{html.escape(final_url)}</p><p>Click <b>Browser</b> above to open directly.</p></body></html>"
            return {"ok": True, "url": u, "final_url": final_url, "domain": _extract_domain(final_url), "html": body}

        raw_html = r.text or ""
        # Strip CSP meta tags that can block base/styles inside sandboxed iframe
        raw_html = re.sub(r'<meta[^>]+http-equiv=["\']?content-security-policy["\']?[^>]*>', "", raw_html, flags=re.IGNORECASE)
        raw_html = re.sub(r'<meta[^>]+http-equiv=["\']?x-frame-options["\']?[^>]*>', "", raw_html, flags=re.IGNORECASE)

        base_tag = f'<base href="{html.escape(final_url)}">'
        nav_bridge = """<script>
(function(){
  document.addEventListener('click', function(e){
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a) return;
    var h = a.href || '';
    if (h && /^https?:\\/\\//i.test(h)) {
      e.preventDefault();
      window.parent.postMessage({ type: 'avs_mini_nav', url: h }, '*');
    }
  }, true);
  document.addEventListener('submit', function(e){
    var f = e.target;
    if (!f || (f.method && f.method.toLowerCase() !== 'get')) return;
    try {
      var act = f.action || document.baseURI;
      var u = new URL(act, document.baseURI);
      var fd = new FormData(f);
      fd.forEach(function(v, k){ u.searchParams.set(k, String(v)); });
      if (/^https?:\\/\\//i.test(u.href)) {
        e.preventDefault();
        window.parent.postMessage({ type: 'avs_mini_nav', url: u.href }, '*');
      }
    } catch (err) {}
  }, true);
})();
</script>"""

        if re.search(r"<head[^>]*>", raw_html, flags=re.IGNORECASE):
            raw_html = re.sub(r"(<head[^>]*>)", r"\1" + base_tag, raw_html, count=1, flags=re.IGNORECASE)
        else:
            raw_html = f"<!DOCTYPE html><html><head><meta charset='utf-8'>{base_tag}</head><body>{raw_html}</body></html>"

        if "</body>" in raw_html.lower():
            raw_html = re.sub(r"</body>", nav_bridge + "</body>", raw_html, count=1, flags=re.IGNORECASE)
        else:
            raw_html += nav_bridge

        return {
            "ok": True,
            "url": u,
            "final_url": final_url,
            "domain": _extract_domain(final_url),
            "html": raw_html[:450000],
        }
    except Exception as e:
        return {"ok": False, "url": u, "error": f"Proxy load failed: {type(e).__name__}: {e}"}

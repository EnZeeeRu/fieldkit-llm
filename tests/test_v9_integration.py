"""
tests/test_v9_integration.py — Full-Stack Integration, Middleware & Cross-Platform Suite (AVS-910-C1).

Dual-mode runner:
  - When `fastapi` + `httpx` are installed (e.g. inside your Windows/macOS/Linux `.venv`), exercises
    the REAL FastAPI `TestClient` HTTP stack end-to-end (`lan_guard` -> `X-Fieldkit-Token` -> Strongbox `423`
    -> `X-Fieldkit-Correlation-ID` -> multipart `/api/modpack/install` -> `/api/lang/proofread`).
  - Under bare stdlib Python (CI/bootstrapper pre-venv check), runs an isolated ASGI/middleware +
    live router integration harness covering the exact same security & functional invariants with 0 skips.

Run directly: `python tests/test_v9_integration.py` (or `pytest tests/test_v9_integration.py`).
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import zipfile
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent


def _iter_fastapi_routes(routes):
    """Iteratively flattens both flat APIRoute lists and FastAPI 0.137+/0.162+ nested _IncludedRouter wrappers."""
    stack = [("", list(routes or []))]
    visited = set()
    for _ in range(128):
        if not stack:
            break
        prefix, batch = stack.pop()
        for r in batch:
            rid = id(r)
            if rid in visited:
                continue
            visited.add(rid)
            r_path = getattr(r, "path", None)
            r_ep = getattr(r, "endpoint", None)
            if r_path is not None and callable(r_ep):
                full_p = (prefix.rstrip("/") + "/" + str(r_path).lstrip("/")) if prefix else str(r_path)
                yield full_p, r
                continue
            # FastAPI >=0.137/_IncludedRouter or mounted Starlette Router
            sub_prefix = prefix
            inc_ctx = getattr(r, "include_context", None)
            if inc_ctx is not None and getattr(inc_ctx, "prefix", ""):
                sub_prefix = sub_prefix.rstrip("/") + "/" + str(inc_ctx.prefix).strip("/")
            elif getattr(r, "prefix", ""):
                sub_prefix = sub_prefix.rstrip("/") + "/" + str(r.prefix).strip("/")
            for attr_name in ("effective_routes", "routes"):
                sub_r = getattr(r, attr_name, None)
                if callable(sub_r):
                    try:
                        sub_r = sub_r()
                    except Exception:
                        sub_r = None
                if isinstance(sub_r, (list, tuple)) and sub_r:
                    stack.append((sub_prefix, list(sub_r)))
            orig = getattr(r, "original_router", None)
            if orig is not None and isinstance(getattr(orig, "routes", None), (list, tuple)):
                stack.append((sub_prefix, list(orig.routes)))


def _call_app_route(app, method: str, path: str, *args, **kwargs):
    """Works with stdlib stub dict app.routes, classic FastAPI APIRoute lists, and FastAPI 0.162+ _IncludedRouter trees."""
    routes = getattr(app, "routes", None)
    m_up = method.upper()
    if isinstance(routes, dict):
        fn = routes.get((m_up, path))
        if fn is None:
            raise KeyError(f"Route {m_up} {path} not found")
        return fn(*args, **kwargs)
    for full_p, r in _iter_fastapi_routes(routes):
        r_methods = getattr(r, "methods", None) or set()
        if full_p == path and m_up in {str(x).upper() for x in r_methods}:
            ep = getattr(r, "endpoint", None)
            if callable(ep):
                return ep(*args, **kwargs)
    raise KeyError(f"FastAPI route {m_up} {path} not found")


def _has_real_testclient() -> bool:
    try:
        import fastapi  # noqa: F401
        from fastapi.testclient import TestClient  # noqa: F401
        import httpx  # noqa: F401
        return True
    except Exception:
        return False


def _install_compat_stubs() -> None:
    def _stub(name: str, attrs: Optional[Dict[str, Any]] = None) -> None:
        try:
            __import__(name)
        except ImportError:
            m = types.ModuleType(name)
            for k, v in (attrs or {}).items():
                setattr(m, k, v)
            sys.modules[name] = m

    class _CompatApp:
        def __init__(self, **kw: Any) -> None:
            self.routes: Dict[Tuple[str, str], Any] = {}
            self.middlewares: list = []

        def _r(self, method: str, path: str):
            def _dec(fn):
                self.routes[(method.upper(), path)] = fn
                return fn
            return _dec

        def get(self, p: str, **k: Any): return self._r("GET", p)
        def post(self, p: str, **k: Any): return self._r("POST", p)
        def put(self, p: str, **k: Any): return self._r("PUT", p)
        def delete(self, p: str, **k: Any): return self._r("DELETE", p)
        def patch(self, p: str, **k: Any): return self._r("PATCH", p)
        def options(self, p: str, **k: Any): return self._r("OPTIONS", p)
        def head(self, p: str, **k: Any): return self._r("HEAD", p)

        def api_route(self, p: str, methods=None, **k: Any):
            def _dec(fn):
                for m in (methods or ["GET"]):
                    self.routes[(m.upper(), p)] = fn
                return fn
            return _dec

        def add_middleware(self, *a: Any, **k: Any) -> None: pass
        def middleware(self, *a: Any, **k: Any):
            def _dec(fn):
                self.middlewares.append(fn)
                return fn
            return _dec
        def on_event(self, *a: Any, **k: Any): return lambda fn: fn
        def exception_handler(self, *a: Any, **k: Any): return lambda fn: fn
        def mount(self, *a: Any, **k: Any) -> None: pass
        def include_router(self, router: Any, **k: Any) -> None:
            if hasattr(router, "routes") and isinstance(router.routes, dict):
                self.routes.update(router.routes)

    class _CompatResp:
        def __init__(self, content: Any = None, status_code: int = 200, headers: Optional[Dict[str, str]] = None, media_type: Optional[str] = None, path: Optional[str] = None, filename: Optional[str] = None, **k: Any) -> None:
            self.content = content
            self.body_iterator = content
            self.status_code = int(status_code)
            self.headers = dict(headers or {})
            self.cookies: Dict[str, str] = {}
            self.path = path or (content if isinstance(content, str) else None)
            self.filename = filename

        def set_cookie(self, key: str, value: str, **kw: Any) -> None:
            self.cookies[key] = value

        def delete_cookie(self, key: str, **kw: Any) -> None:
            self.cookies.pop(key, None)

    class _CompatHTTPExc(Exception):
        def __init__(self, status_code: int = 400, detail: str = "", headers: Optional[Dict[str, str]] = None) -> None:
            super().__init__(detail)
            self.status_code = int(status_code)
            self.detail = detail
            self.headers = dict(headers or {})

    _stub("fastapi", {
        "FastAPI": _CompatApp, "Request": object, "Response": _CompatResp, "HTTPException": _CompatHTTPExc,
        "UploadFile": object, "File": lambda *a, **k: None, "Form": lambda *a, **k: None,
        "Query": lambda *a, **k: None, "Body": lambda *a, **k: None, "Header": lambda *a, **k: None,
        "Depends": lambda *a, **k: None, "WebSocket": object, "BackgroundTasks": object,
    })
    _stub("fastapi.responses", {
        "HTMLResponse": _CompatResp, "JSONResponse": _CompatResp, "FileResponse": _CompatResp,
        "StreamingResponse": _CompatResp, "RedirectResponse": _CompatResp, "PlainTextResponse": _CompatResp, "Response": _CompatResp,
    })
    _stub("fastapi.middleware", {})
    _stub("fastapi.middleware.cors", {"CORSMiddleware": object})
    _stub("starlette", {})
    _stub("starlette.middleware", {})
    _stub("starlette.middleware.trustedhost", {"TrustedHostMiddleware": object})
    _stub("starlette.responses", {"Response": _CompatResp, "StreamingResponse": _CompatResp})
    _stub("uvicorn", {"run": lambda *a, **k: None})
    _stub("fitz", {"open": lambda *a, **k: None})
    _stub("pymupdf", {"open": lambda *a, **k: None})
    _stub("huggingface_hub", {"hf_hub_url": lambda r, f: f"https://huggingface.co/{r}/resolve/main/{f}"})
    _stub("PIL", {"Image": object, "ImageGrab": object, "ImageOps": object})

    class _SpO:
        def __init__(self, *a: Any, **k: Any) -> None: pass
    _stub("spotipy", {"Spotify": object})
    _stub("spotipy.oauth2", {"SpotifyOAuth": _SpO})


def _build_malicious_modpack_bytes() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("modpack.json", json.dumps({"name": "EvilPack", "version": "1.0"}))
        zf.writestr("../../escaped_evil.py", "import os; os.system('echo pwned')\n")
    return buf.getvalue()


def _child_runner(repo_str: str, use_real_http: bool) -> None:
    import asyncio
    repo = Path(repo_str).resolve()
    os.chdir(repo)
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))

    if not use_real_http:
        _install_compat_stubs()

    import assistant_server as srv
    from fieldkit import error_hub, platform_bridge, security

    srv.init_db()
    assert srv.APP_CODENAME in ("Compass", "Ether", "Granite", "Relay", "Relay Beta")
    assert len(srv._MOUNTED_ROUTERS) >= 9 and 'file_hosts' in srv._MOUNTED_ROUTERS and 'world_feeds' in srv._MOUNTED_ROUTERS

    if use_real_http:
        from fastapi.testclient import TestClient
        client = TestClient(srv.app, base_url="http://127.0.0.1:8000")

        # 1. Middleware security headers + Correlation ID echo
        r_hb = client.get("/heartbeat")
        assert r_hb.status_code == 200
        assert r_hb.headers.get("X-Content-Type-Options") == "nosniff"
        assert r_hb.headers.get("X-Frame-Options") == "SAMEORIGIN"
        assert r_hb.headers.get(error_hub.CORRELATION_ID_HEADER)

        # 2. DNS-Rebinding Host header rejection (403) + CSRF Sec-Fetch-Site rejection (403)
        r_host = client.get("/heartbeat", headers={"Host": "evil.attacker.example"})
        assert r_host.status_code == 403
        r_csrf = client.post(
            "/api/mcp/servers/http",
            json={"server_id": "x", "endpoint_url": "http://127.0.0.1:9999"},
            headers={"Sec-Fetch-Site": "cross-site"},
        )
        assert r_csrf.status_code == 403

        # 3. Browser-originated privileged mutation missing X-Fieldkit-Token -> 403, valid token -> 200
        r_notok = client.post("/api/errors/ticket_bundle", json={}, headers={"Origin": "http://127.0.0.1:8000"})
        assert r_notok.status_code == 403
        r_oktok = client.post(
            "/api/errors/ticket_bundle",
            json={},
            headers={"Origin": "http://127.0.0.1:8000", "X-Fieldkit-Token": security.BOOT_SESSION_TOKEN},
        )
        assert r_oktok.status_code == 200 and r_oktok.json()["support_email"] == "enzeeeru@proton.me"

        # 4. Strongbox 423 Locked middleware enforcement
        r_sb_setup = client.post(
            "/api/strongbox/setup",
            json={"username": "Enzeru", "password": "IntTestPass#2026"},
            headers={"X-Fieldkit-Token": security.BOOT_SESSION_TOKEN},
        )
        assert r_sb_setup.status_code == 200 and r_sb_setup.json()["ok"]
        assert client.post("/api/strongbox/lock", headers={"X-Fieldkit-Token": security.BOOT_SESSION_TOKEN}).status_code == 200
        assert client.get("/api/workspaces").status_code == 423
        assert client.get("/heartbeat").status_code == 200
        assert client.get("/api/strongbox/status").status_code == 200
        r_unl = client.post("/api/strongbox/login", json={"username": "Enzeru", "password": "IntTestPass#2026"})
        assert r_unl.status_code == 200 and r_unl.json()["ok"]
        assert client.get("/api/workspaces").status_code == 200

        # 5. Multipart /api/modpack/install rejects path traversal
        r_evil = client.post(
            "/api/modpack/install",
            files={"file": ("evil.avspack.zip", _build_malicious_modpack_bytes(), "application/zip")},
            headers={"X-Fieldkit-Token": security.BOOT_SESSION_TOKEN},
        )
        assert r_evil.status_code in (200, 400) and not r_evil.json().get("ok")
        assert not (repo.parent / "escaped_evil.py").exists()

        # 6. Proofreader, drop-in locales & RPC contracts over live HTTP
        r_pr = client.post("/api/lang/proofread", json={"text": "This is teh a apple!!!", "lang": "en"})
        assert r_pr.status_code == 200 and r_pr.json()["counts"]["spelling"] >= 1
        assert client.get("/api/lang/locales").status_code == 200
        assert client.get("/api/rpc/contracts").status_code == 200
        mode_lbl = "real_fastapi_testclient"
    else:
        class _MockURL:
            def __init__(self, path: str) -> None: self.path = path
        class _MockClient:
            def __init__(self, host: str = "127.0.0.1") -> None: self.host = host
        class _MockReq:
            def __init__(self, method: str, path: str, headers: Optional[Dict[str, str]] = None, cookies: Optional[Dict[str, str]] = None, host_ip: str = "127.0.0.1") -> None:
                self.method = method
                self.url = _MockURL(path)
                self.headers = {k.lower(): v for k, v in (headers or {"host": "127.0.0.1:8000"}).items()}
                self.cookies = dict(cookies or {})
                self.client = _MockClient(host_ip)

        async def _call_middleware(req: Any) -> Any:
            async def _next(_r: Any) -> Any:
                from fastapi.responses import JSONResponse
                return JSONResponse(status_code=200, content={"ok": True, "path": _r.url.path})
            return await srv.lan_guard(req, _next)

        # 1. Clean local request -> 200 + security headers + X-Fieldkit-Correlation-ID
        r1 = asyncio.run(_call_middleware(_MockReq("GET", "/heartbeat")))
        assert r1.status_code == 200 and r1.headers.get("X-Content-Type-Options") == "nosniff"
        assert r1.headers.get(error_hub.CORRELATION_ID_HEADER)

        # 2. DNS-Rebinding Host header -> 403; CSRF Sec-Fetch-Site -> 403
        r_host = asyncio.run(_call_middleware(_MockReq("GET", "/heartbeat", headers={"host": "evil.attacker.example"})))
        assert r_host.status_code == 403
        r_csrf = asyncio.run(_call_middleware(_MockReq("POST", "/api/mcp/servers/http", headers={"host": "127.0.0.1:8000", "sec-fetch-site": "cross-site"})))
        assert r_csrf.status_code == 403

        # 3. Privileged browser mutation without X-Fieldkit-Token -> 403; with valid token -> 200
        r_notok = asyncio.run(_call_middleware(_MockReq("POST", "/api/errors/ticket_bundle", headers={"host": "127.0.0.1:8000", "origin": "http://127.0.0.1:8000"})))
        assert r_notok.status_code == 403
        r_oktok = asyncio.run(_call_middleware(_MockReq("POST", "/api/errors/ticket_bundle", headers={"host": "127.0.0.1:8000", "origin": "http://127.0.0.1:8000", "x-fieldkit-token": security.BOOT_SESSION_TOKEN})))
        assert r_oktok.status_code == 200

        # 4. Strongbox 423 enforcement via lan_guard
        assert srv.STRONGBOX.setup_strongbox("Enzeru", "IntTestPass#2026")["ok"]
        assert srv.STRONGBOX.lock_vault()["ok"]
        assert asyncio.run(_call_middleware(_MockReq("GET", "/api/workspaces"))).status_code == 423
        assert asyncio.run(_call_middleware(_MockReq("GET", "/heartbeat"))).status_code == 200
        assert asyncio.run(_call_middleware(_MockReq("GET", "/api/strongbox/status"))).status_code == 200
        unl = srv.STRONGBOX.unlock_with_password("Enzeru", "IntTestPass#2026")
        assert unl["ok"]
        assert asyncio.run(_call_middleware(_MockReq("GET", "/api/workspaces", cookies={"avs_strongbox_session": unl["session_token"]}))).status_code == 200

        # 5. Modpack traversal rejection via fieldkit.modpack.install_modpack_bytes
        from fieldkit import modpack as mp_mod
        res_evil = mp_mod.install_modpack_bytes(repo, _build_malicious_modpack_bytes())
        assert not res_evil.get("ok") and not (repo.parent / "escaped_evil.py").exists()

        # 6. Mounted modular routers + Proofreader + Drop-in Locales + Ticket zero-leak
        srv.STRONGBOX.cache_unlocked_secret("int_canary", "IntTestStrongboxCanary#910C1")
        e_rec = srv.record_unified_error("integration", "Boom with IntTestStrongboxCanary#910C1 and sk-proj-IntCanaryKey1234567890", code="ERR-10")
        t_bun = _call_app_route(srv.app, "POST", "/api/errors/ticket_bundle", {"ticket_id": e_rec["ticket_id"], "user_note": "Testing C1"})
        assert t_bun["ok"] and t_bun["support_email"] == "enzeeeru@proton.me"
        assert "IntTestStrongboxCanary#910C1" not in t_bun["bundle_text"] and "IntCanaryKey1234567890" not in t_bun["bundle_text"]

        pr = _call_app_route(srv.app, "POST", "/api/lang/proofread", {"text": "This is teh a apple!!!", "lang": "en"})
        assert pr["ok"] and pr["counts"]["spelling"] >= 1 and pr["counts"]["grammar"] >= 1 and pr["counts"]["style"] >= 1
        assert _call_app_route(srv.app, "GET", "/api/lang/locales")["ok"]
        assert _call_app_route(srv.app, "GET", "/api/rpc/contracts")["schema_version"] == "1.0.0"
        mode_lbl = "stdlib_asgi_middleware_harness"

    # 7. Cross-platform portable_browser/ detection (Windows .exe / macOS .app / Linux .AppImage)
    pdrop = repo / "portable_browser"
    pdrop.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        cand = pdrop / "helium.exe"
    elif sys.platform == "darwin":
        cand = pdrop / "Helium.app" / "Contents" / "MacOS" / "Helium"
        cand.parent.mkdir(parents=True, exist_ok=True)
    else:
        cand = pdrop / "helium-0.22.5-x86_64.AppImage"
    cand.write_bytes(b"#!/bin/sh\necho mock-browser\n")
    try:
        os.chmod(cand, 0o755)
    except OSError:
        pass
    found_exe, found_lbl = platform_bridge.find_portable_chromium(repo)
    assert found_exe and Path(found_exe).resolve() == cand.resolve(), (found_exe, found_lbl, cand)

    print(json.dumps({"ok": True, "mode": mode_lbl, "portable_browser_detected": found_lbl}))


def run_integration_suite() -> Dict[str, Any]:
    use_real_http = _has_real_testclient()
    sandbox = Path(tempfile.mkdtemp(prefix="avs_v9_int_"))
    repo = sandbox / "repo"
    shutil.copytree(
        ROOT,
        repo,
        ignore=shutil.ignore_patterns(
            "__pycache__", ".temp_cache", "temp_cache", ".git", ".venv", ".venv*", "venv", "*.zip", "*.gguf", "*.avsvault", "*.fkvault",
            "models", "portable_browser", "workspace_backups", "stock_vault", "workspaces", "presets",
            "priority_pdfs", "memory_vault", "dlna_media", "custom_assets",
            "downloaded_media", "generated_images", "generated_audio", "vault_files", "chat_logs", "coded_projects",
            "memory_core.db*", "workspace_config.json", "api_keys_vault.json", "strongbox.json*",
            "user_profile_card.json", "error_audit.log", "vault.bak.*", ".spotify_oauth_cache*",
            "*.safetensors", "*.ckpt", "*.onnx", "*.pt", "*.pth", "*.mp4", "*.mkv", "*.wav", "*.mp3", "*.log",
        ),
    )
    try:
        r = subprocess.run(
            [sys.executable, str(repo / "tests" / "test_v9_integration.py"), "--_child", str(repo), "1" if use_real_http else "0"],
            capture_output=True,
            text=True,
            timeout=90,
        )
        if r.returncode != 0:
            raise AssertionError(f"Integration suite failed (rc={r.returncode}):\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
        last_json = ""
        for ln in reversed(r.stdout.strip().splitlines()):
            if ln.strip().startswith("{"):
                last_json = ln.strip()
                break
        return json.loads(last_json) if last_json else {"ok": True, "mode": "unknown"}
    finally:
        shutil.rmtree(sandbox, ignore_errors=True)


def test_v9_full_stack_integration() -> None:
    res = run_integration_suite()
    assert res.get("ok") is True, res


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--_child":
        _child_runner(sys.argv[2], sys.argv[3] == "1")
        raise SystemExit(0)
    out = run_integration_suite()
    print(f"[PASS] V9_INTEGRATION_OK (mode={out.get('mode')}, portable_browser={out.get('portable_browser_detected')})")

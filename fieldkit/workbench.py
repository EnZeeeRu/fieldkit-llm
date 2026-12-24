"""
fieldkit/workbench.py — Isolated, killable subprocess Python & Polyglot Workbench + dynamic `vault` RPC shims.
Supports Python (`vault.py` + `toolbox`), Node/JS (`vault.mjs`), and Bash/PowerShell/Ruby/PHP/Lua/Perl
via `FIELDKIT_RPC_URL` + `FIELDKIT_WORKBENCH_TOKEN` with Safe Auto gating and REPL-style last-expression capture.
"""
import ast
import json
import os
import re
import shutil
import sys
import time
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

from fieldkit import kernel

SAFE_AUTO_BLOCKED_PATTERNS = (
    (r"\b(?:os\.remove|os\.unlink|os\.rmdir|shutil\.rmtree|os\.system|subprocess\.)", "Destructive/shell calls are blocked in Safe Auto mode (switch Workbench Trust to Full PC to allow)."),
    (r"(?:vault|toolbox\.system)\.osworld\(\s*[\'\"](?:click|double_click|right_click|type|write|hotkey|key|press)[\'\"]", "Raw OSWorld mouse/keyboard control is blocked in Safe Auto mode."),
)

POLYGLOT_SAFE_AUTO_BLOCKED = (
    (r"\b(?:rm\s+-rf|del\s+/|format\s+[a-z]:|child_process|Remove-Item\s+.*-Recurse)\b", "Destructive shell/process commands are blocked in Safe Auto mode (switch Workbench Trust to Full PC to allow)."),
)

POLYGLOT_RUNNERS: Dict[str, tuple] = {
    "js": (".mjs", ["node"]),
    "javascript": (".mjs", ["node"]),
    "node": (".mjs", ["node"]),
    "mjs": (".mjs", ["node"]),
    "ts": (".ts", ["deno", "run", "--allow-net=127.0.0.1", "--allow-env=FIELDKIT_RPC_URL,FIELDKIT_WORKBENCH_TOKEN"]),
    "sh": (".sh", ["bash"]),
    "bash": (".sh", ["bash"]),
    "zsh": (".sh", ["zsh"]),
    "ps1": (".ps1", ["pwsh", "-NoProfile", "-File"]),
    "powershell": (".ps1", ["pwsh", "-NoProfile", "-File"]),
    "cmd": (".cmd", ["cmd.exe", "/c"]),
    "bat": (".cmd", ["cmd.exe", "/c"]),
    "rb": (".rb", ["ruby"]),
    "ruby": (".rb", ["ruby"]),
    "php": (".php", ["php"]),
    "lua": (".lua", ["lua"]),
    "pl": (".pl", ["perl"]),
    "perl": (".pl", ["perl"]),
}


def write_dynamic_vault_shim(temp_dir: Path, port: int = 8000, token: str = "") -> Path:
    """Writes a session-scoped `vault.py` RPC client into `.temp_cache` pointing to the active backend port."""
    tdir = Path(temp_dir)
    tdir.mkdir(parents=True, exist_ok=True)
    shim_path = tdir / "vault.py"
    shim_lines = [
        '"""Session-scoped Fieldkit LLM Workbench RPC shim (auto-generated)."""',
        "import json",
        "import urllib.request",
        "",
        f'_RPC_URL = "http://127.0.0.1:{int(port)}/workbench/rpc"',
        f"_TOKEN = {token!r}",
        "",
        "def _rpc(action: str, args: dict = None, timeout: float = 30.0):",
        "    payload = json.dumps({'action': action, 'args': args or {}}).encode('utf-8')",
        "    req = urllib.request.Request(_RPC_URL, data=payload, headers={'Content-Type': 'application/json', 'X-Workbench-Token': _TOKEN}, method='POST')",
        "    with urllib.request.urlopen(req, timeout=float(timeout)) as resp:",
        "        data = json.loads(resp.read().decode('utf-8', errors='replace'))",
        "    if not data.get('ok'):",
        "        raise RuntimeError(data.get('error') or f\"RPC '{action}' failed\")",
        "    return data.get('result')",
        "",
        "def _rpc_long(action: str, args: dict = None, timeout: float = 180.0):",
        "    return _rpc(action, args, timeout=timeout)",
        "",
        "def weather(location='', latitude=None, longitude=None): return _rpc('weather', {'location': location, 'latitude': latitude, 'longitude': longitude})",
        "def web(query='', engine='auto', max_results=6): return _rpc('web', {'query': query, 'engine': engine, 'max_results': max_results})",
        "def pc_info(): return _rpc('pc_info', {})",
        "def files(query=''): return _rpc('files', {'query': query})",
        "def spotify(action='current_track', query=''): return _rpc('spotify', {'action': action, 'query': query})",
        "def open_app(app=''): return _rpc('open_app', {'app': app})",
        "def osworld(action='list_windows', arg=''): return _rpc('osworld', {'action': action, 'arg': arg})",
        "def memory_save(category, fact): return _rpc('memory_save', {'category': category, 'fact': fact})",
        "def memory_list(): return _rpc('memory_list', {})",
        "def forget(target): return _rpc('memory_delete', {'target': target})",
        "def lore(keywords): return _rpc('lore', {'keywords': keywords})",
        "def profile(): return _rpc('profile', {})",
        "def write_file(path, content, append=False): return _rpc('write_file', {'path': path, 'content': content, 'append': append})",
        "def write_desktop(filename, content): return _rpc('write_file', {'path': f'Desktop/{filename}', 'content': content, 'append': False})",
        "def read_file(path): return _rpc('read_file', {'path': path})",
        "def browser(url='', private=False, search='', browser='auto'): return _rpc('browser', {'url': url, 'private': private, 'search': search, 'browser': browser})",
        "def run_cmd(command, shell='auto', timeout=30, elevate=False, cwd=''): return _rpc_long('run_cmd', {'command': command, 'shell': shell, 'timeout': timeout, 'elevate': bool(elevate), 'cwd': str(cwd or '')}, timeout=max(35.0, float(timeout or 30) + 15.0))",
        "def search_app(query, manager='auto'): return _rpc('search_app', {'query': query, 'manager': manager})",
        "def install_app(package, manager='auto', dry_run=False, elevate=False): return _rpc_long('install_app', {'package': package, 'manager': manager, 'dry_run': dry_run, 'elevate': bool(elevate)})",
        "def toggle(setting, value): return _rpc('toggle', {'setting': setting, 'value': value})",
        "def settings(): return _rpc('settings', {})",
        "def pip_list(): return _rpc('pip_list', {})",
        "def test_all(include_active=False): return _rpc_long('test_all', {'include_active': include_active})",
        "def test_step(tool_name): return _rpc_long('test_step', {'tool_name': tool_name})",
        "def generate_image(prompt, negative_prompt='', model='', lora='', steps=0, width=0, height=0): return _rpc_long('generate_image', {'prompt': prompt, 'negative_prompt': negative_prompt, 'model': model, 'lora': lora, 'steps': steps, 'width': width, 'height': height})",
        "def generate_music(prompt, duration=12, lyrics='', model=''): return _rpc_long('generate_music', {'prompt': prompt, 'duration': duration, 'lyrics': lyrics, 'model': model})",
        "def toggles(): return _rpc('settings', {})",
        "class _CoderRPC:",
        "    def __call__(self, action='list', project='', **kw): return _rpc('coder', {'action': str(action or 'list'), 'project': str(project or ''), **kw})",
        "    def create(self, project, files): return _rpc('coder', {'action': 'create_files', 'project': project, 'files': files})",
        "    def write(self, project, rel_path, content): return _rpc('coder', {'action': 'write_file', 'project': project, 'rel_path': rel_path, 'content': content})",
        "    def read(self, project, rel_path): return _rpc('coder', {'action': 'read_file', 'project': project, 'rel_path': rel_path})",
        "    def list(self, project=''): return _rpc('coder', {'action': 'list', 'project': project})",
        "    def test(self, project, entry='', test_code='', timeout=20.0): return _rpc('coder', {'action': 'test', 'project': project, 'entry': entry, 'test_code': test_code, 'timeout': timeout})",
        "    def run(self, project, entry='main.py', timeout=20.0): return _rpc('coder', {'action': 'test', 'project': project, 'entry': entry, 'timeout': timeout})",
        "    def pack_zip(self, project, zip_name=''): return _rpc('coder', {'action': 'pack_zip', 'project': project, 'zip_name': zip_name})",
        "    def remember(self, project, note, category='architecture'): return _rpc('coder', {'action': 'remember', 'project': project, 'content': note, 'entry': category})",
        "    def recall(self, project, query=''): return _rpc('coder', {'action': 'recall', 'project': project, 'entry': query})",
        "    def design_guide(self): return _rpc('coder', {'action': 'design_guide'})",
        "coder = _CoderRPC()",
        "def retrieve(ref_id, query='', offset=0, limit=3200): return _rpc('retrieve_ccr', {'ref_id': ref_id, 'query': query, 'offset': offset, 'limit': limit})",
        "def crusher_stats(): return _rpc('crusher_stats', {})",
        "def handoff(target_mode='assistant', reason=''): return _rpc('handoff', {'target_mode': target_mode, 'reason': reason})",
        "def models(): return _rpc('models', {})",
        "def load_model(name): return _rpc_long('load_model', {'name': name})",
        "def fs_tree(path='', depth=2): return _rpc('fs_tree', {'path': path, 'depth': depth})",
        "def cloud_roots(): return _rpc('cloud_roots', {})",
        "def cloud_hosts(): return _rpc('cloud_hosts', {})",
        "def cloud_share(path, host='auto', expire='24h', password='', guest=False): return _rpc_long('cloud_share', {'path': path, 'host': host, 'expire': expire, 'password': password, 'guest': guest})",
        "def cloud_drops(status='active'): return _rpc('cloud_drops', {'status': status})",
        "def cloud_browse(host, folder_id='', query=''): return _rpc('cloud_browse', {'host': host, 'folder_id': folder_id, 'query': query})",
        "def cloud_pull(host, item_id='', dest_root='vault_files', url=''): return _rpc_long('cloud_pull', {'host': host, 'item_id': item_id, 'dest_root': dest_root, 'url': url})",
        "def cloud_delete_drop(drop_id, remote=True): return _rpc('cloud_delete_drop', {'drop_id': drop_id, 'remote': remote})",
        "def fetch_url(url, max_chars=3200): return _rpc('fetch_url', {'url': url, 'max_chars': max_chars})",
        "def docs(topic): return _rpc('docs', {'topic': topic})",
        "def world_briefing(lat=None, lon=None, radius_km=250.0, layers=None, query=''): return _rpc('world_briefing', {'lat': lat, 'lon': lon, 'radius_km': radius_km, 'layers': layers, 'query': query})",
        "def workspace_query(query, workspace_id='', top_k=5): return _rpc('workspace_query', {'query': query, 'workspace_id': workspace_id, 'top_k': top_k})",
        "def workspace_ingest(doc_name, content, workspace_id=''): return _rpc('workspace_ingest', {'doc_name': doc_name, 'content': content, 'workspace_id': workspace_id})",
        "def vram_preflight(model_name='', n_ctx=0, kv_quant=''): return _rpc('vram_preflight', {'model_name': model_name, 'n_ctx': n_ctx, 'kv_quant': kv_quant})",
        "def job_queue_status(job_id=''): return _rpc('job_queue_status', {'job_id': job_id})",
        "def media_models(): return _rpc('media_models', {})",
        "def mcp_status(): return _rpc('mcp_status', {})",
        "def mcp_call(qualified_name, args=None): return _rpc_long('mcp_call', {'namespaced_tool': qualified_name, 'arguments': args or {}})",
    ]
    shim_path.write_text("\n".join(shim_lines) + "\n", encoding="utf-8", newline="\n")
    return shim_path


def write_polyglot_vault_js_shim(temp_dir: Path, port: int = 8000, token: str = "") -> Path:
    """Writes a zero-dependency ES module (`vault.mjs`) so Node.js/Deno/Bun scripts can invoke FieldOS RPCs cleanly."""
    tdir = Path(temp_dir)
    tdir.mkdir(parents=True, exist_ok=True)
    js_path = tdir / "vault.mjs"
    rpc_url = f"http://127.0.0.1:{int(port)}/workbench/rpc"
    js_src = (
        f"// Session-scoped Fieldkit LLM Polyglot RPC Bridge (Node 18+ / Deno / Bun)\n"
        f"export const RPC_URL = {json.dumps(rpc_url)};\n"
        f"const TOKEN = {json.dumps(str(token or ''))};\n\n"
        "export async function rpc(action, args = {}) {\n"
        "  const res = await fetch(RPC_URL, {\n"
        "    method: 'POST',\n"
        "    headers: { 'Content-Type': 'application/json', 'X-Workbench-Token': TOKEN },\n"
        "    body: JSON.stringify({ action, args }),\n"
        "  });\n"
        "  const data = await res.json();\n"
        "  if (!res.ok || !data.ok) throw new Error(data.error || `RPC '${action}' failed (HTTP ${res.status})`);\n"
        "  return data.result;\n"
        "}\n\n"
        "export const vault = {\n"
        "  rpc,\n"
        "  web: (query = '', engine = 'auto', max_results = 6) => rpc('web', { query, engine, max_results }),\n"
        "  weather: (location = '') => rpc('weather', { location }),\n"
        "  pc_info: () => rpc('pc_info', {}),\n"
        "  files: (query = '') => rpc('files', { query }),\n"
        "  fs_tree: (path = '', depth = 2) => rpc('fs_tree', { path, depth }),\n"
        "  read_file: (path) => rpc('read_file', { path }),\n"
        "  write_file: (path, content, append = false) => rpc('write_file', { path, content, append }),\n"
        "  write_desktop: (filename, content) => rpc('write_file', { path: `Desktop/${filename}`, content, append: false }),\n"
        "  memory_save: (category, fact) => rpc('memory_save', { category, fact }),\n"
        "  memory_list: () => rpc('memory_list', {}),\n"
        "  forget: (target) => rpc('memory_delete', { target }),\n"
        "  lore: (keywords) => rpc('lore', { keywords }),\n"
        "  profile: () => rpc('profile', {}),\n"
        "  fetch_url: (url, max_chars = 3200) => rpc('fetch_url', { url, max_chars }),\n"
        "  docs: (topic) => rpc('docs', { topic }),\n"
        "  settings: () => rpc('settings', {}),\n"
        "  toggle: (setting, value) => rpc('toggle', { setting, value }),\n"
        "  models: () => rpc('models', {}),\n"
        "  media_models: () => rpc('media_models', {}),\n"
        "  cloud_roots: () => rpc('cloud_roots', {}),\n"
        "  cloud_hosts: () => rpc('cloud_hosts', {}),\n"
        "  cloud_drops: (status = 'active') => rpc('cloud_drops', { status }),\n"
        "  cloud_browse: (host, folder_id = '', query = '') => rpc('cloud_browse', { host, folder_id, query }),\n"
        "  cloud_share: (path, host = 'auto', expire = '24h', password = '', guest = false) => rpc('cloud_share', { path, host, expire, password, guest }),\n"
        "  world_briefing: (lat = null, lon = null, radius_km = 250.0, layers = null, query = '') => rpc('world_briefing', { lat, lon, radius_km, layers, query }),\n"
        "  workspace_query: (query, workspace_id = '', top_k = 5) => rpc('workspace_query', { query, workspace_id, top_k }),\n"
        "  workspace_ingest: (doc_name, content, workspace_id = '') => rpc('workspace_ingest', { doc_name, content, workspace_id }),\n"
        "  vram_preflight: (model_name = '', n_ctx = 0, kv_quant = '') => rpc('vram_preflight', { model_name, n_ctx, kv_quant }),\n"
        "  job_queue_status: (job_id = '') => rpc('job_queue_status', { job_id }),\n"
        "  mcp_status: () => rpc('mcp_status', {}),\n"
        "  mcp_call: (namespaced_tool, args = {}) => rpc('mcp_call', { namespaced_tool, arguments: args }),\n"
        "  osworld: (action = 'list_windows', arg = '') => rpc('osworld', { action, arg }),\n"
        "  browser: (url = '', private_mode = false, search = '', browser = 'auto') => rpc('browser', { url, private: private_mode, search, browser }),\n"
        "  spotify: (action = 'current_track', query = '') => rpc('spotify', { action, query }),\n"
        "};\n"
        "export default vault;\n"
    )
    js_path.write_text(js_src, encoding="utf-8", newline="\n")
    return js_path


def _rewrite_with_auto_print_last_expr(code_str: str) -> str:
    """REPL convenience for compact 2B-9B LLMs: prints the last bare expression if non-None."""
    try:
        tree = ast.parse(code_str)
    except SyntaxError:
        return code_str
    if not tree.body or not isinstance(tree.body[-1], ast.Expr):
        return code_str
    last_expr = tree.body[-1]
    if isinstance(last_expr.value, ast.Call) and isinstance(last_expr.value.func, ast.Name) and last_expr.value.func.id == "print":
        return code_str
    # Split cleanly at the start line of the final top-level expression
    lines = code_str.splitlines()
    start_idx = max(0, (last_expr.lineno or 1) - 1)
    prefix = "\n".join(lines[:start_idx])
    tail = "\n".join(lines[start_idx:]).strip()
    if not tail:
        return code_str
    wrapped = f"_avs_last_val = ({tail})\nif _avs_last_val is not None:\n    print(_avs_last_val)\n"
    candidate = (prefix + "\n" + wrapped) if prefix else wrapped
    try:
        ast.parse(candidate)
        return candidate
    except SyntaxError:
        return code_str


def run_workbench_subprocess(
    code_str: str,
    temp_dir: Path,
    port: int = 8000,
    token: str = "",
    timeout_sec: float = 20.0,
    trust_level: str = "safe_auto",
) -> Dict[str, object]:
    """Runs Python code in an isolated, killable child subprocess with `vault` & `toolbox` pre-available on sys.path."""
    clean_code = (code_str or "").strip()
    if not clean_code:
        return {"ok": False, "exit_code": -1, "elapsed_sec": 0.0, "output": "Empty code block."}

    if (trust_level or "safe_auto").strip().lower() != "full_pc":
        for pat, msg in SAFE_AUTO_BLOCKED_PATTERNS:
            if re.search(pat, clean_code):
                return {"ok": False, "exit_code": -1, "elapsed_sec": 0.0, "output": f"[Safe Auto Gate] {msg}"}

    tdir = Path(temp_dir)
    tdir.mkdir(parents=True, exist_ok=True)
    write_dynamic_vault_shim(tdir, port=port, token=token)
    write_polyglot_vault_js_shim(tdir, port=port, token=token)

    script_path = tdir / f"wb_sub_{int(time.time() * 1000)}_{os.getpid()}.py"
    preamble = (
        "import os, re, json, math, time\n"
        "from pathlib import Path\n"
        "import vault\n"
        "try:\n"
        "    from fieldkit import kernel as _arvos_kernel\n"
        "    toolbox = _arvos_kernel.build_live_toolbox(backend=vault)\n"
        "except Exception:\n"
        "    toolbox = vault\n\n"
    )
    exec_body = _rewrite_with_auto_print_last_expr(clean_code)
    script_path.write_text(preamble + exec_body + "\n", encoding="utf-8", newline="\n")

    env = os.environ.copy()
    repo_root_str = str(Path(__file__).resolve().parent.parent)
    prev_pp = env.get("PYTHONPATH", "")
    pp_parts = [str(tdir.resolve()), repo_root_str]
    if prev_pp:
        pp_parts.append(prev_pp)
    env["PYTHONPATH"] = os.pathsep.join(pp_parts)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["FIELDKIT_RPC_URL"] = f"http://127.0.0.1:{int(port)}/workbench/rpc"
    env["FIELDKIT_WORKBENCH_TOKEN"] = str(token or "")

    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, "-u", str(script_path)],
            cwd=str(tdir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1.0, min(60.0, float(timeout_sec))),
        )
        elapsed = round(time.perf_counter() - t0, 2)
        out = (proc.stdout or "").strip() or "(Executed cleanly with no stdout output)"
        repair_hint = ""
        if proc.returncode != 0:
            repair_hint = kernel.build_surgical_repair_hint(out)
            if repair_hint and repair_hint not in out:
                out = f"{out}\n{repair_hint}"
        return {
            "ok": proc.returncode == 0,
            "exit_code": int(proc.returncode),
            "elapsed_sec": elapsed,
            "output": out[:8000],
            "repair_hint": repair_hint,
        }
    except subprocess.TimeoutExpired:
        elapsed = round(time.perf_counter() - t0, 2)
        return {
            "ok": False,
            "exit_code": -1,
            "elapsed_sec": elapsed,
            "output": f"Subprocess timed out and was killed after {timeout_sec:.0f}s.",
        }
    except Exception as e:
        elapsed = round(time.perf_counter() - t0, 2)
        return {
            "ok": False,
            "exit_code": -1,
            "elapsed_sec": elapsed,
            "output": f"{type(e).__name__}: {e}",
        }
    finally:
        try:
            script_path.unlink(missing_ok=True)
        except Exception:
            pass


def run_polyglot_workbench(
    language: str,
    code_str: str,
    temp_dir: Path,
    port: int = 8000,
    token: str = "",
    timeout_sec: float = 20.0,
    trust_level: str = "safe_auto",
) -> Dict[str, object]:
    """Runs Python or polyglot (Node/JS, Bash, PowerShell, Ruby, PHP, Lua, Perl) Workbench snippets with FieldOS RPC access."""
    lang = str(language or "python").strip().lower()
    if lang in ("py", "python", "python3", "workbench"):
        return run_workbench_subprocess(code_str, temp_dir, port=port, token=token, timeout_sec=timeout_sec, trust_level=trust_level)

    clean_code = (code_str or "").strip()
    if not clean_code:
        return {"ok": False, "exit_code": -1, "elapsed_sec": 0.0, "output": "Empty code block."}
    spec = POLYGLOT_RUNNERS.get(lang)
    if spec is None:
        return {"ok": False, "exit_code": -1, "elapsed_sec": 0.0, "output": f"Unsupported polyglot language '{lang}'. Supported: python, {', '.join(sorted(POLYGLOT_RUNNERS))}."}
    if (trust_level or "safe_auto").strip().lower() != "full_pc":
        if lang in ("sh", "bash", "zsh", "ps1", "powershell", "cmd", "bat"):
            return {"ok": False, "exit_code": -1, "elapsed_sec": 0.0, "output": f"[Safe Auto Gate] Shell language '{lang}' requires Workbench Trust = 'full_pc'."}
        for pat, msg in POLYGLOT_SAFE_AUTO_BLOCKED:
            if re.search(pat, clean_code, flags=re.IGNORECASE):
                return {"ok": False, "exit_code": -1, "elapsed_sec": 0.0, "output": f"[Safe Auto Gate] {msg}"}

    ext, argv_base = spec
    argv_use = list(argv_base)
    if lang in ("ps1", "powershell") and not shutil.which(argv_use[0]) and shutil.which("powershell.exe"):
        argv_use = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
    elif lang == "sh" and not shutil.which(argv_use[0]) and shutil.which("sh"):
        argv_use = ["sh"]
    if not shutil.which(argv_use[0]):
        return {"ok": False, "exit_code": -1, "elapsed_sec": 0.0, "output": f"Runtime '{argv_use[0]}' not found on PATH for language '{lang}'."}

    tdir = Path(temp_dir)
    tdir.mkdir(parents=True, exist_ok=True)
    write_polyglot_vault_js_shim(tdir, port=port, token=token)
    script_path = tdir / f"wb_poly_{int(time.time() * 1000)}_{os.getpid()}{ext}"
    script_path.write_text(clean_code + "\n", encoding="utf-8", newline="\n")

    env = os.environ.copy()
    env["FIELDKIT_RPC_URL"] = f"http://127.0.0.1:{int(port)}/workbench/rpc"
    env["FIELDKIT_WORKBENCH_TOKEN"] = str(token or "")
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            argv_use + [str(script_path)],
            cwd=str(tdir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(1.0, min(60.0, float(timeout_sec))),
        )
        elapsed = round(time.perf_counter() - t0, 2)
        out = (proc.stdout or "").strip() or "(Executed cleanly with no stdout output)"
        perm_denied = False
        try:
            from fieldkit import platform_bridge as _pb_w
            perm_denied = (proc.returncode != 0) and (not _pb_w.is_process_elevated()) and _pb_w.looks_like_permission_error(out, int(proc.returncode))
        except Exception:
            perm_denied = False
        res_out: Dict[str, object] = {
            "ok": proc.returncode == 0,
            "exit_code": int(proc.returncode),
            "elapsed_sec": elapsed,
            "language": lang,
            "permission_denied": perm_denied,
            "needs_elevation": perm_denied,
            "output": out[:8000],
        }
        if perm_denied:
            res_out["elevation_prompt"] = (
                "Permission denied while running as a standard user. "
                "Ask the user if they want to elevate to Administrator/Root and retry with vault.run_cmd(..., elevate=True)."
            )
        return res_out
    except subprocess.TimeoutExpired:
        return {"ok": False, "exit_code": -1, "elapsed_sec": round(time.perf_counter() - t0, 2), "language": lang, "output": f"Polyglot '{lang}' timed out after {timeout_sec:.0f}s."}
    finally:
        try:
            script_path.unlink(missing_ok=True)
        except Exception:
            pass

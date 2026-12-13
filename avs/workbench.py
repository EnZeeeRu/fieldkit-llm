"""
avs/workbench.py — Isolated, killable subprocess Python Workbench & dynamic `vault.py` RPC shim.
"""
import os
import re
import sys
import time
import subprocess
from pathlib import Path
from typing import Dict

from avs import kernel

SAFE_AUTO_BLOCKED_PATTERNS = (
    (r"\b(?:os\.remove|os\.unlink|os\.rmdir|shutil\.rmtree|os\.system|subprocess\.)", "Destructive/shell calls are blocked in Safe Auto mode (switch Workbench Trust to Full PC to allow)."),
    (r"(?:vault|toolbox\.system)\.osworld\(\s*[\'\"](?:click|double_click|right_click|type|write|hotkey|key|press)[\'\"]", "Raw OSWorld mouse/keyboard control is blocked in Safe Auto mode."),
)


def write_dynamic_vault_shim(temp_dir: Path, port: int = 8000, token: str = "") -> Path:
    """Writes a session-scoped `vault.py` RPC client into `.temp_cache` pointing to the active backend port."""
    tdir = Path(temp_dir)
    tdir.mkdir(parents=True, exist_ok=True)
    shim_path = tdir / "vault.py"
    shim_lines = [
        '"""Session-scoped AetherVault Studio Workbench RPC shim (auto-generated)."""',
        "import json",
        "import urllib.request",
        "",
        f'_RPC_URL = "http://127.0.0.1:{int(port)}/workbench/rpc"',
        f"_TOKEN = {token!r}",
        "",
        "def _rpc(action: str, args: dict = None):",
        "    payload = json.dumps({'action': action, 'args': args or {}}).encode('utf-8')",
        "    req = urllib.request.Request(_RPC_URL, data=payload, headers={'Content-Type': 'application/json', 'X-Workbench-Token': _TOKEN}, method='POST')",
        "    with urllib.request.urlopen(req, timeout=30) as resp:",
        "        data = json.loads(resp.read().decode('utf-8', errors='replace'))",
        "    if not data.get('ok'):",
        "        raise RuntimeError(data.get('error') or f\"RPC '{action}' failed\")",
        "    return data.get('result')",
        "",
        "def weather(location='', latitude=None, longitude=None): return _rpc('weather', {'location': location, 'latitude': latitude, 'longitude': longitude})",
        "def web(query=''): return _rpc('web', {'query': query})",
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
        "def run_cmd(command, shell='auto', timeout=30): return _rpc_long('run_cmd', {'command': command, 'shell': shell, 'timeout': timeout})",
        "def search_app(query, manager='auto'): return _rpc('search_app', {'query': query, 'manager': manager})",
        "def install_app(package, manager='auto', dry_run=False): return _rpc_long('install_app', {'package': package, 'manager': manager, 'dry_run': dry_run})",
        "def toggle(setting, value): return _rpc('toggle', {'setting': setting, 'value': value})",
        "def settings(): return _rpc('settings', {})",
        "def pip_list(): return _rpc('pip_list', {})",
        "def test_all(include_active=False): return _rpc('test_all', {'include_active': include_active})",
        "def test_step(tool_name): return _rpc('test_step', {'tool_name': tool_name})",
        "def generate_image(prompt): return _rpc('generate_image', {'prompt': prompt})",
        "def generate_music(prompt, duration=8): return _rpc('generate_music', {'prompt': prompt, 'duration': duration})",
        "def toggles(): return _rpc('settings', {})",
        "class _CoderRPC:",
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
        "def load_model(name): return _rpc('load_model', {'name': name})",
        "def fs_tree(path='', depth=2): return _rpc('fs_tree', {'path': path, 'depth': depth})",
        "def cloud_roots(): return _rpc('cloud_roots', {})",
        "def cloud_hosts(): return _rpc('cloud_hosts', {})",
        "def cloud_share(path, host='auto', expire='24h', password='', guest=False): return _rpc('cloud_share', {'path': path, 'host': host, 'expire': expire, 'password': password, 'guest': guest})",
        "def cloud_drops(status='active'): return _rpc('cloud_drops', {'status': status})",
        "def cloud_browse(host, folder_id='', query=''): return _rpc('cloud_browse', {'host': host, 'folder_id': folder_id, 'query': query})",
        "def cloud_pull(host, item_id='', dest_root='vault_files', url=''): return _rpc('cloud_pull', {'host': host, 'item_id': item_id, 'dest_root': dest_root, 'url': url})",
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
        "def mcp_call(qualified_name, args=None): return _rpc('mcp_call', {'namespaced_tool': qualified_name, 'arguments': args or {}})",
    ]
    shim_path.write_text("\n".join(shim_lines) + "\n", encoding="utf-8", newline="\n")
    return shim_path


def run_workbench_subprocess(
    code_str: str,
    temp_dir: Path,
    port: int = 8000,
    token: str = "",
    timeout_sec: float = 20.0,
    trust_level: str = "safe_auto",
) -> Dict[str, object]:
    """Runs Python code in an isolated, killable child subprocess with `vault` pre-available on sys.path."""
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

    script_path = tdir / f"wb_sub_{int(time.time() * 1000)}_{os.getpid()}.py"
    preamble = (
        "import os, re, json, math, time\n"
        "from pathlib import Path\n"
        "import vault\n"
        "try:\n"
        "    from avs import kernel as _arvos_kernel\n"
        "    toolbox = _arvos_kernel.build_live_toolbox(backend=vault)\n"
        "except Exception:\n"
        "    toolbox = vault\n\n"
    )
    script_path.write_text(preamble + clean_code + "\n", encoding="utf-8", newline="\n")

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

# =============================================================================
#                           <\              _
#                             \\          _/{
#   ArVOS              _       \\       _-   -_
#   Hack it.         /{        / `\   _-  -  - -_
#   Mod it.        _~  =      ( @  \ -    -   -  -_
#   Fork it!     _- -   ~-_   \( \  \      -    -  -_
#   v^v^       _~  -   -   ~_ | 1 \  \      _-~-_ -  -_
#            _-   -    -     ~  |V: \ \  _-~     ~-_-  -_
#         _-~   -    -       /  | :  \ \            ~-_- -_
#      _-~    -   _.._      {   | : _-``               ~- _-_
#   _-~   -__..--~    ~-_  {   : \:}
# =~__.--~~              ~-_\  :  /
#                            \ : /__
#                           //`Y'--\\      =
#                          <+       \\
#                           \\      WWW
#                           MMM
#
#  HACK IT. MOD IT. FORK IT! — Open source of open source for local LLMs &
#  the Hugging Face community. Built to be torn open, remixed & made yours.
#  Start in MYOF/, custom_tools/, custom_ui/, or fieldkit.kernel.register_branch().
#  Secret Bonus Egg (5/4) — Run in Web Terminal:  /bopit B0P-H4CK-M0D-F0RK-V4UL7
# =============================================================================
"""
fieldkit/kernel.py — ArVOS (AetherVault OS — v10.0.0 Ether) Agent-Facing OS Kernel.
100% Python Standard Library.

Design pillars:
  1. Generic Shallow Hierarchy:
       AVS is the modular engine board (`fieldkit/*`); ArVOS is the live OS stage the LLM
       drives using strictly generic primitives (`workspace`, `workbench`, `toolbox`,
       `explorer`, `cloud`, `search`, `memory`, `jobs`, `presets`, `system`).
  2. ~250-Token Live Dashboard Header (`[ArVOS | Ether v10.0.0]`):
       Injected *after* the static Core Persona prefix so llama.cpp KV-cache reuse
       stays intact while keeping baseline tool overhead well under 1,000 tokens.
  3. Progressive Discovery (`toolbox.help(branch)`):
       Loads exact method signatures per branch on demand with fuzzy `difflib` typo recovery.
  4. 1-Line Surgical Self-Repair Hints:
       Intercepts `AttributeError`, `TypeError`, and `NameError` and returns a single-line
       signature/spelling hint so compact 4B-12B models self-correct on attempt #2.
"""
from __future__ import annotations

import difflib
import re
import threading
from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from fieldkit import contracts

PRODUCT_NAME = "Fieldkit LLM"
OS_NAME = "FieldOS"
OS_FULL_NAME = "FieldOS (Fieldkit OS)"
UI_NAME = "Windshield"
UI_FULL_NAME = "Windshield (WMW Visualizer — Where's My Windshield)"
OS_VERSION = "1.2.0"
OS_CODENAME = "Granite"

BOPIT_PTERO_ASCII = (
    '                          <\\              _' + "\n"
    '                            \\\\          _/{' + "\n"
    '  ArVOS              _       \\\\       _-   -_' + "\n"
    '  Hack it.         /{        / `\\   _-  -  - -_' + "\n"
    '  Mod it.        _~  =      ( @  \\ -    -   -  -_' + "\n"
    '  Fork it!     _- -   ~-_   \\( \\  \\      -    -  -_' + "\n"
    '  v^v^       _~  -   -   ~_ | 1 \\  \\      _-~-_ -  -_' + "\n"
    '           _-   -    -     ~  |V: \\ \\  _-~     ~-_-  -_' + "\n"
    '        _-~   -    -       /  | :  \\ \\            ~-_- -_' + "\n"
    '     _-~    -   _.._      {   | : _-``               ~- _-_' + "\n"
    '  _-~   -__..--~    ~-_  {   : \\:}' + "\n"
    '=~__.--~~              ~-_\\  :  /' + "\n"
    '                           \\ : /__' + "\n"
    "                          //`Y'--\\\\      =" + "\n"
    '                         <+       \\\\' + "\n"
    '                          \\\\      WWW' + "\n"
    '                          MMM'
)
_BOPIT_SECRET_TOPICS = {"bopit", "bop_it", "forkit", "fork_it", "hackit", "hack_it", "modit", "mod_it", "ptero", "myof", "v^v^"}
MAX_DASHBOARD_CHARS = 1080  # ~250-270 tokens hard ceiling

ARVOS_LAYERS: Dict[str, Dict[str, Any]] = {
    "kernel": {
        "surface": "presets & policy",
        "role": "Cascading presets, deterministic policy engine, VRAM advisor, error tickets.",
    },
    "workspace": {
        "surface": "explorer & cloud",
        "role": "Unified virtual filesystem across local PC roots, ephemeral drops & 2-way remote mounts.",
    },
    "workbench": {
        "surface": "sandbox & jobs",
        "role": "Isolated killable Python execution + crash-resilient SQLite background job queue.",
    },
    "toolbox": {
        "surface": "drivers",
        "role": "Shallow self-documenting branches (files, cloud, search, memory, manager, media, system).",
    },
    "memory": {
        "surface": "state & knowledge",
        "role": "Profile cards, Memory Vault, isolated per-workspace RAG, and branching chat trees.",
    },
}


@dataclass(frozen=True)
class BranchMethodSpec:
    name: str
    signature: str
    summary: str
    backend_attr: str = ""
    trust_tier: str = "safe_auto"
    mutating: bool = False
    outbound: bool = False
    untrusted_source: bool = False
    aliases: Tuple[str, ...] = ()


# Canonical shallow driver catalog (7 generic branches, 1 level deep)
FIELDOS_BRANCH_SPECS: Dict[str, Tuple[str, Tuple[BranchMethodSpec, ...]]] = {
    "files": (
        "Local Explorer roots, reading/writing files, directory trees, and safe relocation.",
        (
            BranchMethodSpec("list", "list(query='')", "Search or list files across allowed Explorer roots.", "files"),
            BranchMethodSpec("read", "read(path)", "Read text from a local file inside allowed roots.", "read_file"),
            BranchMethodSpec("write", "write(path, content, append=False)", "Write or append text to a workspace/PC file.", "write_file", mutating=True),
            BranchMethodSpec("write_desktop", "write_desktop(filename, content)", "Save a file directly onto the user's Desktop.", "write_desktop", mutating=True),
            BranchMethodSpec("tree", "tree(path='', depth=2)", "Show a compact directory tree.", "fs_tree"),
        ),
    ),
    "cloud": (
        "Vault Cloud local drives, ephemeral file drops (Gofile/Litterbox/etc.), and 2-way remote mounts.",
        (
            BranchMethodSpec("roots", "roots()", "List local Explorer roots & connected remote mounts.", "cloud_roots"),
            BranchMethodSpec("hosts", "hosts()", "List file hosting providers, tiers, size caps & capabilities.", "cloud_hosts"),
            BranchMethodSpec("share", "share(path, host='auto', expire='24h', password='', guest=False)", "Upload a local file for an ephemeral or account share link.", "cloud_share", mutating=True, outbound=True),
            BranchMethodSpec("drops", "drops(status='active')", "List tracked Active Drops and expiry countdowns.", "cloud_drops"),
            BranchMethodSpec("browse", "browse(host, folder_id='', query='')", "Browse a connected 2-way remote mount.", "cloud_browse", untrusted_source=True),
            BranchMethodSpec("pull", "pull(host, item_id, dest_root='vault_files')", "Download a remote file into a local Explorer root.", "cloud_pull", mutating=True, untrusted_source=True),
            BranchMethodSpec("delete_drop", "delete_drop(drop_id, remote=True)", "Delete a tracked drop remotely and/or from local ledger.", "cloud_delete_drop", mutating=True, outbound=True),
        ),
    ),
    "search": (
        "Multi-engine live web search, SSRF-safe page reading, docs lookup, and live weather.",
        (
            BranchMethodSpec("web", "web(query, engine='auto', max_results=6)", "Search the live web with zero-key multi-engine search.", "web", untrusted_source=True),
            BranchMethodSpec("open", "open(url, max_chars=3200)", "Fetch and extract clean readable text from a public URL.", "fetch_url", untrusted_source=True),
            BranchMethodSpec("docs", "docs(topic)", "Fetch concise library/API documentation snippets.", "docs", untrusted_source=True),
            BranchMethodSpec("weather", "weather(location='', latitude=None, longitude=None)", "Get live weather and 2-day forecast.", "weather"),
            BranchMethodSpec("world", "world(lat=None, lon=None, radius_km=250, layers=None, query='')", "Fetch compact public OSINT situational briefing (USGS quakes, CelesTrak sats, adsb.fi flights, GDELT, weather).", "world_briefing", untrusted_source=True),
        ),
    ),
    "memory": (
        "User/Persona profile, persistent Memory Vault, Lore, and isolated per-workspace RAG.",
        (
            BranchMethodSpec("profile", "profile()", "Read the persistent User Profile Card.", "profile"),
            BranchMethodSpec("save", "save(category, fact)", "Save a persistent fact to the Memory Vault.", "memory_save", mutating=True),
            BranchMethodSpec("list", "list()", "List active Memory Vault entries.", "memory_list"),
            BranchMethodSpec("forget", "forget(target)", "Remove a memory entry by ID or keyword.", "forget", mutating=True),
            BranchMethodSpec("lore", "lore(keywords)", "Retrieve relevant Lore chunks from Knowledge base.", "lore"),
            BranchMethodSpec("workspace_query", "workspace_query(query, workspace_id='', top_k=5)", "Query isolated per-workspace RAG store.", "workspace_query"),
            BranchMethodSpec("workspace_ingest", "workspace_ingest(doc_name, content, workspace_id='')", "Index text into isolated per-workspace RAG store.", "workspace_ingest", mutating=True),
        ),
    ),
    "manager": (
        "Models, Hugging Face inspection, VRAM pre-flight, presets, settings, jobs & updates.",
        (
            BranchMethodSpec("models", "models()", "List installed local GGUF models.", "models"),
            BranchMethodSpec("load_model", "load_model(name)", "Load a local GGUF model by filename.", "load_model", mutating=True),
            BranchMethodSpec("preflight", "preflight(model_name='', n_ctx=0, kv_quant='')", "Estimate VRAM + KV-cache fit before loading.", "vram_preflight"),
            BranchMethodSpec("settings", "settings()", "Inspect current Studio toggles & active preset.", "settings"),
            BranchMethodSpec("toggle", "toggle(setting, value)", "Toggle a Studio setting or workspace mode.", "toggle", mutating=True),
            BranchMethodSpec("jobs", "jobs(job_id='')", "Inspect SQLite background job queue status.", "job_queue_status"),
            BranchMethodSpec("handoff", "handoff(target_mode='assistant', reason='')", "Hand off turn to another specialist mode.", "handoff"),
            BranchMethodSpec("pip_list", "pip_list()", "List installed Python packages in runtime.", "pip_list"),
        ),
    ),
    "media": (
        "Spotify playback control, DLNA toggle, and local/HF Image (checkpoints + LoRAs) & Music/Audio generation.",
        (
            BranchMethodSpec("spotify", "spotify(action='current_track', query='')", "Control Spotify playback or search tracks.", "spotify"),
            BranchMethodSpec("models", "models()", "List installed local Image models/checkpoints, LoRAs & Music/Audio engines.", "media_models"),
            BranchMethodSpec("image", "image(prompt, negative_prompt='', model='', lora='', steps=0, width=0, height=0)", "Generate an image with local Diffusers/SDXL/Flux/.safetensors checkpoints + optional LoRA.", "generate_image", mutating=True),
            BranchMethodSpec("music", "music(prompt, duration=12, lyrics='', model='')", "Compose music/audio with local ACE-Step/MusicGen/StableAudio/Bark or Synth.", "generate_music", mutating=True),
        ),
    ),
    "system": (
        "Host PC telemetry, apps, browser, OSWorld, coding workspace, MCP & plugins.",
        (
            BranchMethodSpec("pc_info", "pc_info()", "Read live host OS, RAM, GPU, and active brain telemetry.", "pc_info"),
            BranchMethodSpec("open_app", "open_app(app)", "Launch a desktop application.", "open_app", trust_tier="full_pc", mutating=True),
            BranchMethodSpec("browser", "browser(url='', private=False, search='', browser='auto')", "Open a URL or search in the desktop/portable browser.", "browser"),
            BranchMethodSpec("osworld", "osworld(action='list_windows', arg='')", "Inspect windows/screenshots or drive desktop GUI.", "osworld"),
            BranchMethodSpec("run_cmd", "run_cmd(command, shell='auto', timeout=30, elevate=False, cwd='')", "Execute a PowerShell/pwsh/CMD/WSL/Bash/Zsh command with optional sudo/UAC elevation (Full PC trust).", "run_cmd", trust_tier="full_pc", mutating=True, outbound=True),
            BranchMethodSpec("search_app", "search_app(query, manager='auto')", "Search OS package managers (winget/choco/scoop/brew/flatpak/apt/dnf/pacman).", "search_app", outbound=True),
            BranchMethodSpec("install_app", "install_app(package, manager='auto', dry_run=False, elevate=False)", "Install an OS app via winget/choco/scoop/brew/flatpak/apt/dnf/pacman/zypper/apk with optional sudo/UAC elevation (Full PC trust; dry-run in Safe Auto).", "install_app", trust_tier="full_pc", mutating=True, outbound=True),
            BranchMethodSpec("coder", "coder(action='list', project='')", "Access the coding project workspace.", "coder"),
            BranchMethodSpec("mcp_status", "mcp_status()", "List connected external MCP servers and pinned tools.", "mcp_status"),
            BranchMethodSpec("mcp_call", "mcp_call(qualified_name, args=None)", "Invoke a pinned external MCP tool (server_id::tool).", "mcp_call", outbound=True, untrusted_source=True),
            BranchMethodSpec("retrieve", "retrieve(ref_id, query='', offset=0, limit=3200)", "Retrieve raw text from a Context Crusher ref.", "retrieve"),
        ),
    ),
}

_LEGACY_TOPIC_MAP: Dict[str, str] = {
    "web": "search",
    "weather": "search",
    "spotify": "media",
    "pc": "system",
    "studio": "manager",
    "knowledge": "memory",
    "gauntlet": "manager",
    "explorer": "files",
    "hosts": "cloud",
    "presets": "manager",
    "jobs": "manager",
    "plugins": "system",
    "mcp": "system",
}


_BRANCH_LOCK = threading.RLock()
_CUSTOM_BRANCH_HANDLERS: Dict[str, Dict[str, Callable[..., Any]]] = {}


def register_branch(
    branch_name: str,
    summary: str,
    methods: Iterable[Any],
    *,
    handlers: Optional[Dict[str, Callable[..., Any]]] = None,
    overwrite: bool = False,
) -> Dict[str, Any]:
    """
    Extends ArVOS cleanly without editing core kernel code.
    Fork developers and plugins can register a new shallow `toolbox.<branch>` namespace
    (e.g. `toolbox.gamedev`, `toolbox.finance`) or override an existing branch (`overwrite=True`).
    Every registered method automatically inherits `fieldkit/policy.py`, `toolbox.help()`,
    and 1-line surgical self-repair hints.
    """
    bname = re.sub(r"[^a-z0-9_]", "_", str(branch_name or "").strip().lower()).strip("_")
    if not bname:
        return {"ok": False, "error": "Invalid branch_name."}
    with _BRANCH_LOCK:
        if bname in FIELDOS_BRANCH_SPECS and not overwrite:
            return {"ok": False, "error": f"Branch '{bname}' already exists (pass overwrite=True to replace)."}
        specs_list: List[BranchMethodSpec] = []
        h_map: Dict[str, Callable[..., Any]] = dict(handlers or {})
        for item in (methods or ()):
            if isinstance(item, BranchMethodSpec):
                specs_list.append(item)
            elif isinstance(item, dict):
                mname = str(item.get("name") or "").strip()
                if not mname:
                    continue
                msig = str(item.get("signature") or f"{mname}()").strip()
                msum = str(item.get("summary") or f"Custom {bname}.{mname} action.").strip()
                specs_list.append(
                    BranchMethodSpec(
                        name=mname,
                        signature=msig,
                        summary=msum,
                        backend_attr=str(item.get("backend_attr") or mname),
                        trust_tier=str(item.get("trust_tier") or "safe_auto"),
                        mutating=bool(item.get("mutating", False)),
                        outbound=bool(item.get("outbound", False)),
                        untrusted_source=bool(item.get("untrusted_source", False)),
                    )
                )
                if callable(item.get("handler")):
                    h_map[mname] = item["handler"]
        if not specs_list:
            return {"ok": False, "error": "Provide at least one BranchMethodSpec or method dict."}
        FIELDOS_BRANCH_SPECS[bname] = (str(summary or f"Custom ArVOS branch '{bname}'.").strip(), tuple(specs_list))
        if h_map:
            _CUSTOM_BRANCH_HANDLERS[bname] = h_map
        return {"ok": True, "branch": bname, "method_count": len(specs_list)}


def unregister_branch(branch_name: str) -> Dict[str, Any]:
    bname = str(branch_name or "").strip().lower()
    with _BRANCH_LOCK:
        existed = bname in FIELDOS_BRANCH_SPECS
        FIELDOS_BRANCH_SPECS.pop(bname, None)
        _CUSTOM_BRANCH_HANDLERS.pop(bname, None)
    return {"ok": existed, "branch": bname}

def describe_kernel_tree() -> Dict[str, Any]:
    """Returns the structured generic ArVOS kernel map for UI, APIs, and developer docs."""
    return {
        "product_name": PRODUCT_NAME,
        "os_name": OS_NAME,
        "os_full_name": OS_FULL_NAME,
        "ui_name": UI_NAME,
        "ui_full_name": UI_FULL_NAME,
        "version": OS_VERSION,
        "codename": OS_CODENAME,
        "layers": dict(ARVOS_LAYERS),
        "branches": {
            bname: {
                "summary": bdesc,
                "methods": [
                    {
                        "name": m.name,
                        "signature": m.signature,
                        "summary": m.summary,
                        "trust_tier": m.trust_tier,
                        "mutating": m.mutating,
                        "outbound": m.outbound,
                        "untrusted_source": m.untrusted_source,
                    }
                    for m in mspecs
                ],
            }
            for bname, (bdesc, mspecs) in FIELDOS_BRANCH_SPECS.items()
        },
    }


def list_branch_names() -> List[str]:
    return list(FIELDOS_BRANCH_SPECS.keys())


def format_progressive_help(branch: str = "", allowed_branches: Optional[Iterable[str]] = None) -> str:
    """
    Progressive disclosure cheatsheet for compact local LLMs:
      - `toolbox.help()` -> ultra-compact 7-branch index (~120 tokens)
      - `toolbox.help('files')` -> exact signatures for ONLY that branch
      - `toolbox.help('filse')` -> fuzzy suggestion so typos recover in 1 line
    """
    allowed = {str(b).strip().lower() for b in allowed_branches} if allowed_branches is not None else None
    q = str(branch or "").strip().lower()
    if q.startswith("toolbox."):
        q = q[8:]
    if "." in q:
        q = q.split(".", 1)[0]
    q = _LEGACY_TOPIC_MAP.get(q, q)

    if q in _BOPIT_SECRET_TOPICS:
        return (
            BOPIT_PTERO_ASCII
            + "\n\n=== 🎛️ HACK IT. MOD IT. FORK IT! (FieldOS Toolbox Secret) ===\n"
            + "Fieldkit LLM & FieldOS are MIT-licensed to be the open source of open source\n"
            + "for local LLMs, modders, and the Hugging Face community:\n"
            + "  • Hack it : Register new kernel branches via fieldkit.kernel.register_branch()\n"
            + "  • Mod it  : Drop hot-reload plugins in custom_tools/ or themes in custom_themes/\n"
            + "  • Fork it : Build your own WMW in custom_ui/ or spin up MYOF/ (see MYOF_MANUAL.md)\n"
            + "  • Bonus Egg (★ 5/4): Run `/bopit B0P-H4CK-M0D-F0RK-V4UL7` in the Web Terminal!"
        )

    if not q:
        lines = [
            f"=== {OS_NAME} TOOLBOX ({OS_CODENAME}) ===",
            "Call `toolbox.help('<branch>')` to load exact signatures on demand:",
        ]
        for bname, (bdesc, mspecs) in FIELDOS_BRANCH_SPECS.items():
            if allowed is not None and bname not in allowed:
                continue
            m_preview = ", ".join(m.name for m in mspecs[:5])
            if len(mspecs) > 5:
                m_preview += ", ..."
            lines.append(f"- toolbox.{bname}: {bdesc} [{m_preview}]")
        lines.append("")
        lines.append("QUICK ROUTING (Similar Actions):")
        lines.append("  • Read/Explore: files.read (local file) | search.open (web URL) | memory.lore (saved PDFs/notes) | cloud.browse (remote S3/WebDAV)")
        lines.append("  • Search/Intel: search.web (internet) | search.world (OSINT quakes/flights/weather) | memory.workspace_query (workspace RAG)")
        lines.append("  • Send/Export: cloud.share (upload link) | files.write_desktop (save to Desktop) | media.image (generate art)")
        lines.append("  • System/Apps: system.open_app (launch app) | system.run_cmd (shell) | manager.toggle (flip AVS setting)")
        return "\n".join(lines)

    if q in FIELDOS_BRANCH_SPECS:
        if allowed is not None and q not in allowed:
            return f"[SCOPE] Branch 'toolbox.{q}' is disabled by the active preset. Enabled: {', '.join(sorted(allowed)) or 'none'}."
        bdesc, mspecs = FIELDOS_BRANCH_SPECS[q]
        lines = [f"=== toolbox.{q} — {bdesc} ==="]
        for m in mspecs:
            tier_tag = " [full_pc]" if m.trust_tier == "full_pc" else ""
            lines.append(f"  toolbox.{q}.{m.signature}{tier_tag} — {m.summary}")
        return "\n".join(lines)

    method_hits: List[str] = []
    for bname, (_, mspecs) in FIELDOS_BRANCH_SPECS.items():
        if allowed is not None and bname not in allowed:
            continue
        for m in mspecs:
            if q == m.name or q in m.name or q in m.summary.lower():
                method_hits.append(f"  toolbox.{bname}.{m.signature} — {m.summary}")
    if method_hits:
        return f"=== toolbox matches for '{branch}' ===\n" + "\n".join(method_hits[:8])

    near = difflib.get_close_matches(q, list(FIELDOS_BRANCH_SPECS.keys()), n=3, cutoff=0.45)
    hint = f" Did you mean: {', '.join(near)}?" if near else f" Valid branches: {', '.join(FIELDOS_BRANCH_SPECS.keys())}."
    return f"Unknown toolbox branch '{branch}'.{hint}"


def build_dashboard(
    *,
    preset_name: str = "Everyday Companion",
    policy_profile: str = "balanced",
    workspace_id: str = "default",
    workspace_mode: str = "assistant",
    trust_tier: str = "safe_auto",
    active_model: str = "standby",
    explorer_roots: Optional[List[str]] = None,
    cloud_hosts_summary: Optional[List[str]] = None,
    active_jobs_count: int = 0,
    allowed_branches: Optional[Iterable[str]] = None,
    experimental_custom: bool = False,
    media_summary: str = "",
    model_adapter_hint: str = "",
    host_specs_hint: str = "",
) -> str:
    """
    Builds the ~250-token live ArVOS Dashboard header injected *after* the static
    Core Persona prefix (preserving llama.cpp KV-cache prefix hits).
    """
    allowed_list = (
        [b for b in FIELDOS_BRANCH_SPECS.keys() if b in set(allowed_branches)]
        if allowed_branches is not None
        else list(FIELDOS_BRANCH_SPECS.keys())
    )
    roots_str = ", ".join(str(r) for r in (explorer_roots or ["vault_files", "knowledge"])[:4])
    hosts_str = ", ".join(str(h) for h in (cloud_hosts_summary or ["Gofile:Guest", "Litterbox:Ready"])[:4])
    exp_tag = " [EXPERIMENTAL-CUSTOM]" if experimental_custom else ""

    lines = [
        f"[{OS_NAME} | {OS_CODENAME} v{OS_VERSION}]",
        f"- Preset: {preset_name}{exp_tag} | Mode: {workspace_mode} | Policy: {policy_profile} ({trust_tier})",
        f"- Workspace: {workspace_id} | Brain: {active_model} | Jobs: {int(active_jobs_count or 0)} active",
        f"- Sources: explorer=[{roots_str}] | cloud=[{hosts_str}]",
        f"- Toolbox Branches: {', '.join(allowed_list) if allowed_list else 'none (chat-only)'}",
    ]
    if media_summary:
        lines.append(f"- Media Studio: {media_summary}")
    if model_adapter_hint:
        lines.append(f"- Model Adapter: {model_adapter_hint}")
    if host_specs_hint:
        lines.append(f"- Host PC Ward: {host_specs_hint}")
    lines.append("- Workbench Rule: Run concise Python in a ```workbench block against `toolbox.<branch>` or `vault.<method>` (call `toolbox.help('<branch>')` before guessing args).")
    text = "\n".join(lines)
    if len(text) > MAX_DASHBOARD_CHARS:
        text = text[: MAX_DASHBOARD_CHARS - 3].rstrip() + "..."
    return text


def build_surgical_repair_hint(error_or_output: Any, branch_hint: str = "") -> str:
    """
    Returns a compact 1-line surgical self-repair hint for `AttributeError`, `TypeError`,
    or `NameError` so a small 4B-12B local model fixes its call on retry #1.
    """
    if isinstance(error_or_output, BaseException):
        raw = f"{type(error_or_output).__name__}: {error_or_output}"
    else:
        raw = str(error_or_output or "").strip()

    if not raw:
        return ""

    m_attr = re.search(r"AttributeError:\s*(.+?)\s+has no attribute ['\"]([A-Za-z0-9_]+)['\"]", raw)
    if m_attr:
        owner_txt, bad_attr = m_attr.group(1), m_attr.group(2)
        b_match = re.search(r"toolbox\.([a-z0-9_]+)|BranchNamespace\(['\"]([a-z0-9_]+)['\"]\)", owner_txt, re.I)
        target_branch = (b_match.group(1) or b_match.group(2)).lower() if b_match else branch_hint.lower()
        if target_branch and target_branch in FIELDOS_BRANCH_SPECS:
            mspecs = FIELDOS_BRANCH_SPECS[target_branch][1]
            names = [m.name for m in mspecs]
            near = difflib.get_close_matches(bad_attr, names, n=2, cutoff=0.4)
            if near:
                sigs = [next(m.signature for m in mspecs if m.name == n) for n in near]
                return f"[SELF-REPAIR HINT] toolbox.{target_branch} has no '{bad_attr}'. Try: " + " | ".join(f"toolbox.{target_branch}.{s}" for s in sigs)
            return f"[SELF-REPAIR HINT] toolbox.{target_branch} has no '{bad_attr}'. Valid: {', '.join(names)} (call toolbox.help('{target_branch}'))."

        near_b = difflib.get_close_matches(bad_attr, list(FIELDOS_BRANCH_SPECS.keys()), n=2, cutoff=0.45)
        if near_b:
            return f"[SELF-REPAIR HINT] No branch '{bad_attr}'. Did you mean: " + ", ".join(f"toolbox.{b}" for b in near_b) + " (or call toolbox.help())?"
        flat_methods = {m.name: f"toolbox.{b}.{m.signature}" for b, (_, ms) in FIELDOS_BRANCH_SPECS.items() for m in ms}
        near_m = difflib.get_close_matches(bad_attr, list(flat_methods.keys()), n=2, cutoff=0.45)
        if near_m:
            return f"[SELF-REPAIR HINT] '{bad_attr}' moved under a branch. Try: " + " | ".join(flat_methods[n] for n in near_m)
        valid_b = ", ".join(FIELDOS_BRANCH_SPECS.keys())
        return f"[SELF-REPAIR HINT] Unknown attribute '{bad_attr}'. Valid branches: {valid_b} (call toolbox.help('<branch>') for methods)."

    m_kw = re.search(r"TypeError:\s*(?:[A-Za-z0-9_.]+\.)?([A-Za-z0-9_]+)\(\)\s+(got an unexpected keyword argument ['\"][^'\"]+['\"]|missing \d+ required positional argument[^;\n]+|takes \d+ positional argument[^;\n]+)", raw)
    if m_kw:
        fn_name, detail = m_kw.group(1), m_kw.group(2).strip()
        for bname, (_, mspecs) in FIELDOS_BRANCH_SPECS.items():
            for m in mspecs:
                if m.name == fn_name or m.backend_attr == fn_name:
                    return f"[SELF-REPAIR HINT] {fn_name}(): {detail}. Exact signature: toolbox.{bname}.{m.signature}"
        return f"[SELF-REPAIR HINT] {fn_name}(): {detail}. Call toolbox.help() to check parameter names."

    m_name = re.search(r"NameError:\s*name ['\"]([A-Za-z0-9_]+)['\"] is not defined", raw)
    if m_name:
        bad_name = m_name.group(1)
        if bad_name in FIELDOS_BRANCH_SPECS:
            return f"[SELF-REPAIR HINT] Use 'toolbox.{bad_name}' (not bare '{bad_name}')."
        flat_methods = {m.name: f"toolbox.{b}.{m.signature}" for b, (_, ms) in FIELDOS_BRANCH_SPECS.items() for m in ms}
        if bad_name in flat_methods:
            return f"[SELF-REPAIR HINT] Use '{flat_methods[bad_name]}' instead of bare '{bad_name}'."
        near_b = difflib.get_close_matches(bad_name, list(FIELDOS_BRANCH_SPECS.keys()), n=2, cutoff=0.5)
        if near_b:
            return f"[SELF-REPAIR HINT] '{bad_name}' is not defined. Did you mean toolbox.{near_b[0]}?"

    return ""


class BranchNamespace:
    """Shallow ArVOS driver branch (e.g., `toolbox.files`, `toolbox.cloud`, `toolbox.search`)."""

    def __init__(
        self,
        branch_name: str,
        specs: Tuple[BranchMethodSpec, ...],
        backend: Any = None,
        policy_gate: Optional[Callable[[str, str, Dict[str, Any]], Tuple[bool, str]]] = None,
        custom_handlers: Optional[Dict[str, Callable[..., Any]]] = None,
    ) -> None:
        self._branch_name = branch_name
        self._specs = {m.name: m for m in specs}
        self._backend = backend
        self._policy_gate = policy_gate
        self._custom_handlers = dict(custom_handlers or {})

    def help(self) -> str:
        return format_progressive_help(self._branch_name)

    def _invoke(self, mspec: BranchMethodSpec, *args: Any, **kwargs: Any) -> Any:
        if callable(self._policy_gate):
            allowed, reason = self._policy_gate(
                self._branch_name,
                mspec.name,
                {
                    "args": args,
                    "kwargs": kwargs,
                    "trust_tier": mspec.trust_tier,
                    "mutating": mspec.mutating,
                    "outbound": mspec.outbound,
                    "untrusted_source": mspec.untrusted_source,
                },
            )
            if not allowed:
                raise PermissionError(f"[POLICY BLOCK] toolbox.{self._branch_name}.{mspec.name}: {reason}")

        handler = self._custom_handlers.get(mspec.name)
        if handler is None and self._backend is not None and mspec.backend_attr:
            handler = getattr(self._backend, mspec.backend_attr, None)
        if not callable(handler):
            raise NotImplementedError(f"toolbox.{self._branch_name}.{mspec.name} is not wired in this runtime yet.")

        try:
            res = handler(*args, **kwargs)
        except TypeError as te:
            hint = build_surgical_repair_hint(te, branch_hint=self._branch_name)
            raise TypeError(f"{te} {hint}".strip()) from None

        if isinstance(res, str) and len(res) > contracts.MAX_OBS_CHARS:
            return contracts.clamp_text(res, contracts.MAX_OBS_CHARS)
        return res

    def __getattr__(self, item: str) -> Any:
        if item.startswith("_"):
            raise AttributeError(f"BranchNamespace('{self._branch_name}') has no attribute '{item}'")
        mspec = self._specs.get(item)
        if mspec is not None:
            def _call(*args: Any, **kwargs: Any) -> Any:
                return self._invoke(mspec, *args, **kwargs)
            _call.__name__ = mspec.name
            _call.__doc__ = f"toolbox.{self._branch_name}.{mspec.signature} — {mspec.summary}"
            return _call
        err = AttributeError(f"BranchNamespace('{self._branch_name}') has no attribute '{item}'")
        hint = build_surgical_repair_hint(err, branch_hint=self._branch_name)
        raise AttributeError(f"{err} {hint}".strip())

    def __repr__(self) -> str:
        return f"<{OS_NAME} Branch toolbox.{self._branch_name}: {', '.join(self._specs.keys())}>"


class FieldOSKernel:
    """
    Root `toolbox` object exposed inside the Workbench.
    Provides shallow branches (`toolbox.files`, `toolbox.cloud`, `toolbox.search`,
    `toolbox.memory`, `toolbox.manager`, `toolbox.media`, `toolbox.system`),
    progressive `toolbox.help(branch)`, policy gating, and 1-line surgical self-repair.
    """

    def __init__(
        self,
        backend: Any = None,
        policy_gate: Optional[Callable[[str, str, Dict[str, Any]], Tuple[bool, str]]] = None,
        allowed_branches: Optional[Iterable[str]] = None,
        branch_overrides: Optional[Dict[str, Dict[str, Callable[..., Any]]]] = None,
    ) -> None:
        self._backend = backend
        self._policy_gate = policy_gate
        self._allowed_branches = {str(b).strip().lower() for b in allowed_branches} if allowed_branches is not None else None
        self._branches: Dict[str, BranchNamespace] = {}
        ov = branch_overrides or {}
        with _BRANCH_LOCK:
            spec_items = list(FIELDOS_BRANCH_SPECS.items())
            reg_handlers = {k: dict(v) for k, v in _CUSTOM_BRANCH_HANDLERS.items()}
        for bname, (_, mspecs) in spec_items:
            if self._allowed_branches is not None and bname not in self._allowed_branches:
                continue
            merged_h = dict(reg_handlers.get(bname) or {})
            if isinstance(ov.get(bname), dict):
                merged_h.update(ov[bname])
            self._branches[bname] = BranchNamespace(
                branch_name=bname,
                specs=mspecs,
                backend=backend,
                policy_gate=policy_gate,
                custom_handlers=merged_h,
            )

    def help(self, branch: str = "") -> str:
        return format_progressive_help(branch, allowed_branches=self._allowed_branches)

    def branches(self) -> List[str]:
        return list(self._branches.keys())

    def tree(self) -> Dict[str, Any]:
        return describe_kernel_tree()

    _BRANCH_ALIASES: Dict[str, str] = {
        "pc": "system",
        "system_info": "system",
        "sys": "system",
        "hardware": "system",
        "fs": "files",
        "file": "files",
        "lore": "memory",
        "knowledge": "memory",
        "web": "search",
        "diag": "manager",
        "diagnostics": "manager",
        "gauntlet": "manager",
    }

    def __getattr__(self, item: str) -> Any:
        if item.startswith("_"):
            raise AttributeError(f"toolbox has no attribute '{item}'")
        target = self._BRANCH_ALIASES.get(item.lower(), item)
        if target in self._branches:
            return self._branches[target]
        if target in FIELDOS_BRANCH_SPECS and self._allowed_branches is not None and target not in self._allowed_branches:
            raise PermissionError(f"[SCOPE] Branch 'toolbox.{target}' is disabled by the active preset.")
        err = AttributeError(f"toolbox has no attribute '{item}'")
        hint = build_surgical_repair_hint(err)
        raise AttributeError(f"{err} {hint}".strip())

    def __repr__(self) -> str:
        return f"<{OS_NAME} toolbox ({OS_CODENAME} v{OS_VERSION}): {', '.join(self._branches.keys())}>"


def build_live_toolbox(
    backend: Any = None,
    policy_gate: Optional[Callable[[str, str, Dict[str, Any]], Tuple[bool, str]]] = None,
    allowed_branches: Optional[Iterable[str]] = None,
    branch_overrides: Optional[Dict[str, Dict[str, Callable[..., Any]]]] = None,
) -> FieldOSKernel:
    return FieldOSKernel(
        backend=backend,
        policy_gate=policy_gate,
        allowed_branches=allowed_branches,
        branch_overrides=branch_overrides,
    )


def run_self_test() -> str:
    dash = build_dashboard(
        preset_name="Roleplay & Lore",
        policy_profile="chill",
        workspace_id="lore_main",
        workspace_mode="roleplay",
        active_model="gemma-4-E4B-it-Q4_K_M.gguf",
        explorer_roots=["vault_files", "knowledge"],
        cloud_hosts_summary=["Gofile:Guest", "Litterbox:Ready"],
        active_jobs_count=1,
        allowed_branches=["memory", "media"],
    )
    assert len(dash) <= MAX_DASHBOARD_CHARS, f"Dashboard exceeded budget: {len(dash)}"
    assert f"[{OS_NAME} | {OS_CODENAME} v{OS_VERSION}]" in dash and "Toolbox Branches: memory, media" in dash

    h_root = format_progressive_help()
    h_files = format_progressive_help("files")
    h_typo = format_progressive_help("filse")
    assert f"{OS_NAME} TOOLBOX" in h_root and "toolbox.cloud" in h_root
    assert "toolbox.files.read(path)" in h_files
    assert "Did you mean: files" in h_typo

    hint_attr = build_surgical_repair_hint("AttributeError: BranchNamespace('cloud') has no attribute 'shrae'")
    assert "[SELF-REPAIR HINT]" in hint_attr and "toolbox.cloud.share" in hint_attr, hint_attr
    hint_kw = build_surgical_repair_hint("TypeError: share() got an unexpected keyword argument 'ttl'")
    assert "[SELF-REPAIR HINT]" in hint_kw and "expire='24h'" in hint_kw, hint_kw
    hint_name = build_surgical_repair_hint("NameError: name 'files' is not defined")
    assert "[SELF-REPAIR HINT]" in hint_name and "toolbox.files" in hint_name, hint_name

    class _FakeVault:
        def read_file(self, path: str) -> str:
            return f"READ:{path}"
        def write_file(self, path: str, content: str, append: bool = False) -> str:
            return f"WROTE:{path}:{len(content)}"

    blocked_calls: List[str] = []
    def _gate(branch: str, method: str, meta: Dict[str, Any]) -> Tuple[bool, str]:
        if meta.get("mutating"):
            blocked_calls.append(f"{branch}.{method}")
            return False, "Read-only test policy"
        return True, "ok"

    tb = build_live_toolbox(backend=_FakeVault(), policy_gate=_gate, allowed_branches=["files", "search"])
    assert tb.files.read("notes.md") == "READ:notes.md"
    try:
        tb.files.write("notes.md", "hi")
        raise AssertionError("Expected policy_gate PermissionError")
    except PermissionError:
        pass
    assert blocked_calls == ["files.write"]

    try:
        _ = tb.files.reed
        raise AssertionError("Expected AttributeError with self-repair hint")
    except AttributeError as ae:
        assert "[SELF-REPAIR HINT]" in str(ae) and "toolbox.files.read" in str(ae)

    try:
        _ = tb.system
        raise AssertionError("Expected scope PermissionError")
    except PermissionError:
        pass

    # Custom ArVOS branch registration SDK check (AVS-1000-D0)
    reg = register_branch(
        "dice_sdk_test",
        "Test custom branch for ArVOS fork SDK.",
        [{"name": "roll", "signature": "roll(sides=20)", "summary": "Roll a die.", "handler": lambda sides=20: f"ROLLED:d{sides}"}],
    )
    assert reg["ok"] and "dice_sdk_test" in list_branch_names()
    tb_ext = build_live_toolbox()
    assert tb_ext.dice_sdk_test.roll(12) == "ROLLED:d12"
    assert "toolbox.dice_sdk_test.roll(sides=20)" in tb_ext.help("dice_sdk_test")
    assert unregister_branch("dice_sdk_test")["ok"] and "dice_sdk_test" not in list_branch_names()

    return "KERNEL_SELFTEST_OK"

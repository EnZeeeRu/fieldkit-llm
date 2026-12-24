# Security Policy & Threat Model — Fieldkit LLM (AVS) / FieldOS

Fieldkit LLM (`v11.2.4 — Granite`) is a local-first, zero-telemetry portable AI workstation distributed under the **MIT License ("AS IS")**. Security boundaries are enforced deterministically in Python at the execution edge rather than relying solely on LLM prompt instructions.

---

## 1. What FieldOS Protects Against

| Boundary | Module | Enforcement Mechanism |
| :--- | :--- | :--- |
| **Secret & Credential Leaks** | `fieldkit/policy.py`, `fieldkit/file_hosts.py`, `fieldkit/error_hub.py`, `assistant_server.py` | Unconditional denylist blocking reads, `/api/source_preview`, or outbound uploads of `api_keys_vault.json`, `.env*`, `strongbox.json`, `*.avsvault`, SSH/private keys, `memory_core.db`, and `stock_vault/*`. Deterministic secret scrubbing on all logs and bug reports. |
| **Compositional Exfiltration ($S_1 \circ S_2$)** | `fieldkit/policy.py` (`TurnTaintTracker`) | When a turn ingests untrusted external data (`toolbox.search.web`, `search.open`, `search.world`, `cloud.browse`, `cloud.pull`, `system.mcp_call`), chaining into outbound sinks (`cloud.share`, `cloud.delete_drop`, `system.run_cmd`, `files.write_desktop`) is deterministically blocked unless explicitly requested by the user. |
| **Path Traversal & Symlink Escapes** | `fieldkit/policy.py` (`is_path_within_roots`), `fieldkit/modpack.py`, `assistant_server.py` | `os.path.realpath` canonicalization confines file reads/writes, `/api/source_preview` (Safe Auto + LAN cloud-root boundary enforcement), and `.avspack.zip` extractions inside allowed Explorer roots. |
| **SSRF & DNS Rebinding** | `fieldkit/security.py`, `fieldkit/mcp_bridge.py` | Validates `Host`, `Origin`, and `Sec-Fetch-Site` headers; blocks loopback (`127.0.0.0/8`, `::1`) and cloud metadata (`169.254.169.254`) unconditionally—even when `allow_private_lan=True` is opted in for self-hosted NAS/MinIO. |
| **At-Rest Local Encryption** | `fieldkit/strongbox.py` | AES-256-GCM with per-write random 96-bit nonces, `scrypt` KDF, optional TOTP 2FA, pre-seal `WAL TRUNCATE` across `memory_core.db`, `job_queue.db`, `vt_cache.db`, `file_hosts.db`, and `workspaces/*/rag_index.db`, plus Panic Lock (`Ctrl+Shift+L`). |
| **Plugin & OTA Supply Chain** | `fieldkit/script_shield.py`, `fieldkit/updater.py`, `fieldkit/project_meta.py` | SHA-256 content pinning for approved plugins/MCP tools, AST scanning, source-code-locked `GITHUB_REPO` (immune to runtime config tampering), and optional PEP 458 / Ed25519 `manifest.sig` verification. |
| **Zero-CDN Offline Purity** | `ui_studio.html`, `fieldkit/ui/icons.js`, `fieldkit/ui/search.js`, `fieldkit/web_explorer.py` | Zero external CDN scripts/CSS or third-party favicon beacons on page boot. All UI icons render from a local inline SVG sprite; interactive 2D Leaflet tiles load strictly on demand when online and fall back to offline 3D Vector Earth. |

---

## 2. Explicit Scope Boundaries (What Requires a VM or Container)

- **Polyglot In-Process / Subprocess Workbench (`fieldkit/workbench.py`)** is an application-level safety gate (`Safe Auto` vs. `Full PC`), **not** a kernel-level hypervisor.
- Switching Workbench Trust to **`Full PC`** (`full_pc`) or running arbitrary native binaries / untrusted third-party `.exe` scripts grants host-user privileges. If you want to detonate unknown malware or untrusted native executables, run Fieldkit LLM inside an isolated VM or container (`deploy/Dockerfile`).
- **Zero Telemetry / No Phone-Home:** Fieldkit LLM never transmits analytics, prompts, or error logs in the background. Bug reports (`POST /api/errors/send_report`) only fire when explicitly clicked by the user and pass through `fieldkit/error_hub.py`'s secret scrubber first.

---

## 3. Reporting a Vulnerability or Broken Integration

1. **Preferred (Direct Email):** Send a secret-scrubbed `FK-TKT-*` report or security advisory to **`enzeeeru@proton.me`** (or the `SUPPORT_EMAIL` configured in your fork's `fieldkit/project_meta.py`).
2. **Non-Sensitive Bugs / Broken Scripts:** Use **Settings -> Diagnostics -> Bug Reporter** (`📨 Send Report Now` or `🐙 Open GitHub Issue`).
3. **Never** post raw API keys, Strongbox passphrases, or private chat transcripts in public GitHub issues.

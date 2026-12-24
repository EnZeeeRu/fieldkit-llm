"""
fieldkit/error_hub.py — Unified Error Auditing Hub Secret-Redaction Scrubber, Correlation IDs & Support Ticket Engine (AVS-910-A2).

100% Python standard library. Guarantees:
1. Deterministic secret redaction across ERR-01..ERR-22 BEFORE any message, detail, traceback,
   or hook payload hits `error_audit.log`, `STATE["last_debug"]`, `STATE["error_history"]`, or UI JSON:
   - Layer A: Pattern-based scrubber (OpenAI/Anthropic/Gemini/Groq/HF/GitHub/AWS/Slack/Telegram
     tokens, Bearer/Basic auth headers, URL credentials, query/JSON secret fields, JWTs, PEM private
     keys, Strongbox AVS-XXXX-XXXX-XXXX recovery codes).
   - Layer B: Live unlocked Strongbox secret fingerprinting (delegates directly into
     `StrongboxManager.scrub_unlocked_secrets()` so raw keys never leave Strongbox's RAM buffers,
     scrubbing exact, URL-encoded, and Base64 variants with `[REDACTED:SBX:<6-hex-fp>]`).
   - Layer C: Active BYOK/service vault secret fingerprinting when Strongbox is disabled
     (`[REDACTED:VAULT:<6-hex-fp>]`).
2. UUID v4 Correlation IDs (`X-Fieldkit-Correlation-ID` / `AVS_CORRELATION_ID`) stored in `contextvars`
   and propagated seamlessly across Frontend -> FastAPI Middleware -> Error Hub -> Polyglot/Workbench Workers.
3. Deterministic Support Ticket Reports (`FK-TKT-YYYYMMDD-XXXXXX`):
   - Every error entry stamps a deterministic Ticket ID linked to its UUID correlation ID.
   - `build_support_ticket_bundle()` builds a 100% secret-scrubbed diagnostic bundle (ticket header,
     OS/Python/SQLite/AVS version, scrubbed `error_audit.log` slice — zero chat logs, zero memory
     vault, zero workspace files, zero keys) for opt-in user submission to `enzeeeru@proton.me`.

CLI Self-Test: `python -m fieldkit.error_hub selftest`
"""
from __future__ import annotations

import base64
import contextlib
import contextvars
import hashlib
import json
import os
import platform
import re
import sqlite3
import sys
import threading
import time
import smtplib
import urllib.error
import urllib.parse
import urllib.request
import uuid
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

from fieldkit import project_meta

SUPPORT_TICKET_EMAIL = project_meta.get_support_email()
BUG_REPORT_CATEGORIES: Tuple[Dict[str, str], ...] = (
    {"id": "broken_script", "label": "Broken Script / Custom Tool"},
    {"id": "broken_integration", "label": "Broken API / MCP / Cloud Integration"},
    {"id": "broken_library", "label": "Missing / Broken Python Library"},
    {"id": "osint_feed", "label": "World Pulse / OSINT Feed Issue"},
    {"id": "windshield_ui", "label": "Windshield UI / Visual Bug"},
    {"id": "general_bug", "label": "General Bug / Crash Report"},
)
CORRELATION_ID_HEADER = "X-Fieldkit-Correlation-ID"
CORRELATION_ID_ENV = "AVS_CORRELATION_ID"
_SAFE_CID_RE = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
_TICKET_ID_RE = re.compile(r"^FK-TKT-\d{8}-[0-9A-F]{6}$")

_CORRELATION_ID_VAR: contextvars.ContextVar[str] = contextvars.ContextVar("avs_correlation_id", default="")

_SCRUBBER_LOCK = threading.RLock()
_STRONGBOX_SCRUBBER: Optional[Callable[[str], str]] = None
_EXTRA_SECRETS_PROVIDER: Optional[Callable[[], Iterable[str]]] = None


def new_correlation_id() -> str:
    return str(uuid.uuid4())


def normalize_correlation_id(raw: Optional[str]) -> str:
    cand = str(raw or "").strip()
    if cand and _SAFE_CID_RE.match(cand):
        return cand
    return new_correlation_id()


def get_correlation_id(create_if_missing: bool = False) -> str:
    cur = _CORRELATION_ID_VAR.get()
    if cur:
        return cur
    if create_if_missing:
        return new_correlation_id()
    return ""


def set_correlation_id(cid: Optional[str]) -> contextvars.Token:
    return _CORRELATION_ID_VAR.set(normalize_correlation_id(cid))


def reset_correlation_id(token: contextvars.Token) -> None:
    try:
        _CORRELATION_ID_VAR.reset(token)
    except Exception:
        pass


@contextlib.contextmanager
def correlation_scope(cid: Optional[str] = None) -> Iterator[str]:
    norm = normalize_correlation_id(cid)
    tok = _CORRELATION_ID_VAR.set(norm)
    try:
        yield norm
    finally:
        reset_correlation_id(tok)


def is_valid_ticket_id(ticket_id: Optional[str]) -> bool:
    return bool(_TICKET_ID_RE.match(str(ticket_id or "").strip().upper()))


def generate_ticket_id(
    correlation_id: Optional[str] = None,
    *,
    code: str = "",
    source: str = "",
    date_ymd: Optional[str] = None,
) -> str:
    """
    Generates a deterministic, human-readable Support Ticket ID (`FK-TKT-YYYYMMDD-XXXXXX`)
    tied to the event's correlation ID so logs, UI banners, and exported bundles match 1:1.
    """
    cid = normalize_correlation_id(correlation_id)
    ymd = str(date_ymd or time.strftime("%Y%m%d")).strip()
    if not re.match(r"^\d{8}$", ymd):
        ymd = time.strftime("%Y%m%d")
    seed = f"{cid}|{str(code or '').strip()}|{str(source or '').strip()}".encode("utf-8", errors="ignore")
    short_hex = hashlib.sha256(seed).hexdigest()[:6].upper()
    return f"FK-TKT-{ymd}-{short_hex}"


def register_strongbox_scrubber(fn: Optional[Callable[[str], str]]) -> None:
    """Registers a callback (e.g. `STRONGBOX.scrub_unlocked_secrets`) that scrubs live unlocked secrets in-place."""
    global _STRONGBOX_SCRUBBER
    with _SCRUBBER_LOCK:
        _STRONGBOX_SCRUBBER = fn


def register_extra_secrets_provider(fn: Optional[Callable[[], Iterable[str]]]) -> None:
    """Registers a fallback provider yielding active BYOK/service secret strings for fingerprinting."""
    global _EXTRA_SECRETS_PROVIDER
    with _SCRUBBER_LOCK:
        _EXTRA_SECRETS_PROVIDER = fn


def secret_fingerprint(secret_value: str | bytes) -> str:
    raw = secret_value.encode("utf-8", errors="ignore") if isinstance(secret_value, str) else bytes(secret_value)
    return hashlib.sha256(raw).hexdigest()[:6]


# Ordered pattern scrubbers (most specific multi-line / structured tokens first)
_PEM_BLOCK_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.IGNORECASE,
)
_RECOVERY_CODE_RE = re.compile(r"\bAVS-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}\b", re.IGNORECASE)
_PROVIDER_TOKEN_PATTERNS: Tuple[Tuple[str, re.Pattern], ...] = (
    ("OPENAI_KEY", re.compile(r"\bsk-(?:proj-|svcacct-|admin-|live-|test-)?[A-Za-z0-9_-]{16,}\b")),
    ("ANTHROPIC_KEY", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b")),
    ("OPENROUTER_KEY", re.compile(r"\bsk-or-v\d+-[A-Za-z0-9_-]{16,}\b")),
    ("GOOGLE_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("GROQ_KEY", re.compile(r"\bgsk_[0-9A-Za-z_-]{16,}\b")),
    ("HF_TOKEN", re.compile(r"\bhf_[0-9A-Za-z]{20,}\b")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("AWS_KEY", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("SLACK_TOKEN", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{12,}\b")),
    ("TELEGRAM_TOKEN", re.compile(r"\b\d{7,12}:[A-Za-z0-9_-]{25,}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")),
)
_AUTH_HEADER_RE = re.compile(
    r"((?:authorization|x-api-key|x-fieldkit-token|x-avs-token|x-avs-strongbox|x-mcp-token|cookie|set-cookie)\s*[:=]\s*(?:bearer\s+|basic\s+)?)([^\s'\",;\]\}]{6,})",
    re.IGNORECASE,
)
_BEARER_RE = re.compile(r"\b(Bearer|Basic)\s+([A-Za-z0-9._~+/=-]{10,})", re.IGNORECASE)
_URL_CREDS_RE = re.compile(r"(https?://|ftps?://|wss?://)([^:@/\s]{1,64}):([^@/\s]{3,128})@", re.IGNORECASE)
_QUERY_SECRET_RE = re.compile(
    r"([?&](?:api_?key|access_?token|refresh_?token|token|client_?secret|secret|password|passwd|auth|key)=)([^&\s'\"\)\]]+)",
    re.IGNORECASE,
)
_JSON_KV_SECRET_RE = re.compile(
    r'(["\']?(?:api_?key|client_?secret|bot_?token|access_?token|refresh_?token|session_?token|password|passwd|master_?password|recovery_?code|totp_?secret|private_?key|mcp_?auth_?token|github_?token|virustotal_?api_?key|remote_?api_?key)["\']?\s*[:=]\s*["\'])([^"\']{4,})(["\'])',
    re.IGNORECASE,
)


def _scrub_literal_secrets(text: str, secrets_iter: Iterable[str], tag_prefix: str = "VAULT") -> str:
    if not text:
        return text
    uniq = sorted(
        {str(s).strip() for s in secrets_iter if isinstance(s, str) and len(str(s).strip()) >= 6},
        key=len,
        reverse=True,
    )
    out = text
    for sec in uniq:
        fp = secret_fingerprint(sec)
        repl = f"[REDACTED:{tag_prefix}:{fp}]"
        if sec in out:
            out = out.replace(sec, repl)
        quoted = urllib.parse.quote(sec, safe="")
        if quoted != sec and quoted in out:
            out = out.replace(quoted, repl)
        b64 = base64.b64encode(sec.encode("utf-8", errors="ignore")).decode("ascii")
        if len(b64) >= 8 and b64 in out:
            out = out.replace(b64, repl)
    return out


def scrub_secrets(text: Any, *, extra_secrets: Optional[Iterable[str]] = None) -> str:
    """
    Deterministically scrubs unlocked Strongbox secrets, active vault secrets, and
    known API-key / credential patterns from `text`. Safe and idempotent.
    """
    if text is None:
        return ""
    out = str(text)
    if not out:
        return ""

    # 1. Explicit caller-supplied secrets
    if extra_secrets is not None:
        out = _scrub_literal_secrets(out, extra_secrets, tag_prefix="SECRET")

    # 2. Live unlocked Strongbox scrubber (runs inside StrongboxManager lock so raw keys never leave RAM cache)
    with _SCRUBBER_LOCK:
        sb_fn = _STRONGBOX_SCRUBBER
        vault_fn = _EXTRA_SECRETS_PROVIDER

    if callable(sb_fn):
        try:
            out = str(sb_fn(out))
        except Exception:
            pass

    if callable(vault_fn):
        try:
            vals = vault_fn()
            if vals:
                out = _scrub_literal_secrets(out, vals, tag_prefix="VAULT")
        except Exception:
            pass

    # 3. Deterministic regex patterns
    out = _PEM_BLOCK_RE.sub("[REDACTED:PRIVATE_KEY]", out)
    out = _RECOVERY_CODE_RE.sub("[REDACTED:RECOVERY_CODE]", out)
    for label, pat in _PROVIDER_TOKEN_PATTERNS:
        out = pat.sub(f"[REDACTED:{label}]", out)
    out = _URL_CREDS_RE.sub(
        lambda m: m.group(0) if m.group(3).startswith("[REDACTED:") else f"{m.group(1)}{m.group(2)}:[REDACTED:URL_PASS]@",
        out,
    )
    out = _QUERY_SECRET_RE.sub(
        lambda m: m.group(0) if m.group(2).startswith("[REDACTED:") else (m.group(1) + "[REDACTED:QUERY_SECRET]"),
        out,
    )
    out = _JSON_KV_SECRET_RE.sub(
        lambda m: m.group(0) if m.group(2).startswith("[REDACTED:") else (m.group(1) + "[REDACTED:FIELD]" + m.group(3)),
        out,
    )
    out = _AUTH_HEADER_RE.sub(
        lambda m: m.group(0) if m.group(2).startswith("[REDACTED:") else (m.group(1) + "[REDACTED:HEADER]"),
        out,
    )
    out = _BEARER_RE.sub(
        lambda m: m.group(0) if m.group(2).startswith("[REDACTED:") else (m.group(1) + " [REDACTED:TOKEN]"),
        out,
    )
    return out


def scrub_payload(obj: Any, *, extra_secrets: Optional[Iterable[str]] = None) -> Any:
    """Recursively scrubs strings inside dicts/lists/tuples without mutating the input."""
    if isinstance(obj, str):
        return scrub_secrets(obj, extra_secrets=extra_secrets)
    if isinstance(obj, dict):
        return {k: scrub_payload(v, extra_secrets=extra_secrets) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub_payload(v, extra_secrets=extra_secrets) for v in obj]
    if isinstance(obj, tuple):
        return tuple(scrub_payload(v, extra_secrets=extra_secrets) for v in obj)
    return obj


# =============================================================================
# UNIFIED TICKET LOG FORMATTER & SUPPORT BUNDLE GENERATOR
# =============================================================================
def format_unified_log_line(
    *,
    code: str,
    ticket_id: str,
    correlation_id: str,
    source: str,
    title: str,
    message: str,
    detail: str = "",
    ts_full: Optional[str] = None,
) -> str:
    ts = str(ts_full or time.strftime("%Y-%m-%d %H:%M:%S"))
    s_src = scrub_secrets(str(source or "system").strip() or "system")
    s_title = scrub_secrets(str(title or "Subsystem Error").strip() or "Subsystem Error")
    s_msg = scrub_secrets(str(message or "Unknown error").strip() or "Unknown error")
    s_det = scrub_secrets(str(detail or "").strip())[:400]
    line = (
        f"[{ts}] [{str(code or 'ERR-UNIFIED')}] [tkt={ticket_id}] [cid={correlation_id}] [{s_src}] "
        f"{s_title} | {s_msg}"
        + (f" | Detail: {s_det}" if s_det else "")
    )
    return line


def find_ticket_entries(
    log_path: Optional[Path],
    *,
    ticket_id: str = "",
    error_history: Optional[Sequence[Dict[str, Any]]] = None,
    max_lines: int = 80,
) -> Dict[str, Any]:
    """Finds scrubbed error history cards and error_audit.log lines matching `ticket_id` (or correlation ID)."""
    q = str(ticket_id or "").strip()
    q_up = q.upper()
    matched_cards: List[Dict[str, Any]] = []
    for item in (error_history or ()):
        if not isinstance(item, dict):
            continue
        t_val = str(item.get("ticket_id") or "").upper()
        c_val = str(item.get("correlation_id") or "")
        if not q or t_val == q_up or c_val == q:
            matched_cards.append(scrub_payload(dict(item)))

    matched_lines: List[str] = []
    recent_lines: List[str] = []
    lp = Path(log_path) if log_path is not None else None
    if lp is not None and lp.exists() and lp.is_file():
        try:
            all_lines = lp.read_text(encoding="utf-8", errors="replace").splitlines()
            scrubbed_all = [scrub_secrets(ln) for ln in all_lines[-max(200, int(max_lines)):]]
            recent_lines = scrubbed_all[-max(1, min(120, int(max_lines))):]
            if q:
                for ln in scrubbed_all:
                    if q_up in ln.upper() or q in ln:
                        matched_lines.append(ln)
            else:
                matched_lines = list(recent_lines)
        except Exception:
            pass

    return {
        "query": q,
        "matched_cards": matched_cards,
        "matched_lines": matched_lines[-max(1, min(120, int(max_lines))):],
        "recent_lines": recent_lines,
    }


def build_support_ticket_bundle(
    log_path: Optional[Path],
    *,
    ticket_id: str = "",
    error_history: Optional[Sequence[Dict[str, Any]]] = None,
    app_version: str = "",
    app_codename: str = "",
    sqlite_version: Optional[str] = None,
    user_note: str = "",
    category: str = "general_bug",
    target_component: str = "",
    support_email: str = "",
    max_log_lines: int = 50,
    extra_secrets: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """
    Constructs a 100% secret-scrubbed, zero-telemetry Support Ticket Report bundle
    encouraging the user to send their scrubbed error logs & ticket ID to `enzeeeru@proton.me`.
    Strictly excludes chat messages, memory vault, workspace files, API keys, and Strongbox secrets.
    """
    eff_ver = str(app_version or project_meta.FIELDKIT_RUNTIME_VERSION).strip()
    eff_code = str(app_codename or project_meta.FIELDKIT_RUNTIME_CODENAME).strip()
    lookup = find_ticket_entries(
        log_path,
        ticket_id=ticket_id,
        error_history=error_history,
        max_lines=max_log_lines,
    )
    cards = lookup["matched_cards"]
    primary = cards[0] if cards else {}

    resolved_tkt = str(primary.get("ticket_id") or "").strip().upper()
    if not resolved_tkt:
        cand_q = str(ticket_id or "").strip().upper()
        resolved_tkt = cand_q if is_valid_ticket_id(cand_q) else generate_ticket_id(get_correlation_id(create_if_missing=True), code="ERR-SUPPORT", source="support_bundle")

    resolved_cid = str(primary.get("correlation_id") or get_correlation_id(create_if_missing=True))
    err_code = str(primary.get("code") or "ERR-UNIFIED")
    err_title = scrub_secrets(str(primary.get("title") or f"{project_meta.PROJECT_NAME} Support Ticket"))
    err_source = scrub_secrets(str(primary.get("source") or "system"))
    err_msg = scrub_secrets(str(primary.get("message") or "(See attached scrubbed error_audit.log lines)"))
    err_fix = scrub_secrets(str(primary.get("fix") or ""))
    clean_note = scrub_secrets(str(user_note or "").strip())[:1000]

    sq_ver = str(sqlite_version or sqlite3.sqlite_version)
    py_ver = platform.python_version()
    os_desc = f"{platform.system()} {platform.release()} ({platform.machine()})"
    now_utc = time.strftime("%Y-%m-%d %H:%M:%S")
    dest_email = str(support_email or project_meta.get_support_email() or SUPPORT_TICKET_EMAIL).strip()
    clean_cat = re.sub(r"[^a-z0-9_-]", "_", str(category or "general_bug").strip().lower())[:40] or "general_bug"
    clean_comp = scrub_secrets(str(target_component or "").strip(), extra_secrets=extra_secrets)[:120]

    diagnostics = {
        "app_version": f"v{eff_ver} {eff_code}",
        "os": os_desc,
        "python_version": py_ver,
        "sqlite_version": sq_ver,
        "generated_at": now_utc,
        "secrets_scrubbed": True,
        "telemetry_mode": "100% Local / Opt-In User Email Only",
    }

    lines_out: List[str] = [
        "========================================================================",
        f"  {project_meta.PROJECT_NAME.upper()} SUPPORT TICKET REPORT — {resolved_tkt}",
        "========================================================================",
        f"Support Recipient : {dest_email}",
        f"Ticket ID         : {resolved_tkt}",
        f"Correlation ID    : {resolved_cid}",
        f"Error Code        : {err_code} ({err_title})",
        f"Subsystem Source  : {err_source}",
        f"App Version       : {diagnostics['app_version']}",
        f"Host Platform     : {os_desc}",
        f"Python / SQLite   : Python {py_ver} | SQLite {sq_ver}",
        f"Generated At      : {now_utc}",
        "Privacy Guarantee : 100% Secret-Scrubbed (API keys, Strongbox secrets, tokens,",
        "                    chat history, and personal files are excluded).",
        "------------------------------------------------------------------------",
        f"Summary           : {err_msg}",
    ]
    if err_fix:
        lines_out.append(f"Suggested Fix     : {err_fix}")
    if clean_note:
        lines_out.extend([
            "------------------------------------------------------------------------",
            "User Notes (what I was doing when this happened):",
            clean_note,
        ])
    lines_out.extend([
        "------------------------------------------------------------------------",
        f"Matched Ticket Log Entries ({len(lookup['matched_lines'])}):",
    ])
    if lookup["matched_lines"]:
        lines_out.extend(lookup["matched_lines"])
    else:
        lines_out.append("(No exact ticket line matched in error_audit.log — recent tail included below)")

    lines_out.extend([
        "------------------------------------------------------------------------",
        f"Recent Scrubbed error_audit.log Tail (last {len(lookup['recent_lines'])} lines):",
    ])
    if lookup["recent_lines"]:
        lines_out.extend(lookup["recent_lines"])
    else:
        lines_out.append("(error_audit.log is currently empty)")
    lines_out.extend([
        "========================================================================",
        f"To report this issue, send this scrubbed report + ticket ID to: {dest_email}",
    ])

    bundle_text = scrub_secrets("\n".join(lines_out) + "\n")
    subject = f"[{project_meta.PROJECT_NAME} Support] {resolved_tkt} ({err_code}: {err_title[:48]})"
    mail_body_preview = (
        f"Hello,\n\n"
        f"Here is my {project_meta.PROJECT_NAME} support ticket report:\n"
        f"- Ticket ID: {resolved_tkt}\n"
        f"- Correlation ID: {resolved_cid}\n"
        f"- Error: [{err_code}] {err_title}\n"
        f"- Version: {diagnostics['app_version']} | {os_desc} | Python {py_ver} | SQLite {sq_ver}\n"
        + (f"- What happened: {clean_note}\n" if clean_note else "")
        + "\n--- Scrubbed Log Snippet ---\n"
        + "\n".join((lookup["matched_lines"] or lookup["recent_lines"])[-8:])[:900]
        + f"\n\n(Full scrubbed report file: {resolved_tkt}.txt)\n"
    )
    mail_body_preview = scrub_secrets(mail_body_preview)
    mailto_uri = (
        f"mailto:{urllib.parse.quote(dest_email)}"
        f"?subject={urllib.parse.quote(subject)}"
        f"&body={urllib.parse.quote(mail_body_preview)}"
    )

    gh_title = f"[{clean_cat}] {resolved_tkt}: {err_title}"[:120]
    gh_body = scrub_secrets(
        f"### Bug Report ({clean_cat})\n"
        + (f"- **Affected Script / Integration / Library:** `{clean_comp}`\n" if clean_comp else "")
        + f"- **Ticket ID:** `{resolved_tkt}`\n"
        + f"- **Version:** `{diagnostics['app_version']}` | `{os_desc}` | Python `{py_ver}` | SQLite `{sq_ver}`\n"
        + (f"- **Notes:** {clean_note}\n" if clean_note else "")
        + "\n```text\n"
        + "\n".join((lookup["matched_lines"] or lookup["recent_lines"])[-10:])[:1100]
        + "\n```\n",
        extra_secrets=extra_secrets,
    )
    github_issue_url = (
        f"{project_meta.get_github_issues_url()}"
        f"?title={urllib.parse.quote(gh_title)}"
        f"&body={urllib.parse.quote(gh_body)}"
    )

    return {
        "ok": True,
        "ticket_id": resolved_tkt,
        "correlation_id": resolved_cid,
        "category": clean_cat,
        "target_component": clean_comp,
        "error_code": err_code,
        "support_email": dest_email,
        "github_repo": project_meta.get_github_repo(),
        "github_issue_url": github_issue_url,
        "relay_configured": bool(project_meta.get_bug_report_relay_url()),
        "support_prompt": f"Need help? Send this scrubbed report with Ticket ID {resolved_tkt} to {dest_email}.",
        "filename": f"{resolved_tkt}.txt",
        "mailto_uri": mailto_uri,
        "diagnostics": diagnostics,
        "matched_count": len(lookup["matched_lines"]),
        "bundle_text": bundle_text,
    }


def dispatch_bug_report(
    log_path: Optional[Path],
    *,
    category: str = "general_bug",
    target_component: str = "",
    ticket_id: str = "",
    user_note: str = "",
    error_history: Optional[Sequence[Dict[str, Any]]] = None,
    app_version: str = "",
    app_codename: str = "",
    delivery: str = "auto",
    relay_url: str = "",
    smtp_config: Optional[Dict[str, Any]] = None,
    offline_mode: bool = False,
    extra_secrets: Optional[Iterable[str]] = None,
) -> Dict[str, Any]:
    """
    Strictly opt-in, user-clicked bug report dispatcher (zero silent phone-home).
    Builds a 100% secret-scrubbed FK-TKT-* report and sends via:
      1. Configured write-only HTTPS intake relay (`deploy/bug_report_worker.js` -> SUPPORT_EMAIL), OR
      2. Optional user-supplied BYOK SMTP (`smtplib` SSL/STARTTLS, creds kept strictly in api_keys_vault.json), OR
      3. Graceful fallback returning pre-filled `mailto:` + GitHub Issue URLs.
    """
    bundle = build_support_ticket_bundle(
        log_path,
        ticket_id=ticket_id,
        error_history=error_history,
        app_version=app_version,
        app_codename=app_codename,
        user_note=user_note,
        category=category,
        target_component=target_component,
        extra_secrets=extra_secrets,
    )
    mode = str(delivery or "auto").strip().lower()
    eff_relay = str(relay_url or project_meta.get_bug_report_relay_url() or "").strip()

    if offline_mode and mode in ("auto", "relay", "smtp"):
        return {
            **bundle,
            "delivered": False,
            "delivery_mode": "offline_fallback",
            "message": "Offline mode active — use Download .txt, Email client (mailto), or GitHub Issue once online.",
        }

    # Lane 1: Write-only HTTPS Relay (Cloudflare Email-Routing Worker -> SUPPORT_EMAIL)
    if mode in ("auto", "relay") and eff_relay:
        from fieldkit import security as _avs_sec
        ok_u, u_err = _avs_sec.is_safe_public_url(eff_relay)
        if not ok_u:
            return {**bundle, "ok": False, "delivered": False, "delivery_mode": "relay", "error": f"Blocked unsafe relay URL: {u_err}"}
        payload_bytes = json.dumps(
            {
                "ticket_id": bundle["ticket_id"],
                "category": bundle["category"],
                "target_component": bundle["target_component"],
                "support_email": bundle["support_email"],
                "bundle_text": bundle["bundle_text"],
            },
            ensure_ascii=False,
        ).encode("utf-8")
        req = urllib.request.Request(
            eff_relay,
            data=payload_bytes,
            headers={"Content-Type": "application/json", "User-Agent": f"FieldkitLLM/{app_version or project_meta.FIELDKIT_RUNTIME_VERSION}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=12.0) as resp:
                status_code = int(getattr(resp, "status", 200))
                if 200 <= status_code < 300:
                    return {
                        **bundle,
                        "delivered": True,
                        "delivery_mode": "relay",
                        "message": f"Scrubbed ticket {bundle['ticket_id']} delivered via intake relay to {bundle['support_email']}.",
                    }
                return {**bundle, "ok": False, "delivered": False, "delivery_mode": "relay", "error": f"Relay HTTP {status_code}"}
        except Exception as exc:
            return {**bundle, "ok": False, "delivered": False, "delivery_mode": "relay", "error": scrub_secrets(str(exc), extra_secrets=extra_secrets)}

    # Lane 2: Optional BYOK SMTP (user's own outbound mail server — never bundled credentials!)
    scfg = smtp_config if isinstance(smtp_config, dict) else {}
    if mode in ("auto", "smtp") and str(scfg.get("host") or "").strip():
        host = str(scfg.get("host") or "").strip()
        port = int(scfg.get("port") or 587)
        username = str(scfg.get("username") or "").strip()
        password = str(scfg.get("password") or "").strip()
        from_addr = str(scfg.get("from_address") or username or "").strip()
        use_ssl = bool(scfg.get("use_ssl", port == 465))
        if not from_addr:
            return {**bundle, "ok": False, "delivered": False, "delivery_mode": "smtp", "error": "BYOK SMTP requires a sender address."}
        msg = EmailMessage()
        msg["Subject"] = f"[AVS Bug Report] [{bundle['category']}] {bundle['ticket_id']}"
        msg["From"] = from_addr
        msg["To"] = bundle["support_email"]
        msg.set_content(bundle["bundle_text"])
        try:
            if use_ssl:
                with smtplib.SMTP_SSL(host, port, timeout=15.0) as srv_s:
                    if username and password:
                        srv_s.login(username, password)
                    srv_s.send_message(msg)
            else:
                with smtplib.SMTP(host, port, timeout=15.0) as srv_s:
                    srv_s.ehlo()
                    srv_s.starttls()
                    if username and password:
                        srv_s.login(username, password)
                    srv_s.send_message(msg)
            return {
                **bundle,
                "delivered": True,
                "delivery_mode": "smtp",
                "message": f"Scrubbed ticket {bundle['ticket_id']} emailed via BYOK SMTP to {bundle['support_email']}.",
            }
        except Exception as exc:
            return {**bundle, "ok": False, "delivered": False, "delivery_mode": "smtp", "error": scrub_secrets(str(exc), extra_secrets=extra_secrets)}

    # Lane 3: Ready-to-click Mailto / GitHub Issue fallback (always available out of the box)
    return {
        **bundle,
        "delivered": False,
        "delivery_mode": "mailto_or_github",
        "message": (
            f"Scrubbed report {bundle['ticket_id']} is ready. No intake relay or BYOK SMTP is configured — "
            f"click Email ({bundle['support_email']}) or Open GitHub Issue."
        ),
    }


_SWALLOW_RING_LOCK = threading.Lock()
_SWALLOW_RING: List[Dict[str, Any]] = []
_SWALLOW_RING_MAX = 80


def swallow(
    exc: BaseException,
    where: str,
    *,
    level: str = "debug",
    code: str = "ERR-SWALLOW",
    log_path: Optional[Path] = None,
    recorder: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    """
    Centralized replacement for bare `except Exception: pass`.
    Scrubs secrets, stamps a deterministic FK-TKT-* ID + correlation ID, records to an
    in-memory diagnostic ring buffer, optionally appends a scrubbed line to error_audit.log
    or invokes `record_unified_error()`, and NEVER raises.
    """
    try:
        cid = get_correlation_id(create_if_missing=True)
        src = scrub_secrets(str(where or "unknown").strip() or "unknown")[:120]
        msg = scrub_secrets(f"{type(exc).__name__}: {exc}")[:320]
        lvl = str(level or "debug").strip().lower()
        tkt = generate_ticket_id(cid, code=code, source=src)
        rec_obj = {
            "ticket_id": tkt,
            "correlation_id": cid,
            "level": lvl,
            "code": code,
            "where": src,
            "message": msg,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        with _SWALLOW_RING_LOCK:
            _SWALLOW_RING.append(rec_obj)
            if len(_SWALLOW_RING) > _SWALLOW_RING_MAX:
                del _SWALLOW_RING[: len(_SWALLOW_RING) - _SWALLOW_RING_MAX]
        if callable(recorder) and lvl in ("warn", "warning", "error", "critical"):
            try:
                recorder(src, msg, code=code, title=f"Handled Error ({src})", correlation_id=cid)
            except Exception:
                pass
        elif log_path is not None:
            try:
                lp = Path(log_path)
                lp.parent.mkdir(parents=True, exist_ok=True)
                line = format_unified_log_line(
                    code=code,
                    ticket_id=tkt,
                    correlation_id=cid,
                    source=src,
                    title=f"Swallowed [{lvl}]",
                    message=msg,
                )
                with lp.open("a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
            except Exception:
                pass
        return rec_obj
    except Exception:
        return {"ticket_id": "", "where": str(where), "level": str(level), "message": ""}


def get_recent_swallowed(limit: int = 30) -> List[Dict[str, Any]]:
    with _SWALLOW_RING_LOCK:
        return list(_SWALLOW_RING[-max(1, int(limit)):])


def run_self_test() -> str:
    import tempfile

    assert SUPPORT_TICKET_EMAIL == "enzeeeru@proton.me"

    # 1. Correlation ID validation & scope
    cid_gen = new_correlation_id()
    assert len(cid_gen) == 36 and normalize_correlation_id(cid_gen) == cid_gen
    assert normalize_correlation_id("bad id with spaces!!") != "bad id with spaces!!"
    with correlation_scope(cid_gen) as active_cid:
        assert active_cid == cid_gen and get_correlation_id() == cid_gen
    assert get_correlation_id() == ""

    # 2. Deterministic Support Ticket ID generation
    tkt1 = generate_ticket_id(cid_gen, code="ERR-10", source="engine", date_ymd="20261202")
    tkt2 = generate_ticket_id(cid_gen, code="ERR-10", source="engine", date_ymd="20261202")
    assert tkt1 == tkt2 and is_valid_ticket_id(tkt1) and tkt1.startswith("FK-TKT-20261202-")

    # 3. Pattern & live secret scrubbing + idempotence
    canary_openai = "sk-proj-TestCanaryOpenAIKey9876543210"
    canary_gemini = "AIzaSyTestCanaryGeminiKey1234567890"
    canary_groq = "gsk_TestCanaryGroqKey1234567890"
    canary_tg = "123456789:AAHTestCanaryTelegramBotTokenXYZ12345"
    canary_custom = "MyArbitraryUnlockedStrongboxSecret#778899"
    canary_rec = "AVS-ABCD-EF12-3456"
    raw = (
        f"ERR trace openai={canary_openai} gemini={canary_gemini} groq={canary_groq} "
        f"tg={canary_tg} rec={canary_rec} custom={canary_custom} "
        f"url=https://admin:SuperPass99@host.local/?api_key=InlineSecret12345 "
        f"Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTYifQ.sigSecret998877"
    )
    scrubbed = scrub_secrets(raw, extra_secrets=[canary_custom])
    for leak in (canary_openai, canary_gemini, canary_groq, canary_tg, canary_custom, canary_rec, "SuperPass99", "InlineSecret12345", "sigSecret998877"):
        assert leak not in scrubbed, f"Secret leaked after scrub_secrets(): {leak}"
    assert scrub_secrets(scrubbed, extra_secrets=[canary_custom]) == scrubbed, "scrub_secrets() is not idempotent!"

    # 4. Support Ticket Bundle generation & zero-leak audit
    with tempfile.TemporaryDirectory(prefix="avs_tkt_selftest_") as td_s:
        log_p = Path(td_s) / "error_audit.log"
        line = format_unified_log_line(
            code="ERR-10",
            ticket_id=tkt1,
            correlation_id=cid_gen,
            source="gguf_loader",
            title="Engine Crash",
            message=f"Failed with {canary_openai}",
            detail=f"Bearer {canary_custom}",
            ts_full="2026-12-02 13:00:00",
        )
        log_p.write_text(line + "\n", encoding="utf-8")
        bundle = build_support_ticket_bundle(
            log_p,
            ticket_id=tkt1,
            user_note=f"Crashed while testing key {canary_gemini}",
        )
        assert bundle["ok"] and bundle["ticket_id"] == tkt1
        assert bundle["support_email"] == "enzeeeru@proton.me"
        assert "mailto:enzeeeru%40proton.me" in bundle["mailto_uri"]
        assert tkt1 in bundle["bundle_text"] and "enzeeeru@proton.me" in bundle["bundle_text"]
        for leak in (canary_openai, canary_gemini, canary_custom):
            assert leak not in bundle["bundle_text"] and leak not in bundle["mailto_uri"]

    # 5. Bug report dispatch SSRF block & fallback metadata
    bad_rel = dispatch_bug_report(None, category="broken_script", target_component="demo.py", delivery="relay", relay_url="http://127.0.0.1:8000/evil")
    assert bad_rel["ok"] is False and "Blocked unsafe relay URL" in bad_rel.get("error", "")
    fb_rel = dispatch_bug_report(None, category="broken_library", target_component="llama_cpp", delivery="auto", relay_url="")
    assert fb_rel["ok"] is True and fb_rel["delivery_mode"] == "mailto_or_github"
    assert "github.com/" in fb_rel["github_issue_url"] and fb_rel["category"] == "broken_library"
    # 6. Central swallow() helper test (scrubs secrets, stamps ticket, never raises)
    sw_rec = swallow(RuntimeError(f"Secret leak test {canary_openai}"), "selftest.swallow", level="debug")
    assert sw_rec.get("ticket_id", "").startswith("FK-TKT-") and canary_openai not in sw_rec.get("message", "")
    assert any(x.get("where") == "selftest.swallow" for x in get_recent_swallowed(10))
    return "ERROR_HUB_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.error_hub selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))

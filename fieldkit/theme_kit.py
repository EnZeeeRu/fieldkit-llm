"""
fieldkit/theme_kit.py — Modular Theme Kit & Custom CSS Sanitizer (Fieldkit LLM Granite).
Zero third-party dependencies (100% Python stdlib).
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REQUIRED_COLOR_KEYS = ("bg", "sidebar", "panel", "accent", "accent_soft", "text", "border")

VALID_WINDOW_SHAPES = ("editorial_pill", "sharp_bevel", "glossy_aero", "flat_holo", "neon_chamfer")
VALID_CHAT_LAYOUTS = ("editorial", "bubbles")

WINDOW_SHAPE_PRESETS: Dict[str, Dict[str, str]] = {
    "editorial_pill": {
        "radius_window": "16px",
        "radius_card": "12px",
        "radius_bubble": "16px",
        "radius_input": "22px",
        "radius_btn": "10px",
        "backdrop_blur": "14px",
        "shadow_window": "0 18px 48px rgba(0,0,0,0.42)",
    },
    "sharp_bevel": {
        "radius_window": "0px",
        "radius_card": "0px",
        "radius_bubble": "0px",
        "radius_input": "0px",
        "radius_btn": "0px",
        "backdrop_blur": "0px",
        "shadow_window": "inset -1px -1px #0a0a0a, inset 1px 1px #ffffff, inset -2px -2px #808080, inset 2px 2px #dfdfdf",
    },
    "glossy_aero": {
        "radius_window": "14px",
        "radius_card": "12px",
        "radius_bubble": "14px",
        "radius_input": "18px",
        "radius_btn": "18px",
        "backdrop_blur": "16px",
        "shadow_window": "0 12px 34px rgba(0,115,204,0.28), inset 0 1px 0 rgba(255,255,255,0.72)",
    },
    "flat_holo": {
        "radius_window": "3px",
        "radius_card": "3px",
        "radius_bubble": "4px",
        "radius_input": "3px",
        "radius_btn": "3px",
        "backdrop_blur": "4px",
        "shadow_window": "0 4px 16px rgba(0,0,0,0.38)",
    },
    "neon_chamfer": {
        "radius_window": "2px",
        "radius_card": "4px",
        "radius_bubble": "6px",
        "radius_input": "4px",
        "radius_btn": "3px",
        "backdrop_blur": "10px",
        "shadow_window": "0 0 26px rgba(255,42,133,0.34), 0 0 10px rgba(0,240,255,0.22)",
    },
}

SVG_RESPONSE_HEADERS: Dict[str, str] = {
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-cache",
}
DEFAULT_COLORS: Dict[str, str] = {
    "bg": "#0d0e12",
    "sidebar": "#14151c",
    "panel": "#1b1d27",
    "accent": "#7c3aed",
    "accent_soft": "#a78bfa",
    "text": "#e5e7eb",
    "border": "#2b2e3d",
}

_DANGEROUS_CSS_PATTERNS = (
    (re.compile(r"@import\b[^;]*;?", re.I), "Removed blocked @import rule"),
    (re.compile(r"expression\s*\([^)]*\)", re.I), "Removed legacy CSS expression()"),
    (re.compile(r"javascript\s*:", re.I), "Removed javascript: URI"),
    (re.compile(r"data\s*:\s*(?:text/html|application/javascript|text/javascript)", re.I), "Removed active data: URI"),
    (re.compile(r"vbscript\s*:", re.I), "Removed vbscript: URI"),
    (re.compile(r"behavior\s*:[^;{}]*;?", re.I), "Removed IE behavior: directive"),
    (re.compile(r"-moz-binding\s*:[^;{}]*;?", re.I), "Removed -moz-binding directive"),
    (re.compile(r"url\s*\(\s*['\"]?\s*(?:https?:|//|file:|ftp:)[^)]*\)", re.I), "Removed external url() fetch"),
    (re.compile(r"</?script\b[^>]*>", re.I), "Removed embedded script tag"),
)


LEGACY_THEME_ALIASES: Dict[str, str] = {"aether_violet": "obsidian_violet"}


def sanitize_theme_id(raw_id: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_-]", "_", str(raw_id or "").strip()).strip("_-").lower()
    if not clean or clean.startswith("_"):
        return ""
    return LEGACY_THEME_ALIASES.get(clean[:48], clean[:48])


def _clean_color(val: Any, fallback: str) -> str:
    s = str(val or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3,8}", s) or re.fullmatch(r"rgba?\([0-9.,\s%]+\)", s):
        return s
    return fallback


def _hex_luminance(val: str) -> float:
    h = str(val or "").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) < 6 or not re.fullmatch(r"[0-9a-fA-F]{6,8}", h):
        return 0.0
    rgb = [int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(fg: str, bg: str) -> float:
    la, lb = _hex_luminance(fg), _hex_luminance(bg)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _resolve_theme_svg(raw: Dict[str, Any]) -> Tuple[str, str, List[str]]:
    raw_svg_inline = str(raw.get("svg_backdrop_markup") or "").strip()
    if raw_svg_inline:
        clean_markup, warns = sanitize_svg_markup(raw_svg_inline)
        uri, _ = svg_to_safe_data_uri(clean_markup) if clean_markup else ("", [])
        return uri, clean_markup, warns
    cand_u = str(raw.get("svg_backdrop") or "").strip()
    if cand_u.startswith("data:image/svg+xml") and not re.search(
        r"(?:<script|onload=|onclick=|onerror=|javascript:|foreignobject)", cand_u, re.I
    ):
        return cand_u, "", []
    return "", "", []


def _scope_selector_list(selector_str: str, prefix: str) -> str:
    parts = [p.strip() for p in selector_str.split(",") if p.strip()]
    out: List[str] = []
    for p in parts:
        if prefix in p:
            out.append(p)
        elif p == "body" or p.startswith("body.") or p.startswith("body[") or p.startswith("body:"):
            out.append(prefix + p[4:])
        elif p == ":root" or p == "html":
            out.append(prefix)
        else:
            out.append(f"{prefix} {p}")
    return ", ".join(out) if out else prefix



def sanitize_svg_markup(raw_svg: str, max_bytes: int = 128 * 1024) -> Tuple[str, List[str]]:
    """OWASP-hardened 100% stdlib SVG sanitizer (blocks XXE/DOCTYPE, script, foreignObject, on*, external URLs)."""
    warnings: List[str] = []
    txt = str(raw_svg or "").strip()
    if not txt:
        return "", warnings
    if len(txt.encode("utf-8", errors="ignore")) > max_bytes:
        return "", [f"SVG exceeds {max_bytes // 1024} KB limit"]
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", txt, re.I):
        return "", ["Rejected SVG containing DOCTYPE/ENTITY (XXE guard)"]
    if not re.search(r"<svg\b", txt, re.I):
        return "", ["Invalid SVG: missing <svg> root element"]

    for tag in ("script", "foreignObject", "iframe", "object", "embed", "audio", "video", "meta", "link"):
        pat_pair = re.compile(rf"<\s*{tag}\b[^>]*>[\s\S]*?<\s*/\s*{tag}\s*>", re.I)
        pat_self = re.compile(rf"<\s*{tag}\b[^>]*/?\s*>", re.I)
        if pat_pair.search(txt):
            txt = pat_pair.sub("", txt)
            warnings.append(f"Removed blocked <{tag}> element")
        if pat_self.search(txt):
            txt = pat_self.sub("", txt)
            warnings.append(f"Removed blocked <{tag}/> element")

    on_pat = re.compile(r"\s+on[a-zA-Z0-9_-]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)
    if on_pat.search(txt):
        txt = on_pat.sub("", txt)
        warnings.append("Removed inline on* event handler attribute")

    uri_pat = re.compile(r"\s+(?:xlink:)?(?:href|src)\s*=\s*(?:\"[^\"]*(?:javascript:|vbscript:|data:text/html|https?:|//|file:)[^\"]*\"|'[^']*(?:javascript:|vbscript:|data:text/html|https?:|//|file:)[^']*')", re.I)
    if uri_pat.search(txt):
        txt = uri_pat.sub("", txt)
        warnings.append("Removed unsafe or external href/src reference")

    ext_url_pat = re.compile(r"url\s*\(\s*['\"]?\s*(?:https?:|//|file:|javascript:)[^)]*\)", re.I)
    if ext_url_pat.search(txt):
        txt = ext_url_pat.sub("none", txt)
        warnings.append("Removed external CSS url() inside SVG")

    return txt.strip(), warnings


def svg_to_safe_data_uri(raw_svg: str) -> Tuple[str, List[str]]:
    clean, warns = sanitize_svg_markup(raw_svg)
    if not clean:
        return "", warns
    import urllib.parse as _up
    return "data:image/svg+xml;utf8," + _up.quote(clean, safe=":,;/=?@!$'*+"), warns


def _clean_token_val(val: Any, fallback: str) -> str:
    s = str(val or "").strip()
    if not s or len(s) > 160:
        return fallback
    if any(bad in s.lower() for bad in ("javascript:", "expression(", "url(", "</style", "<script")):
        return fallback
    return s


def sanitize_custom_theme_css(raw_css: str, theme_id: str = "custom") -> Tuple[str, List[str]]:
    warnings: List[str] = []
    tid = sanitize_theme_id(theme_id) or "custom"
    css = str(raw_css or "")
    for pat, msg in _DANGEROUS_CSS_PATTERNS:
        if pat.search(css):
            css = pat.sub("", css)
            warnings.append(msg)

    css = css.strip()
    if not css:
        return "", warnings

    prefix = f'body[data-theme-fx="{tid}"]'
    out_lines: List[str] = []
    buf = ""
    depth = 0
    in_at_block = False
    for ch in css:
        if ch == "{":
            header = buf.strip()
            buf = ""
            if depth == 0:
                if header.startswith("@"):
                    in_at_block = True
                    out_lines.append(header + " {")
                else:
                    out_lines.append(_scope_selector_list(header, prefix) + " {")
            elif in_at_block and depth == 1 and not header.lower().startswith(("@", "from", "to")) and not re.match(r"^\d+%$", header):
                out_lines.append("  " + _scope_selector_list(header, prefix) + " {")
            else:
                out_lines.append(header + " {")
            depth += 1
        elif ch == "}":
            body = buf.strip()
            buf = ""
            if body:
                out_lines.append("  " + body)
            depth = max(0, depth - 1)
            if in_at_block and depth == 0:
                in_at_block = False
            out_lines.append("}")
        else:
            buf += ch
    if buf.strip():
        out_lines.append(buf.strip())
    return "\n".join(out_lines), warnings


def normalize_theme_dict(raw: Dict[str, Any], fallback_id: str, source: str = "stock", css_text: str = "") -> Dict[str, Any]:
    tid = sanitize_theme_id(str(raw.get("id") or fallback_id)) or sanitize_theme_id(fallback_id) or "custom_theme"
    raw_colors = raw.get("colors") if isinstance(raw.get("colors"), dict) else {}
    colors = {k: _clean_color(raw_colors.get(k), DEFAULT_COLORS[k]) for k in REQUIRED_COLOR_KEYS}
    clean_css = ""
    css_warnings: List[str] = []
    if css_text:
        if source == "stock":
            clean_css = str(css_text)
        else:
            clean_css, css_warnings = sanitize_custom_theme_css(css_text, tid)
    _wshape = str(raw.get("window_shape") or "").strip().lower()
    if _wshape not in VALID_WINDOW_SHAPES:
        _wshape = (
            "sharp_bevel" if tid == "retro_90s"
            else ("glossy_aero" if tid in ("retro_2000s", "frutiger_aero")
                  else ("flat_holo" if tid == "retro_2010s"
                        else ("neon_chamfer" if tid == "vaporwave" else "editorial_pill")))
        )
    _clay = str(raw.get("chat_layout") or ("bubbles" if tid in ("retro_90s", "retro_2000s") else "editorial")).strip().lower()
    if _clay not in VALID_CHAT_LAYOUTS:
        _clay = "editorial"
    base_toks = dict(WINDOW_SHAPE_PRESETS.get(_wshape) or WINDOW_SHAPE_PRESETS["editorial_pill"])
    raw_toks = raw.get("tokens") if isinstance(raw.get("tokens"), dict) else {}
    _norm_tokens = {k: _clean_token_val(raw_toks.get(k), v) for k, v in base_toks.items()}
    for extra_k in ("font_ui", "font_body", "hud_accent", "hud_style"):
        if raw_toks.get(extra_k):
            _norm_tokens[extra_k] = _clean_token_val(raw_toks.get(extra_k), "")
    _svg_uri, _svg_markup, _svg_warns = _resolve_theme_svg(raw)
    return {
        "id": tid,
        "name": str(raw.get("name") or tid.replace("_", " ").title())[:64],
        "icon": str(raw.get("icon") or "🎨")[:8],
        "category": str(raw.get("category") or ("custom" if source == "custom" else "classic"))[:24],
        "featured": bool(raw.get("featured", True)),
        "has_fx": bool(raw.get("has_fx", bool(clean_css))),
        "order": int(raw.get("order") or (900 if source == "custom" else 100)),
        "tagline": str(raw.get("tagline") or "")[:140],
        "author": str(raw.get("author") or "Local Creator")[:64],
        "version": str(raw.get("version") or "1.0.0")[:24],
        "license": str(raw.get("license") or "MIT")[:32],
        "preview_gradient": str(raw.get("preview_gradient") or f"linear-gradient(135deg,{colors['bg']},{colors['accent']})")[:180],
        "preview_text_color": _clean_color(raw.get("preview_text_color"), colors["text"]),
        "preview_border": str(raw.get("preview_border") or f"1px solid {colors['border']}")[:80],
        "window_shape": _wshape,
        "chat_layout": _clay,
        "tokens": _norm_tokens,
        "svg_backdrop": _svg_uri,
        "svg_backdrop_markup": _svg_markup,
        "svg_warnings": _svg_warns,
        "contrast_bg": contrast_ratio(colors["text"], colors["bg"]),
        "contrast_panel": contrast_ratio(colors["text"], colors["panel"]),
        "colors": colors,
        "css": clean_css,
        "css_warnings": css_warnings,
        "source": source,
    }


class ThemeManager:
    def __init__(self, code_dir: Path, base_dir: Path):
        self.code_dir = Path(code_dir).resolve()
        self.base_dir = Path(base_dir).resolve()
        self.stock_dir = self.code_dir / "fieldkit" / "themes"
        self.custom_dir = self.base_dir / "custom_themes"
        self.themes: Dict[str, Dict[str, Any]] = {}
        self.errors: Dict[str, str] = {}
        self._last_fp: Any = None
        self.reload()

    def _compute_dir_fingerprint(self) -> Any:
        snap: List[Tuple[str, float, int]] = []
        for root_d in (self.stock_dir, self.custom_dir):
            if not root_d.exists():
                continue
            for p in sorted(root_d.rglob("*")):
                if p.is_file() and p.suffix.lower() in (".json", ".css"):
                    try:
                        st = p.stat()
                        snap.append((p.relative_to(root_d).as_posix(), st.st_mtime, st.st_size))
                    except Exception:
                        pass
        return tuple(snap)

    def sync_if_changed(self) -> bool:
        fp = self._compute_dir_fingerprint()
        if fp != self._last_fp:
            self.reload()
            return True
        return False

    def _load_theme_json_file(self, jf: Path, source: str) -> None:
        try:
            raw = json.loads(jf.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Theme JSON must be an object.")
            css_text = ""
            css_rel = str(raw.get("css_file") or "").strip()
            if css_rel:
                css_p = (jf.parent / Path(css_rel).name).resolve()
                if css_p.parent == jf.parent.resolve() and css_p.is_file():
                    css_text = css_p.read_text(encoding="utf-8", errors="replace")
            elif isinstance(raw.get("custom_css"), str):
                css_text = raw["custom_css"]
            fallback_id = jf.parent.name if jf.name.lower() == "theme.json" else jf.stem
            norm = normalize_theme_dict(raw, fallback_id=fallback_id, source=source, css_text=css_text)
            self.themes[norm["id"]] = norm
        except Exception as exc:
            self.errors[jf.name] = str(exc)

    def reload(self) -> Dict[str, Dict[str, Any]]:
        self.themes = {}
        self.errors = {}
        if self.stock_dir.exists():
            for jf in sorted(self.stock_dir.glob("*.json")):
                if jf.name.startswith("_"):
                    continue
                self._load_theme_json_file(jf, "stock")
        if self.custom_dir.exists():
            for item in sorted(self.custom_dir.iterdir()):
                if item.name.startswith("_"):
                    continue
                if item.is_file() and item.suffix.lower() == ".json":
                    self._load_theme_json_file(item, "custom")
                elif item.is_dir():
                    tj = item / "theme.json"
                    if tj.is_file():
                        self._load_theme_json_file(tj, "custom")
        self._last_fp = self._compute_dir_fingerprint()
        return self.themes

    def list_public(self) -> List[Dict[str, Any]]:
        return sorted(self.themes.values(), key=lambda t: (int(t.get("order", 100)), str(t.get("name", "")).lower()))

    def get_theme(self, theme_id: str) -> Optional[Dict[str, Any]]:
        key = str(theme_id or "").strip().lower()
        if key in self.themes:
            return self.themes[key]
        for t in self.themes.values():
            if t["name"].lower() == key or t["id"].lower() == key:
                return t
        return None

    def get_colors_map(self) -> Dict[str, Dict[str, str]]:
        return {tid: dict(t["colors"]) for tid, t in self.themes.items()}

    def export_custom_theme(
        self,
        name: str,
        colors: Dict[str, Any],
        tagline: str = "Custom theme exported from Fieldkit LLM",
        author: str = "Local Creator",
        icon: str = "🎨",
        custom_css: str = "",
        theme_id: str = "",
        preview_gradient: str = "",
        preview_text_color: str = "",
        preview_border: str = "",
        window_shape: str = "editorial_pill",
        chat_layout: str = "editorial",
        svg_backdrop_markup: str = "",
    ) -> Dict[str, Any]:
        tid = sanitize_theme_id(theme_id or name)
        if not tid:
            return {"ok": False, "error": "Invalid theme ID or name."}
        self.custom_dir.mkdir(parents=True, exist_ok=True)
        dest_dir = (self.custom_dir / tid).resolve()
        if self.custom_dir.resolve() not in dest_dir.parents:
            return {"ok": False, "error": "Invalid theme destination path."}
        dest_dir.mkdir(parents=True, exist_ok=True)

        norm_colors = {k: _clean_color((colors or {}).get(k), DEFAULT_COLORS[k]) for k in REQUIRED_COLOR_KEYS}
        clean_css, warns = sanitize_custom_theme_css(custom_css, tid)
        meta: Dict[str, Any] = {
            "id": tid,
            "name": str(name or tid)[:64],
            "icon": str(icon or "🎨")[:8],
            "category": "custom",
            "featured": True,
            "tagline": str(tagline or "")[:140],
            "author": str(author or "Local Creator")[:64],
            "version": "1.0.0",
            "license": "CC BY 4.0",
            "preview_gradient": str(preview_gradient or f"linear-gradient(135deg,{norm_colors['bg']},{norm_colors['accent']})")[:180],
            "preview_text_color": _clean_color(preview_text_color, norm_colors["text"]) if preview_text_color else norm_colors["text"],
            "preview_border": _clean_color(preview_border, norm_colors["border"]) if preview_border else norm_colors["border"],
            "window_shape": window_shape if window_shape in VALID_WINDOW_SHAPES else "editorial_pill",
            "chat_layout": chat_layout if chat_layout in VALID_CHAT_LAYOUTS else "editorial",
            "colors": norm_colors,
        }
        if svg_backdrop_markup and svg_backdrop_markup.strip():
            clean_svg, svg_warns = sanitize_svg_markup(svg_backdrop_markup)
            warns.extend(svg_warns)
            if clean_svg:
                meta["svg_backdrop_markup"] = clean_svg
        if clean_css:
            meta["css_file"] = "theme.css"
            (dest_dir / "theme.css").write_text(clean_css + "\n", encoding="utf-8", newline="\n")
        (dest_dir / "theme.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
        self.reload()
        return {
            "ok": True,
            "id": tid,
            "theme": self.themes.get(tid),
            "contrast_bg": contrast_ratio(norm_colors["text"], norm_colors["bg"]),
            "contrast_panel": contrast_ratio(norm_colors["text"], norm_colors["panel"]),
            "warnings": warns,
            "path": str(dest_dir),
        }

    def delete_custom_theme(self, theme_id: str) -> Dict[str, Any]:
        tid = sanitize_theme_id(theme_id)
        if not tid:
            return {"ok": False, "error": "Invalid theme ID."}
        existing = self.themes.get(tid)
        if existing and existing.get("source") == "stock":
            return {"ok": False, "error": "Cannot delete a built-in stock theme."}
        removed = False
        sub = (self.custom_dir / tid).resolve()
        if self.custom_dir.resolve() in sub.parents and sub.exists():
            shutil.rmtree(sub)
            removed = True
        jf = (self.custom_dir / f"{tid}.json").resolve()
        if self.custom_dir.resolve() in jf.parents and jf.is_file():
            jf.unlink()
            removed = True
        self.reload()
        if not removed:
            return {"ok": False, "error": f"Custom theme '{tid}' not found."}
        return {"ok": True, "deleted": tid}


def verify_theme_target(target_path: Path) -> Dict[str, Any]:
    p = Path(target_path).resolve()
    if not p.exists():
        return {"ok": False, "error": f"Theme target not found: {p}"}
    jf = (p / "theme.json") if p.is_dir() else p
    if not jf.is_file():
        return {"ok": False, "error": f"Missing theme.json in {p.name}"}
    try:
        raw = json.loads(jf.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return {"ok": False, "error": "theme.json must be a JSON object."}
        css_text = ""
        css_rel = str(raw.get("css_file") or "").strip()
        if css_rel:
            cp = (jf.parent / Path(css_rel).name).resolve()
            if cp.is_file():
                css_text = cp.read_text(encoding="utf-8", errors="replace")
        norm = normalize_theme_dict(raw, fallback_id=p.stem, source="custom", css_text=css_text)
        return {"ok": True, "id": norm["id"], "name": norm["name"], "warnings": norm.get("css_warnings") or []}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}

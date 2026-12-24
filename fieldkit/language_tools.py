"""
fieldkit/language_tools.py — Offline Multi-Language Detection, Lore-Safe Spellcheck & Argos Translate Bridge.
Zero required external dependencies: gracefully upgrades when optional `pyspellchecker`, `argostranslate`,
or `langid` packages are installed via the Studio API & Library Manager.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Iterable

SUPPORTED_UI_LOCALES = {
    "en": {"name": "English", "native": "English", "speech": "en-US", "news_hl": "en-US", "news_gl": "US", "news_ceid": "US:en"},
    "es": {"name": "Spanish", "native": "Español", "speech": "es-AR", "news_hl": "es-419", "news_gl": "AR", "news_ceid": "AR:es-419"},
}

SPEECH_LOCALE_OPTIONS = [
    ("en-US", "English (US)"),
    ("en-GB", "English (UK)"),
    ("es-AR", "Español (Argentina)"),
    ("es-ES", "Español (España)"),
    ("es-MX", "Español (México)"),
    ("pt-BR", "Português (Brasil)"),
    ("fr-FR", "Français (France)"),
    ("de-DE", "Deutsch (Deutschland)"),
    ("it-IT", "Italiano (Italia)"),
    ("ja-JP", "日本語 (Japan)"),
]

SPELLCHECK_LANGS = {"en", "es", "fr", "de", "pt", "it", "ru", "ar", "nl"}

_FALLBACK_COMMON_TYPOS = {
    "en": {
        "teh": "the", "recieve": "receive", "seperate": "separate", "definately": "definitely",
        "occured": "occurred", "untill": "until", "wich": "which", "becuase": "because",
        "thier": "their", "beleive": "believe", "langauge": "language", "pelase": "please",
        "qeue": "queue", "ndentify": "identify", "repalce": "replace", "stilyze": "stylize",
        "everthing": "everything", "everythign": "everything", "autoupdate": "auto-update",
    },
    "es": {
        "qeu": "que", "porqeu": "porque", "tambien": "también", "tambíen": "también",
        "mas": "más", "aqui": "aquí", "asi": "así", "despues": "después", "quiza": "quizá",
        "facil": "fácil", "dificil": "difícil", "rapido": "rápido", "musica": "música",
        "cancion": "canción", "pronostico": "pronóstico", "traduccion": "traducción",
        "ortografia": "ortografía", "configuracion": "configuración", "informacion": "información",
    },
}

_LANG_STOP_HINTS = {
    "es": {"que", "para", "como", "pero", "este", "esta", "esto", "hola", "clima", "tiempo", "gracias", "por", "favor", "puedes", "podes", "poné", "pone", "quiero", "tengo", "donde", "dónde", "cómo", "qué", "estás", "estas", "canción", "cancion", "música", "musica", "buscar", "traducir", "idioma", "español"},
    "pt": {"você", "voce", "não", "nao", "para", "como", "obrigado", "olá", "ola", "tudo", "bem", "agora", "aqui", "música", "português"},
    "fr": {"bonjour", "merci", "avec", "pour", "dans", "vous", "nous", "mais", "très", "tres", "français", "salut", "comment"},
    "de": {"hallo", "danke", "nicht", "aber", "auch", "noch", "bitte", "wetter", "deutsch", "wie", "geht", "kannst"},
    "it": {"ciao", "grazie", "come", "stai", "molto", "bene", "italiano", "tempo", "musica", "questo"},
    "en": {"the", "and", "that", "this", "with", "what", "when", "where", "how", "please", "weather", "search", "play", "song", "thank", "thanks", "hello", "would", "could", "should"},
}


def configure_portable_argos_dir(model_dir: Path | None) -> Path | None:
    """Points Argos Translate package storage inside AetherVault's portable models/translate folder."""
    if not model_dir:
        return None
    t_dir = Path(model_dir) / "translate"
    t_dir.mkdir(parents=True, exist_ok=True)
    os.environ["ARGOS_PACKAGES_DIR"] = str(t_dir)
    return t_dir


def detect_language(text: str, default: str = "en") -> str:
    """Offline language detector (uses optional `langid` if installed, else deterministic stdlib heuristics)."""
    sample = (text or "").strip()
    if not sample:
        return default

    # Fast script checks for non-Latin scripts
    if re.search(r"[\u3040-\u30ff]", sample):
        return "ja"
    if re.search(r"[\uac00-\ud7af]", sample):
        return "ko"
    if re.search(r"[\u4e00-\u9fff]", sample):
        return "zh"
    if re.search(r"[\u0400-\u04ff]", sample):
        return "ru"
    if re.search(r"[\u0600-\u06ff]", sample):
        return "ar"

    if importlib.util.find_spec("langid") is not None and len(sample) >= 18:
        try:
            import langid  # type: ignore
            code, _conf = langid.classify(sample)
            if code and len(code) == 2:
                return code.lower()
        except Exception:
            pass

    low = sample.lower()
    if "¿" in sample or "¡" in sample or "ñ" in low:
        return "es"

    words = re.findall(r"[a-zA-Záéíóúüñçàèìòùâêîôûäöüß]+", low)
    if not words:
        return default

    scores: dict[str, float] = {}
    for code, hints in _LANG_STOP_HINTS.items():
        scores[code] = sum(1.0 for w in words if w in hints)
    if any(ch in low for ch in ("á", "é", "í", "ó", "ú")):
        scores["es"] = scores.get("es", 0.0) + 1.2
    if any(ch in low for ch in ("ã", "õ", "ç")):
        scores["pt"] = scores.get("pt", 0.0) + 1.5
    if any(ch in low for ch in ("ä", "ö", "ü", "ß")):
        scores["de"] = scores.get("de", 0.0) + 1.5

    best_code = max(scores, key=lambda k: scores[k])
    if scores.get(best_code, 0.0) >= 1.0:
        return best_code
    return default


def _preserve_case(orig: str, repl: str) -> str:
    if not orig or not repl:
        return repl
    if orig.isupper():
        return repl.upper()
    if orig[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def spellcheck_text(
    text: str,
    lang: str = "auto",
    custom_words: Iterable[str] | None = None,
    max_issues: int = 25,
) -> dict[str, Any]:
    """
    Universal offline multi-language spell checker with Lore/Glossary custom-word whitelisting.
    - Uses `pyspellchecker` when installed (supports en, es, fr, de, pt, it, ru, ar, nl).
    - Falls back cleanly to a lightweight built-in typo & repeated-word checker when offline/uninstalled.
    - Never alters code blocks, URLs, slash commands, or whitelisted lore/character names.
    """
    raw = str(text or "")
    if not raw.strip():
        return {"ok": True, "lang": "en", "engine": "noop", "issues": [], "corrected": raw, "whitelisted_count": 0}

    use_lang = detect_language(raw) if (not lang or lang == "auto") else str(lang).strip().lower()[:2]
    if use_lang not in SPELLCHECK_LANGS:
        use_lang = "en"

    whitelist = {
        "aethervault", "specpulse", "osworld", "gguf", "vulkan", "bluesky", "atproto",
        "spotipy", "fastapi", "uvicorn", "pymupdf", "sqlite", "workbench", "bootstrapper",
        "gemma", "deepseek", "qwen", "llama", "mistral", "hermes", "dolphin", "enzeru", "enzy",
        "posadas", "misiones", "argostranslate", "pyspellchecker", "json", "mcp", "ota", "vram",
    }
    for w in (custom_words or []):
        tok = str(w or "").strip().lower()
        if len(tok) >= 2:
            whitelist.add(tok)

    # Mask fenced code blocks & URLs so we never corrupt code or links
    protected_spans: list[tuple[int, int]] = []
    for pat in (r"```[\s\S]*?```", r"`[^`\n]+`", r"https?://\S+", r"\bvault\.[a-zA-Z0-9_]+", r"/[a-zA-Z0-9_/-]+"):
        for m in re.finditer(pat, raw):
            protected_spans.append((m.start(), m.end()))

    def _in_protected(pos: int) -> bool:
        return any(s <= pos < e for s, e in protected_spans)

    issues: list[dict[str, Any]] = []
    replacements: list[tuple[int, int, str]] = []
    engine_name = "builtin-fallback"

    has_pyspell = importlib.util.find_spec("spellchecker") is not None
    if has_pyspell:
        try:
            from spellchecker import SpellChecker  # type: ignore
            sc = SpellChecker(language=use_lang)
            sc.word_frequency.load_words(whitelist)
            engine_name = f"pyspellchecker ({use_lang})"
            for m in re.finditer(r"\b([A-Za-zÁÉÍÓÚÜÑáéíóúüñÇçÀÈÌÒÙàèìòùÂÊÎÔÛâêîôûÄÖÜäöüß]{2,32})\b", raw):
                if _in_protected(m.start()):
                    continue
                word = m.group(1)
                low_w = word.lower()
                if low_w in whitelist or word.isupper():
                    continue
                if low_w in sc.unknown([low_w]):
                    best = sc.correction(low_w) or ""
                    cands = [c for c in (sc.candidates(low_w) or []) if c and c != low_w][:4]
                    if best and best != low_w and best not in cands:
                        cands.insert(0, best)
                    if cands:
                        sug = _preserve_case(word, cands[0])
                        issues.append({
                            "word": word,
                            "suggestions": [_preserve_case(word, c) for c in cands[:4]],
                            "start": m.start(),
                            "end": m.end(),
                        })
                        replacements.append((m.start(), m.end(), sug))
                        if len(issues) >= max_issues:
                            break
        except Exception:
            has_pyspell = False

    if not has_pyspell:
        typo_map = _FALLBACK_COMMON_TYPOS.get(use_lang, _FALLBACK_COMMON_TYPOS["en"])
        for m in re.finditer(r"\b([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,32})\b", raw):
            if _in_protected(m.start()):
                continue
            word = m.group(1)
            low_w = word.lower()
            if low_w in whitelist:
                continue
            if low_w in typo_map:
                sug = _preserve_case(word, typo_map[low_w])
                if sug != word:
                    issues.append({"word": word, "suggestions": [sug], "start": m.start(), "end": m.end()})
                    replacements.append((m.start(), m.end(), sug))
                    if len(issues) >= max_issues:
                        break
        # Also catch immediate repeated words ("the the", "de de")
        for m in re.finditer(r"\b([A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{2,})\s+\1\b", raw, flags=re.IGNORECASE):
            if _in_protected(m.start()):
                continue
            issues.append({"word": m.group(0), "suggestions": [m.group(1)], "start": m.start(), "end": m.end()})
            replacements.append((m.start(), m.end(), m.group(1)))

    corrected = raw
    for s_idx, e_idx, sug in sorted(replacements, key=lambda x: x[0], reverse=True):
        corrected = corrected[:s_idx] + sug + corrected[e_idx:]

    return {
        "ok": True,
        "lang": use_lang,
        "engine": engine_name,
        "pyspellchecker_installed": has_pyspell,
        "issue_count": len(issues),
        "issues": issues,
        "corrected": corrected,
        "whitelisted_count": len(whitelist),
        "hint": "" if has_pyspell else "Install 'pyspellchecker' in API & Library Manager for full multi-language dictionary coverage.",
    }


def list_installed_argos_pairs(model_dir: Path | None = None) -> list[dict[str, str]]:
    """Lists locally installed offline Argos Translate language pairs inside models/translate/."""
    configure_portable_argos_dir(model_dir)
    if importlib.util.find_spec("argostranslate") is None:
        return []
    try:
        import argostranslate.package as argos_pkg  # type: ignore
        pkgs = argos_pkg.get_installed_packages() or []
        return [
            {
                "from_code": getattr(p, "from_code", ""),
                "to_code": getattr(p, "to_code", ""),
                "from_name": getattr(p, "from_name", ""),
                "to_name": getattr(p, "to_name", ""),
                "pair": f"{getattr(p, 'from_code', '')}->{getattr(p, 'to_code', '')}",
            }
            for p in pkgs
        ]
    except Exception:
        return []


def install_argos_language_pair(from_code: str, to_code: str, model_dir: Path | None = None, offline_mode: bool = False) -> dict[str, Any]:
    """Downloads and installs an offline .argosmodel language pack into models/translate/."""
    if offline_mode:
        return {"ok": False, "error": "Offline Mode is ON — disable Offline Mode briefly to download the language pack."}
    if importlib.util.find_spec("argostranslate") is None:
        return {"ok": False, "error": "Package 'argostranslate' is not installed yet. Install it from the API & Library Manager sidebar first!"}
    fc = (from_code or "en").strip().lower()[:2]
    tc = (to_code or "es").strip().lower()[:2]
    if fc == tc:
        return {"ok": False, "error": "Source and target languages must be different."}
    configure_portable_argos_dir(model_dir)
    try:
        import argostranslate.package as argos_pkg  # type: ignore
        argos_pkg.update_package_index()
        available = argos_pkg.get_available_packages() or []
        match = next((p for p in available if p.from_code == fc and p.to_code == tc), None)
        if not match:
            return {"ok": False, "error": f"No Argos offline language pack found for '{fc} -> {tc}'."}
        dl_path = match.download()
        argos_pkg.install_from_path(dl_path)
        return {
            "ok": True,
            "pair": f"{fc}->{tc}",
            "message": f"Installed offline Argos Translate pack '{fc} -> {tc}' into portable models/translate/!",
            "installed_pairs": list_installed_argos_pairs(model_dir),
        }
    except Exception as e:
        return {"ok": False, "error": f"Failed to install Argos pack '{fc}->{tc}': {e}"}


def translate_text(
    text: str,
    to_lang: str = "en",
    from_lang: str = "auto",
    model_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Offline neural translation via Argos Translate (with automatic pivot chaining & code-block preservation).
    """
    raw = str(text or "").strip()
    if not raw:
        return {"ok": True, "translated": "", "from_lang": from_lang, "to_lang": to_lang, "engine": "noop"}

    src = detect_language(raw) if (not from_lang or from_lang == "auto") else str(from_lang).strip().lower()[:2]
    dst = (to_lang or "en").strip().lower()[:2]
    if src == dst:
        return {"ok": True, "translated": raw, "from_lang": src, "to_lang": dst, "engine": "identity"}

    configure_portable_argos_dir(model_dir)
    if importlib.util.find_spec("argostranslate") is None:
        return {
            "ok": False,
            "translated": raw,
            "from_lang": src,
            "to_lang": dst,
            "engine": "unavailable",
            "error": "Offline translator 'argostranslate' is not installed. Click Install on 'Argos Translate' in the API & Library Manager sidebar!",
        }

    try:
        import argostranslate.translate as argos_tr  # type: ignore
        installed_langs = argos_tr.get_installed_languages() or []
        from_obj = next((l for l in installed_langs if l.code == src), None)
        to_obj = next((l for l in installed_langs if l.code == dst), None)
        if not from_obj or not to_obj:
            return {
                "ok": False,
                "translated": raw,
                "from_lang": src,
                "to_lang": dst,
                "engine": "argostranslate",
                "installed_pairs": list_installed_argos_pairs(model_dir),
                "error": f"Offline pack '{src} -> {dst}' is not downloaded yet. Install it in Studio Settings -> Language & Translation!",
            }
        translator = from_obj.get_translation(to_obj)
        if not translator:
            return {
                "ok": False,
                "translated": raw,
                "from_lang": src,
                "to_lang": dst,
                "engine": "argostranslate",
                "installed_pairs": list_installed_argos_pairs(model_dir),
                "error": f"No offline translation route installed from '{src}' to '{dst}'.",
            }
        # Preserve fenced code blocks untranslated
        saved_blocks: list[str] = []
        def _stash(m: re.Match) -> str:
            saved_blocks.append(m.group(0))
            return f"__AVSCODEBLOCK{len(saved_blocks)-1}__"
        masked = re.sub(r"```[\s\S]*?```", _stash, raw)
        translated = translator.translate(masked)
        for idx, blk in enumerate(saved_blocks):
            translated = translated.replace(f"__AVSCODEBLOCK{idx}__", blk)
        return {
            "ok": True,
            "translated": translated,
            "from_lang": src,
            "to_lang": dst,
            "engine": "argostranslate",
        }
    except Exception as e:
        return {"ok": False, "translated": raw, "from_lang": src, "to_lang": dst, "engine": "argostranslate", "error": str(e)}


def _sanitize_locale_code(lang_code: str) -> str:
    raw = re.sub(r"[^a-zA-Z0-9_-]", "", str(lang_code or "en")).lower()[:10]
    return raw or "en"


def load_locale_pack(
    locales_dir: Path,
    lang_code: str = "en",
    custom_locales_dir: Path | None = None,
) -> dict[str, Any]:
    """
    Loads `locales/en.json` as canonical fallback base, then merges stock `locales/<lang>.json`
    and user drop-in `custom_locales/<lang>.json` so partial community packs never break UI.
    """
    base: dict[str, Any] = {}
    en_p = Path(locales_dir) / "en.json"
    if en_p.exists():
        try:
            base = json.loads(en_p.read_text(encoding="utf-8"))
        except Exception:
            base = {}

    code = _sanitize_locale_code(lang_code)
    search_paths: list[Path] = []
    if code != "en":
        search_paths.append(Path(locales_dir) / f"{code}.json")
    if custom_locales_dir is not None:
        search_paths.append(Path(custom_locales_dir) / f"{code}.json")

    for lang_p in search_paths:
        if lang_p.exists() and lang_p.is_file() and not lang_p.is_symlink():
            try:
                override = json.loads(lang_p.read_text(encoding="utf-8"))
                if isinstance(override, dict):
                    for k, v in override.items():
                        if isinstance(v, dict) and isinstance(base.get(k), dict):
                            base[k] = {**base[k], **v}
                        else:
                            base[k] = v
            except Exception:
                pass
    return base


def list_available_locales(
    locales_dir: Path,
    custom_locales_dir: Path | None = None,
) -> list[dict[str, Any]]:
    """Auto-discovers all stock (`locales/*.json`) and community drop-in (`custom_locales/*.json`) language packs."""
    en_pack = load_locale_pack(locales_dir, "en")
    en_ui_keys = set((en_pack.get("ui") or {}).keys())
    total_keys = max(1, len(en_ui_keys))

    found: dict[str, dict[str, Any]] = {}
    sources = [("stock", Path(locales_dir))]
    if custom_locales_dir is not None:
        sources.append(("custom", Path(custom_locales_dir)))

    for src_kind, folder in sources:
        if not folder.exists() or not folder.is_dir():
            continue
        for p in sorted(folder.glob("*.json")):
            if not p.is_file() or p.is_symlink() or p.name.startswith("_"):
                continue
            code = _sanitize_locale_code(p.stem)
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    continue
            except Exception:
                continue
            meta = raw.get("meta") if isinstance(raw.get("meta"), dict) else {}
            ui_map = raw.get("ui") if isinstance(raw.get("ui"), dict) else {}
            cov_hits = len(en_ui_keys & set(ui_map.keys())) if code != "en" else len(en_ui_keys)
            cov_pct = min(100, int(round((cov_hits / total_keys) * 100)))
            found[code] = {
                "code": code,
                "name": str(meta.get("name") or SUPPORTED_UI_LOCALES.get(code) or code.upper()),
                "speech": str(meta.get("speech") or ("es-AR" if code == "es" else f"{code}-{code.upper()}")),
                "source": src_kind,
                "coverage_pct": cov_pct,
                "key_count": len(ui_map),
            }

    if "en" not in found:
        found["en"] = {"code": "en", "name": "English", "speech": "en-US", "source": "stock", "coverage_pct": 100, "key_count": len(en_ui_keys)}
    return sorted(found.values(), key=lambda x: (0 if x["code"] == "en" else (1 if x["code"] == "es" else 2), x["code"]))


def export_locale_template(locales_dir: Path, target_code: str = "pt") -> dict[str, Any]:
    """Generates a ready-to-translate JSON template containing every canonical key from `locales/en.json`."""
    code = _sanitize_locale_code(target_code or "xx")
    base = load_locale_pack(locales_dir, "en")
    tpl = {
        "meta": {
            "code": code,
            "name": f"Language Name ({code})",
            "speech": f"{code}-{code.upper()}",
            "notes": "Drop this file into custom_locales/<code>.json (or locales/<code>.json) and reload Studio.",
        },
        "ui": dict(base.get("ui") or {}),
        "manager": dict(base.get("manager") or {}),
    }
    return {
        "ok": True,
        "filename": f"{code}.json",
        "key_count": len(tpl["ui"]) + len(tpl["manager"]),
        "template": tpl,
        "json_text": json.dumps(tpl, indent=2, ensure_ascii=False) + "\n",
    }


def get_language_capabilities(
    model_dir: Path | None = None,
    locales_dir: Path | None = None,
    custom_locales_dir: Path | None = None,
) -> dict[str, Any]:
    discovered = list_available_locales(locales_dir, custom_locales_dir) if locales_dir else [{"code": "en", "name": "English", "speech": "en-US", "source": "stock", "coverage_pct": 100}]
    return {
        "pyspellchecker_installed": importlib.util.find_spec("spellchecker") is not None,
        "argostranslate_installed": importlib.util.find_spec("argostranslate") is not None,
        "langid_installed": importlib.util.find_spec("langid") is not None,
        "installed_argos_pairs": list_installed_argos_pairs(model_dir),
        "supported_ui_locales": {x["code"]: x["name"] for x in discovered},
        "available_locale_files": [x["code"] for x in discovered],
        "locales": discovered,
        "speech_locales": [{"code": c, "label": lbl} for c, lbl in SPEECH_LOCALE_OPTIONS],
        "spellcheck_languages": sorted(SPELLCHECK_LANGS),
    }


# =============================================================================
# AVS-910-B6: LANGUAGETOOL-STYLE MULTI-LANGUAGE PROOFREADER & CUSTOM DICTIONARY
# =============================================================================
CUSTOM_DICT_REL = Path("stock_vault") / "custom_dictionary.json"

_MULTI_TYPO_RULES: dict[str, dict[str, list[str]]] = {
    "en": {
        "teh": ["the"], "recieve": ["receive"], "seperate": ["separate"], "definately": ["definitely"],
        "occured": ["occurred"], "untill": ["until"], "wierd": ["weird"], "thier": ["their"],
        "becuase": ["because"], "langaje": ["language"], "languaje": ["language"], "songle": ["single"],
        "somethiing": ["something"], "propper": ["proper"], "haves": ["has"],
    },
    "es": {
        "habia": ["había"], "tambien": ["también"], "despues": ["después"], "mas": ["más"],
        "facil": ["fácil"], "dificil": ["difícil"], "rapido": ["rápido"], "codigo": ["código"],
        "pagina": ["página"], "numero": ["número"], "informacion": ["información"],
        "configuracion": ["configuración"], "traduccion": ["traducción"], "ortografia": ["ortografía"],
    },
    "pt": {
        "voce": ["você"], "nao": ["não"], "tambem": ["também"], "entao": ["então"],
        "codigo": ["código"], "informacao": ["informação"], "portugues": ["português"],
    },
    "fr": {
        "etre": ["être"], "tres": ["très"], "apres": ["après"], "francais": ["français"],
        "deja": ["déjà"], "probleme": ["problème"], "systeme": ["système"],
    },
    "de": {
        "fuer": ["für"], "ueber": ["über"], "koennen": ["können"], "muessen": ["müssen"],
        "groesse": ["Größe"], "aenderung": ["Änderung"],
    },
}


def load_custom_dictionary(base_dir: Path | None) -> set[str]:
    if base_dir is None:
        return set()
    p = Path(base_dir) / CUSTOM_DICT_REL
    if not p.exists():
        return set()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        words = data.get("words") if isinstance(data, dict) else data
        if isinstance(words, list):
            return {str(w).strip().lower() for w in words if str(w).strip()}
    except Exception:
        pass
    return set()


def add_custom_dictionary_word(base_dir: Path, word: str) -> dict[str, Any]:
    clean = re.sub(r"[^A-Za-z0-9_\-\u00C0-\u024F']+", "", str(word or "").strip())
    if len(clean) < 2:
        return {"ok": False, "error": "Word must be at least 2 characters."}
    words = load_custom_dictionary(base_dir)
    words.add(clean.lower())
    p = Path(base_dir) / CUSTOM_DICT_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {"words": sorted(words), "count": len(words)}
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(str(tmp), str(p))
    return {"ok": True, "word": clean, "count": len(words)}


def _query_optional_languagetool_server(
    text: str,
    lang: str,
    lt_url: str,
    whitelist: set[str],
) -> tuple[list[dict[str, Any]], str]:
    """Optionally queries a local/self-hosted LanguageTool `/v2/check` endpoint (loopback or verified URL)."""
    url = str(lt_url or "").strip()
    if not url:
        return [], ""
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("http", "https") or not host:
        return [], "Invalid LanguageTool URL"
    is_loopback = host in ("127.0.0.1", "localhost", "::1")
    if not is_loopback:
        try:
            from fieldkit import security as _sec
            ok_pub, err_pub = _sec.is_safe_public_url(url)
            if not ok_pub:
                return [], err_pub
        except Exception:
            return [], "Blocked non-loopback LanguageTool URL"
    if not url.rstrip("/").endswith("/v2/check"):
        url = url.rstrip("/") + "/v2/check"
    lt_lang = {"en": "en-US", "es": "es", "pt": "pt-BR", "fr": "fr", "de": "de-DE"}.get(lang, "auto")
    body = urllib.parse.urlencode({"text": text[:6000], "language": lt_lang}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        out: list[dict[str, Any]] = []
        for m in (data.get("matches") or [])[:40]:
            off = int(m.get("offset") or 0)
            ln = int(m.get("length") or 0)
            span = text[off:off + ln]
            if span.lower() in whitelist:
                continue
            rule = m.get("rule") or {}
            cat_id = str(((rule.get("category") or {}).get("id")) or "").upper()
            category = "spelling" if "TYPO" in cat_id or "SPELL" in cat_id else ("style" if "STYLE" in cat_id or "REDUND" in cat_id else "grammar")
            sugs = [str(r.get("value") or "") for r in (m.get("replacements") or [])[:5] if r.get("value")]
            out.append({
                "category": category,
                "rule_id": str(rule.get("id") or "LT_RULE"),
                "offset": off,
                "length": ln,
                "word": span,
                "message": str(m.get("message") or "LanguageTool suggestion"),
                "suggestions": sugs,
                "engine": "languagetool",
            })
        return out, "languagetool"
    except Exception as exc:
        return [], f"LanguageTool server unreachable ({type(exc).__name__}); using offline proofreader."


def proofread_text(
    text: str,
    *,
    lang: str = "auto",
    custom_words: set[str] | list[str] | None = None,
    base_dir: Path | None = None,
    languagetool_url: str = "",
    offline_mode: bool = False,
) -> dict[str, Any]:
    """
    LanguageTool-style multi-language proofreader (EN, ES, PT, FR, DE):
      - Tier 1 (Always-on Offline): Spelling (lore-safe + custom dictionary), Grammar (duplicate words,
        a/an, Spanish paired punctuation, capitalization, punctuation spacing), Style (multi-space,
        excessive punctuation).
      - Tier 2 (Optional Local LanguageTool Server): Merges live matches if configured & online.
    Returns exact character offsets + lengths for inline red/amber/blue highlighting and click-to-fix.
    """
    raw = str(text or "")
    if not raw.strip():
        return {"ok": True, "lang": "en", "engine": "offline_proofreader", "issues": [], "corrected": raw, "counts": {"spelling": 0, "grammar": 0, "style": 0}, "whitelisted_count": 0}

    eff_lang = str(lang or "auto").strip().lower()[:2]
    if eff_lang in ("", "au"):
        eff_lang = detect_language(raw, default="en")
    if eff_lang not in ("en", "es", "pt", "fr", "de"):
        eff_lang = "en"

    wl: set[str] = {str(w).strip().lower() for w in (custom_words or []) if str(w).strip()}
    wl |= load_custom_dictionary(base_dir)

    issues: list[dict[str, Any]] = []
    seen_spans: set[tuple[int, int]] = set()

    def _add_issue(cat: str, rule_id: str, off: int, length: int, msg: str, suggestions: list[str], engine: str = "offline") -> None:
        if length <= 0 or off < 0 or off + length > len(raw):
            return
        if (off, length) in seen_spans:
            return
        seen_spans.add((off, length))
        issues.append({
            "category": cat,  # spelling | grammar | style
            "rule_id": rule_id,
            "offset": off,
            "length": length,
            "word": raw[off:off + length],
            "message": msg,
            "suggestions": [s for s in suggestions if s != raw[off:off + length]][:5],
            "engine": engine,
        })

    # Mask fenced code blocks & URLs so code never gets false-flagged
    masked_ranges: list[tuple[int, int]] = []
    for pat in (r"```[\s\S]*?```", r"`[^`]+`", r"https?://\S+"):
        for m in re.finditer(pat, raw):
            masked_ranges.append((m.start(), m.end()))

    def _in_masked(pos: int, end: int) -> bool:
        return any(not (end <= s or pos >= e) for s, e in masked_ranges)

    # --- 1. Offline Spelling (built-in multi-lang typo dictionary + pyspellchecker via spellcheck_text) ---
    typo_map = _MULTI_TYPO_RULES.get(eff_lang, _MULTI_TYPO_RULES["en"])
    for m in re.finditer(r"\b([A-Za-z\u00C0-\u024F']{2,32})\b", raw):
        if _in_masked(m.start(), m.end()):
            continue
        tok = m.group(1)
        low = tok.lower()
        if low in wl:
            continue
        if low in typo_map:
            sugs = [_preserve_case(tok, s) for s in typo_map[low]]
            _add_issue("spelling", f"TYPO_{eff_lang.upper()}", m.start(), len(tok), f"Possible spelling mistake in '{tok}'.", sugs)

    sp_res = spellcheck_text(raw, lang=eff_lang, custom_words=wl)
    for it in (sp_res.get("issues") or []):
        w = str(it.get("word") or "")
        if not w or w.lower() in wl:
            continue
        for m in re.finditer(rf"\b{re.escape(w)}\b", raw):
            if not _in_masked(m.start(), m.end()):
                _add_issue("spelling", "SPELL_OFFLINE", m.start(), len(w), f"Possible spelling mistake in '{w}'.", list(it.get("suggestions") or []), engine=str(sp_res.get("engine") or "offline"))
                break

    # --- 2. Grammar & Punctuation Rules (Language-Aware) ---
    for m in re.finditer(r"\b([A-Za-z\u00C0-\u024F]{2,})\s+\1\b", raw, flags=re.IGNORECASE):
        if not _in_masked(m.start(), m.end()):
            _add_issue("grammar", "REPEATED_WORD", m.start(), m.end() - m.start(), f"Repeated word '{m.group(1)}'.", [m.group(1)])

    if eff_lang == "en":
        for m in re.finditer(r"\b(a)\s+([aeiou][a-z]{2,})\b", raw, flags=re.IGNORECASE):
            if _in_masked(m.start(), m.end()):
                continue
            nxt_low = m.group(2).lower()
            if nxt_low.startswith(("uni", "use", "user", "euro", "one", "once")):
                continue
            repl = ("An " if m.group(1)[0].isupper() else "an ") + m.group(2)
            _add_issue("grammar", "EN_A_VS_AN", m.start(), m.end() - m.start(), f"Use 'an' before vowel sound '{m.group(2)}'.", [repl])

    if eff_lang == "es":
        for m in re.finditer(r"(?:^|[.!\n]\s*)([^¿¡\n?.!]{3,80}\?)", raw):
            seg = m.group(1).strip()
            off = m.start(1)
            if not _in_masked(off, off + len(seg)) and not seg.startswith("¿"):
                _add_issue("grammar", "ES_OPEN_QUESTION", off, len(seg), "En español las preguntas llevan signo de apertura '¿'.", ["¿" + seg])

    for m in re.finditer(r"(\w)\s+([,.;:!?])", raw):
        if not _in_masked(m.start(), m.end()):
            _add_issue("grammar", "SPACE_BEFORE_PUNCT", m.start(), m.end() - m.start(), "Remove extra space before punctuation.", [m.group(1) + m.group(2)])

    # --- 3. Style Rules ---
    for m in re.finditer(r"(?<=\S) {2,}(?=\S)", raw):
        if not _in_masked(m.start(), m.end()):
            _add_issue("style", "DOUBLE_SPACE", m.start(), m.end() - m.start(), "Multiple consecutive spaces.", [" "])

    for m in re.finditer(r"!{3,}", raw):
        if not _in_masked(m.start(), m.end()):
            _add_issue("style", "EXCESSIVE_EXCLAMATION", m.start(), m.end() - m.start(), "Multiple exclamation marks — consider a single '!'.", ["!"])

    # --- 4. Optional Local / Self-Hosted LanguageTool Server Merge ---
    engine_label = "offline_proofreader"
    lt_note = ""
    if languagetool_url and not offline_mode:
        lt_matches, lt_status = _query_optional_languagetool_server(raw, eff_lang, languagetool_url, wl)
        if lt_status == "languagetool":
            engine_label = "offline+languagetool"
            for lm in lt_matches:
                _add_issue(lm["category"], lm["rule_id"], lm["offset"], lm["length"], lm["message"], lm["suggestions"], engine="languagetool")
        elif lt_status:
            lt_note = lt_status

    issues.sort(key=lambda x: (x["offset"], x["length"]))

    corrected = raw
    last_start = len(raw) + 1
    for iss in reversed(issues):
        off = iss["offset"]
        ln = iss["length"]
        sugs = iss.get("suggestions") or []
        if sugs and (off + ln) <= last_start:
            corrected = corrected[:off] + sugs[0] + corrected[off + ln:]
            last_start = off

    counts = {
        "spelling": sum(1 for i in issues if i["category"] == "spelling"),
        "grammar": sum(1 for i in issues if i["category"] == "grammar"),
        "style": sum(1 for i in issues if i["category"] == "style"),
    }
    return {
        "ok": True,
        "lang": eff_lang,
        "engine": engine_label,
        "note": lt_note,
        "issues": issues,
        "counts": counts,
        "corrected": corrected,
        "whitelisted_count": len(wl),
    }


def run_self_test() -> str:
    import tempfile

    with tempfile.TemporaryDirectory(prefix="avs_lang_selftest_") as td_s:
        td = Path(td_s)
        loc_d = td / "locales"
        cust_d = td / "custom_locales"
        loc_d.mkdir(parents=True)
        cust_d.mkdir(parents=True)

        (loc_d / "en.json").write_text(json.dumps({"meta": {"code": "en", "name": "English", "speech": "en-US"}, "ui": {"send": "Send", "stop": "Stop"}}), encoding="utf-8")
        (cust_d / "pt.json").write_text(json.dumps({"meta": {"code": "pt", "name": "Português", "speech": "pt-BR"}, "ui": {"send": "Enviar"}}), encoding="utf-8")
        avail = list_available_locales(loc_d, cust_d)
        codes = [x["code"] for x in avail]
        assert "en" in codes and "pt" in codes, avail
        pt_pack = load_locale_pack(loc_d, "pt", cust_d)
        assert pt_pack["ui"]["send"] == "Enviar" and pt_pack["ui"]["stop"] == "Stop"
        tpl = export_locale_template(loc_d, "fr")
        assert tpl["ok"] and tpl["filename"] == "fr.json" and "Send" in tpl["json_text"]

        p_en = proofread_text("This is teh  the a apple!!!", lang="en", base_dir=td)
        assert p_en["ok"] and p_en["counts"]["spelling"] >= 1 and p_en["counts"]["grammar"] >= 1 and p_en["counts"]["style"] >= 1, p_en

        add_r = add_custom_dictionary_word(td, "langaje")
        assert add_r["ok"]
        p_wl = proofread_text("My custom word langaje stays clean.", lang="en", base_dir=td)
        assert not any(i["word"].lower() == "langaje" for i in p_wl["issues"]), p_wl

        p_es = proofread_text("Hola , tambien funciona esto?", lang="es", base_dir=td)
        assert p_es["ok"] and len(p_es["issues"]) >= 2, p_es

    return "LANGUAGE_TOOLS_SELFTEST_OK"


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        raise SystemExit(0)
    print(json.dumps(get_language_capabilities(), indent=2))


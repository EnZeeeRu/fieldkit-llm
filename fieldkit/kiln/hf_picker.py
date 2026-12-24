"""
hf_picker.py — Generic BYOM Hugging Face Scanner, Saved Pullable Catalog (Import/Export),
and Live-Progress Streaming Downloader for KilnStudio.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import urllib.parse
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from fieldkit import vram_guard
from fieldkit.kiln.sd_installer import stream_download_file

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
MODELS_ROOT = ROOT_DIR / "models"
MODELS_DIR = MODELS_ROOT / "image"
LLM_DIR = MODELS_ROOT / "llm"
TAG_LISTS_DIR = ROOT_DIR / "tag_lists"
WEIGHT_EXTS = (".gguf", ".safetensors", ".ckpt")
TAG_EXTS = (".txt", ".csv")


def normalize_repo_id(raw: str) -> str:
    text = str(raw or "").strip()
    if text.lower().startswith(("http://", "https://")):
        parsed = urllib.parse.urlparse(text)
        parts = [p for p in parsed.path.strip("/").split("/") if p]
        if len(parts) >= 2:
            return f"{parts[0]}/{parts[1]}"
    text = text.split("?", 1)[0].split("#", 1)[0].strip("/")
    parts = [p for p in text.split("/") if p]
    return f"{parts[0]}/{parts[1]}" if len(parts) >= 2 else text


def suggest_alias(repo_id: str, filename: str) -> str:
    stem = Path(filename).stem
    base = stem if len(stem) >= 4 else repo_id.split("/")[-1]
    clean = re.sub(r"[^A-Za-z0-9_-]+", "_", base).strip("_").lower()
    return clean[:32] or "model"


@dataclass
class ModelEntry:
    alias: str
    repo_id: str
    filename: str
    local_path: str
    width: int = 512
    height: int = 512
    steps: int = 20
    cfg_scale: float = 7.0
    sampler: str = "euler_a"
    default_negative: str = "blurry, low quality, deformed, watermark"
    tag_dialect: str = "natural"
    tag_list_file: str = ""
    spoiler: bool = False


@dataclass
class CatalogEntry:
    alias: str
    repo_id: str
    filename: str
    size_gb: float = 0.0
    width: int = 512
    height: int = 512
    steps: int = 20
    cfg_scale: float = 7.0
    sampler: str = "euler_a"
    default_negative: str = "blurry, low quality, deformed, watermark"
    tag_dialect: str = "natural"
    tag_list_file: str = ""
    spoiler: bool = False
    notes: str = ""


class ModelRegistry:
    """Manages Installed checkpoints (`models.json`) and Saved Pullable Bookmarks (`catalog.json`)."""

    def __init__(self, models_dir: Path = MODELS_DIR) -> None:
        self.models_dir = models_dir
        self.registry_file = models_dir / "models.json"
        self.catalog_file = (MODELS_ROOT / "catalog.json") if models_dir == MODELS_DIR else (models_dir / "catalog.json")
        self.models_dir.mkdir(parents=True, exist_ok=True)
        LLM_DIR.mkdir(parents=True, exist_ok=True)
        TAG_LISTS_DIR.mkdir(parents=True, exist_ok=True)
        self.models: Dict[str, ModelEntry] = {}
        self.catalog: Dict[str, CatalogEntry] = {}
        self.active_alias: Optional[str] = None
        self.load()

    def load(self) -> None:
        if self.registry_file.is_file():
            try:
                raw = json.loads(self.registry_file.read_text(encoding="utf-8"))
                self.active_alias = raw.get("active")
                self.models = {k: ModelEntry(**v) for k, v in (raw.get("models") or {}).items()}
            except Exception:
                self.models, self.active_alias = {}, None
        if self.catalog_file.is_file():
            try:
                raw_c = json.loads(self.catalog_file.read_text(encoding="utf-8"))
                self.catalog = {k: CatalogEntry(**v) for k, v in (raw_c.get("catalog") or {}).items()}
            except Exception:
                self.catalog = {}

    def save(self) -> None:
        self.registry_file.write_text(
            json.dumps({"active": self.active_alias, "models": {k: asdict(v) for k, v in self.models.items()}}, indent=2) + "\n",
            encoding="utf-8",
        )
        self.catalog_file.write_text(
            json.dumps({"schema": "kilnstudio_catalog_v1", "catalog": {k: asdict(v) for k, v in self.catalog.items()}}, indent=2) + "\n",
            encoding="utf-8",
        )

    def _hf_headers(self) -> Dict[str, str]:
        tok = str(os.environ.get("HF_TOKEN") or "").strip()
        return {"Authorization": f"Bearer {tok}"} if tok else {}

    def scan_hf_repo(self, raw_repo: str) -> Dict[str, Any]:
        from huggingface_hub import HfApi
        repo_id = normalize_repo_id(raw_repo)
        tok = str(os.environ.get("HF_TOKEN") or "").strip() or None
        info = HfApi(token=tok).repo_info(repo_id=repo_id, files_metadata=True)
        skip_dirs = ("unet/", "vae/", "text_encoder/", "text_encoder_2/", "safety_checker/")
        checkpoints: List[Dict[str, Any]] = []
        tag_files: List[Dict[str, Any]] = []

        for sib in info.siblings or []:
            rfile = str(getattr(sib, "rfilename", "") or "")
            low = rfile.lower()
            size_b = int(getattr(sib, "size", 0) or 0)
            if low.endswith(WEIGHT_EXTS) and not any(low.startswith(p) for p in skip_dirs):
                checkpoints.append({
                    "file": rfile,
                    "size_bytes": size_b,
                    "size_gb": round(size_b / (1024 ** 3), 2),
                    "suggested_alias": suggest_alias(repo_id, rfile),
                })
            elif low.endswith(TAG_EXTS) and size_b < 50 * 1024 * 1024:
                if any(k in low for k in ("tag", "vocab", "prompt", "booru", "e621", "list")):
                    tag_files.append({"file": rfile, "size_kb": round(size_b / 1024, 1)})

        checkpoints.sort(key=lambda item: (0 if item["file"].lower().endswith(".gguf") else 1, item["size_bytes"]))
        return {"repo_id": repo_id, "files": checkpoints, "tag_files": tag_files}

    def _resolve_hf_url(self, repo_id: str, filename: str) -> str:
        from huggingface_hub import hf_hub_url
        return hf_hub_url(repo_id=repo_id, filename=filename)

    def save_to_catalog(
        self,
        alias: str,
        raw_repo: str,
        filename: str,
        *,
        size_gb: float = 0.0,
        spoiler: bool = False,
        tag_dialect: str = "natural",
        notes: str = "",
    ) -> Tuple[bool, str]:
        repo_id = normalize_repo_id(raw_repo)
        clean_alias = re.sub(r"[^A-Za-z0-9_-]+", "_", alias).strip("_") or suggest_alias(repo_id, filename)
        self.catalog[clean_alias] = CatalogEntry(
            alias=clean_alias,
            repo_id=repo_id,
            filename=filename.strip(),
            size_gb=round(float(size_gb or 0.0), 2),
            spoiler=bool(spoiler),
            tag_dialect=tag_dialect or "natural",
            notes=str(notes or "")[:200],
        )
        self.save()
        return True, f"Saved '{clean_alias}' to pullable catalog (0 MB downloaded)."

    def remove_from_catalog(self, alias: str) -> Tuple[bool, str]:
        if alias not in self.catalog:
            return False, f"'{alias}' is not in your saved catalog."
        del self.catalog[alias]
        self.save()
        return True, f"Removed '{alias}' from saved catalog."

    def export_catalog(self) -> Dict[str, Any]:
        return {
            "schema": "kilnstudio_catalog_v1",
            "count": len(self.catalog),
            "catalog": [asdict(entry) for entry in self.catalog.values()],
        }

    def import_catalog(self, payload: Any, merge: bool = True) -> Tuple[bool, str]:
        if isinstance(payload, dict) and isinstance(payload.get("catalog"), list):
            items = payload["catalog"]
        elif isinstance(payload, dict) and isinstance(payload.get("catalog"), dict):
            items = list(payload["catalog"].values())
        elif isinstance(payload, list):
            items = payload
        else:
            return False, "Invalid catalog JSON format (expected a list or {'catalog': [...]})."

        if not merge:
            self.catalog = {}
        added = 0
        allowed = set(CatalogEntry.__dataclass_fields__.keys())
        for raw in items[:200]:
            if not isinstance(raw, dict) or not raw.get("repo_id") or not raw.get("filename"):
                continue
            repo_id = normalize_repo_id(str(raw["repo_id"]))
            filename = str(raw["filename"]).strip()
            alias = re.sub(r"[^A-Za-z0-9_-]+", "_", str(raw.get("alias") or suggest_alias(repo_id, filename))).strip("_")
            clean = {k: v for k, v in raw.items() if k in allowed}
            clean["alias"], clean["repo_id"], clean["filename"] = alias, repo_id, filename
            self.catalog[alias] = CatalogEntry(**clean)
            added += 1
        self.save()
        return True, f"Imported {added} model bookmark(s) into your saved catalog."

    def pull_model(
        self,
        alias: str,
        raw_repo: str,
        filename: str,
        *,
        spoiler: bool = False,
        tag_dialect: str = "natural",
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> Tuple[bool, str]:
        repo_id = normalize_repo_id(raw_repo)
        clean_alias = re.sub(r"[^A-Za-z0-9_-]+", "_", alias).strip("_") or suggest_alias(repo_id, filename)
        est_bytes = 0
        try:
            scan = self.scan_hf_repo(repo_id)
            for item in scan["files"]:
                if item["file"] == filename:
                    est_bytes = int(item["size_bytes"])
                    break
        except Exception:
            est_bytes = 0

        disk = vram_guard.check_disk_headroom(self.models_dir, needed_bytes=est_bytes, require_unknown_reserve=(est_bytes <= 0))
        if not disk.get("ok"):
            return False, str(disk.get("message") or "PC Ward blocked download (low disk space).")

        dest = self.models_dir / clean_alias / Path(filename).name
        url = self._resolve_hf_url(repo_id, filename.strip())
        ok, msg = stream_download_file(
            url, dest, label=f"Model: {clean_alias}", headers=self._hf_headers(), progress_cb=progress_cb, cancel_event=cancel_event
        )
        if not ok:
            return False, msg

        cat = self.catalog.get(clean_alias)
        entry = ModelEntry(
            alias=clean_alias,
            repo_id=repo_id,
            filename=filename.strip(),
            local_path=str(dest.resolve()),
            width=cat.width if cat else 512,
            height=cat.height if cat else 512,
            steps=cat.steps if cat else 20,
            cfg_scale=cat.cfg_scale if cat else 7.0,
            sampler=cat.sampler if cat else "euler_a",
            default_negative=cat.default_negative if cat else "blurry, low quality, deformed, watermark",
            tag_dialect=cat.tag_dialect if cat else tag_dialect,
            tag_list_file=cat.tag_list_file if cat else "",
            spoiler=cat.spoiler if cat else spoiler,
        )
        self.models[clean_alias] = entry
        if clean_alias not in self.catalog:
            size_gb = round(dest.stat().st_size / (1024 ** 3), 2)
            self.catalog[clean_alias] = CatalogEntry(alias=clean_alias, repo_id=repo_id, filename=filename.strip(), size_gb=size_gb, spoiler=entry.spoiler, tag_dialect=entry.tag_dialect)
        self.active_alias = clean_alias
        self.save()
        return True, f"Pulled & activated '{clean_alias}' ({round(dest.stat().st_size / (1024**3), 2)} GB)."

    def pull_tag_file(
        self,
        raw_repo: str,
        filename: str,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> Tuple[bool, str]:
        repo_id = normalize_repo_id(raw_repo)
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{repo_id.split('/')[-1]}_{Path(filename).name}")
        dest = TAG_LISTS_DIR / safe_name
        url = self._resolve_hf_url(repo_id, filename.strip())
        ok, msg = stream_download_file(
            url, dest, label=f"Tag List: {safe_name}", headers=self._hf_headers(), progress_cb=progress_cb, cancel_event=cancel_event
        )
        return (True, f"Saved tag list '{safe_name}' to tag_lists/.") if ok else (False, msg)

    def pull_llm_gguf(
        self,
        raw_repo: str,
        filename: str,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        cancel_event: Optional[threading.Event] = None,
    ) -> Tuple[bool, str, str]:
        repo_id = normalize_repo_id(raw_repo)
        disk = vram_guard.check_disk_headroom(LLM_DIR, needed_bytes=3 * 1024 ** 3)
        if not disk.get("ok"):
            return False, str(disk.get("message") or "Low disk space."), ""
        dest = LLM_DIR / Path(filename).name
        url = self._resolve_hf_url(repo_id, filename.strip())
        ok, msg = stream_download_file(
            url, dest, label=f"Tag-Forge LLM: {dest.name}", headers=self._hf_headers(), progress_cb=progress_cb, cancel_event=cancel_event
        )
        return (True, f"Downloaded Tag-Forge LLM: {dest.name}", str(dest.resolve())) if ok else (False, msg, "")

    def register_local(self, alias: str, file_path: str, spoiler: bool = False) -> Tuple[bool, str]:
        p = Path(file_path).expanduser().resolve()
        clean_alias = re.sub(r"[^A-Za-z0-9_-]+", "_", alias).strip("_") or suggest_alias("local", p.name)
        if not p.is_file():
            return False, f"File not found: {file_path}"
        self.models[clean_alias] = ModelEntry(alias=clean_alias, repo_id="local", filename=p.name, local_path=str(p), spoiler=spoiler)
        self.active_alias = clean_alias
        self.save()
        return True, f"Registered & activated local model '{clean_alias}'."

    def update_preset(self, alias: str, updates: Dict[str, Any]) -> Tuple[bool, str]:
        if alias not in self.models:
            return False, f"Unknown model alias '{alias}'."
        entry = self.models[alias]
        for key in ("width", "height", "steps", "cfg_scale", "sampler", "default_negative", "tag_dialect", "tag_list_file", "spoiler"):
            if key in updates and updates[key] is not None:
                setattr(entry, key, updates[key])
        if alias in self.catalog:
            for key in ("width", "height", "steps", "cfg_scale", "sampler", "default_negative", "tag_dialect", "tag_list_file", "spoiler"):
                if key in updates and updates[key] is not None:
                    setattr(self.catalog[alias], key, updates[key])
        self.save()
        return True, f"Updated preset for '{alias}'."

    def delete_local_weights(self, alias: str) -> Tuple[bool, str]:
        if alias not in self.models:
            return False, f"Unknown model alias '{alias}'."
        p = Path(self.models[alias].local_path)
        freed_gb = 0.0
        if p.is_file() and self.models_dir.resolve() in p.resolve().parents:
            freed_gb = round(p.stat().st_size / (1024 ** 3), 2)
            p.unlink()
        del self.models[alias]
        if self.active_alias == alias:
            self.active_alias = next(iter(self.models), None)
        self.save()
        return True, f"Uninstalled '{alias}' (freed {freed_gb} GB; bookmark kept in Saved Catalog)."

    def select(self, alias: str) -> Tuple[bool, str]:
        if alias not in self.models:
            return False, f"Unknown model alias '{alias}'."
        self.active_alias = alias
        self.save()
        return True, f"Active model switched to '{alias}'."

    def toggle_spoiler(self, alias: str) -> Tuple[bool, str]:
        if alias not in self.models:
            return False, f"Unknown model alias '{alias}'."
        self.models[alias].spoiler = not self.models[alias].spoiler
        if alias in self.catalog:
            self.catalog[alias].spoiler = self.models[alias].spoiler
        self.save()
        return True, f"Spoiler guard for '{alias}' is now {'ON' if self.models[alias].spoiler else 'OFF'}."

    def quantize_to_gguf(self, alias: str, quant_type: str, sd_bin: Path) -> Tuple[bool, str]:
        if alias not in self.models:
            return False, f"Unknown model alias '{alias}'."
        src = Path(self.models[alias].local_path)
        if not src.is_file() or src.suffix.lower() == ".gguf":
            return False, f"Cannot quantize '{alias}' (missing or already GGUF)."
        disk = vram_guard.check_disk_headroom(src.parent, needed_bytes=src.stat().st_size)
        if not disk.get("ok"):
            return False, str(disk.get("message") or "Low disk space.")
        qclean = re.sub(r"[^a-z0-9_]+", "", quant_type.lower()) or "q8_0"
        out_path = src.with_name(f"{src.stem}_{qclean}.gguf")
        try:
            proc = subprocess.run([str(sd_bin), "-M", "convert", "-m", str(src), "-o", str(out_path), "--type", qclean], timeout=300)
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            return False, "sd-cli conversion timed out after 300s."
        if rc != 0 or not out_path.is_file():
            return False, f"sd-cli conversion failed (exit code {rc})."
        new_alias = f"{alias}_{qclean}"
        orig = self.models[alias]
        self.models[new_alias] = ModelEntry(**{**asdict(orig), "alias": new_alias, "filename": out_path.name, "local_path": str(out_path.resolve())})
        self.active_alias = new_alias
        self.save()
        return True, f"Quantized & activated '{new_alias}' ({round(out_path.stat().st_size / (1024**3), 2)} GB)."

    def current(self) -> Optional[ModelEntry]:
        return self.models.get(self.active_alias) if self.active_alias else None

    def sync_untracked_image_weights(self) -> None:
        if not self.models_dir.is_dir():
            return
        known_paths = {str(Path(m.local_path).resolve()).lower() for m in self.models.values() if m.local_path}
        changed = False
        for fp in sorted(self.models_dir.iterdir())[:64]:
            if not fp.is_file() or fp.suffix.lower() not in WEIGHT_EXTS:
                continue
            rlow = str(fp.resolve()).lower()
            if rlow in known_paths:
                continue
            alias = suggest_alias("local", fp.name)
            if alias in self.models:
                alias = f"{alias}_{len(self.models)}"
            self.models[alias] = ModelEntry(alias=alias, repo_id="local", filename=fp.name, local_path=str(fp.resolve()))
            if not self.active_alias:
                self.active_alias = alias
            known_paths.add(rlow)
            changed = True
        if changed:
            self.save()

    def to_payload(self) -> Dict[str, Any]:
        self.sync_untracked_image_weights()
        installed = []
        for alias, entry in self.models.items():
            p = Path(entry.local_path)
            d = asdict(entry)
            d["active"] = (alias == self.active_alias)
            d["exists"] = p.is_file()
            d["size_gb"] = round(p.stat().st_size / (1024 ** 3), 2) if p.is_file() else 0.0
            installed.append(d)
        catalog = []
        for alias, entry in self.catalog.items():
            d = asdict(entry)
            d["installed"] = alias in self.models and Path(self.models[alias].local_path).is_file()
            catalog.append(d)
        return {"active": self.active_alias, "models": installed, "catalog": catalog}

    def format_list(self) -> str:
        if not self.models:
            return "No models installed yet. Use the Web UI (Saved Catalog / HF Scanner) or `scan <repo>`."
        return "\n".join(
            f" {'*' if a == self.active_alias else ' '} {a} ({m.width}x{m.height}) — {m.filename}"
            for a, m in self.models.items()
        )

#!/usr/bin/env python3
"""
scripts/pack_bootstrapper.py — 1-Command Permanent Fork Bootstrapper ZIP Packer (MIT License).
100% Python Standard Library.

Stamps `bootstrapper_sample/fork_origin.json` from `fieldkit/project_meta.py` and packs a
ready-to-publish `dist/<PROJECT_SHORT>_Bootstrapper.zip` (Launch.bat CRLF, Launch.sh LF 0755,
bootstrapper.py, fork_origin.json) for your fork's GitHub `releases/tag/Bootstrapper`!
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fieldkit import project_meta as avs_meta


def pack_fork_bootstrapper(base_dir: Path = ROOT, out_dir: Path | None = None) -> Path:
    root = Path(base_dir).resolve()
    bs_dir = root / "bootstrapper_sample"
    assert (bs_dir / "bootstrapper.py").is_file(), "Missing bootstrapper_sample/bootstrapper.py!"
    pub = avs_meta.get_public_project_meta(root)
    short = "".join(c for c in pub["project_short"] if c.isalnum() or c in "_-") or "MYOF"

    origin_data = {
        "project_name": pub["project_name"],
        "project_short": short,
        "github_repo": pub["github_repo"],
        "upstream_runtime_repo": pub["upstream_runtime_repo"],
        "support_email": pub["support_email"],
        "entry_script": "myof_manager.py",
    }
    fo_p = bs_dir / "fork_origin.json"
    fo_p.write_text(json.dumps(origin_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    dist = Path(out_dir).resolve() if out_dir else (root / "dist")
    dist.mkdir(parents=True, exist_ok=True)
    out_zip = dist / f"{short}_Bootstrapper.zip"
    if out_zip.exists():
        out_zip.unlink()

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for fn in ("Launch.bat", "Launch.sh", "bootstrapper.py", "fork_origin.json"):
            raw = (bs_dir / fn).read_bytes()
            if fn == "Launch.bat":
                raw = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            elif fn == "Launch.sh":
                raw = raw.replace(b"\r\n", b"\n")
            zi = zipfile.ZipInfo(fn)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (0o100755 << 16) if fn == "Launch.sh" else (0o100644 << 16)
            zf.writestr(zi, raw)

    with zipfile.ZipFile(out_zip, "r") as zchk:
        assert zchk.testzip() is None
    return out_zip


def main() -> int:
    zp = pack_fork_bootstrapper(ROOT)
    print(f"[PACK BOOTSTRAPPER OK] Created {zp.relative_to(ROOT).as_posix()} ({zp.stat().st_size:,} B, 4 files, CRC OK)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

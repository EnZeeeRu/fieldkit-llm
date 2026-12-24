"""
fieldkit/strongbox.py — Fieldkit LLM v8.5.0 Encrypted Local Strongbox & 2FA Engine.
Zero-Telemetry, 100% Offline Cryptography:
  - KDF: OWASP-aligned `hashlib.scrypt` (N=2^16, r=8, p=2, 64 MiB RAM, 16-byte random salt per slot)
  - Cipher: Authenticated AES-256-GCM (`cryptography.hazmat.primitives.ciphers.aead.AESGCM`)
  - Envelope Encryption: random 256-bit Master Vault Key (MVK) held strictly in RAM while unlocked;
    wrapped in `strongbox.json` across:
      * Slot 0: Username + Master Password (AAD bound to normalized username + vault version)
      * Slots 1..8: High-entropy single-use offline Recovery Codes (`AVS-XXXX-XXXX-XXXX`)
        — using a recovery code unwraps MVK, permanently burns that code, and lets you set a new
        password (and optionally reset 2FA). Zero backdoors — if both password and all codes are
        lost, the vault is mathematically unrecoverable.
  - 2FA Failsafe: Pure stdlib RFC 6238 TOTP (SHA-1, 6 digits, 30s period, +/-1 step drift window)
    compatible with Google Authenticator, Authy, Aegis, 1Password, Microsoft Authenticator, etc.,
    with 100% offline SVG QR rendering (via reportlab.graphics.barcode.qrencoder — 0 network calls).
  - At-Rest Sealing: Encrypts `api_keys_vault.json` -> `strongbox_keys.enc` and
    `memory_core.db`, `user_profile_card.json`, `.spotify_token_cache` (plus optional
    `priority_pdfs/` & `vault_files/`) -> `strongbox_data.enc` on Lock / Safe Shutdown.
  - Encrypted `.avsvault` Portable Exports: Wraps any workspace `.ZIP` into an authenticated
    AES-256-GCM binary carrying the Strongbox key-wrapping header so importing onto any fresh/free
    AVS instance requires the exact Username + Password (or Recovery Code).

CLI Self-Test: `python -m fieldkit.strongbox selftest`
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import shutil
import struct
import sys
import threading
import time
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    HAS_CRYPTOGRAPHY = True
except Exception:
    AESGCM = None  # type: ignore[assignment]
    HAS_CRYPTOGRAPHY = False

STRONGBOX_META_FILE = "strongbox.json"
STRONGBOX_KEYS_ENC = "strongbox_keys.enc"
STRONGBOX_DATA_ENC = "strongbox_data.enc"
AVSVAULT_MAGIC = b"AVSVAULT1"
STRONGBOX_SCHEMA_VERSION = 2
GCM_NONCE_BYTES = 12

SCRYPT_N = 65536
SCRYPT_R = 8
SCRYPT_P = 2
SCRYPT_MAXMEM = 128 * 1024 * 1024

CORE_SENSITIVE_FILES = (
    "memory_core.db",
    "user_profile_card.json",
    ".spotify_token_cache",
    "partner_evolution.json",
    "custom_tools_config.json",
    "stock_vault/mcp_trust.json",
    "stock_vault/script_trust.json",
    "stock_vault/job_queue.db",
    "stock_vault/vt_cache.db",
    "stock_vault/file_hosts.db",
)
CORE_SENSITIVE_DIRS = ("workspaces",)
EXTENDED_SENSITIVE_DIRS = ("priority_pdfs", "vault_files")


def _require_crypto() -> None:
    if not HAS_CRYPTOGRAPHY or AESGCM is None:
        raise RuntimeError(
            "The 'cryptography' library is required for Strongbox AES-256-GCM encryption. "
            "Install it via Toolbox Pip Manager or `pip install cryptography`."
        )


def normalize_username(username: str) -> str:
    return re.sub(r"\s+", " ", str(username or "").strip()).lower()[:64]


def _derive_kek(secret_material: str, salt: bytes, n: int = SCRYPT_N, r: int = SCRYPT_R, p: int = SCRYPT_P) -> bytes:
    return hashlib.scrypt(
        secret_material.encode("utf-8"),
        salt=salt,
        n=int(n),
        r=int(r),
        p=int(p),
        maxmem=max(SCRYPT_MAXMEM, int(n) * int(r) * 256),
        dklen=32,
    )


def zero_buffer(buf: Optional[bytearray]) -> None:
    """Overwrites a mutable bytearray buffer in-place with zero bytes."""
    if isinstance(buf, bytearray) and len(buf) > 0:
        buf[:] = bytes(len(buf))


def _fsync_dir(dir_path: Path) -> None:
    """Best-effort parent directory fsync after os.replace() (POSIX durable rename; safe no-op on Windows)."""
    flags = getattr(os, "O_RDONLY", 0) | getattr(os, "O_DIRECTORY", 0)
    try:
        fd = os.open(str(dir_path), flags)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def atomic_write_fsync(
    target: Path,
    data: bytes,
    *,
    mode: int = 0o600,
    _simulate_crash_before_replace: bool = False,
) -> None:
    """
    Crash-safe atomic write:
    1. Write full bytes to a unique same-directory `.tmp` file.
    2. Flush + `os.fsync()` the temp file descriptor before closing.
    3. Atomically swap via `os.replace(tmp, target)`.
    4. `fsync()` the parent directory so the rename survives power loss.
    """
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target.parent / f".{target.name}.{os.getpid()}.{secrets.token_hex(6)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0)
    fd = os.open(str(tmp_path), flags, mode)
    try:
        view = memoryview(data)
        written = 0
        while written < len(view):
            n_out = os.write(fd, view[written:])
            if n_out <= 0:
                raise OSError(f"Short write while staging {tmp_path.name}")
            written += n_out
        os.fsync(fd)
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    os.close(fd)

    if _simulate_crash_before_replace:
        raise RuntimeError(f"SIMULATED_MID_WRITE_CRASH:{tmp_path.name}")

    try:
        os.replace(str(tmp_path), str(target))
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    _fsync_dir(target.parent)


def recover_orphaned_tmp_files(base_dir: Path) -> List[str]:
    """Removes any orphaned Strongbox `.tmp` staging files left behind by a mid-write crash/kill."""
    cleaned: List[str] = []
    root = Path(base_dir)
    if not root.exists():
        return cleaned
    prefixes = (
        f".{STRONGBOX_META_FILE}.",
        f".{STRONGBOX_KEYS_ENC}.",
        f".{STRONGBOX_DATA_ENC}.",
        ".api_keys_vault.json.",
        f"{STRONGBOX_META_FILE}.tmp",
        f"{STRONGBOX_KEYS_ENC}.tmp",
        f"{STRONGBOX_DATA_ENC}.tmp",
    )
    try:
        for child in root.iterdir():
            if not child.is_file():
                continue
            nm = child.name
            if nm.endswith(".tmp") and any(nm.startswith(p) for p in prefixes):
                try:
                    child.unlink(missing_ok=True)
                    cleaned.append(nm)
                except OSError:
                    pass
    except OSError:
        pass
    return cleaned


def _wrap_mvk(mvk: bytes | bytearray, secret_material: str, aad: bytes, n: int = SCRYPT_N, r: int = SCRYPT_R, p: int = SCRYPT_P) -> Dict[str, Any]:
    _require_crypto()
    if len(mvk) != 32:
        raise ValueError("MVK must be exactly 32 bytes (256-bit).")
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(GCM_NONCE_BYTES)
    kek_buf = bytearray(_derive_kek(secret_material, salt, n=n, r=r, p=p))
    try:
        ct = AESGCM(bytes(kek_buf)).encrypt(nonce, bytes(mvk), aad)
    finally:
        zero_buffer(kek_buf)
    return {
        "kdf": "scrypt",
        "n": int(n),
        "r": int(r),
        "p": int(p),
        "salt": base64.b64encode(salt).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ct": base64.b64encode(ct).decode("ascii"),
    }


def _unwrap_mvk(slot: Dict[str, Any], secret_material: str, aad: bytes) -> Optional[bytearray]:
    _require_crypto()
    kek_buf: Optional[bytearray] = None
    try:
        salt = base64.b64decode(slot["salt"])
        nonce = base64.b64decode(slot["nonce"])
        ct = base64.b64decode(slot["ct"])
        if len(nonce) != GCM_NONCE_BYTES:
            return None
        kek_buf = bytearray(_derive_kek(
            secret_material,
            salt,
            n=int(slot.get("n", SCRYPT_N)),
            r=int(slot.get("r", SCRYPT_R)),
            p=int(slot.get("p", SCRYPT_P)),
        ))
        mvk = AESGCM(bytes(kek_buf)).decrypt(nonce, ct, aad)
        return bytearray(mvk) if len(mvk) == 32 else None
    except Exception:
        return None
    finally:
        zero_buffer(kek_buf)


def encrypt_blob(mvk: bytes | bytearray, plaintext: bytes | bytearray, aad: bytes) -> bytes:
    _require_crypto()
    if len(mvk) != 32:
        raise ValueError("MVK must be exactly 32 bytes (256-bit).")
    nonce = secrets.token_bytes(GCM_NONCE_BYTES)
    ct = AESGCM(bytes(mvk)).encrypt(nonce, bytes(plaintext), aad)
    return b"SBX1" + nonce + ct


def extract_blob_nonce(blob: bytes) -> bytes:
    """Extracts the 96-bit (12-byte) AES-256-GCM nonce from an SBX1 ciphertext blob."""
    if len(blob) < 4 + GCM_NONCE_BYTES + 16 or blob[:4] != b"SBX1":
        raise ValueError("Corrupted or unrecognized Strongbox ciphertext header.")
    return bytes(blob[4:4 + GCM_NONCE_BYTES])


def decrypt_blob(mvk: bytes | bytearray, blob: bytes, aad: bytes) -> bytes:
    _require_crypto()
    if len(mvk) != 32:
        raise ValueError("MVK must be exactly 32 bytes (256-bit).")
    if len(blob) < 4 + GCM_NONCE_BYTES + 16 or blob[:4] != b"SBX1":
        raise ValueError("Corrupted or unrecognized Strongbox ciphertext header.")
    nonce = blob[4:4 + GCM_NONCE_BYTES]
    ct = blob[4 + GCM_NONCE_BYTES:]
    return AESGCM(bytes(mvk)).decrypt(nonce, ct, aad)


def generate_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _totp_at_counter(secret_b32: str, counter: int, digits: int = 6) -> str:
    clean = re.sub(r"[^A-Z2-7]", "", str(secret_b32 or "").upper())
    pad = "=" * ((8 - len(clean) % 8) % 8)
    key = base64.b32decode(clean + pad, casefold=True)
    msg = struct.pack(">Q", int(counter))
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    off = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[off:off + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return str(code_int).zfill(digits)


def compute_totp(secret_b32: str, timestamp: Optional[float] = None, step: int = 30) -> str:
    ts = time.time() if timestamp is None else float(timestamp)
    return _totp_at_counter(secret_b32, int(ts // step))


def verify_totp(secret_b32: str, code: str, timestamp: Optional[float] = None, step: int = 30, window: int = 1) -> bool:
    clean_code = re.sub(r"\D+", "", str(code or ""))
    if len(clean_code) != 6 or not secret_b32:
        return False
    ts = time.time() if timestamp is None else float(timestamp)
    base_ctr = int(ts // step)
    for delta in range(-window, window + 1):
        cand = _totp_at_counter(secret_b32, base_ctr + delta)
        if hmac.compare_digest(cand, clean_code):
            return True
    return False


def build_totp_uri(username: str, secret_b32: str, issuer: str = "Fieldkit LLM") -> str:
    label = urllib.parse.quote(f"{issuer}:{username}")
    iss_q = urllib.parse.quote(issuer)
    return f"otpauth://totp/{label}?secret={secret_b32}&issuer={iss_q}&algorithm=SHA1&digits=6&period=30"



def _pure_python_qr_matrix(payload: str) -> List[List[int]]:
    """
    Minimal 100% stdlib ISO/IEC 18004 QR Code encoder (Byte mode, ECC Level L, Versions 1..10, Mask 0).
    Supports up to 271 UTF-8 bytes (more than enough for any otpauth://totp/... URI).
    """
    data = str(payload or "").encode("utf-8")
    # (version, total_codewords, ec_per_block, g1_blocks, g1_data_cw, g2_blocks, g2_data_cw, align_centers)
    _V_SPEC = [
        (1, 26, 7, 1, 19, 0, 0, ()),
        (2, 44, 10, 1, 34, 0, 0, (6, 18)),
        (3, 70, 15, 1, 55, 0, 0, (6, 22)),
        (4, 100, 20, 1, 80, 0, 0, (6, 26)),
        (5, 134, 26, 1, 108, 0, 0, (6, 30)),
        (6, 172, 18, 2, 68, 0, 0, (6, 34)),
        (7, 196, 20, 2, 78, 0, 0, (6, 22, 38)),
        (8, 242, 24, 2, 97, 0, 0, (6, 24, 42)),
        (9, 292, 30, 2, 116, 0, 0, (6, 26, 46)),
        (10, 346, 18, 2, 68, 2, 69, (6, 28, 50)),
    ]
    chosen = None
    for sp in _V_SPEC:
        ver = sp[0]
        cap_cw = sp[3] * sp[4] + sp[5] * sp[6]
        hdr_bits = 4 + (8 if ver < 10 else 16)
        if (hdr_bits + len(data) * 8) <= cap_cw * 8:
            chosen = sp
            break
    if chosen is None:
        return []

    ver, _tot_cw, ec_len, g1_b, g1_d, g2_b, g2_d, aligns = chosen
    total_data_cw = g1_b * g1_d + g2_b * g2_d
    size = 17 + 4 * ver

    # Build bit stream: Byte mode (0100) + char count + bytes + terminator + pad
    bits: List[int] = []
    def _push(val: int, nbits: int) -> None:
        for i in range(nbits - 1, -1, -1):
            bits.append((val >> i) & 1)

    _push(0b0100, 4)
    _push(len(data), 8 if ver < 10 else 16)
    for b in data:
        _push(b, 8)
    rem = total_data_cw * 8 - len(bits)
    _push(0, min(4, max(0, rem)))
    while len(bits) % 8 != 0:
        bits.append(0)
    cw: List[int] = []
    for i in range(0, len(bits), 8):
        v = 0
        for bit in bits[i:i + 8]:
            v = (v << 1) | bit
        cw.append(v)
    pad_idx = 0
    while len(cw) < total_data_cw:
        cw.append(0xEC if pad_idx % 2 == 0 else 0x11)
        pad_idx += 1

    # GF(256) with primitive polynomial 0x11D
    gf_exp = [0] * 512
    gf_log = [0] * 256
    x = 1
    for i in range(255):
        gf_exp[i] = x
        gf_log[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        gf_exp[i] = gf_exp[i - 255]

    def _gf_mul(a: int, b: int) -> int:
        return 0 if (a == 0 or b == 0) else gf_exp[gf_log[a] + gf_log[b]]

    # Generator polynomial of degree ec_len
    gen = [1]
    for i in range(ec_len):
        nxt = [0] * (len(gen) + 1)
        a_i = gf_exp[i]
        for j, c in enumerate(gen):
            nxt[j] ^= c
            nxt[j + 1] ^= _gf_mul(c, a_i)
        gen = nxt

    def _rs_ecc(block: List[int]) -> List[int]:
        reg = [0] * ec_len
        for b in block:
            fac = b ^ reg[0]
            reg = reg[1:] + [0]
            if fac:
                for j in range(ec_len):
                    reg[j] ^= _gf_mul(gen[j + 1], fac)
        return reg

    # Split into blocks and interleave
    data_blocks: List[List[int]] = []
    ec_blocks: List[List[int]] = []
    off = 0
    for _ in range(g1_b):
        blk = cw[off:off + g1_d]
        off += g1_d
        data_blocks.append(blk)
        ec_blocks.append(_rs_ecc(blk))
    for _ in range(g2_b):
        blk = cw[off:off + g2_d]
        off += g2_d
        data_blocks.append(blk)
        ec_blocks.append(_rs_ecc(blk))

    stream: List[int] = []
    max_d = max(len(b) for b in data_blocks)
    for i in range(max_d):
        for b in data_blocks:
            if i < len(b):
                stream.append(b[i])
    for i in range(ec_len):
        for eb in ec_blocks:
            stream.append(eb[i])

    # Place function patterns on matrix (-1 = empty, 0 = white, 1 = black)
    mat = [[-1] * size for _ in range(size)]
    func = [[False] * size for _ in range(size)]

    def _set_func(r: int, c: int, val: int) -> None:
        if 0 <= r < size and 0 <= c < size:
            mat[r][c] = val
            func[r][c] = True

    def _finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_core = 2 <= dr <= 4 and 2 <= dc <= 4
                    _set_func(r, c, 1 if (in_outer and (on_border or in_core)) else 0)

    _finder(0, 0)
    _finder(0, size - 7)
    _finder(size - 7, 0)

    # Alignment patterns
    for ar in aligns:
        for ac in aligns:
            if func[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    _set_func(ar + dr, ac + dc, 1 if max(abs(dr), abs(dc)) != 1 else 0)

    # Timing patterns & dark module
    for i in range(8, size - 8):
        if not func[6][i]:
            _set_func(6, i, 1 if i % 2 == 0 else 0)
        if not func[i][6]:
            _set_func(i, 6, 1 if i % 2 == 0 else 0)
    _set_func(4 * ver + 9, 8, 1)

    # Reserve format info & version info (v >= 7)
    for i in range(9):
        if not func[8][i]:
            _set_func(8, i, 0)
        if not func[i][8]:
            _set_func(i, 8, 0)
    for i in range(8):
        _set_func(8, size - 1 - i, 0)
        _set_func(size - 1 - i, 8, 0)

    if ver >= 7:
        # Compute 18-bit Golay(18,6) version info
        v_rem = ver
        for _ in range(12):
            v_rem = (v_rem << 1) ^ (0x1F25 if (v_rem & 0x800) else 0)
        v_bits = (ver << 12) | (v_rem & 0xFFF)
        for i in range(18):
            bit = (v_bits >> i) & 1
            r, c = i // 3, size - 11 + (i % 3)
            _set_func(r, c, bit)
            _set_func(c, r, bit)

    # Place data + ECC bits in standard upward/downward 2-column zigzag with Mask 0 ((r + c) % 2 == 0)
    bit_iter: List[int] = []
    for byte_val in stream:
        for sh in range(7, -1, -1):
            bit_iter.append((byte_val >> sh) & 1)
    b_idx = 0
    col = size - 1
    up = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if up else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not func[r][c]:
                    raw_b = bit_iter[b_idx] if b_idx < len(bit_iter) else 0
                    b_idx += 1
                    mat[r][c] = raw_b ^ (1 if (r + c) % 2 == 0 else 0)
        col -= 2
        up = not up

    # Write 15-bit format info for ECC Level L (01) + Mask 0 (000) -> 0b01000 = 8 -> BCH + mask 0x5412 = 0x77C4
    fmt_bits = 0x77C4
    # Positions around top-left finder
    tl_coords = [
        (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
        (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
    ]
    for i, (r, c) in enumerate(tl_coords):
        mat[r][c] = (fmt_bits >> (14 - i)) & 1
    # Mirror copy along bottom-left & top-right
    for i in range(7):
        mat[size - 1 - i][8] = (fmt_bits >> (14 - i)) & 1
    for i in range(8):
        mat[8][size - 8 + i] = (fmt_bits >> (7 - i)) & 1

    return mat


def _matrix_to_qr_svg(mat: List[List[int]], box_px: int = 188) -> str:
    n = len(mat)
    if n <= 0:
        return ""
    quiet = 4
    total = n + quiet * 2
    rects: List[str] = []
    for r in range(n):
        row = mat[r]
        for c in range(n):
            if row[c]:
                rects.append(f'<rect x="{c + quiet}" y="{r + quiet}" width="1" height="1"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="{box_px}" height="{box_px}" shape-rendering="crispEdges" role="img" aria-label="Offline 2FA QR Code">'
        f'<rect width="{total}" height="{total}" fill="#ffffff"/>'
        f'<g fill="#0b0d14">{"".join(rects)}</g></svg>'
    )


def render_qr_svg_offline(payload: str, box_px: int = 188) -> str:
    try:
        from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
        q = QRCode(None, QRErrorCorrectLevel.M)
        q.addData(str(payload or ""))
        q.make()
        n = int(q.getModuleCount())
        mat = [[1 if q.isDark(r, c) else 0 for c in range(n)] for r in range(n)]
        return _matrix_to_qr_svg(mat, box_px=box_px)
    except Exception:
        try:
            mat = _pure_python_qr_matrix(str(payload or ""))
            return _matrix_to_qr_svg(mat, box_px=box_px)
        except Exception:
            return ""


def generate_recovery_codes(count: int = 8) -> List[str]:
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    codes: List[str] = []
    for _ in range(count):
        parts = ["".join(secrets.choice(alphabet) for _ in range(4)) for _ in range(3)]
        codes.append("AVS-" + "-".join(parts))
    return codes


def _normalize_recovery_code(raw: str) -> str:
    clean = re.sub(r"[^A-Z0-9]", "", str(raw or "").upper())
    if clean.startswith("AVS") and len(clean) == 15:
        return f"AVS-{clean[3:7]}-{clean[7:11]}-{clean[11:15]}"
    return str(raw or "").strip().upper()


def wrap_zip_as_avsvault(zip_bytes: bytes, strongbox_meta: Dict[str, Any], mvk: bytes | bytearray) -> bytes:
    _require_crypto()
    if len(mvk) != 32:
        raise ValueError("MVK must be exactly 32 bytes (256-bit).")
    header_obj = {
        "format": "avsvault-v1",
        "username": strongbox_meta.get("username", ""),
        "username_norm": strongbox_meta.get("username_norm", ""),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "aad_tag": strongbox_meta.get("aad_tag", ""),
        "password_slot": strongbox_meta.get("password_slot"),
        "recovery_slots": [
            {"id": s["id"], "slot": s["slot"]}
            for s in (strongbox_meta.get("recovery_slots") or [])
            if not s.get("used")
        ],
    }
    hdr_bytes = json.dumps(header_obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    nonce = secrets.token_bytes(GCM_NONCE_BYTES)
    ct = AESGCM(bytes(mvk)).encrypt(nonce, zip_bytes, AVSVAULT_MAGIC + hdr_bytes)
    return AVSVAULT_MAGIC + struct.pack(">I", len(hdr_bytes)) + hdr_bytes + nonce + ct


def is_avsvault_bytes(raw_bytes: bytes) -> bool:
    return isinstance(raw_bytes, (bytes, bytearray)) and len(raw_bytes) > 40 and bytes(raw_bytes[:len(AVSVAULT_MAGIC)]) == AVSVAULT_MAGIC


def inspect_avsvault_header(raw_bytes: bytes) -> Dict[str, Any]:
    if not is_avsvault_bytes(raw_bytes):
        return {"ok": False, "error": "Not an encrypted .avsvault archive."}
    off = len(AVSVAULT_MAGIC)
    hdr_len = struct.unpack(">I", raw_bytes[off:off + 4])[0]
    if hdr_len <= 0 or hdr_len > 256 * 1024 or off + 4 + hdr_len + 12 + 16 > len(raw_bytes):
        return {"ok": False, "error": "Corrupted .avsvault header length."}
    hdr = json.loads(raw_bytes[off + 4:off + 4 + hdr_len].decode("utf-8"))
    return {
        "ok": True,
        "format": hdr.get("format", "avsvault-v1"),
        "username": hdr.get("username", ""),
        "created_at": hdr.get("created_at", ""),
        "recovery_slot_count": len(hdr.get("recovery_slots") or []),
    }


def decrypt_avsvault_bytes(
    raw_bytes: bytes,
    username: str = "",
    password: str = "",
    recovery_code: str = "",
) -> Tuple[bool, bytes, str]:
    _require_crypto()
    if not is_avsvault_bytes(raw_bytes):
        return False, b"", "Not an encrypted .avsvault archive."
    off = len(AVSVAULT_MAGIC)
    hdr_len = struct.unpack(">I", raw_bytes[off:off + 4])[0]
    hdr_bytes = raw_bytes[off + 4:off + 4 + hdr_len]
    hdr = json.loads(hdr_bytes.decode("utf-8"))
    u_norm = str(hdr.get("username_norm") or normalize_username(hdr.get("username") or ""))
    aad = f"avs-strongbox-v1:{u_norm}:{hdr.get('aad_tag', '')}".encode("utf-8")

    mvk: Optional[bytearray] = None
    try:
        if recovery_code.strip():
            rc_norm = _normalize_recovery_code(recovery_code)
            for rs in (hdr.get("recovery_slots") or []):
                mvk = _unwrap_mvk(rs.get("slot") or {}, f"recovery:{u_norm}:{rc_norm}", aad)
                if mvk is not None:
                    break
            if mvk is None:
                return False, b"", "Invalid Recovery Code for this .avsvault archive."
        else:
            if normalize_username(username) != u_norm:
                return False, b"", "Username does not match this .avsvault archive."
            mvk = _unwrap_mvk(hdr.get("password_slot") or {}, f"{u_norm}:{password}", aad)
            if mvk is None:
                return False, b"", "Invalid Password for this .avsvault archive."

        nonce_pos = off + 4 + hdr_len
        nonce = raw_bytes[nonce_pos:nonce_pos + GCM_NONCE_BYTES]
        ct = raw_bytes[nonce_pos + GCM_NONCE_BYTES:]
        try:
            zip_bytes = AESGCM(bytes(mvk)).decrypt(nonce, ct, AVSVAULT_MAGIC + hdr_bytes)
            return True, zip_bytes, "Decrypted .avsvault successfully."
        except Exception:
            return False, b"", "AES-256-GCM integrity verification failed (file corrupted or tampered)."
    finally:
        zero_buffer(mvk)


class StrongboxManager:
    def __init__(self, base_dir: Path, kdf_n: int = SCRYPT_N, kdf_r: int = SCRYPT_R, kdf_p: int = SCRYPT_P):
        self.base_dir = Path(base_dir).resolve()
        self.meta_path = self.base_dir / STRONGBOX_META_FILE
        self.keys_enc_path = self.base_dir / STRONGBOX_KEYS_ENC
        self.data_enc_path = self.base_dir / STRONGBOX_DATA_ENC
        self._kdf_n = int(kdf_n)
        self._kdf_r = int(kdf_r)
        self._kdf_p = int(kdf_p)
        self._lock = threading.RLock()
        self._mvk: Optional[bytearray] = None
        self._session_hmac_key: bytearray = bytearray(secrets.token_bytes(32))
        self._secret_cache: Dict[str, bytearray] = {}
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._tg_sessions: Dict[str, float] = {}
        self._pending_totp_buf: Optional[bytearray] = None
        self._failed_attempts: int = 0
        self._lockout_until: float = 0.0
        self._last_activity_ts: float = time.time()
        self._last_recovery_cleaned: List[str] = recover_orphaned_tmp_files(self.base_dir)

    def _wipe_sensitive_memory_locked(self) -> None:
        """Deterministically zeroes every in-RAM mutable key/secret bytearray buffer."""
        zero_buffer(self._mvk)
        self._mvk = None
        zero_buffer(self._pending_totp_buf)
        self._pending_totp_buf = None
        for _buf in list(self._secret_cache.values()):
            zero_buffer(_buf)
        self._secret_cache.clear()
        zero_buffer(self._session_hmac_key)
        self._session_hmac_key[:] = secrets.token_bytes(32)
        self._sessions.clear()
        self._tg_sessions.clear()

    def cache_unlocked_secret(self, name: str, value: str | bytes) -> None:
        """Stores a decrypted secret in a zeroable bytearray buffer while Strongbox is unlocked."""
        with self._lock:
            key = str(name or "").strip()
            if not key:
                return
            if key in self._secret_cache:
                zero_buffer(self._secret_cache[key])
            raw = value.encode("utf-8") if isinstance(value, str) else bytes(value)
            self._secret_cache[key] = bytearray(raw)

    def read_unlocked_secret_buffer(self, name: str) -> Optional[bytearray]:
        """Returns the active mutable bytearray buffer for an unlocked secret (or None if locked)."""
        with self._lock:
            if self.is_enabled() and self._mvk is None:
                return None
            return self._secret_cache.get(str(name or "").strip())

    def scrub_unlocked_secrets(self, text: str) -> str:
        """
        Scrubs every live unlocked secret held in `_secret_cache` (plus URL-encoded and Base64
        forms) directly inside the Strongbox lock so raw secret strings never leave Strongbox.
        """
        if not text:
            return text
        with self._lock:
            if self.is_enabled() and self._mvk is None:
                return text
            if not self._secret_cache:
                return text
            items: List[Tuple[str, str, str]] = []
            for _buf in self._secret_cache.values():
                if not isinstance(_buf, bytearray) or len(_buf) < 6:
                    continue
                if all(b == 0 for b in _buf):
                    continue
                raw = bytes(_buf)
                s = raw.decode("utf-8", errors="ignore").strip()
                if len(s) < 6:
                    continue
                fp = hashlib.sha256(raw).hexdigest()[:6]
                b64 = base64.b64encode(raw).decode("ascii")
                items.append((s, fp, b64))
        if not items:
            return text
        items.sort(key=lambda t: len(t[0]), reverse=True)
        out = text
        for s, fp, b64 in items:
            repl = f"[REDACTED:SBX:{fp}]"
            if s in out:
                out = out.replace(s, repl)
            quoted = urllib.parse.quote(s, safe="")
            if quoted != s and quoted in out:
                out = out.replace(quoted, repl)
            if len(b64) >= 8 and b64 in out:
                out = out.replace(b64, repl)
        return out

    def _refresh_secret_cache_from_bytes_locked(self, raw_kv: bytes) -> None:
        for _buf in list(self._secret_cache.values()):
            zero_buffer(_buf)
        self._secret_cache.clear()
        try:
            kd = json.loads(raw_kv.decode("utf-8"))
            if isinstance(kd, dict):
                for sk, sv in (kd.get("service_secrets") or {}).items():
                    if isinstance(sv, str) and sv.strip():
                        self._secret_cache[f"service:{sk}"] = bytearray(sv.strip().encode("utf-8"))
                for pk, pv in (kd.get("provider_keys") or {}).items():
                    if isinstance(pv, str) and pv.strip():
                        self._secret_cache[f"provider:{pk}"] = bytearray(pv.strip().encode("utf-8"))
                for idx, slot in enumerate(kd.get("api_slots") or []):
                    if isinstance(slot, dict):
                        ak = str(slot.get("api_key") or "").strip()
                        if ak:
                            self._secret_cache[f"slot:{idx}"] = bytearray(ak.encode("utf-8"))
                for idx, slot in enumerate(kd.get("slots") or []):
                    if isinstance(slot, dict):
                        ak = str(slot.get("api_key") or "").strip()
                        if ak:
                            self._secret_cache[f"vslot:{idx}:single"] = bytearray(ak.encode("utf-8"))
                        for k_i, k_v in enumerate(slot.get("keys") or []):
                            ks = str(k_v or "").strip()
                            if ks:
                                self._secret_cache[f"vslot:{idx}:{k_i}"] = bytearray(ks.encode("utf-8"))
        except Exception:
            pass

    def _load_meta(self) -> Optional[Dict[str, Any]]:
        if not self.meta_path.exists():
            return None
        try:
            d = json.loads(self.meta_path.read_text(encoding="utf-8"))
            return d if isinstance(d, dict) and d.get("enabled") else None
        except Exception:
            return None

    def _save_meta(self, meta: Dict[str, Any], *, _simulate_crash_before_replace: bool = False) -> None:
        payload = (json.dumps(meta, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        atomic_write_fsync(
            self.meta_path,
            payload,
            _simulate_crash_before_replace=_simulate_crash_before_replace,
        )

    def _snapshot_pre_migration_backup_locked(self, prev_version: int) -> Path:
        """Writes an fsynced `vault.bak.v<prev>` backup snapshot before any schema migration."""
        bak_path = self.base_dir / f"vault.bak.v{int(prev_version)}"
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in (self.meta_path, self.keys_enc_path, self.data_enc_path):
                if p.exists() and p.is_file():
                    zf.write(p, arcname=p.name)
        atomic_write_fsync(bak_path, buf.getvalue())
        return bak_path

    def migrate_vault_schema_locked(
        self,
        meta: Dict[str, Any],
        mvk: bytearray,
        *,
        verify_credential: Optional[str] = None,
        _inject_verify_failure: bool = False,
    ) -> Dict[str, Any]:
        """
        Upgrades older Strongbox schemas (`version < STRONGBOX_SCHEMA_VERSION`) safely:
        1. Snapshots `vault.bak.v<prev>` via `fsync()` + `os.replace()`.
        2. Writes upgraded metadata to a staging file.
        3. Runs a full test decrypt against the staged metadata + sealed blobs.
        4. Only promotes and deletes migration staging files AFTER test decrypt passes.
        """
        prev_ver = int(meta.get("version") or 1)
        if prev_ver >= STRONGBOX_SCHEMA_VERSION:
            return {"ok": True, "migrated": False, "version": prev_ver}

        bak_path = self._snapshot_pre_migration_backup_locked(prev_ver)
        upgraded = dict(meta)
        upgraded["version"] = STRONGBOX_SCHEMA_VERSION
        upgraded["migrated_from"] = prev_ver
        upgraded["migrated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        upgraded["hygiene_flags"] = {
            "nonce_bits": GCM_NONCE_BYTES * 8,
            "fsync_atomic_writes": True,
            "zeroed_key_buffers": True,
            "verified_seal_before_unlink": True,
        }

        staging_path = self.base_dir / f".strongbox_migration_v{prev_ver}_to_v{STRONGBOX_SCHEMA_VERSION}.{secrets.token_hex(6)}.staging"
        staged_bytes = (json.dumps(upgraded, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        atomic_write_fsync(staging_path, staged_bytes)

        # Full test decrypt BEFORE promoting or deleting migration staging files!
        try:
            if _inject_verify_failure:
                raise ValueError("Injected migration test-decrypt failure")
            staged_meta = json.loads(staging_path.read_text(encoding="utf-8"))
            aad_staged = self._aad_for_meta(staged_meta)
            if verify_credential is not None:
                chk_mvk = _unwrap_mvk(staged_meta.get("password_slot") or {}, verify_credential, aad_staged)
                try:
                    if chk_mvk is None or bytes(chk_mvk) != bytes(mvk):
                        raise ValueError("Staged password slot test-decrypt mismatch")
                finally:
                    zero_buffer(chk_mvk)
            if self.keys_enc_path.exists():
                _dec_k = decrypt_blob(mvk, self.keys_enc_path.read_bytes(), aad_staged + b":keys")
                json.loads(_dec_k.decode("utf-8"))
            if self.data_enc_path.exists():
                _dec_d = decrypt_blob(mvk, self.data_enc_path.read_bytes(), aad_staged + b":data")
                with zipfile.ZipFile(io.BytesIO(_dec_d), "r") as _zf:
                    if _zf.testzip() is not None:
                        raise ValueError("Staged data archive CRC check failed")
            if staged_meta.get("totp_enabled") and staged_meta.get("totp_secret_enc"):
                self._get_totp_secret_locked(staged_meta, mvk)
        except Exception as exc:
            # Leave staging intact for forensic inspection or clean up? Keep live vault untouched and preserve vault.bak.<prev>!
            return {
                "ok": False,
                "migrated": False,
                "version": prev_ver,
                "backup_path": str(bak_path),
                "staging_path": str(staging_path),
                "error": f"Migration test-decrypt failed (live vault untouched): {exc}",
            }

        self._save_meta(upgraded)
        # Re-read live meta and clean up staging ONLY after promotion succeeded
        meta.clear()
        meta.update(upgraded)
        try:
            staging_path.unlink(missing_ok=True)
        except OSError:
            pass
        return {
            "ok": True,
            "migrated": True,
            "from_version": prev_ver,
            "version": STRONGBOX_SCHEMA_VERSION,
            "backup_path": str(bak_path),
        }

    def _aad_for_meta(self, meta: Dict[str, Any]) -> bytes:
        return f"avs-strongbox-v1:{meta.get('username_norm', '')}:{meta.get('aad_tag', '')}".encode("utf-8")

    def is_enabled(self) -> bool:
        return self._load_meta() is not None

    def is_unlocked(self) -> bool:
        with self._lock:
            if not self.is_enabled():
                return True
            self._check_idle_autolock_locked()
            return self._mvk is not None

    def _check_idle_autolock_locked(self) -> None:
        meta = self._load_meta()
        if not meta or self._mvk is None:
            return
        idle_min = int(meta.get("idle_lock_minutes") or 0)
        if idle_min > 0 and (time.time() - self._last_activity_ts) > (idle_min * 60):
            self._seal_and_clear_locked(meta)

    def touch_activity(self) -> None:
        self._last_activity_ts = time.time()

    def get_public_status(self) -> Dict[str, Any]:
        with self._lock:
            meta = self._load_meta()
            self._check_idle_autolock_locked()
            if not meta:
                return {
                    "ok": True,
                    "enabled": False,
                    "locked": False,
                    "cryptography_installed": HAS_CRYPTOGRAPHY,
                    "username": "",
                    "totp_enabled": False,
                    "recovery_codes_remaining": 0,
                    "seal_extended_dirs": False,
                    "telegram_remote_unlock": False,
                    "idle_lock_minutes": 30,
                }
            rem_codes = sum(1 for s in (meta.get("recovery_slots") or []) if not s.get("used"))
            lock_rem = max(0, int(round(self._lockout_until - time.time())))
            return {
                "ok": True,
                "enabled": True,
                "locked": self._mvk is None,
                "cryptography_installed": HAS_CRYPTOGRAPHY,
                "username": meta.get("username", ""),
                "totp_enabled": bool(meta.get("totp_enabled", False)),
                "recovery_codes_remaining": rem_codes,
                "seal_extended_dirs": bool(meta.get("seal_extended_dirs", False)),
                "telegram_remote_unlock": bool(meta.get("telegram_remote_unlock", False)),
                "idle_lock_minutes": int(meta.get("idle_lock_minutes") or 30),
                "lockout_seconds": lock_rem,
                "active_sessions": len(self._sessions),
                "keys_sealed_on_disk": self.keys_enc_path.exists(),
                "data_sealed_on_disk": self.data_enc_path.exists(),
            }

    def setup_strongbox(
        self,
        username: str,
        password: str,
        seal_extended_dirs: bool = False,
        telegram_remote_unlock: bool = False,
        idle_lock_minutes: int = 30,
    ) -> Dict[str, Any]:
        _require_crypto()
        u_raw = str(username or "").strip()
        u_norm = normalize_username(u_raw)
        pw = str(password or "")
        if len(u_norm) < 2:
            return {"ok": False, "error": "Username must be at least 2 characters."}
        if len(pw) < 8:
            return {"ok": False, "error": "Password must be at least 8 characters for Strongbox security."}

        with self._lock:
            if self.is_enabled():
                return {"ok": False, "error": "Strongbox is already enabled. Use Change Password or Disable instead."}
            mvk = bytearray(secrets.token_bytes(32))
            aad_tag = secrets.token_hex(12)
            aad = f"avs-strongbox-v1:{u_norm}:{aad_tag}".encode("utf-8")

            pw_slot = _wrap_mvk(mvk, f"{u_norm}:{pw}", aad, n=self._kdf_n, r=self._kdf_r, p=self._kdf_p)
            plain_codes = generate_recovery_codes(8)
            rec_slots = []
            for idx, code in enumerate(plain_codes, 1):
                rec_slots.append({
                    "id": idx,
                    "used": False,
                    "slot": _wrap_mvk(mvk, f"recovery:{u_norm}:{code}", aad, n=self._kdf_n, r=self._kdf_r, p=self._kdf_p),
                })

            meta = {
                "version": STRONGBOX_SCHEMA_VERSION,
                "enabled": True,
                "username": u_raw[:64],
                "username_norm": u_norm,
                "aad_tag": aad_tag,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "password_slot": pw_slot,
                "recovery_slots": rec_slots,
                "totp_enabled": False,
                "totp_secret_enc": "",
                "seal_extended_dirs": bool(seal_extended_dirs),
                "telegram_remote_unlock": bool(telegram_remote_unlock),
                "idle_lock_minutes": max(0, min(1440, int(idle_lock_minutes))),
            }
            self._save_meta(meta)
            self._mvk = mvk
            self._last_activity_ts = time.time()
            self.sync_encrypted_keys_mirror()
            sess_tok = self.issue_session_token(u_raw, device="setup")
            return {
                "ok": True,
                "username": u_raw,
                "recovery_codes": plain_codes,
                "session_token": sess_tok,
                "message": "Strongbox enabled! Save your 8 single-use Recovery Codes offline right now — they will NOT be shown again.",
            }

    def issue_session_token(self, username: str, device: str = "web") -> str:
        with self._lock:
            sid = secrets.token_urlsafe(24)
            sig = hmac.new(bytes(self._session_hmac_key), sid.encode("ascii"), hashlib.sha256).hexdigest()[:24]
            tok = f"{sid}.{sig}"
            self._sessions[tok] = {"username": username, "device": device, "created_at": time.time()}
            return tok

    def verify_session_token(self, token: str) -> bool:
        with self._lock:
            if not self.is_enabled():
                return True
            self._check_idle_autolock_locked()
            if self._mvk is None:
                return False
            if not token or token not in self._sessions:
                return False
            parts = token.split(".", 1)
            if len(parts) != 2:
                return False
            exp_sig = hmac.new(bytes(self._session_hmac_key), parts[0].encode("ascii"), hashlib.sha256).hexdigest()[:24]
            ok = hmac.compare_digest(parts[1], exp_sig)
            if ok:
                self._last_activity_ts = time.time()
            return ok

    def sync_encrypted_keys_mirror(self, *, _simulate_crash_before_replace: bool = False) -> None:
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return
            kv_p = self.base_dir / "api_keys_vault.json"
            if kv_p.exists() and kv_p.is_file():
                raw_kv = kv_p.read_bytes()
                self._refresh_secret_cache_from_bytes_locked(raw_kv)
                aad = self._aad_for_meta(meta) + b":keys"
                enc = encrypt_blob(self._mvk, raw_kv, aad)
                atomic_write_fsync(
                    self.keys_enc_path,
                    enc,
                    _simulate_crash_before_replace=_simulate_crash_before_replace,
                )

    def _seal_and_clear_locked(self, meta: Dict[str, Any]) -> None:
        if self._mvk is None:
            return
        aad_base = self._aad_for_meta(meta)
        kv_p = self.base_dir / "api_keys_vault.json"
        if kv_p.exists() and kv_p.is_file():
            raw_kv = kv_p.read_bytes()
            if meta.get("telegram_remote_unlock"):
                try:
                    kd = json.loads(raw_kv.decode("utf-8"))
                    tg_tok = str(((kd.get("service_secrets") or {}).get("telegram_bot_token")) or "").strip()
                    if tg_tok:
                        wake_p = self.base_dir / "stock_vault" / ".tg_headless_wake"
                        atomic_write_fsync(wake_p, tg_tok.encode("utf-8"))
                except Exception:
                    pass
            else:
                wake_p = self.base_dir / "stock_vault" / ".tg_headless_wake"
                if wake_p.exists():
                    wake_p.unlink(missing_ok=True)
            enc_k = encrypt_blob(self._mvk, raw_kv, aad_base + b":keys")
            atomic_write_fsync(self.keys_enc_path, enc_k)
            # Verified round-trip test decrypt from disk BEFORE unlinking plaintext keys!
            _disk_k = self.keys_enc_path.read_bytes()
            if decrypt_blob(self._mvk, _disk_k, aad_base + b":keys") != raw_kv:
                raise RuntimeError("Strongbox keys seal test-decrypt verification failed; plaintext preserved.")
            try:
                kv_p.unlink()
            except Exception:
                pass

        # Flush SQLite WAL journals across ALL sensitive DBs (memory_core, job_queue, vt_cache, workspaces/*/rag_index.db) BEFORE sealing!
        db_candidates: List[Path] = [
            self.base_dir / "memory_core.db",
            self.base_dir / "stock_vault" / "job_queue.db",
            self.base_dir / "stock_vault" / "vt_cache.db",
            self.base_dir / "stock_vault" / "file_hosts.db",
        ]
        ws_root = self.base_dir / "workspaces"
        if ws_root.exists() and ws_root.is_dir():
            for _ws_db in sorted(ws_root.rglob("*.db")):
                if _ws_db.is_file() and not _ws_db.is_symlink():
                    db_candidates.append(_ws_db)
        for db_live in db_candidates:
            if db_live.exists() and db_live.is_file():
                try:
                    from fieldkit import sqlite_wal as _sq_wal
                    _sq_wal.wal_checkpoint_truncate(db_live, reason="strongbox_seal")
                except Exception:
                    try:
                        import sqlite3 as _sq
                        _c = _sq.connect(str(db_live), timeout=5)
                        try:
                            _c.execute("PRAGMA busy_timeout=5000")
                            _c.execute("PRAGMA journal_size_limit=67108864")
                            _c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                        finally:
                            _c.close()
                    except Exception:
                        pass

        buf = io.BytesIO()
        sealed_paths: List[Path] = []
        sealed_seen: set = set()
        dirs_to_seal: List[str] = list(CORE_SENSITIVE_DIRS)
        if meta.get("seal_extended_dirs"):
            dirs_to_seal.extend(EXTENDED_SENSITIVE_DIRS)

        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for fn in CORE_SENSITIVE_FILES:
                fp = self.base_dir / fn
                if fp.exists() and fp.is_file() and not fp.is_symlink():
                    arc = Path(fn).as_posix()
                    if arc not in sealed_seen:
                        zf.write(fp, arcname=arc)
                        sealed_paths.append(fp)
                        sealed_seen.add(arc)
            for dname in dirs_to_seal:
                dp = self.base_dir / dname
                if dp.exists() and dp.is_dir():
                    for f in sorted(dp.rglob("*")):
                        if f.is_file() and not f.is_symlink():
                            if f.name.endswith(("-wal", "-shm")):
                                continue
                            arc = f.relative_to(self.base_dir).as_posix()
                            if arc not in sealed_seen:
                                zf.write(f, arcname=arc)
                                sealed_paths.append(f)
                                sealed_seen.add(arc)

        if sealed_paths:
            raw_zip_bytes = buf.getvalue()
            enc_d = encrypt_blob(self._mvk, raw_zip_bytes, aad_base + b":data")
            atomic_write_fsync(self.data_enc_path, enc_d)
            # Verified round-trip test decrypt + ZIP CRC check from disk BEFORE unlinking plaintext files!
            _disk_d = decrypt_blob(self._mvk, self.data_enc_path.read_bytes(), aad_base + b":data")
            with zipfile.ZipFile(io.BytesIO(_disk_d), "r") as _vzf:
                if _vzf.testzip() is not None or len(_vzf.namelist()) != len(sealed_paths):
                    raise RuntimeError("Strongbox data seal test-decrypt verification failed; plaintext preserved.")
            for fp in sealed_paths:
                try:
                    fp.unlink()
                except Exception:
                    pass
                if fp.suffix == ".db":
                    for suf in ("-wal", "-shm"):
                        sp = Path(f"{fp}{suf}")
                        if sp.exists():
                            try:
                                sp.unlink()
                            except Exception:
                                pass

        self._wipe_sensitive_memory_locked()

    def _unseal_files_locked(self, meta: Dict[str, Any], mvk: bytes | bytearray) -> None:
        recover_orphaned_tmp_files(self.base_dir)
        aad_base = self._aad_for_meta(meta)
        if self.keys_enc_path.exists():
            raw_kv = decrypt_blob(mvk, self.keys_enc_path.read_bytes(), aad_base + b":keys")
            self._refresh_secret_cache_from_bytes_locked(raw_kv)
            kv_p = self.base_dir / "api_keys_vault.json"
            atomic_write_fsync(kv_p, raw_kv)
        if self.data_enc_path.exists():
            raw_zip = decrypt_blob(mvk, self.data_enc_path.read_bytes(), aad_base + b":data")
            with zipfile.ZipFile(io.BytesIO(raw_zip), "r") as zf:
                for member in zf.namelist():
                    if member.endswith("/") or ".." in member or member.startswith("/"):
                        continue
                    dest = (self.base_dir / member).resolve()
                    if self.base_dir not in dest.parents and dest != self.base_dir:
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    atomic_write_fsync(dest, zf.read(member))

    def lock_vault(self) -> Dict[str, Any]:
        with self._lock:
            meta = self._load_meta()
            if not meta:
                self._wipe_sensitive_memory_locked()
                return {"ok": False, "error": "Strongbox is not enabled."}
            try:
                self._seal_and_clear_locked(meta)
            finally:
                self._wipe_sensitive_memory_locked()
            return {"ok": True, "locked": True, "message": "Strongbox locked — all keys zeroed in RAM and sensitive files sealed on disk."}

    def panic_lock(self, reason: str = "panic") -> Dict[str, Any]:
        """Emergency panic lock: seals if possible, deletes headless wake token, and unconditionally zeroes all RAM key buffers."""
        seal_err = ""
        with self._lock:
            meta = self._load_meta()
            try:
                if meta and self._mvk is not None:
                    self._seal_and_clear_locked(meta)
            except Exception as exc:
                seal_err = f"{type(exc).__name__}: {exc}"
            finally:
                self._wipe_sensitive_memory_locked()
                try:
                    (self.base_dir / "stock_vault" / ".tg_headless_wake").unlink(missing_ok=True)
                except OSError:
                    pass
        return {
            "ok": True,
            "locked": True,
            "panic": True,
            "reason": str(reason or "panic"),
            "seal_warning": seal_err,
            "message": "Strongbox PANIC LOCK engaged — all key/secret RAM buffers zeroed and active sessions revoked.",
        }

    def _record_failure_locked(self) -> str:
        self._failed_attempts += 1
        if self._failed_attempts >= 5:
            wait = min(300, 15 * (2 ** min(4, self._failed_attempts - 5)))
            self._lockout_until = time.time() + wait
            return f"Too many failed attempts — Strongbox locked out for {wait}s."
        return f"Invalid credentials ({self._failed_attempts}/5 attempts before cooldown)."

    def _get_totp_secret_locked(self, meta: Dict[str, Any], mvk: bytes) -> str:
        enc_b64 = str(meta.get("totp_secret_enc") or "").strip()
        if not enc_b64:
            return ""
        raw = decrypt_blob(mvk, base64.b64decode(enc_b64), self._aad_for_meta(meta) + b":totp")
        return raw.decode("ascii")

    def unlock_with_password(self, username: str, password: str, totp_code: str = "", device: str = "web") -> Dict[str, Any]:
        _require_crypto()
        with self._lock:
            meta = self._load_meta()
            if not meta:
                return {"ok": True, "enabled": False, "locked": False}
            now = time.time()
            if now < self._lockout_until:
                return {"ok": False, "error": f"Too many failed attempts. Wait {int(self._lockout_until - now)}s and retry."}

            u_norm = normalize_username(username)
            if u_norm != meta.get("username_norm"):
                return {"ok": False, "error": self._record_failure_locked()}

            aad = self._aad_for_meta(meta)
            mvk = _unwrap_mvk(meta.get("password_slot") or {}, f"{u_norm}:{password}", aad)
            if mvk is None:
                return {"ok": False, "error": self._record_failure_locked()}

            if meta.get("totp_enabled"):
                if not str(totp_code or "").strip():
                    zero_buffer(mvk)
                    return {"ok": False, "totp_required": True, "error": "Enter your 6-digit 2FA Authenticator code."}
                sec_b32 = self._get_totp_secret_locked(meta, mvk)
                if not verify_totp(sec_b32, totp_code):
                    zero_buffer(mvk)
                    return {"ok": False, "totp_required": True, "error": self._record_failure_locked()}

            # Auto-migrate older schema versions safely (vault.bak.<prev> + full test decrypt)
            if int(meta.get("version") or 1) < STRONGBOX_SCHEMA_VERSION:
                self.migrate_vault_schema_locked(meta, mvk, verify_credential=f"{u_norm}:{password}")

            was_locked = self._mvk is None
            self._failed_attempts = 0
            self._lockout_until = 0.0
            if self._mvk is not None and self._mvk is not mvk:
                zero_buffer(self._mvk)
            self._mvk = mvk
            self._last_activity_ts = now
            if was_locked:
                self._unseal_files_locked(meta, mvk)
            sess_tok = self.issue_session_token(meta["username"], device=device)
            return {
                "ok": True,
                "username": meta["username"],
                "session_token": sess_tok,
                "unsealed": was_locked,
                "message": f"Strongbox unlocked for {meta['username']}.",
            }

    def recover_with_code(
        self,
        username: str,
        recovery_code: str,
        new_password: str,
        reset_2fa: bool = True,
    ) -> Dict[str, Any]:
        _require_crypto()
        if len(str(new_password or "")) < 8:
            return {"ok": False, "error": "New password must be at least 8 characters."}
        with self._lock:
            meta = self._load_meta()
            if not meta:
                return {"ok": False, "error": "Strongbox is not enabled."}
            now = time.time()
            if now < self._lockout_until:
                return {"ok": False, "error": f"Locked out for {int(self._lockout_until - now)}s."}
            u_norm = normalize_username(username)
            if u_norm != meta.get("username_norm"):
                return {"ok": False, "error": self._record_failure_locked()}

            rc_norm = _normalize_recovery_code(recovery_code)
            aad = self._aad_for_meta(meta)
            mvk: Optional[bytearray] = None
            matched_slot = None
            for rs in (meta.get("recovery_slots") or []):
                if rs.get("used"):
                    continue
                cand = _unwrap_mvk(rs.get("slot") or {}, f"recovery:{u_norm}:{rc_norm}", aad)
                if cand is not None:
                    mvk = cand
                    matched_slot = rs
                    break
            if mvk is None or matched_slot is None:
                return {"ok": False, "error": self._record_failure_locked()}

            matched_slot["used"] = True
            matched_slot["used_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
            matched_slot["slot"] = {}
            meta["password_slot"] = _wrap_mvk(mvk, f"{u_norm}:{new_password}", aad, n=self._kdf_n, r=self._kdf_r, p=self._kdf_p)
            if reset_2fa:
                meta["totp_enabled"] = False
                meta["totp_secret_enc"] = ""
            self._save_meta(meta)

            was_locked = self._mvk is None
            self._failed_attempts = 0
            self._lockout_until = 0.0
            if self._mvk is not None and self._mvk is not mvk:
                zero_buffer(self._mvk)
            self._mvk = mvk
            self._last_activity_ts = now
            if was_locked:
                self._unseal_files_locked(meta, mvk)
            sess_tok = self.issue_session_token(meta["username"], device="recovery")
            rem = sum(1 for s in (meta.get("recovery_slots") or []) if not s.get("used"))
            return {
                "ok": True,
                "username": meta["username"],
                "session_token": sess_tok,
                "recovery_codes_remaining": rem,
                "message": f"Vault recovered & password updated! Recovery code burned permanently ({rem} remaining).",
            }

    def change_password(self, current_password: str, new_password: str) -> Dict[str, Any]:
        _require_crypto()
        if len(str(new_password or "")) < 8:
            return {"ok": False, "error": "New password must be at least 8 characters."}
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return {"ok": False, "error": "Unlock Strongbox first."}
            u_norm = meta["username_norm"]
            aad = self._aad_for_meta(meta)
            chk = _unwrap_mvk(meta.get("password_slot") or {}, f"{u_norm}:{current_password}", aad)
            try:
                if chk is None:
                    return {"ok": False, "error": "Current password is incorrect."}
            finally:
                zero_buffer(chk)
            meta["password_slot"] = _wrap_mvk(self._mvk, f"{u_norm}:{new_password}", aad, n=self._kdf_n, r=self._kdf_r, p=self._kdf_p)
            self._save_meta(meta)
            return {"ok": True, "message": "Master Password updated cleanly."}

    def regenerate_recovery_codes(self, current_password: str) -> Dict[str, Any]:
        _require_crypto()
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return {"ok": False, "error": "Unlock Strongbox first."}
            u_norm = meta["username_norm"]
            aad = self._aad_for_meta(meta)
            chk_r = _unwrap_mvk(meta.get("password_slot") or {}, f"{u_norm}:{current_password}", aad)
            try:
                if chk_r is None:
                    return {"ok": False, "error": "Current password is incorrect."}
            finally:
                zero_buffer(chk_r)
            plain_codes = generate_recovery_codes(8)
            meta["recovery_slots"] = [
                {"id": i, "used": False, "slot": _wrap_mvk(self._mvk, f"recovery:{u_norm}:{c}", aad, n=self._kdf_n, r=self._kdf_r, p=self._kdf_p)}
                for i, c in enumerate(plain_codes, 1)
            ]
            self._save_meta(meta)
            return {"ok": True, "recovery_codes": plain_codes, "message": "Generated 8 brand-new single-use Recovery Codes (old codes invalidated)."}

    def begin_totp_enrollment(self) -> Dict[str, Any]:
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return {"ok": False, "error": "Enable and unlock Strongbox before setting up 2FA."}
            sec = generate_totp_secret()
            zero_buffer(self._pending_totp_buf)
            self._pending_totp_buf = bytearray(sec.encode("ascii"))
            uri = build_totp_uri(meta["username"], sec)
            svg = render_qr_svg_offline(uri, box_px=188)
            return {
                "ok": True,
                "secret": sec,
                "otpauth_uri": uri,
                "qr_svg": svg,
                "message": "Scan this offline QR code in Google Authenticator / Authy / Aegis, then enter the 6-digit code to activate 2FA.",
            }

    def confirm_totp_enrollment(self, code: str) -> Dict[str, Any]:
        _require_crypto()
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return {"ok": False, "error": "Unlock Strongbox first."}
            if not self._pending_totp_buf:
                return {"ok": False, "error": "Start 2FA setup first."}
            pending_str = bytes(self._pending_totp_buf).decode("ascii")
            if not verify_totp(pending_str, code):
                return {"ok": False, "error": "Invalid 6-digit code. Check your Authenticator app clock and retry."}
            enc_sec = encrypt_blob(self._mvk, self._pending_totp_buf, self._aad_for_meta(meta) + b":totp")
            meta["totp_enabled"] = True
            meta["totp_secret_enc"] = base64.b64encode(enc_sec).decode("ascii")
            self._save_meta(meta)
            zero_buffer(self._pending_totp_buf)
            self._pending_totp_buf = None
            return {"ok": True, "totp_enabled": True, "message": "2FA Authenticator enabled! Future logins will require Password + 6-digit code."}

    def disable_totp(self, current_password: str, code: str) -> Dict[str, Any]:
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return {"ok": False, "error": "Unlock Strongbox first."}
            aad = self._aad_for_meta(meta)
            chk_d = _unwrap_mvk(meta.get("password_slot") or {}, f"{meta['username_norm']}:{current_password}", aad)
            try:
                if chk_d is None:
                    return {"ok": False, "error": "Current password is incorrect."}
            finally:
                zero_buffer(chk_d)
            if meta.get("totp_enabled"):
                sec = self._get_totp_secret_locked(meta, self._mvk)
                if not verify_totp(sec, code):
                    return {"ok": False, "error": "Invalid 6-digit 2FA code."}
            meta["totp_enabled"] = False
            meta["totp_secret_enc"] = ""
            self._save_meta(meta)
            return {"ok": True, "totp_enabled": False, "message": "2FA Authenticator disabled."}

    def update_options(self, seal_extended_dirs: Optional[bool] = None, telegram_remote_unlock: Optional[bool] = None, idle_lock_minutes: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return {"ok": False, "error": "Unlock Strongbox first."}
            if seal_extended_dirs is not None:
                meta["seal_extended_dirs"] = bool(seal_extended_dirs)
            if telegram_remote_unlock is not None:
                meta["telegram_remote_unlock"] = bool(telegram_remote_unlock)
            if idle_lock_minutes is not None:
                meta["idle_lock_minutes"] = max(0, min(1440, int(idle_lock_minutes)))
            self._save_meta(meta)
            return {"ok": True, **self.get_public_status()}

    def disable_strongbox(self, current_password: str, totp_code: str = "") -> Dict[str, Any]:
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return {"ok": False, "error": "Unlock Strongbox first before disabling."}
            aad = self._aad_for_meta(meta)
            chk_d = _unwrap_mvk(meta.get("password_slot") or {}, f"{meta['username_norm']}:{current_password}", aad)
            try:
                if chk_d is None:
                    return {"ok": False, "error": "Current password is incorrect."}
            finally:
                zero_buffer(chk_d)
            if meta.get("totp_enabled"):
                sec = self._get_totp_secret_locked(meta, self._mvk)
                if not verify_totp(sec, totp_code):
                    return {"ok": False, "error": "Invalid 6-digit 2FA code."}
            self._unseal_files_locked(meta, self._mvk)
            for p in (self.meta_path, self.keys_enc_path, self.data_enc_path, self.base_dir / "stock_vault" / ".tg_headless_wake"):
                if p.exists():
                    try:
                        p.unlink()
                    except Exception:
                        pass
            self._wipe_sensitive_memory_locked()
            return {"ok": True, "enabled": False, "message": "Strongbox disabled and all local files restored to unlocked plaintext."}

    def is_telegram_chat_authorized(self, chat_id: str) -> bool:
        with self._lock:
            if not self.is_enabled():
                return True
            if self._mvk is None:
                return False
            exp = self._tg_sessions.get(str(chat_id), 0.0)
            return time.time() < exp

    def authorize_telegram_chat(self, chat_id: str, username: str, password: str, totp_code: str = "", ttl_sec: int = 3600) -> Dict[str, Any]:
        res = self.unlock_with_password(username, password, totp_code=totp_code, device=f"telegram:{chat_id}")
        if res.get("ok"):
            with self._lock:
                self._tg_sessions[str(chat_id)] = time.time() + max(300, int(ttl_sec))
        return res

    def get_headless_telegram_token(self) -> str:
        meta = self._load_meta()
        if not meta or not meta.get("telegram_remote_unlock"):
            return ""
        wake_p = self.base_dir / "stock_vault" / ".tg_headless_wake"
        if wake_p.exists():
            try:
                return wake_p.read_text(encoding="utf-8").strip()
            except Exception:
                return ""
        return ""

    def wrap_export_zip(self, zip_bytes: bytes) -> Optional[bytes]:
        with self._lock:
            meta = self._load_meta()
            if not meta or self._mvk is None:
                return None
            return wrap_zip_as_avsvault(zip_bytes, meta, self._mvk)

    def sign_metadata_hmac(self, domain: str, payload_bytes: bytes) -> Optional[str]:
        """Signs metadata (e.g. Script Shield SHA-256 pins) using a domain-separated MVK subkey."""
        with self._lock:
            if not self.is_enabled() or self._mvk is None:
                return None
            dom = str(domain or "default").encode("utf-8")
            subkey = bytearray(hmac.new(bytes(self._mvk), b"avs-meta-hmac-v1:" + dom, hashlib.sha256).digest())
            try:
                return hmac.new(bytes(subkey), bytes(payload_bytes), hashlib.sha256).hexdigest()
            finally:
                zero_buffer(subkey)

    def verify_metadata_hmac(self, domain: str, payload_bytes: bytes, sig_hex: str) -> bool:
        """Verifies a Strongbox-signed metadata HMAC-SHA256 tag in constant time."""
        expected = self.sign_metadata_hmac(domain, payload_bytes)
        if not expected or not sig_hex:
            return False
        return hmac.compare_digest(expected, str(sig_hex).strip().lower())


def run_self_test() -> str:
    import tempfile
    _require_crypto()
    with tempfile.TemporaryDirectory() as td_s:
        td = Path(td_s)
        (td / "stock_vault").mkdir()
        (td / "workspaces" / "ws_secret").mkdir(parents=True)
        (td / "api_keys_vault.json").write_text('{"service_secrets":{"spotify_client_secret":"s3cr3t"}}', encoding="utf-8")
        (td / "memory_core.db").write_bytes(b"SQLite format 3\x00test-db-bytes")
        (td / "user_profile_card.json").write_text('{"name":"Enzeru"}', encoding="utf-8")
        (td / "stock_vault" / "mcp_trust.json").write_text('{"servers":{"demo":{}}}', encoding="utf-8")
        (td / "stock_vault" / "script_trust.json").write_text('{"approved":{}}', encoding="utf-8")
        (td / "stock_vault" / "job_queue.db").write_bytes(b"SQLite format 3\x00job-q")
        (td / "stock_vault" / "vt_cache.db").write_bytes(b"SQLite format 3\x00vt-c")
        (td / "stock_vault" / "file_hosts.db").write_bytes(b"SQLite format 3\x00fh-db")
        (td / "workspaces" / "ws_secret" / "rag_index.db").write_bytes(b"SQLite format 3\x00ws-rag-secret")

        sb = StrongboxManager(td, kdf_n=16384, kdf_r=8, kdf_p=1)
        su = sb.setup_strongbox("Enzeru", "OwlStrong#2026")
        assert su["ok"] and len(su["recovery_codes"]) == 8
        rc0 = su["recovery_codes"][0]

        enr = sb.begin_totp_enrollment()
        assert enr["ok"] and "<svg" in enr["qr_svg"] and "otpauth://totp/" in enr["otpauth_uri"]
        assert sb.confirm_totp_enrollment(compute_totp(enr["secret"]))["ok"]

        vault_blob = sb.wrap_export_zip(b"PK\x03\x04fake-zip-payload")
        assert vault_blob is not None and is_avsvault_bytes(vault_blob)
        ok_v, dec_v, _ = decrypt_avsvault_bytes(vault_blob, username="Enzeru", password="OwlStrong#2026")
        assert ok_v and dec_v == b"PK\x03\x04fake-zip-payload"
        assert not decrypt_avsvault_bytes(vault_blob, username="Enzeru", password="WrongPassword")[0]

        assert sb.lock_vault()["ok"]
        assert not (td / "api_keys_vault.json").exists()
        assert not (td / "memory_core.db").exists()
        assert not (td / "workspaces" / "ws_secret" / "rag_index.db").exists()
        assert not (td / "stock_vault" / "mcp_trust.json").exists()
        assert not (td / "stock_vault" / "job_queue.db").exists()
        assert not (td / "stock_vault" / "vt_cache.db").exists()
        assert not (td / "stock_vault" / "file_hosts.db").exists()
        assert (td / STRONGBOX_KEYS_ENC).exists() and (td / STRONGBOX_DATA_ENC).exists()
        assert not sb.is_unlocked()

        no_2fa = sb.unlock_with_password("Enzeru", "OwlStrong#2026")
        assert not no_2fa["ok"] and no_2fa.get("totp_required") is True

        ok_u = sb.unlock_with_password("Enzeru", "OwlStrong#2026", totp_code=compute_totp(enr["secret"]))
        assert ok_u["ok"] and sb.is_unlocked()
        assert "s3cr3t" in (td / "api_keys_vault.json").read_text(encoding="utf-8")
        assert (td / "memory_core.db").read_bytes() == b"SQLite format 3\x00test-db-bytes"
        assert (td / "workspaces" / "ws_secret" / "rag_index.db").read_bytes() == b"SQLite format 3\x00ws-rag-secret"
        assert (td / "stock_vault" / "mcp_trust.json").read_text(encoding="utf-8") == '{"servers":{"demo":{}}}'
        assert (td / "stock_vault" / "job_queue.db").read_bytes() == b"SQLite format 3\x00job-q"
        assert (td / "stock_vault" / "file_hosts.db").read_bytes() == b"SQLite format 3\x00fh-db"

        assert sb.lock_vault()["ok"]
        rec = sb.recover_with_code("Enzeru", rc0, "NewPass#9999", reset_2fa=True)
        assert rec["ok"] and rec["recovery_codes_remaining"] == 7
        assert sb.lock_vault()["ok"]
        assert not sb.recover_with_code("Enzeru", rc0, "Another#1111")["ok"]
        assert sb.unlock_with_password("Enzeru", "NewPass#9999")["ok"]

        # AVS-856-02 Hygiene Assertions:
        # 1) Unique random 96-bit GCM nonces across 100 consecutive writes
        mvk_ref = sb._mvk
        assert isinstance(mvk_ref, bytearray) and len(mvk_ref) == 32
        nonces = {extract_blob_nonce(encrypt_blob(mvk_ref, b"same-plaintext", b"aad")) for _ in range(100)}
        assert len(nonces) == 100 and all(len(n) == GCM_NONCE_BYTES for n in nonces)

        # 2) Mid-write crash simulation leaves existing strongbox_keys.enc intact & recovers orphan .tmp
        sb.sync_encrypted_keys_mirror()
        good_keys_blob = (td / STRONGBOX_KEYS_ENC).read_bytes()
        crashed = False
        try:
            sb.sync_encrypted_keys_mirror(_simulate_crash_before_replace=True)
        except RuntimeError as ce:
            crashed = "SIMULATED_MID_WRITE_CRASH" in str(ce)
        assert crashed and (td / STRONGBOX_KEYS_ENC).read_bytes() == good_keys_blob
        cleaned_tmps = recover_orphaned_tmp_files(td)
        assert len(cleaned_tmps) >= 1 and (td / STRONGBOX_KEYS_ENC).read_bytes() == good_keys_blob

        # 3) Pre-migration vault.bak.v1 snapshot + full test decrypt before deleting staging files
        meta_cur = sb._load_meta()
        assert meta_cur is not None
        meta_cur["version"] = 1
        sb._save_meta(meta_cur)
        mig_fail = sb.migrate_vault_schema_locked(meta_cur, mvk_ref, _inject_verify_failure=True)
        assert not mig_fail["ok"] and (td / "vault.bak.v1").exists() and sb._load_meta()["version"] == 1
        Path(mig_fail["staging_path"]).unlink(missing_ok=True)
        mig_ok = sb.migrate_vault_schema_locked(meta_cur, mvk_ref, verify_credential="enzeru:NewPass#9999")
        assert mig_ok["ok"] and mig_ok["migrated"] and (td / "vault.bak.v1").exists()
        assert sb._load_meta()["version"] == STRONGBOX_SCHEMA_VERSION
        assert not list(td.glob(".strongbox_migration_*.staging"))

        # 4) Panic lock zeroes mutable bytearray MVK & secret cache buffers in-place
        sb.cache_unlocked_secret("api_demo", "sk-live-secret-zero-me")
        sec_buf = sb.read_unlocked_secret_buffer("api_demo")
        assert isinstance(sec_buf, bytearray) and b"sk-live-secret-zero-me" in sec_buf
        p_res = sb.panic_lock(reason="selftest_panic")
        assert p_res["ok"] and p_res["panic"] and not sb.is_unlocked()
        assert all(b == 0 for b in mvk_ref), "MVK bytearray was NOT zeroed in-place on panic_lock!"
        assert all(b == 0 for b in sec_buf), "Secret cache bytearray was NOT zeroed in-place on panic_lock!"
    return "STRONGBOX_SELFTEST_OK"


def _cli_main(argv: List[str]) -> int:
    if argv and argv[0] in ("selftest", "test"):
        print(f"[PASS] {run_self_test()}")
        return 0
    print("Usage: python -m fieldkit.strongbox selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli_main(sys.argv[1:]))

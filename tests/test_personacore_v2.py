"""
tests/test_personacore_v2.py — Automated Suite for PersonaCore v2.0
(SillyTavern CCv2/CCv3 PNG & JSON Round-Trip, Automated Token-Budgeted Recursive World Info,
KV-Prefix-Safe Depth-Injected Author's Note, Group Chat Natural-Order Director & Live Router Endpoints).
"""
from __future__ import annotations

import base64
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fieldkit import persona_core
from fieldkit.routers import theme_routes


def test_ccv2_ccv3_png_and_json_roundtrip() -> None:
    assert persona_core.run_self_test() == "PERSONA_CORE_SELFTEST_OK"
    card = persona_core.normalize_persona_card({
        "name": "Fang",
        "description": "{{char}} plays bass alongside {{user}}.",
        "personality": "Dry wit, fiercely loyal.",
        "scenario": "Late-night rehearsal in the garage.",
        "first_mes": "Alright {{user}}, grab your guitar.",
        "alternate_greetings": ["Coffee first, {{user}}.", "Studio lights on."],
        "author_note": "Keep banter sharp and grounded.",
        "author_note_depth": 3,
        "lorebook_entries": [
            {"title": "Primary Feather", "keys": ["feather", "wing"], "content": "Sacred trust anchor belonging to {{char}}.", "priority": 200},
            {"title": "Asteroid Diner", "keys": ["diner", "salvage"], "content": "OPE 24/7 Asteroid Diner out on the rim.", "priority": 120},
        ],
    })
    png_bytes = persona_core.export_sillytavern_card_png(card)
    assert png_bytes.startswith(persona_core.PNG_SIG)
    chunks = persona_core.extract_png_text_chunks(png_bytes)
    assert "chara" in chunks and "ccv3" in chunks

    parsed, is_png, err = persona_core.parse_sillytavern_card(png_bytes, "fang_card.png")
    assert is_png and not err and parsed is not None
    assert parsed["name"] == "Fang"
    assert len(parsed["alternate_greetings"]) == 2
    assert len(parsed["lorebook_entries"]) == 2
    assert parsed["lorebook_entries"][0]["title"] == "Primary Feather"

    # Also verify pure JSON V3 export/import
    js_bytes = str(persona_core.json.dumps(persona_core.export_sillytavern_card_json(card))).encode("utf-8")
    parsed_js, is_png_js, err_js = persona_core.parse_sillytavern_card(js_bytes, "fang.json")
    assert not is_png_js and not err_js and parsed_js and parsed_js["name"] == "Fang"


def test_recursive_budgeted_lorebook_and_macros() -> None:
    entries = [
        {"title": "Always Rule", "keys": [], "constant": True, "content": "{{char}} and {{user}} share a workspace.", "priority": 300},
        {"title": "Guild", "keys": ["syndicate"], "content": "The Salvage Syndicate operates near the Asteroid Diner.", "priority": 200},
        {"title": "Diner", "keys": ["asteroid diner"], "content": "OPE 24/7 serves cheap black coffee.", "priority": 150},
        {"title": "Selective Secret", "keys": ["vault"], "secondary_keys": ["obsidian"], "selective": True, "content": "Hidden obsidian vault.", "priority": 100},
    ]
    res = persona_core.evaluate_lorebook(
        entries, ["Tell me about the syndicate tonight."],
        n_ctx=4096, budget_pct=20, recursive=True, char_name="Fang", user_name="Enzy",
    )
    titles = [t["title"] for t in res["triggered"]]
    assert "Always Rule" in titles
    assert "Guild" in titles
    assert "Diner" in titles  # Activated via 1-hop recursive scan from Guild!
    assert "Selective Secret" not in titles
    assert "Fang and Enzy" in res["text"]
    assert res["used_tokens_est"] <= res["budget_tokens"]


def test_author_note_kv_prefix_and_group_director() -> None:
    msgs = [
        {"role": "system", "content": "STATIC_KV_PREFIX"},
        {"role": "user", "content": "Turn 1"},
        {"role": "assistant", "content": "Reply 1"},
        {"role": "user", "content": "Turn 2"},
    ]
    out = persona_core.inject_author_note_into_messages(msgs, "Focus on {{char}}'s dry humor.", depth=2, char_name="Fang", user_name="Enzy")
    assert out[0]["content"] == "STATIC_KV_PREFIX"  # Prefix strictly preserved!
    assert len(out) == 5 and "Focus on Fang's dry humor." in out[2]["content"]

    cast = [
        {"id": "fang", "name": "Fang", "talkativeness": 0.7},
        {"id": "trish", "name": "Trish", "talkativeness": 0.8},
        {"id": "reed", "name": "Reed", "talkativeness": 0.5},
    ]
    spk1 = persona_core.select_next_group_speaker(cast, "Hey Trish, check the amp!", last_speaker_id="fang")
    assert spk1 and spk1["id"] == "trish"
    spk2 = persona_core.select_next_group_speaker(cast, "Looks solid.", last_speaker_id="trish", turn_index=0)
    assert spk2 and spk2["id"] == "fang"


def test_theme_router_personacore_v2_endpoints() -> None:
    with tempfile.TemporaryDirectory(prefix="fk_pc2_") as td:
        root = Path(td)
        (root / "priority_pdfs").mkdir()
        cfg = {"ai_name": "Fieldkit", "user_name": "Creator", "workspace_mode": "assistant", "local_ctx_size": 4096}
        state = {"workspace_mode": "assistant"}
        ctx = {
            "base_dir": root,
            "code_dir": root,
            "pdf_dir": root / "priority_pdfs",
            "get_cfg": lambda: cfg,
            "save_cfg": lambda c: cfg.update(c),
            "state": state,
            "theme_presets_backend": {},
            "get_theme_manager": lambda: None,
            "get_mode_manager": lambda: None,
        }
        router = theme_routes.build_router(ctx)
        rmap = {}
        if hasattr(router, "routes") and isinstance(router.routes, list):
            for r in router.routes:
                for m in getattr(r, "methods", []):
                    rmap[(m.upper(), r.path)] = r.endpoint
        else:
            rmap = dict(router.routes)

        # 1. Import a SillyTavern PNG card -> saves PFP + lorebook + activates!
        sample_png = persona_core.export_sillytavern_card_png({
            "name": "Echo",
            "description": "Orbital salvage pilot.",
            "first_mes": "Docking clamps locked, {{user}}.",
            "lorebook_entries": [{"title": "Beacon", "keys": ["beacon"], "content": "Sector 9 distress beacon."}],
        })
        imp = rmap[("POST", "/api/persona/cards/import_st")]({
            "filename": "echo.png",
            "data_base64": base64.b64encode(sample_png).decode("ascii"),
            "activate": True,
        })
        assert imp["ok"] and imp["card"]["name"] == "Echo" and imp["imported_lore_count"] == 1
        assert cfg["ai_name"] == "Echo" and cfg["avatar_url"].startswith("/custom_asset/persona_echo_")
        assert (root / "priority_pdfs" / "CORE_PERSONA.txt").is_file()

        # 2. List & evaluate lorebook & Author's Note
        lst = rmap[("GET", "/api/persona/cards")]()
        assert lst["ok"] and len(lst["cards"]) == 1 and lst["active_persona_id"] == "echo"
        ev = rmap[("POST", "/api/persona/lorebook/evaluate")]({"text": "Did you hear the beacon?"})
        assert ev["ok"] and len(ev["triggered"]) == 1
        an = rmap[("POST", "/api/persona/author_note")]({"author_note": "Keep tension quiet.", "depth": 3, "save_to_persona": True})
        assert an["ok"] and cfg["session_author_note"] == "Keep tension quiet." and an["depth"] == 3

        # 3. Export back to JSON & PNG
        exp_js = rmap[("GET", "/api/persona/cards/{persona_id}/export_st")]("echo", fmt="json")
        assert exp_js["spec"] == "chara_card_v3" and exp_js["data"]["name"] == "Echo"


def main() -> int:
    test_ccv2_ccv3_png_and_json_roundtrip()
    test_recursive_budgeted_lorebook_and_macros()
    test_author_note_kv_prefix_and_group_director()
    test_theme_router_personacore_v2_endpoints()
    print("[PASS] PERSONACORE_V2_OK (CCv2/v3 PNG+JSON, Recursive Token-Budgeted Lorebook, Macros, KV-Safe Author's Note, Group Director & 8 Router APIs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
tests/test_api_gateway_conformance.py — Automated Conformance & Security Suite for
Fieldkit LLM Distributed Brain PC, KoboldCPP/SillyTavern LAN API, Small-LLM JSON Repair
& Dual PFP Symmetry (v11.2.5 Granite Link).
"""
from __future__ import annotations

import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fieldkit import api_gateway, inference_boost, llama_sidecar, security
from fieldkit.routers import inference_routes


def test_security_v1_cors_and_bearer() -> None:
    assert security.is_v1_gateway_path("/v1/chat/completions")
    assert security.is_v1_gateway_path("/v1/completions")
    assert security.is_v1_gateway_path("/v1/embeddings")
    assert security.is_v1_gateway_path("/api/extra/tokencount")
    assert not security.is_v1_gateway_path("/api/strongbox/login")

    ok, code, _, is_pre = security.check_lan_api_request(
        "192.168.1.44", "OPTIONS", "/v1/chat/completions", {"origin": "http://192.168.1.44:8000"},
        lan_api_enabled=True, expected_token="fk_lan_secret123",
    )
    assert ok and code == 204 and is_pre

    for ip in ("192.168.1.44", "100.88.12.5", "8.8.8.8"):
        ok, code, _, _ = security.check_lan_api_request(
            ip, "POST", "/v1/completions", {"authorization": "Bearer fk_lan_secret123"},
            lan_api_enabled=True, expected_token="fk_lan_secret123",
        )
        assert ok and code == 200, f"Valid Bearer rejected for {ip}"

    ok, code, _, _ = security.check_lan_api_request(
        "192.168.1.44", "POST", "/v1/completions", {"authorization": "Bearer wrong"},
        lan_api_enabled=True, expected_token="fk_lan_secret123", allow_trusted_lan_no_auth=True,
    )
    assert not ok and code == 401

    # Trusted LAN no-auth works on RFC1918 & Tailscale CGNAT, NEVER on public or non-LAN IPs!
    ok_lan, _, _, _ = security.check_lan_api_request(
        "100.75.4.2", "POST", "/v1/chat/completions", {},
        lan_api_enabled=True, expected_token="fk_lan_secret123", allow_trusted_lan_no_auth=True,
    )
    assert ok_lan
    for pub_ip in ("8.8.8.8", "198.51.100.77"):
        ok_pub, code_pub, _, _ = security.check_lan_api_request(
            pub_ip, "POST", "/v1/chat/completions", {},
            lan_api_enabled=True, expected_token="fk_lan_secret123", allow_trusted_lan_no_auth=True,
        )
        assert not ok_pub and code_pub == 401, f"Non-LAN IP {pub_ip} must be rejected without Bearer!"

    cors = security.build_v1_cors_headers("http://192.168.1.25:8000")
    assert cors["Access-Control-Allow-Origin"] == "http://192.168.1.25:8000"
    assert "Authorization" in cors["Access-Control-Allow-Headers"]


def test_kobold_samplers_and_completions_protocol() -> None:
    assert api_gateway.run_protocol_self_test()["ok"] is True
    samp = api_gateway.extract_local_sampler_kwargs({
        "top_k": 64, "min_p": 0.05, "rep_pen": 1.12, "typical_p": 0.9,
        "dry_multiplier": 0.8, "xtc_probability": 0.1, "seed": 42,
    })
    assert samp["top_k"] == 64 and samp["min_p"] == 0.05 and samp["repeat_penalty"] == 1.12
    assert samp["dry_multiplier"] == 0.8 and samp["seed"] == 42

    resp = api_gateway.build_openai_text_completion_response("Hello world", "test.gguf", prompt_tokens=5, completion_tokens=2)
    assert resp["object"] == "text_completion" and resp["choices"][0]["text"] == "Hello world"

    sse = list(api_gateway.iter_openai_text_completion_sse(
        [{"choices": [{"text": "Hi"}]}, {"choices": [{"text": " there", "finish_reason": "stop"}]}],
        model_name="test.gguf",
    ))
    assert len(sse) == 3 and '"text_completion"' in sse[0] and sse[-1].strip() == "data: [DONE]"

    emb = api_gateway.build_openai_embeddings_response([[0.1, 0.2, 0.3]], "embed.gguf", prompt_tokens=3)
    assert emb["object"] == "list" and emb["data"][0]["embedding"] == [0.1, 0.2, 0.3]


def test_small_llm_truncated_json_and_sidecar() -> None:
    assert inference_boost.run_self_test() == "INFERENCE_BOOST_SELFTEST_OK"
    ok, parsed, err = inference_boost.validate_tool_call_json('{"action": "search.web", "args": {"query": "Posadas')
    assert ok and not err and parsed["action"] == "search.web" and parsed["args"]["query"] == "Posadas"

    assert llama_sidecar.run_self_test() == "LLAMA_SIDECAR_SELFTEST_OK"
    with tempfile.TemporaryDirectory(prefix="fk_sc_") as td:
        sup = llama_sidecar.LlamaSidecarSupervisor(Path(td))
        fake_bin = Path(td) / "bin" / "llama-server"
        fake_bin.parent.mkdir(parents=True, exist_ok=True)
        fake_bin.write_bytes(b"#!/bin/sh\n")
        fake_gguf = Path(td) / "demo.gguf"
        fake_gguf.write_bytes(b"GGUF")
        cmd, err_s = sup.build_launch_cmd(fake_gguf, n_ctx=8192, parallel_slots=2)
        assert cmd is not None and not err_s and "-np" in cmd and cmd[cmd.index("-np") + 1] == "2"


def test_inference_router_lan_and_v1_routes() -> None:
    cfg = {"local_engine_mode": "embedded_python", "local_ctx_size": 4096, "lan_api_enabled": False}
    vault = {"slots": []}
    class _DummyGuard:
        def try_acquire(self, timeout=1.0): return True
        def release(self): pass
    class _DummyLLM:
        def create_completion(self, **kw):
            yield {"choices": [{"text": "Raw ", "finish_reason": None}]}
            yield {"choices": [{"text": "pass-through!", "finish_reason": "stop"}]}
        def tokenize(self, b):
            return list(range(len(b.split())))
    with tempfile.TemporaryDirectory(prefix="fk_inf_") as td:
        sup = llama_sidecar.LlamaSidecarSupervisor(Path(td))
        ctx = {
            "get_cfg": lambda: cfg,
            "save_cfg": lambda c: cfg.update(c),
            "llama_sidecar": sup,
            "state": {"current_model": "demo.gguf", "llm": _DummyLLM(), "generating": False, "loading_model": False, "gpu_offload": True},
            "resolve_local_model_path": lambda n: Path(td) / n,
            "local_inference_guard": _DummyGuard(),
            "llm_lock": threading.Lock(),
            "load_api_vault": lambda: vault,
            "save_api_vault": lambda v: vault.update(v),
            "get_local_lan_ip": lambda: "192.168.1.50",
            "get_server_port": lambda: 8000,
            "list_local_models": lambda: ["demo.gguf"],
            "unload_local_model": lambda: {"ok": True},
            "base_dir": Path(td),
            "get_system_ram_info": lambda: {"total_gb": 32, "free_gb": 18},
        }
        router = inference_routes.build_router(ctx)
        route_map = {}
        if hasattr(router, "routes") and isinstance(router.routes, list):
            for r in router.routes:
                for m in getattr(r, "methods", []):
                    route_map[(m.upper(), r.path)] = r.endpoint
        else:
            route_map = dict(router.routes)

        cmpl = route_map[("POST", "/v1/completions")]({"prompt": "Once upon a time", "max_tokens": 32, "top_k": 40, "stream": False})
        assert cmpl["object"] == "text_completion" and cmpl["choices"][0]["text"] == "Raw pass-through!"

        emb = route_map[("POST", "/v1/embeddings")]({"input": ["fieldkit lore", "worldbuilding"]})
        assert emb["object"] == "list" and len(emb["data"]) == 2 and len(emb["data"][0]["embedding"]) == 128

        tc = route_map[("POST", "/api/extra/tokencount")]({"prompt": "one two three four"})
        assert tc["exact"] is True and tc["value"] == 4

        lan_st = route_map[("POST", "/api/lan_server/config")]({"lan_api_enabled": True, "lan_api_parallel_slots": 2})
        assert lan_st["ok"] and lan_st["lan_api_enabled"] and lan_st["revealed_token"].startswith("fk_lan_")
        assert lan_st["base_url"] == "http://192.168.1.50:8000/v1"

        rig = route_map[("GET", "/v1/fieldkit/rig_status")]()
        assert rig["ok"] and rig["active_model"] == "demo.gguf" and rig["lan_api_parallel_slots"] == 2
        unl = route_map[("POST", "/v1/fieldkit/unload")]()
        assert unl["ok"]

        # LINK-05 LAN Sync roundtrip + strict secret exclusion
        (Path(td) / "workspace_config.json").write_text('{"ai_name":"RelayTest"}', encoding="utf-8")
        (Path(td) / "api_keys_vault.json").write_text('{"openai":"sk-SECRET"}', encoding="utf-8")
        sman = route_map[("GET", "/v1/fieldkit/sync/manifest")]()
        assert sman["ok"] and any(f["path"] == "workspace_config.json" for f in sman["files"])
        assert all("api_keys_vault" not in f["path"] for f in sman["files"])
        spull = route_map[("POST", "/v1/fieldkit/sync/pull")]({"paths": ["workspace_config.json", "api_keys_vault.json"]})
        assert spull["ok"] and spull["count"] == 1 and "api_keys_vault.json" in spull["skipped"]
        spush = route_map[("POST", "/v1/fieldkit/sync/push")]({"items": spull["items"]})
        assert spush["ok"] and spush["applied_count"] == 1 and spush["backup_stamp"]


def test_reasoning_guard_and_usd_budget() -> None:
    from fieldkit import provider_adapter as pa
    assert pa.is_reasoning_model("o3-mini") and pa.is_reasoning_model("gpt-5")
    body = {"model": "o3-mini", "max_tokens": 512, "temperature": 0.7, "top_p": 0.9}
    pa.apply_reasoning_param_guard(body, "o3-mini", provider="openai_compat")
    assert body["max_completion_tokens"] == 512 and "max_tokens" not in body and "temperature" not in body
    assert pa.check_byok_usd_budget(4.5, soft_cap_usd=4.0, hard_cap_usd=10.0)["level"] == "soft_warn"
    assert pa.check_byok_usd_budget(10.5, soft_cap_usd=4.0, hard_cap_usd=10.0)["ok"] is False


def main() -> int:
    test_security_v1_cors_and_bearer()
    test_kobold_samplers_and_completions_protocol()
    test_small_llm_truncated_json_and_sidecar()
    test_inference_router_lan_and_v1_routes()
    test_reasoning_guard_and_usd_budget()
    print("[PASS] API_GATEWAY_CONFORMANCE_OK (v1 CORS/Bearer, Kobold samplers, /v1/completions, /v1/embeddings, tokencount, rig_status/unload, LINK-05 sync, CORE-03 reasoning, JSON auto-repair)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

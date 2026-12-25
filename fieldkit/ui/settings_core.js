/* fieldkit/ui/settings_core.js — Modular Inference Engine, KV Slots & GGUF MoE Inspector Controls (v11.1.0) */
(function () {
  "use strict";


  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  const _esc = function (v) { return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v); };

  window.refreshInferenceEngineUI = async function () {
    const sel = document.getElementById("cfg-local-engine-mode");
    const kvChk = document.getElementById("cfg-sidecar-kv-cache");
    const gbnfChk = document.getElementById("cfg-lazy-gbnf-tools");
    const badge = document.getElementById("adv-sidecar-status-pill");
    const slotsEl = document.getElementById("adv-kv-slots-summary");
    try {
      const r = await fetch("/api/inference/status", { cache: "no-store" });
      const d = await _safeJson(r);
      if (!d || !d.ok) return;
      if (sel) sel.value = d.local_engine_mode || "embedded_python";
      if (kvChk) kvChk.checked = Boolean(d.llama_sidecar_kv_cache);
      if (gbnfChk) gbnfChk.checked = Boolean(d.lazy_gbnf_tools);
      const sc = d.sidecar || {};
      if (badge) {
        if (sc.online) {
          badge.className = "avs-pill-green";
          badge.textContent = "🟢 Sidecar Online (" + (sc.active_model || sc.url) + ")";
        } else if (sc.binary_installed) {
          badge.className = "avs-pill-amber";
          badge.textContent = "⚡ llama-server Ready (Standby)";
        } else {
          badge.className = "avs-pill-amber";
          badge.textContent = "Embedded Python Active (llama-server optional)";
        }
      }
      if (slotsEl) {
        const cnt = (sc.kv_slots || []).length;
        slotsEl.textContent = "Disk KV Slots (" + cnt + " cached in temp_cache/kv_slots/)";
      }
    } catch (_) {}
  };

  window.saveInferenceEngineSettingsUI = async function (action) {
    const sel = document.getElementById("cfg-local-engine-mode");
    const kvChk = document.getElementById("cfg-sidecar-kv-cache");
    const gbnfChk = document.getElementById("cfg-lazy-gbnf-tools");
    try {
      const r = await fetch("/api/inference/engine", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          local_engine_mode: sel ? sel.value : "embedded_python",
          llama_sidecar_kv_cache: kvChk ? kvChk.checked : true,
          lazy_gbnf_tools: gbnfChk ? gbnfChk.checked : false,
          action: action || "",
        }),
      });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("⚡ Inference Engine: " + (d.local_engine_mode || "updated")) : ("⚠️ " + (d.error || "Update failed")));
      }
      window.refreshInferenceEngineUI();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("⚠️ Engine error: " + e);
    }
  };

  window.inspectActiveModelMoeUI = async function () {
    const out = document.getElementById("adv-moe-inspect-out");
    if (out) { out.style.display = "block"; out.textContent = "⏳ Parsing GGUF v2/v3 header metadata..."; }
    try {
      const r = await fetch("/api/inference/moe_inspect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({}),
      });
      const d = await _safeJson(r);
      if (!out) return;
      if (!d || !d.ok) {
        out.textContent = "ℹ️ " + ((d && d.error) || "No local GGUF selected.");
        return;
      }
      const modeTxt = d.is_moe
        ? ("MoE (" + d.expert_count + " experts, " + d.expert_used_count + " active) · Strategy: " + d.strategy)
        : ("Dense (" + d.architecture + ")");
      out.textContent =
        "Model: " + d.file + " (" + d.total_size_gb + " GB)\n"
        + "Architecture: " + modeTxt + "\n"
        + "Core Tensors (VRAM): ~" + d.core_tensors_vram_gb + " GB | Cold Experts (RAM): ~" + d.sparse_experts_ram_gb + " GB"
        + ((d.llama_cpp_args || []).length ? ("\nAuto Offload Args: " + d.llama_cpp_args.join(" ")) : "");
    } catch (e) {
      if (out) out.textContent = "⚠️ MoE inspect error: " + _esc(e);
    }
  };

  window.clearKvSlotsCacheUI = async function () {
    try {
      const r = await fetch("/api/inference/kv_slots", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "clear" }),
      });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("🧹 Cleared " + (d.removed || 0) + " disk KV slot(s).") : ("⚠️ " + (d.error || "Failed")));
      }
      window.refreshInferenceEngineUI();
    } catch (_) {}
  };
})();

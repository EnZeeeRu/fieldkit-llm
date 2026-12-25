/* fieldkit/ui/v9_cockpit.js — Fieldkit LLM Core Cockpit Helpers */
(function () {
  "use strict";


  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  function escHtml(val) {
    return String(val == null ? "" : val)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function byId(id) {
    return document.getElementById(id);
  }

  function setText(id, txt) {
    const el = byId(id);
    if (el) el.innerText = String(txt == null ? "" : txt);
    return el;
  }

  function ensureStyleTag(id, cssText) {
    let st = byId(id);
    if (!st) {
      st = document.createElement("style");
      st.id = id;
      document.head.appendChild(st);
    }
    if (typeof cssText === "string") st.textContent = cssText;
    return st;
  }

  window.AvsDom = { escHtml: escHtml, byId: byId, setText: setText, ensureStyleTag: ensureStyleTag };

  /* Visibility-aware interval registry: pauses all timers when document.hidden === true */
  const _pollRegistry = {};
  function _startTimer(name) {
    const item = _pollRegistry[name];
    if (!item || item.id) return;
    item.id = setInterval(function () {
      if (document.hidden) return;
      try { item.fn(); } catch (_) {}
    }, item.ms);
  }
  function _stopTimer(name) {
    const item = _pollRegistry[name];
    if (!item || !item.id) return;
    clearInterval(item.id);
    item.id = null;
  }
  document.addEventListener("visibilitychange", function () {
    Object.keys(_pollRegistry).forEach(function (name) {
      if (document.hidden) {
        _stopTimer(name);
      } else {
        const item = _pollRegistry[name];
        if (item) {
          try { item.fn(); } catch (_) {}
          _startTimer(name);
        }
      }
    });
  });

  window.AvsVisibilityPoller = {
    register: function (name, fn, ms, runImmediately) {
      if (!name || typeof fn !== "function") return;
      _stopTimer(name);
      _pollRegistry[name] = { fn: fn, ms: Math.max(500, Number(ms) || 2000), id: null };
      if (runImmediately && !document.hidden) {
        try { fn(); } catch (_) {}
      }
      if (!document.hidden) _startTimer(name);
    },
    unregister: function (name) {
      _stopTimer(name);
      delete _pollRegistry[name];
    },
    list: function () { return Object.keys(_pollRegistry); },
  };

  /* Async memoized client-side token estimator (< 20ms on 500+ messages) */
  const _tokCache = new Map();
  function estimateTokensSync(text) {
    const s = String(text || "");
    if (!s) return 0;
    const key = s.length + ":" + s.slice(0, 32) + ":" + s.slice(-16);
    if (_tokCache.has(key)) return _tokCache.get(key);
    const est = Math.max(1, Math.ceil(s.length / 3.8));
    if (_tokCache.size > 2000) _tokCache.clear();
    _tokCache.set(key, est);
    return est;
  }

  window.AvsTokenEstimator = {
    estimate: estimateTokensSync,
    estimateMessages: function (msgs) {
      let total = 0;
      (msgs || []).forEach(function (m) {
        total += 6 + estimateTokensSync(typeof m === "string" ? m : (m && m.content ? m.content : ""));
      });
      return total;
    },
    clearCache: function () { _tokCache.clear(); },
  };

  /* Modular cockpit panel registry */
  const _panels = {};
  window.AvsCockpit = {
    registerPanel: function (name, handlers) { _panels[name] = handlers || {}; },
    refreshPanel: function (name) {
      const p = _panels[name];
      if (p && typeof p.refresh === "function") return p.refresh();
      return null;
    },
    listPanels: function () { return Object.keys(_panels); },
  };

  /* Live Context Meter updater */
  window.updateLiveTokenContextMeter = function (promptChars, maxCtxTokens) {
    const lbl = byId("ctx-char-label");
    const fill = byId("ctx-mini-fill");
    const draft = byId("user-input") ? byId("user-input").value : "";
    const ctxMax = Math.max(1024, Number(maxCtxTokens || (window.workspaceConfig && window.workspaceConfig.local_ctx_size) || 4096));
    const baseTok = Number(promptChars) > 0 ? Math.ceil(Number(promptChars) / 3.8) : 0;
    const totalTok = baseTok + estimateTokensSync(draft);
    const pct = Math.max(1, Math.min(100, Math.round((totalTok / ctxMax) * 100)));
    if (lbl) lbl.innerText = totalTok + " / " + ctxMax + " tok";
    if (fill) {
      fill.style.width = pct + "%";
      fill.style.background = pct >= 85 ? "#ef4444" : (pct >= 65 ? "#f59e0b" : "var(--accent-soft)");
    }
  };

  /* Strongbox Panic Lock (Ctrl+Shift+L) */
  window.panicStrongboxNow = async function () {
    try {
      const r = await fetch("/api/strongbox/panic", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? "🚨 Strongbox PANIC LOCK engaged — RAM keys zeroed & vault sealed." : ("⚠️ " + (d.error || "Panic lock failed")));
      }
      if (typeof window.refreshStatus === "function") window.refreshStatus();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Panic lock error: " + e);
    }
  };

  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && ev.shiftKey && String(ev.key || "").toLowerCase() === "l") {
      const btn = byId("strongbox-panic-btn");
      if (btn && btn.style.display !== "none") {
        ev.preventDefault();
        window.panicStrongboxNow();
      }
    }
  });

  /* BYOK / Localhost Pre-Flight Probe */
  window.runApiVaultPreflightProbe = async function () {
    const out = byId("api-probe-output");
    if (out) { out.style.display = "block"; out.innerHTML = "⏳ Probing endpoint DNS, Host-header &amp; CORS..."; }
    try {
      const payload = {
        provider: byId("new-api-provider") ? byId("new-api-provider").value : "custom",
        base_url: byId("new-api-baseurl") ? byId("new-api-baseurl").value.trim() : "",
        auth_type: byId("new-api-authtype") ? byId("new-api-authtype").value : "bearer",
        api_key: byId("new-api-keys") ? (byId("new-api-keys").value.split(/\r?\n/)[0] || "").trim() : "",
        model: byId("new-api-model") ? byId("new-api-model").value.trim() : "",
      };
      const r = await fetch("/api_vault/probe", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const d = await _safeJson(r);
      if (!out) return;
      const pillCls = d.ok ? "avs-pill-green" : "avs-pill-red";
      const rem = (d.remediation || d.fix || d.hint) ? ("<div style='margin-top:4px;color:#fde68a;'>💡 " + escHtml(d.remediation || d.fix || d.hint) + "</div>") : "";
      out.innerHTML = "<span class='" + pillCls + "'>" + (d.ok ? "✅ Probe Passed" : "⚠️ Probe Issue") + "</span> "
        + "<span style='font-size:0.74rem;color:#cbd5e1;'>" + escHtml(d.summary || d.message || d.error || "Done") + "</span>" + rem;
    } catch (e) {
      if (out) out.innerHTML = "<span class='avs-pill-red'>❌ Probe Failed</span> " + escHtml(e);
    }
  };

  /* VirusTotal 48h SQLite Cache & Offline Queue UI */
  window.refreshVtCacheStatusUI = async function () {
    const bar = byId("vt-cache-status-bar");
    if (!bar) return;
    try {
      const r = await fetch("/api/shield/vt_status");
      const d = await _safeJson(r);
      const q = Number(d.queued_count || 0);
      const c = Number(d.cached_count || 0);
      const m = Number(d.malicious_count || 0);
      const cls = m > 0 ? "avs-pill-red" : (q > 0 ? "avs-pill-amber" : "avs-pill-green");
      bar.innerHTML = "<span class='" + cls + "'>🗄️ VT Cache: " + c + " cached · " + q + " queued · " + m + " flagged</span>"
        + "<span style='color:#94a3b8;'>TTL: " + escHtml(d.ttl_hours || 48) + "h SQLite WAL</span>";
    } catch (e) {
      bar.innerHTML = "<span class='avs-pill-red'>⚠️ VT status unavailable</span>";
    }
  };

  window.drainVtQueueUI = async function () {
    const bar = byId("vt-cache-status-bar");
    if (bar) bar.innerHTML = "<span class='avs-pill-amber'>⏳ Draining offline VirusTotal hash queue...</span>";
    try {
      const r = await fetch("/api/shield/vt_drain", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ max_items: 6 }) });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("⚡ Drained " + (d.drained || 0) + " VT hash(es) (" + (d.remaining || 0) + " remaining)") : ("⚠️ " + (d.error || "Drain skipped")));
      }
      window.refreshVtCacheStatusUI();
    } catch (e) {
      if (bar) bar.innerHTML = "<span class='avs-pill-red'>❌ Drain error: " + escHtml(e) + "</span>";
    }
  };

  /* VRAM + KV-Cache Pre-Flight Traffic Light */
  window.runVramPreflightUI = async function (overrides) {
    const out = byId("vram-preflight-out");
    const strip = byId("adv-vram-preflight-strip");
    const ov = overrides || {};
    const payload = {
      model: ov.model != null ? ov.model : (byId("vram-pf-model") ? byId("vram-pf-model").value.trim() : ""),
      n_ctx: Number(ov.n_ctx || (byId("vram-pf-ctx") ? byId("vram-pf-ctx").value : 4096)),
      kv_quant: ov.kv_quant || (byId("vram-pf-kvquant") ? byId("vram-pf-kvquant").value : "fp16"),
      offload_kqv: ov.offload_kqv != null ? Boolean(ov.offload_kqv) : (byId("vram-pf-offload-kqv") ? byId("vram-pf-offload-kqv").checked : true),
    };
    try {
      const r = await fetch("/api/vram/preflight", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const d = await _safeJson(r);
      const cls = d.status === "green" ? "avs-pill-green" : (d.status === "red" ? "avs-pill-red" : "avs-pill-amber");
      const icon = d.status === "green" ? "🟢" : (d.status === "red" ? "🔴" : "🟡");
      const recs = (d.recommendations || []).map(function (x) { return "<div style='color:#fde68a;font-size:0.71rem;'>• " + escHtml(x) + "</div>"; }).join("");
      window._avsLastVramPlan = d;
      const applyBtn = (d.recommended_ctx || d.recommended_kv_quant) ? "<button class='secondary small-btn' onclick='applyRecommendedVramPlanUI()' style='margin-left:auto;'>⚡ Apply Plan</button>" : "";
      const html = "<div style='display:flex;align-items:center;gap:6px;flex-wrap:wrap;'>"
        + "<span class='" + cls + "'>" + icon + " " + escHtml(d.verdict || d.status) + "</span>"
        + "<span style='font-size:0.72rem;color:#cbd5e1;'>Est: " + escHtml(d.estimated_vram_gb) + " GB (KV " + escHtml(d.kv_cache_gb) + " GB " + escHtml(String(d.kv_quant || "").toUpperCase()) + ") vs " + escHtml(d.usable_vram_gb) + " GB usable VRAM</span>"
        + applyBtn + "</div>" + recs;
      if (out) { out.style.display = "block"; out.innerHTML = html; }
      if (strip) { strip.style.display = "flex"; strip.innerHTML = "<span class='" + cls + "'>" + icon + " " + escHtml(d.estimated_vram_gb) + " GB / " + escHtml(d.usable_vram_gb) + " GB VRAM</span>"; }
    } catch (e) {
      if (out) { out.style.display = "block"; out.innerHTML = "<span class='avs-pill-red'>❌ Pre-flight error: " + escHtml(e) + "</span>"; }
    }
  };

  /* Background Jobs Drawer & Queue UI */
  window.openBackgroundJobsDrawer = function () {
    if (typeof window.openStudioModal === "function") window.openStudioModal("tab-diagnostics");
    window.refreshBackgroundJobsUI();
  };

  window.refreshBackgroundJobsUI = async function () {
    const listEl = byId("avs-jobs-list");
    const sumPill = byId("avs-jobs-summary-pill");
    const topPill = byId("bg-jobs-pill");
    try {
      const r = await fetch("/api/jobs?limit=30");
      const d = await _safeJson(r);
      const jobs = d.jobs || [];
      let running = 0, queued = 0, done = 0;
      jobs.forEach(function (j) {
        if (j.status === "running") running++;
        else if (j.status === "queued" || j.status === "pending") queued++;
        else if (j.status === "completed") done++;
      });
      if (sumPill) sumPill.innerText = running + " running · " + queued + " queued · " + done + " done";
      if (topPill) {
        topPill.style.display = (running + queued) > 0 ? "inline-flex" : "none";
        topPill.innerText = "⚙️ Jobs (" + (running + queued) + ")";
      }
      if (!listEl) return;
      if (!jobs.length) {
        listEl.innerHTML = "<div style='font-size:0.72rem;color:#94a3b8;'>No background jobs recorded yet.</div>";
        return;
      }
      listEl.innerHTML = jobs.slice(0, 15).map(function (j) {
        const cls = j.status === "completed" ? "avs-pill-green" : (j.status === "failed" ? "avs-pill-red" : "avs-pill-amber");
        const pct = j.total_items ? Math.round((Number(j.completed_items || 0) / Number(j.total_items)) * 100) : (j.status === "completed" ? 100 : 0);
        return "<div class='avs-v9-card' style='padding:7px 9px;display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;'>"
          + "<div><span class='" + cls + "'>" + escHtml(j.status) + "</span> <b>" + escHtml(j.job_type) + "</b> <code style='font-size:0.68rem;'>" + escHtml(j.job_id) + "</code></div>"
          + "<div style='display:flex;align-items:center;gap:5px;font-size:0.7rem;color:#cbd5e1;'>" + "<span>" + pct + "% (" + escHtml(j.completed_items || 0) + "/" + escHtml(j.total_items || 0) + ")</span>" + ((j.status === "queued" || j.status === "pending") ? "<button class='secondary small-btn' onclick=\"runBackgroundJobUI('" + escHtml(j.job_id) + "')\">▶</button>" : "") + ((j.status === "running" || j.status === "queued" || j.status === "pending") ? "<button class='secondary small-btn' onclick=\"cancelBackgroundJobUI('" + escHtml(j.job_id) + "')\">✖</button>" : "") + "</div>"
          + "</div>";
      }).join("");
    } catch (_) {}
  };

  window.recoverBackgroundJobsUI = async function () {
    try {
      const r = await fetch("/api/jobs/recover", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("🛟 Recovered " + (d.recovered_count || 0) + " interrupted job(s)") : ("⚠️ " + (d.error || "Recovery failed")));
      }
      window.refreshBackgroundJobsUI();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Job recovery error: " + e);
    }
  };

  window.updateTopbarJobsPill = function (jqStatus) {
    const topPill = byId("bg-jobs-pill");
    const sumPill = byId("avs-jobs-summary-pill");
    if (!jqStatus || typeof jqStatus !== "object") return;
    const running = Number(jqStatus.running || 0);
    const queued = Number(jqStatus.queued || jqStatus.pending || 0);
    const done = Number(jqStatus.completed || jqStatus.done || 0);
    const active = running + queued;
    if (sumPill) sumPill.innerText = running + " running · " + queued + " queued · " + done + " done";
    if (topPill) {
      topPill.style.display = active > 0 ? "inline-flex" : "none";
      topPill.innerText = "⚙️ Jobs (" + active + ")";
    }
  };

  /* === v10.0.0 ETHER — ARVOS MASTER PRESETS, POLICY & PROMINENT PHONE LAN === */
  window.refreshArvosPresetsAndPolicyUI = async function () {
    const sel = byId("avs-master-preset-select");
    const expBtn = byId("avs-exp-policy-reset-btn");
    try {
      const r = await fetch("/api/presets");
      const d = await _safeJson(r);
      if (sel && Array.isArray(d.presets)) {
        const cur = String(d.active_preset || "everyday_companion");
        sel.innerHTML = d.presets.map(function (p) {
          const id = escHtml(p.id);
          const lbl = escHtml((p.icon || "⚡") + " " + (p.name || p.id));
          return "<option value='" + id + "'" + (p.id === cur ? " selected" : "") + ">" + lbl + "</option>";
        }).join("");
      }
      if (expBtn) {
        const isExp = Boolean(d.experimental_custom) || String(d.policy_profile || "") === "custom_experimental";
        expBtn.style.display = isExp ? "inline-flex" : "none";
      }
    } catch (_) {}
  };

  window.applyMasterPresetTopbarUI = async function (presetId) {
    if (!presetId) return;
    try {
      const r = await fetch("/api/presets/" + encodeURIComponent(presetId) + "/apply", { method: "POST" });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("🎛️ Applied FieldOS Preset: " + ((d.preset && d.preset.name) || presetId)) : ("⚠️ " + (d.error || "Preset apply failed")));
      }
      await window.refreshArvosPresetsAndPolicyUI();
      if (typeof window.refreshStatus === "function") window.refreshStatus();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Preset switch error: " + e);
    }
  };

  window.resetMasterPresetTopbarUI = async function () {
    const sel = byId("avs-master-preset-select");
    const pid = (sel && sel.value) ? sel.value : "everyday_companion";
    try {
      await fetch("/api/policy/profile", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset: true }),
      });
      const r = await fetch("/api/presets/" + encodeURIComponent(pid) + "/reset", { method: "POST" });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? "↩️ Reset to curated stock FieldOS Preset & Balanced policy." : ("⚠️ " + (d.error || "Reset failed")));
      }
      await window.refreshArvosPresetsAndPolicyUI();
      if (typeof window.refreshStatus === "function") window.refreshStatus();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Reset error: " + e);
    }
  };

  window.updateProminentLanChipUI = function (lanUrl) {
    const chip = byId("topbar-connect-pill");
    if (!chip || !lanUrl) return;
    const clean = String(lanUrl).replace(/^https?:\/\//i, "");
    const ico = (typeof window.fkIcon === "function") ? window.fkIcon("phone", "avs-svg-ico-sm") : "";
    chip.innerHTML = ico + "<span>LAN: " + escHtml(clean) + "</span>";
    chip.title = "Open on your phone Wi-Fi: " + lanUrl + " (Click for Localhost & QR)";
  };

  window.addEventListener("DOMContentLoaded", function () {
    setTimeout(function () {
      window.refreshArvosPresetsAndPolicyUI();
      try {
        const params = new URLSearchParams(window.location.search || "");
        const wantView = (params.get("view") || "").trim().toLowerCase();
        if (wantView && ["chat", "search", "cloud", "telegram", "world"].indexOf(wantView) >= 0) {
          if (typeof window.switchMainView === "function") window.switchMainView(wantView);
        }
      } catch (_) {}
    }, 350);
  });

  window.syncArvosTopbarFromStatus = function (statusData) {
    if (!statusData || typeof statusData !== "object") return;
    const sel = byId("avs-master-preset-select");
    const expBtn = byId("avs-exp-policy-reset-btn");
    if (sel && statusData.active_preset && sel.value !== statusData.active_preset) {
      const hasOpt = Array.from(sel.options || []).some(function (o) { return o.value === statusData.active_preset; });
      if (hasOpt) sel.value = statusData.active_preset;
    }
    if (expBtn) {
      const isExp = Boolean(statusData.experimental_custom) || String(statusData.policy_profile || "") === "custom_experimental";
      expBtn.style.display = isExp ? "inline-flex" : "none";
    }
    const lastIss = statusData.last_issue || (statusData.last_debug && statusData.last_debug.last_issue);
    if (lastIss && lastIss.ticket_id && typeof window.notifyErrorTicketToast === "function") {
      window.notifyErrorTicketToast(lastIss.ticket_id, lastIss.title || lastIss.code || "", false);
    }
    window.updateTopbarVramFitBadge(statusData);
  };

  window.updateTopbarVramFitBadge = function (statusData) {
    const badge = byId("hud-vram-fit-badge");
    if (!badge) return;
    const hw = (statusData && (statusData.hardware || statusData.vram_status)) || {};
    const vFree = Number(hw.vram_free_gb ?? hw.gpu_vram_free_gb ?? -1);
    const vTot = Number(hw.vram_total_gb ?? hw.gpu_vram_total_gb ?? -1);
    const ramFree = Number(hw.ram_free_gb ?? -1);
    if (vTot > 0 && vFree >= 0) {
      const pctFree = vFree / vTot;
      if (pctFree >= 0.30) {
        badge.className = "topbar-chip avs-vram-green";
        badge.innerHTML = '<span class="avs-status-dot"></span><span>VRAM ' + vFree.toFixed(1) + "G</span>";
        badge.title = "Model fits comfortably in dedicated GPU VRAM (" + vFree.toFixed(1) + " / " + vTot.toFixed(1) + " GB free)";
      } else if (pctFree >= 0.12) {
        badge.className = "topbar-chip avs-vram-yellow";
        badge.innerHTML = '<span class="avs-status-dot warn"></span><span>VRAM ' + vFree.toFixed(1) + "G</span>";
        badge.title = "Tight VRAM headroom — partial RAM spill possible (" + vFree.toFixed(1) + " / " + vTot.toFixed(1) + " GB free)";
      } else {
        badge.className = "topbar-chip avs-vram-red";
        badge.innerHTML = '<span class="avs-status-dot err"></span><span>VRAM ' + vFree.toFixed(1) + "G</span>";
        badge.title = "VRAM nearly full — unload LLM or reduce context/layers (" + vFree.toFixed(1) + " / " + vTot.toFixed(1) + " GB free)";
      }
      badge.style.display = "inline-flex";
    } else if (ramFree > 0) {
      badge.className = ramFree >= 4 ? "topbar-chip avs-vram-green" : "topbar-chip avs-vram-yellow";
      badge.innerHTML = '<span class="avs-status-dot' + (ramFree >= 4 ? "" : " warn") + '"></span><span>RAM ' + ramFree.toFixed(1) + "G</span>";
      badge.style.display = "inline-flex";
    }
  };

  window.refreshCartridgeAndHealthDashboardUI = async function () {
    const strip = byId("avs-cartridge-status-strip");
    const healthBox = byId("avs-unified-health-summary");
    if (!strip && !healthBox) return;
    try {
      const [rPlug, rErr, rSp] = await Promise.all([
        fetch("/api/wmw/plug", { cache: "no-store" }),
        fetch("/api/errors/recent?limit=20", { cache: "no-store" }),
        fetch("/api/specpulse/telemetry", { cache: "no-store" }).catch(function () { return null; }),
      ]);
      if (!rPlug.ok) {
        const plugErr = await rPlug.json().catch(function () { return null; });
        throw new Error((plugErr && plugErr.error) ? plugErr.error : ("HTTP " + rPlug.status + " on /api/wmw/plug"));
      }
      const plug = await rPlug.json().catch(function () { return {}; });
      const errD = rErr.ok ? await rErr.json().catch(function () { return {}; }) : {};
      const spD = (rSp && rSp.ok) ? await rSp.json().catch(function () { return {}; }) : {};
      const carts = (plug && plug.cartridges) || {};
      if (strip) {
        const order = ["persona_core", "crate_shelf", "world_eye", "media_kiln", "bridge_rack"];
        strip.innerHTML = order.map(function (cid) {
          const c = carts[cid] || { name: cid, icon: "🧩", enabled: false, role: "Cartridge not reported" };
          const on = Boolean(c.enabled);
          const pillCls = on ? "avs-pill-green" : "avs-pill-amber";
          const stTxt = on ? "ON" : (c.missing ? "MISSING" : "OFF");
          const reason = on ? (c.role || "Active") : (c.reason || "Disabled via CARTRIDGES['" + cid + "'] or stripped");
          return "<div class='avs-cart-chip' title='" + escHtml(reason) + "'>"
            + "<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;'>"
            + "<strong style='font-size:0.75rem;color:#f1f5f9;'>" + escHtml((c.icon || "🧩") + " " + (c.name || cid)) + "</strong>"
            + "<span class='" + pillCls + "' style='font-size:0.64rem;'>" + stTxt + "</span></div>"
            + "<div style='font-size:0.67rem;color:#94a3b8;margin-top:2px;'>" + escHtml(reason) + "</div></div>";
        }).join("");
      }
      if (healthBox) {
        const timers = window.AvsVisibilityPoller ? window.AvsVisibilityPoller.list() : [];
        const errCnt = (errD.error_history || []).length;
        const swCnt = (errD.swallowed_recent || []).length;
        const ramPct = (spD && spD.ram && spD.ram.percent != null) ? (spD.ram.percent + "%") : "--";
        const vramTxt = (spD && spD.gpu && spD.gpu.vram_used_gb != null && spD.gpu.vram_total_gb)
          ? (Number(spD.gpu.vram_used_gb).toFixed(1) + " / " + Number(spD.gpu.vram_total_gb).toFixed(1) + " GB")
          : "CPU/N/A";
        healthBox.innerHTML =
          "<div class='avs-health-grid'>"
          + "<div class='avs-health-stat'><span>⏱️ Active Pollers</span><strong>" + timers.length + " (" + escHtml(timers.join(", ") || "idle") + ")</strong></div>"
          + "<div class='avs-health-stat'><span>🎫 Error Tickets (Last 20)</span><strong>" + errCnt + " errors · " + swCnt + " handled</strong></div>"
          + "<div class='avs-health-stat'><span>🧠 RAM / GPU VRAM</span><strong>RAM " + escHtml(ramPct) + " · VRAM " + escHtml(vramTxt) + "</strong></div>"
          + "</div>";
      }
    } catch (e) {
      if (strip) strip.innerHTML = "<div style='color:#fca5a5;font-size:0.74rem;'>⚠️ Could not probe cartridges: " + escHtml(e) + "</div>";
    }
  };

  window.applyRecommendedVramPlanUI = async function () {
    const plan = window._avsLastVramPlan;
    if (!plan) return;
    const upd = {};
    if (plan.recommended_ctx) upd.local_ctx_size = Number(plan.recommended_ctx);
    if (plan.recommended_kv_quant) upd.kv_cache_q8 = (String(plan.recommended_kv_quant).toLowerCase() !== "fp16");
    if (typeof plan.recommended_gpu_layers === "number") upd.gpu_layers = plan.recommended_gpu_layers;
    try {
      await fetch("/config/update", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(upd) });
      if (typeof window.showToast === "function") window.showToast("⚡ Applied recommended VRAM / KV-Cache plan!");
      if (typeof window.refreshStatus === "function") window.refreshStatus();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Failed to apply VRAM plan: " + e);
    }
  };

  window.runBackgroundJobUI = async function (jobId) {
    if (!jobId) return;
    try {
      const r = await fetch("/api/jobs/" + encodeURIComponent(jobId) + "/run", { method: "POST" });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") window.showToast(d.ok ? ("▶ Job executed: " + jobId) : ("⚠️ " + (d.error || "Run failed")));
      window.refreshBackgroundJobsUI();
    } catch (_) {}
  };

  window.cancelBackgroundJobUI = async function (jobId) {
    if (!jobId) return;
    try {
      const r = await fetch("/api/jobs/" + encodeURIComponent(jobId) + "/cancel", { method: "POST" });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") window.showToast(d.ok ? ("🛑 Job cancelled: " + jobId) : ("⚠️ " + (d.error || "Cancel failed")));
      window.refreshBackgroundJobsUI();
    } catch (_) {}
  };
})();

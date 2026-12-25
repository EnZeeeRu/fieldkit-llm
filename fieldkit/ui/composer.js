/* fieldkit/ui/composer.js — Brave Leo Floating Composer, Custom /Skills, Unified +/📎 Menu & View Switcher */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  window.customSkillsList = [];
  window.activeMainView = "chat";

  window.switchMainView = function (viewName) {
    window.activeMainView = viewName || "chat";
    const chatBox = document.getElementById("chat-box");
    const leoWrap = document.getElementById("leo-composer-wrap");
    const spellBar = document.getElementById("spellcheck-bar");
    const searchView = document.getElementById("view-search");
    const cloudView = document.getElementById("view-cloud");
    const tgView = document.getElementById("view-telegram");
    const worldView = document.getElementById("view-world");
    const kilnView = document.getElementById("view-kiln");

    const isChat = (viewName === "chat");
    if (chatBox) chatBox.style.display = isChat ? "flex" : "none";
    if (leoWrap) leoWrap.style.display = isChat ? "flex" : "none";
    if (spellBar && !isChat) spellBar.style.display = "none";
    if (searchView) searchView.classList.toggle("active", viewName === "search");
    if (cloudView) cloudView.classList.toggle("active", viewName === "cloud");
    if (tgView) tgView.classList.toggle("active", viewName === "telegram");
    if (worldView) worldView.classList.toggle("active", viewName === "world");
    if (kilnView) kilnView.classList.toggle("active", viewName === "kiln");

    document.querySelectorAll(".avs-view-btn").forEach(b => {
      b.classList.toggle("active", b.getAttribute("data-view") === viewName);
    });
    // Give Search, Explorer & Telegram full widescreen breathing room by auto-hiding the right Control Sidebar
    document.body.classList.toggle("avs-view-wide", !isChat);
    if (viewName === "cloud" && typeof window.refreshCloudView === "function") window.refreshCloudView();
    if (viewName === "telegram" && typeof window.renderTelegramMirror === "function") window.renderTelegramMirror();
    if (viewName === "world" && typeof window.openWorldPulseView === "function") window.openWorldPulseView();
    if (viewName !== "world" && typeof window.pauseWorldPulseView === "function") window.pauseWorldPulseView();
    const kFrame = document.getElementById("kiln-studio-iframe");
    if (viewName === "kiln") {
      if (kFrame && kFrame.dataset.loaded !== "1") {
        if (typeof window.reloadKilnPaneUI === "function") window.reloadKilnPaneUI();
        else { kFrame.src = kFrame.dataset.src || "/kiln?embed=1"; kFrame.dataset.loaded = "1"; }
      }
      if (kFrame && kFrame.contentWindow) {
        try { kFrame.contentWindow.postMessage({ type: "avs-kiln-visibility", active: true }, window.location.origin); } catch (_) {}
      }
    } else if (kFrame && kFrame.dataset.loaded === "1" && kFrame.contentWindow) {
      try { kFrame.contentWindow.postMessage({ type: "avs-kiln-visibility", active: false }, window.location.origin); } catch (_) {}
    }
    if (typeof closeAllMobileSidebars === "function") closeAllMobileSidebars();
  };

  function _syncDrawerToggleVisuals() {
    const collapsed = document.body.classList.contains("studio-drawer-collapsed") || document.body.classList.contains("avs-view-wide");
    const btn = document.getElementById("desktop-drawer-toggle-btn");
    if (btn) {
      btn.title = collapsed ? "Open Studio HUD Controls (Ctrl+\\)" : "Hide Studio HUD Controls (Ctrl+\\)";
      btn.classList.toggle("hud-drawer-open", !collapsed);
      const lbl = btn.querySelector(".hud-drawer-lbl");
      if (lbl) lbl.textContent = collapsed ? "HUD" : "Hide";
    }
    const edge = document.getElementById("avs-right-edge-handle");
    if (edge) {
      edge.style.display = collapsed ? "flex" : "none";
    }
  }

  window.toggleDesktopStudioDrawer = function (forceOpen) {
    if (typeof forceOpen === "boolean") {
      document.body.classList.remove("avs-view-wide");
      document.body.classList.toggle("studio-drawer-collapsed", !forceOpen);
    } else if (document.body.classList.contains("avs-view-wide")) {
      document.body.classList.remove("avs-view-wide");
      document.body.classList.remove("studio-drawer-collapsed");
    } else {
      document.body.classList.toggle("studio-drawer-collapsed");
    }
    const collapsed = document.body.classList.contains("studio-drawer-collapsed");
    try { localStorage.setItem("avs_drawer_collapsed", collapsed ? "1" : "0"); } catch (e) {}
    _syncDrawerToggleVisuals();
  };

  window.toggleLeoPopover = function (popId, evt) {
    if (evt) evt.stopPropagation();
    const target = document.getElementById(popId);
    if (!target) return;
    const willOpen = !target.classList.contains("open");
    document.querySelectorAll(".leo-popover.open").forEach(p => p.classList.remove("open"));
    if (willOpen) {
      target.classList.add("open");
      if (popId === "leo-skills-popover") loadAndRenderSkillsMenu();
    }
  };

  document.addEventListener("click", (e) => {
    if (!e.target.closest || !e.target.closest("#leo-composer")) {
      document.querySelectorAll(".leo-popover.open").forEach(p => p.classList.remove("open"));
    }
  });

  window.loadAndRenderSkillsMenu = async function () {
    try {
      const res = await fetch("/api/skills");
      const data = await _safeJson(res);
      if (data.ok && Array.isArray(data.skills)) window.customSkillsList = data.skills;
    } catch (e) {}
    const box = document.getElementById("leo-skills-scroll");
    if (!box) return;
    const byCat = {};
    (window.customSkillsList || []).forEach(s => {
      const cat = s.category || "Quick Actions";
      if (!byCat[cat]) byCat[cat] = [];
      byCat[cat].push(s);
    });
    let html = "";
    Object.keys(byCat).forEach(cat => {
      html += `<div class="leo-pop-cat">${escapeHtml(cat)}</div>`;
      byCat[cat].forEach(s => {
        const sid = escapeHtml(s.id).replace(/'/g, "&#39;");
        html += `
          <div class="leo-pop-item" onclick="applyCustomSkill('${sid}')">
            <span>${escapeHtml(s.label)}</span>
            <span class="del-btn" onclick="event.stopPropagation(); deleteCustomSkill('${sid}')" title="Remove shortcut">×</span>
          </div>`;
      });
    });
    box.innerHTML = html || '<div style="padding:10px;color:#9ca3af;font-size:0.78rem;">No quick actions yet. Click + New below!</div>';
  };

  window.applyCustomSkill = function (skillId) {
    const sk = (window.customSkillsList || []).find(s => s.id === skillId);
    document.querySelectorAll(".leo-popover.open").forEach(p => p.classList.remove("open"));
    if (!sk) return;
    const inp = document.getElementById("user-input");
    if (!inp) return;
    const cur = inp.value.trim();
    if (sk.prompt.endsWith("\n\n")) {
      inp.value = cur ? (sk.prompt + cur) : sk.prompt;
      inp.focus();
      if (typeof autoResizeChatInput === "function") autoResizeChatInput(inp);
    } else {
      inp.value = sk.prompt;
      if (typeof sendMessage === "function") sendMessage();
    }
  };

  window.createCustomSkillPrompt = async function () {
    const label = prompt("Quick Action name (e.g. 'Dialogue Polish', 'Check Lore'):");
    if (!label || !label.trim()) return;
    const category = prompt("Category (e.g. 'Lore & Writing', 'Rewrite', 'PC & Media'):", "Lore & Writing") || "Custom";
    const promptTxt = prompt("Prompt text (end with space/newline to wrap your input, or write a standalone command):", "Polish this dialogue in-character:\n\n");
    if (!promptTxt || !promptTxt.trim()) return;
    await fetch("/api/skills/save", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ label: label.trim(), category: category.trim(), prompt: promptTxt }),
    });
    await loadAndRenderSkillsMenu();
  };

  window.deleteCustomSkill = async function (skillId) {
    await fetch("/api/skills/delete", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: skillId }),
    });
    await loadAndRenderSkillsMenu();
  };

  window.runQuickStarterPrompt = function (promptText) {
    const inp = document.getElementById("user-input");
    if (!inp) return;
    inp.value = String(promptText || "");
    inp.focus();
    inp.dispatchEvent(new Event("input", { bubbles: true }));
    if (typeof window.sendMessage === "function") window.sendMessage();
  };

  window.renderWelcomeStageIfEmpty = function () {
    const box = document.getElementById("chat-box");
    if (!box || box.children.length > 1) return;
    if (box.querySelector(".avs-welcome-stage")) return;
    const aiName = (window.workspaceConfig || {}).ai_name || "Fieldkit";
    const stage = document.createElement("div");
    stage.className = "avs-welcome-stage avs-sleeper-stage";
    const ico = (name, cls) => (typeof window.fkIcon === "function" ? window.fkIcon(name, cls) : "");
    stage.innerHTML = `
      <div class="avs-sleeper-hero">
        <div class="avs-sleeper-brand-row">
          <img src="/logo.svg" class="avs-sleeper-logo" alt="Fieldkit LLM">
          <span class="avs-sleeper-badge" id="avs-welcome-ver-badge">Fieldkit LLM v12.2.0 Relay · FieldOS v1.2.0</span>
          <button type="button" class="avs-sleeper-dismiss" onclick="this.closest('.avs-welcome-stage').remove()" title="Dismiss welcome stage" aria-label="Dismiss welcome stage">✕</button>
        </div>
        <h2 class="avs-sleeper-title">Good to see you. What are we building with ${escapeHtml(aiName)}?</h2>
        <p class="avs-sleeper-sub">Pack it, boot it, own it — offline-first local AI workbench with zero telemetry. Press <kbd>Ctrl</kbd>+<kbd>K</kbd> for the full Command Deck.</p>
      </div>
      <div class="avs-quickstart-strip" id="avs-qs-live-strip">
        <button type="button" class="avs-qs-step" id="avs-qs-hw" onclick="openStudioModal('tab-diagnostics')"><span>1</span> ${ico("activity", "avs-svg-ico-sm")} Hardware Ready</button>
        <button type="button" class="avs-qs-step" id="avs-qs-model" onclick="openStudioModal('tab-models')"><span>2</span> ${ico("cpu", "avs-svg-ico-sm")} Select Brain</button>
        <button type="button" class="avs-qs-step" id="avs-qs-vault" onclick="openStudioModal('tab-smartapi')"><span>3</span> ${ico("shield", "avs-svg-ico-sm")} Vault Verified</button>
        <button type="button" class="avs-qs-step" id="avs-qs-wings" onclick="runQuickStarterPrompt('@wings')" title="Run 17-step live Tool & Workbench self-check"><span>4</span> ${ico("wrench", "avs-svg-ico-sm")} Verify Tools</button>
      </div>
      <div class="avs-starter-grid">
        <div class="avs-starter-card" onclick="runQuickStarterPrompt('Check my PC specs, RAM, and GPU status.')">
          <div class="avs-starter-kicker" style="color:#34d399;">${ico("activity", "avs-svg-ico-sm")} SpecPulse · Telemetry</div>
          <div class="avs-starter-title">Check my PC &amp; GPU headroom</div>
          <div class="avs-starter-desc">Inspect live CPU, RAM, Vulkan &amp; VRAM telemetry.</div>
        </div>
        <div class="avs-starter-card" onclick="runQuickStarterPrompt('Search today\'s top open-source AI news and summarize the highlights.')">
          <div class="avs-starter-kicker" style="color:#38bdf8;">${ico("search", "avs-svg-ico-sm")} FieldOS · Web Grounding</div>
          <div class="avs-starter-title">Brief me on today&apos;s AI news</div>
          <div class="avs-starter-desc">Zero-key web search with grounded inline citations.</div>
        </div>
        <div class="avs-starter-card" onclick="runQuickStarterPrompt('Use World Eye to brief me on live flights, weather, and hazards near my location.')">
          <div class="avs-starter-kicker" style="color:#fbbf24;">${ico("radar", "avs-svg-ico-sm")} World Eye · OSINT Radar</div>
          <div class="avs-starter-title">Scan local airspace &amp; weather</div>
          <div class="avs-starter-desc">Live ADS-B flights, NASA hazards &amp; local forecast.</div>
        </div>
        <div class="avs-starter-card" onclick="runQuickStarterPrompt('Generate an atmospheric image of a minimalist dark glass workstation overlooking a rainy skyline.')">
          <div class="avs-starter-kicker" style="color:#a78bfa;">${ico("flame", "avs-svg-ico-sm")} Studio · Media Engine</div>
          <div class="avs-starter-title">Generate concept artwork</div>
          <div class="avs-starter-desc">Runs your local Diffusers / .safetensors + LoRA stack.</div>
        </div>
      </div>`;
    box.appendChild(stage);
    fetch("/status", { cache: "no-store" }).then(r => r.ok ? r.json() : null).then(d => {
      const mEl = document.getElementById("avs-qs-model");
      const vEl = document.getElementById("avs-qs-vault");
      const bEl = document.getElementById("avs-welcome-ver-badge");
      if (mEl && d && d.current_model) mEl.innerHTML = "<span>2</span> " + ico("check", "avs-svg-ico-sm") + " " + escapeHtml(String(d.current_model).slice(0, 22));
      if (vEl && d) vEl.innerHTML = "<span>3</span> " + (d.strongbox_enabled ? (ico("lock", "avs-svg-ico-sm") + " Strongbox Active") : (ico("shield", "avs-svg-ico-sm") + " Vault Ready"));
      if (bEl && d && d.module_versions) {
        const mv = d.module_versions;
        const pName = (d.project_meta && d.project_meta.project_name) || "Fieldkit LLM";
        const cn = d.app_codename || "Relay";
        if (mv.avs_runtime) bEl.textContent = pName + " v" + mv.avs_runtime + " " + cn + " · FieldOS v" + (mv.arvos || "1.2.0");
      }
    }).catch(() => {});
  };
  const _syncComposerPills = () => {
    if (document.hidden) return;
    const ico = (name, cls) => (typeof window.fkIcon === "function" ? window.fkIcon(name, cls) : "");
    const mPill = document.getElementById("leo-model-pill");
    const modePill = document.getElementById("leo-mode-pill");
    const topModel = document.getElementById("active-model-label");
    if (mPill && topModel) {
      const clean = (topModel.innerText || "Automatic").replace(/^(?:Model:|API:|🧠 Model:|☁️ API:)\s*/, "").trim();
      mPill.innerText = (clean || "Automatic").slice(0, 24) + " ▾";
    }
    if (modePill) {
      modePill.innerHTML = (window.currentWorkspaceMode === "roleplay")
        ? (ico("sparkles", "avs-svg-ico-sm") + "<span>Roleplay</span>")
        : (ico("wrench", "avs-svg-ico-sm") + "<span>Assistant</span>");
    }
    const sPill = document.getElementById("leo-stream-pill");
    if (sPill) {
      const isStr = Boolean(window.workspaceConfig && window.workspaceConfig.stream_tokens === true);
      sPill.innerHTML = isStr
        ? (ico("zap", "avs-svg-ico-sm") + "<span>Stream</span>")
        : (ico("layers", "avs-svg-ico-sm") + "<span>Status</span>");
      sPill.style.borderColor = isStr ? "#38bdf8" : "var(--accent-soft)";
    }
  };
  if (window.AvsVisibilityPoller) {
    window.AvsVisibilityPoller.register("composer_pills", _syncComposerPills, 1500, { runOnResume: true });
  } else {
    setInterval(_syncComposerPills, 1500);
  }

  try {
    const savedDrawer = localStorage.getItem("avs_drawer_collapsed");
    // Gemini-style clean canvas default: start collapsed on desktop unless explicitly pinned open ("0")
    if (savedDrawer === null || savedDrawer === "1") {
      document.body.classList.add("studio-drawer-collapsed");
    }
    _syncDrawerToggleVisuals();
  } catch (e) {}
  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && ev.key === "\\") {
      ev.preventDefault();
      window.toggleDesktopStudioDrawer();
    }
  });
})();
window.applyQuickModelSwitch = function (modeVal) {
  const bm = document.getElementById("brain-mode-select");
  if (bm && modeVal) {
    bm.value = modeVal;
    if (typeof window.changeBrainMode === "function") window.changeBrainMode();
  }
};

window.setKilnPaneStateUI = function (state, detail) {
  const box = document.getElementById("kiln-pane-state");
  const msg = document.getElementById("kiln-pane-state-msg");
  const kFrame = document.getElementById("kiln-studio-iframe");
  if (!box) return;
  if (state === "ready") {
    box.style.display = "none";
    if (kFrame) kFrame.style.visibility = "visible";
    return;
  }
  box.style.display = "flex";
  if (kFrame) kFrame.style.visibility = "hidden";
  if (msg) {
    if (state === "loading") msg.textContent = "⏳ Loading MediaKiln Studio...";
    else if (state === "offline") msg.textContent = "🔌 MediaKiln Studio is offline or cartridge is disabled." + (detail ? " (" + detail + ")" : "");
    else msg.textContent = "⚠️ MediaKiln Studio failed to load." + (detail ? " (" + detail + ")" : "");
  }
};

window.reloadKilnPaneUI = async function () {
  const kFrame = document.getElementById("kiln-studio-iframe");
  if (!kFrame) return;
  window.setKilnPaneStateUI("loading");
  try {
    const chk = await fetch("/api/kiln/status", { cache: "no-store" });
    if (!chk.ok) {
      window.setKilnPaneStateUI("offline", "HTTP " + chk.status);
      return;
    }
  } catch (err) {
    window.setKilnPaneStateUI("offline", String(err));
    return;
  }
  kFrame.onload = function () { window.setKilnPaneStateUI("ready"); };
  kFrame.onerror = function () { window.setKilnPaneStateUI("error", "iframe load error"); };
  kFrame.src = "/kiln?embed=1&t=" + Date.now();
  kFrame.dataset.loaded = "1";
};

async function _probeFreeVramGb() {
  try {
    const r = await fetch("/api/specpulse/telemetry", { cache: "no-store" });
    const d = await _safeJson(r);
    const g = (d && d.gpu) || {};
    if (g.vram_total_gb > 0 && g.vram_used_gb != null) {
      return { free: Math.max(0, Number(g.vram_total_gb) - Number(g.vram_used_gb)), total: Number(g.vram_total_gb) };
    }
  } catch (_) {}
  return null;
}

window.freeLlmVramForKiln = async function () {
  const btn = document.getElementById("kiln-free-vram-btn");
  const banner = document.getElementById("kiln-vram-banner");
  if (btn) btn.disabled = true;
  try {
    const before = await _probeFreeVramGb();
    const r = await fetch("/unload_model", { method: "POST" });
    const d = await r.json().catch(function () { return {}; });
    const after = await _probeFreeVramGb();
    let vramMsg = "";
    if (before && after) {
      const delta = Math.max(0, after.free - before.free);
      vramMsg = "VRAM Free: " + before.free.toFixed(1) + " GB -> " + after.free.toFixed(1) + " GB / " + after.total.toFixed(1) + " GB" + (delta > 0.05 ? " (+" + delta.toFixed(1) + " GB freed)" : "");
      if (banner) {
        banner.textContent = "🟢 " + vramMsg;
        banner.style.display = "inline-flex";
      }
    }
    if (typeof window.showToast === "function") {
      window.showToast(vramMsg ? ("🧹 " + vramMsg) : ((d && (d.message || d.status)) || "🧹 Unloaded active local LLM — GPU VRAM freed for MediaKiln!"));
    }
    if (typeof window.refreshStatus === "function") window.refreshStatus();
  } catch (e) {
    if (typeof window.showToast === "function") window.showToast("⚠️ Could not unload LLM: " + e);
  } finally {
    if (btn) btn.disabled = false;
  }
};

// Auto-hide MediaKiln nav button cleanly if CARTRIDGES["media_kiln"] is disabled or stripped!
(async function syncMediaKilnCartridgeNav() {
  try {
    const r = await fetch("/api/wmw/plug", { cache: "no-store" });
    const plug = await _safeJson(r);
    const mkEnabled = Boolean(plug && plug.cartridges && plug.cartridges.media_kiln && plug.cartridges.media_kiln.enabled);
    const navBtn = document.getElementById("nav-btn-kiln");
    if (navBtn && plug && plug.cartridges) {
      navBtn.style.display = mkEnabled ? "" : "none";
    }
  } catch (_) {}
})();

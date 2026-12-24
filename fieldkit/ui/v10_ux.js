/* fieldkit/ui/v10_ux.js — Fieldkit LLM Modular UX, Theme Engine 2.0 & Mobile QoL */
(function () {
  "use strict";

  function byId(id) { return document.getElementById(id); }
  function escHtml(s) {
    return (window.AvsDom && typeof window.AvsDom.escHtml === "function")
      ? window.AvsDom.escHtml(s)
      : String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  /* -------------------------------------------------------------------------
   * 1. Dynamic Theme Engine 2.0 Runtime (Window Shapes, Layouts & Safe SVGs)
   * ------------------------------------------------------------------------- */
  window.applyThemeEngine20 = function (presetKey) {
    let k = String(presetKey || (window.workspaceConfig || {}).theme_preset || "fieldkit_slate").trim().toLowerCase();
    if (k === "aether_violet") k = "obsidian_violet";
    const reg = (window._avsThemesById || {})[k] || {};
    const cfg = window.workspaceConfig || {};
    const wshape = String(cfg.window_shape_override || reg.window_shape || (k === "retro_90s" ? "sharp_bevel" : (k === "retro_2000s" || k === "frutiger_aero" ? "glossy_aero" : (k === "retro_2010s" ? "flat_holo" : (k === "vaporwave" ? "neon_chamfer" : "editorial_pill"))))).trim().toLowerCase();
    const clay = String(cfg.chat_layout_override || reg.chat_layout || (k === "retro_90s" || k === "retro_2000s" ? "bubbles" : "editorial")).trim().toLowerCase();

    document.body.setAttribute("data-window-shape", wshape);
    document.body.setAttribute("data-chat-layout", clay);
    const hstyle = String((reg && reg.tokens && reg.tokens.hud_style) || (k === "daylight_studio" ? "uefi_light" : (k === "frutiger_aero" || k === "crystal_glass" ? "uefi_glass" : "uefi_dark")));
    document.body.setAttribute("data-hud-style", hstyle);

    const toks = (reg && reg.tokens && typeof reg.tokens === "object") ? reg.tokens : {};
    const root = document.documentElement;
    if (toks.radius_window) root.style.setProperty("--avs-radius-window", toks.radius_window);
    if (toks.radius_card) root.style.setProperty("--avs-radius-card", toks.radius_card);
    if (toks.radius_bubble) root.style.setProperty("--avs-radius-bubble", toks.radius_bubble);
    if (toks.radius_input) root.style.setProperty("--avs-radius-input", toks.radius_input);
    if (toks.radius_btn) root.style.setProperty("--avs-radius-btn", toks.radius_btn);
    if (toks.backdrop_blur) root.style.setProperty("--avs-blur", toks.backdrop_blur);
    if (toks.shadow_window) root.style.setProperty("--avs-shadow-window", toks.shadow_window);

    const svgLayer = byId("avs-theme-svg-backdrop");
    if (svgLayer) {
      const uri = String(reg.svg_backdrop || "").trim();
      if (uri && uri.indexOf("data:image/svg+xml") === 0) {
        svgLayer.style.backgroundImage = 'url("' + uri.replace(/"/g, "%22") + '")';
        svgLayer.style.opacity = "1";
      } else {
        svgLayer.style.backgroundImage = "none";
        svgLayer.style.opacity = "0";
      }
    }
  };

  /* -------------------------------------------------------------------------
   * 2. Assistant <-> Roleplay Balance Slider (Integrated with Gears & Presets)
   * ------------------------------------------------------------------------- */
  function _balanceLabel(val) {
    const n = Number(val);
    if (n <= 20) return "🛠️ Pure Assistant & Tools (" + n + ")";
    if (n >= 75) return "Deep Roleplay & Lore (" + n + ")";
    return "⚖️ Adaptive Hybrid (" + n + ")";
  }

  window.previewAssistantRoleplayBalanceUI = function (val) {
    const lbl = byId("avs-rp-balance-label");
    if (lbl) lbl.textContent = _balanceLabel(val);
  };

  window.saveAssistantRoleplayBalanceUI = async function (val) {
    const n = Math.max(0, Math.min(100, parseInt(val, 10) || 25));
    window.previewAssistantRoleplayBalanceUI(n);
    try {
      await fetch("/config/update", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ assistant_roleplay_balance: n }),
      });
      if (typeof window.showToast === "function") window.showToast("🎛️ Gear Shift Balance: " + _balanceLabel(n));
    } catch (_) {}
  };

  window.syncAssistantRoleplayBalanceFromStatus = function (data) {
    if (!data || typeof data.assistant_roleplay_balance === "undefined") return;
    const n = Number(data.assistant_roleplay_balance);
    const sl = byId("avs-rp-balance-slider");
    if (sl && document.activeElement !== sl) sl.value = String(n);
    window.previewAssistantRoleplayBalanceUI(n);
  };

  /* -------------------------------------------------------------------------
   * 3. Code Block Copy + Wrap Header Bar (Claude / DeepSeek / Gemini Feel)
   * ------------------------------------------------------------------------- */
  function enhanceCodeBlocks(rootEl) {
    if (!rootEl || !rootEl.querySelectorAll) return;
    const pres = rootEl.querySelectorAll("pre");
    for (let i = 0; i < pres.length; i++) {
      const pre = pres[i];
      if (pre.dataset.avsCodeEnhanced === "1") continue;
      const code = pre.querySelector("code");
      if (!code) continue;
      pre.dataset.avsCodeEnhanced = "1";
      let lang = "code";
      const cls = String(code.className || "");
      const m = cls.match(/language-([a-zA-Z0-9_+#.-]+)/);
      if (m && m[1]) lang = m[1];
      const bar = document.createElement("div");
      bar.className = "avs-code-head";
      bar.innerHTML = "<span class='avs-code-lang'>" + escHtml(lang) + "</span>"
        + "<div class='avs-code-btns'>"
        + "<button type='button' class='avs-code-btn' data-act='wrap'>↩️ Wrap</button>"
        + "<button type='button' class='avs-code-btn' data-act='copy'>📋 Copy</button>"
        + "</div>";
      bar.addEventListener("click", function (ev) {
        const btn = ev.target && ev.target.closest ? ev.target.closest(".avs-code-btn") : null;
        if (!btn) return;
        const act = btn.getAttribute("data-act");
        if (act === "copy") {
          const txt = code.textContent || "";
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(txt).then(function () {
              btn.textContent = "✅ Copied";
              setTimeout(function () { btn.textContent = "📋 Copy"; }, 1400);
            }).catch(function () {});
          }
        } else if (act === "wrap") {
          pre.classList.toggle("avs-code-wrap");
          btn.textContent = pre.classList.contains("avs-code-wrap") ? "↔️ No-Wrap" : "↩️ Wrap";
        }
      });
      pre.insertBefore(bar, pre.firstChild);
    }
  }

  /* -------------------------------------------------------------------------
   * 4. Floating "Jump to Latest" Pill & Scroll Observer
   * ------------------------------------------------------------------------- */
  function initJumpToBottom() {
    const box = byId("chat-box");
    if (!box || byId("avs-jump-bottom-btn")) return;
    const btn = document.createElement("button");
    btn.id = "avs-jump-bottom-btn";
    btn.type = "button";
    btn.className = "avs-jump-bottom-btn";
    btn.textContent = "↓ Jump to latest";
    btn.style.display = "none";
    btn.onclick = function () {
      box.scrollTo({ top: box.scrollHeight, behavior: "smooth" });
    };
    const stage = box.parentElement;
    if (stage) stage.appendChild(btn);

    function checkScroll() {
      const dist = box.scrollHeight - box.scrollTop - box.clientHeight;
      btn.style.display = dist > 220 ? "inline-flex" : "none";
    }
    box.addEventListener("scroll", checkScroll, { passive: true });

    if (typeof MutationObserver !== "undefined") {
      const mo = new MutationObserver(function () {
        enhanceCodeBlocks(box);
        checkScroll();
      });
      mo.observe(box, { childList: true, subtree: true });
    }
    enhanceCodeBlocks(box);
  }

  /* -------------------------------------------------------------------------
   * 5. Ctrl+K / Cmd+K Spotlight Command Palette
   * ------------------------------------------------------------------------- */
  const _cmdItems = [
    { id: "v_chat", label: "💬 Switch to Chat", keys: "chat home", run: function () { if (window.switchMainView) window.switchMainView("chat"); } },
    { id: "v_search", label: "🔎 Switch to Web Explorer & Search", keys: "search web browse", run: function () { if (window.switchMainView) window.switchMainView("search"); } },
    { id: "v_cloud", label: "☁️ Switch to Explorer 2.0 & File Hosts", keys: "cloud explorer files drop", run: function () { if (window.switchMainView) window.switchMainView("cloud"); } },
    { id: "v_world", label: "🌍 Switch to World Pulse OSINT Map", keys: "world map osint globe quakes", run: function () { if (window.switchMainView) window.switchMainView("world"); } },
    { id: "v_tg", label: "✈️ Switch to Telegram Hub", keys: "telegram bot phone", run: function () { if (window.switchMainView) window.switchMainView("telegram"); } },
    { id: "act_new", label: "✨ New Chat Session (Ctrl+Shift+O)", keys: "new chat session clear", run: function () { if (typeof window.startNewChat === "function") window.startNewChat(); } },
    { id: "act_split", label: "⚖️ Split-Chat Side-by-Side Compare", keys: "split diff compare", run: function () { if (window.openSplitChatModal) window.openSplitChatModal(); } },
    { id: "act_xray", label: "🩻 Toggle Live X-Ray Inspector", keys: "xray debug prompt fieldos", run: function () { if (window.toggleXrayDrawer) window.toggleXrayDrawer(); } },
    { id: "act_theme", label: "Open Theme Studio & Window Shapes", keys: "theme studio svg 90s vaporwave aero", run: function () { if (window.openStudioModal) window.openStudioModal("tab-theme"); } },
    { id: "act_backup", label: "Open Backups & Mod Pack Builder", keys: "backup zip modpack export import", run: function () { if (window.openStudioModal) window.openStudioModal("tab-backup"); } },
    { id: "act_diag", label: "🩺 Open Diagnostics, Jobs & Bug Reporter", keys: "diagnostics bug ticket jobs", run: function () { if (window.openStudioModal) window.openStudioModal("tab-diagnostics"); } },
    { id: "act_models", label: "🧠 Open Local Models, Presets & Workspaces", keys: "models gguf preset workspace vram", run: function () { if (window.openStudioModal) window.openStudioModal("tab-models"); } },
    { id: "pre_op", label: "🛠️ Preset: PC Operator & Coder (Nemotron Bolt)", keys: "preset operator coder bolt", run: function () { if (window.applyMasterPresetTopbarUI) window.applyMasterPresetTopbarUI("pc_operator"); } },
    { id: "pre_rp", label: "Preset: Roleplay & Lore (Gemma 4 E4B)", keys: "preset roleplay lore chill", run: function () { if (window.applyMasterPresetTopbarUI) window.applyMasterPresetTopbarUI("roleplay_lore"); } },
    { id: "pre_ev", label: "🗣️ Preset: Everyday Companion", keys: "preset everyday default", run: function () { if (window.applyMasterPresetTopbarUI) window.applyMasterPresetTopbarUI("everyday_companion"); } },
    { id: "th_90s", label: "Theme: 90s Web Classic (Sharp Bevel)", keys: "theme 90s retro win95", run: function () { if (window.applyThemePreset) window.applyThemePreset("retro_90s"); } },
    { id: "th_vw", label: "Theme: Vaporwave (Chamfer + SVG Sun)", keys: "theme vaporwave synth neon", run: function () { if (window.applyThemePreset) window.applyThemePreset("vaporwave"); } },
    { id: "th_fa", label: "Theme: Frutiger Aero (Glossy Glass + SVG)", keys: "theme aero frutiger glass", run: function () { if (window.applyThemePreset) window.applyThemePreset("frutiger_aero"); } },
    { id: "th_10s", label: "Theme: 2010s Flat / Holo", keys: "theme 2010s holo flat", run: function () { if (window.applyThemePreset) window.applyThemePreset("retro_2010s"); } },
    { id: "th_av", label: "Theme: Obsidian Violet (Editorial Pill)", keys: "theme violet obsidian modern", run: function () { if (window.applyThemePreset) window.applyThemePreset("obsidian_violet"); } },
  ];

  function ensureCmdPalette() {
    let bg = byId("avs-cmd-palette-backdrop");
    if (bg) return bg;
    bg = document.createElement("div");
    bg.id = "avs-cmd-palette-backdrop";
    bg.className = "avs-cmd-backdrop";
    bg.style.display = "none";
    bg.innerHTML = "<div class='avs-cmd-modal' onclick='event.stopPropagation()'>"
      + "<input id='avs-cmd-input' placeholder='Jump to view, preset, theme, or tool... (Esc to close)' autocomplete='off'>"
      + "<div id='avs-cmd-list' class='avs-cmd-list'></div>"
      + "</div>";
    bg.addEventListener("click", function () { window.closeCommandPalette(); });
    document.body.appendChild(bg);
    const inp = byId("avs-cmd-input");
    if (inp) {
      inp.addEventListener("input", function () { renderCmdList(inp.value); });
      inp.addEventListener("keydown", function (ev) {
        if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); window.closeCommandPalette(); return; }
        if (ev.key === "Enter") {
          const first = bg.querySelector(".avs-cmd-row");
          if (first) first.click();
        }
      });
    }
    return bg;
  }

  function renderCmdList(query) {
    const list = byId("avs-cmd-list");
    if (!list) return;
    const q = String(query || "").trim().toLowerCase();
    const hits = _cmdItems.filter(function (it) {
      return !q || (it.label.toLowerCase().indexOf(q) >= 0) || (it.keys.toLowerCase().indexOf(q) >= 0);
    });
    list.innerHTML = "";
    hits.slice(0, 12).forEach(function (it) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "avs-cmd-row";
      btn.textContent = it.label;
      btn.onclick = function () {
        window.closeCommandPalette();
        try { it.run(); } catch (_) {}
      };
      list.appendChild(btn);
    });
    if (!hits.length) {
      list.innerHTML = "<div style='padding:10px;font-size:0.76rem;color:#94a3b8;'>No matching commands.</div>";
    }
  }

  window.openCommandPalette = function () {
    const bg = ensureCmdPalette();
    bg.style.display = "flex";
    const inp = byId("avs-cmd-input");
    if (inp) { inp.value = ""; renderCmdList(""); setTimeout(function () { inp.focus(); }, 20); }
  };

  window.closeCommandPalette = function () {
    const bg = byId("avs-cmd-palette-backdrop");
    if (bg) bg.style.display = "none";
  };

  /* -------------------------------------------------------------------------
   * 6. Mobile Thumb-Zone Bottom Nav Bar & visualViewport Keyboard Awareness
   * ------------------------------------------------------------------------- */
  function initMobileBottomNav() {
    if (byId("avs-mobile-bottom-nav")) return;
    const nav = document.createElement("nav");
    nav.id = "avs-mobile-bottom-nav";
    nav.className = "avs-mobile-bottom-nav";
    nav.setAttribute("aria-label", "Mobile Navigation");
    const ico = function (name) {
      return (typeof window.fkIcon === "function") ? window.fkIcon(name, "avs-svg-ico") : "";
    };
    const tabs = [
      { v: "chat", ico: ico("chat"), lbl: "Chat" },
      { v: "search", ico: ico("search"), lbl: "Search" },
      { v: "cloud", ico: ico("cloud"), lbl: "Files" },
      { v: "world", ico: ico("globe"), lbl: "World" },
      { v: "telegram", ico: ico("send"), lbl: "TG" },
    ];
    nav.innerHTML = tabs.map(function (t) {
      return "<button type='button' class='avs-mbn-btn' data-view='" + t.v + "' onclick=\"if(window.switchMainView) window.switchMainView('" + t.v + "'); window.syncMobileBottomNav('" + t.v + "');\">"
        + "<span class='avs-mbn-ico'>" + t.ico + "</span><span class='avs-mbn-lbl'>" + t.lbl + "</span></button>";
    }).join("");
    document.body.appendChild(nav);
    window.syncMobileBottomNav(window.activeMainView || "chat");

    if (window.visualViewport) {
      const onVp = function () {
        const kbOpen = (window.innerHeight - window.visualViewport.height) > 130;
        document.body.classList.toggle("avs-kb-open", kbOpen);
      };
      window.visualViewport.addEventListener("resize", onVp);
    }
  }

  window.syncMobileBottomNav = function (viewId) {
    const nav = byId("avs-mobile-bottom-nav");
    if (!nav) return;
    const active = String(viewId || "chat").toLowerCase();
    nav.querySelectorAll(".avs-mbn-btn").forEach(function (b) {
      b.classList.toggle("active", b.getAttribute("data-view") === active);
    });
  };

  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && String(ev.key || "").toLowerCase() === "k") {
      ev.preventDefault();
      const bg = byId("avs-cmd-palette-backdrop");
      if (bg && bg.style.display === "flex") window.closeCommandPalette();
      else window.openCommandPalette();
    }
  });


  /* -------------------------------------------------------------------------
   * 8. Zero-Clip Scrollable Upper HUD Rail (< / > buttons + Wheel + Touch)
   * ------------------------------------------------------------------------- */
  window.scrollUpperHudRail = function (direction) {
    const track = byId("hud-scroll-track");
    if (!track) return;
    const step = Math.max(160, Math.round(track.clientWidth * 0.55));
    track.scrollBy({ left: direction < 0 ? -step : step, behavior: "smooth" });
  };

  window.updateUpperHudScrollButtons = function () {
    const track = byId("hud-scroll-track");
    const btnL = byId("hud-scroll-left-btn");
    const btnR = byId("hud-scroll-right-btn");
    if (!track || !btnL || !btnR) return;
    const maxScroll = Math.max(0, track.scrollWidth - track.clientWidth);
    const hasOverflow = maxScroll > 4;
    btnL.style.display = hasOverflow ? "inline-flex" : "none";
    btnR.style.display = hasOverflow ? "inline-flex" : "none";
    if (hasOverflow) {
      const atStart = track.scrollLeft <= 2;
      const atEnd = track.scrollLeft >= (maxScroll - 2);
      btnL.disabled = atStart;
      btnR.disabled = atEnd;
      btnL.classList.toggle("hud-scroll-dim", atStart);
      btnR.classList.toggle("hud-scroll-dim", atEnd);
    }
  };

  function initUpperHudRail() {
    const track = byId("hud-scroll-track");
    if (!track) return;
    track.addEventListener("scroll", window.updateUpperHudScrollButtons, { passive: true });
    track.addEventListener("wheel", function (ev) {
      if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX) && track.scrollWidth > track.clientWidth + 4) {
        ev.preventDefault();
        track.scrollLeft += ev.deltaY;
      }
    }, { passive: false });
    window.addEventListener("resize", window.updateUpperHudScrollButtons, { passive: true });
    if (typeof ResizeObserver !== "undefined") {
      try {
        const ro = new ResizeObserver(window.updateUpperHudScrollButtons);
        ro.observe(track);
      } catch (_) {}
    }
    setTimeout(window.updateUpperHudScrollButtons, 120);
    setTimeout(window.updateUpperHudScrollButtons, 900);
  }

  window.addEventListener("DOMContentLoaded", function () {
    initJumpToBottom();
    initMobileBottomNav();
    initUpperHudRail();
    setTimeout(function () { window.applyThemeEngine20(); }, 250);
  });

  /* -------------------------------------------------------------------------
   * 7. Gigabyte UEFI / Game HUD Live Telemetry Mirror (0 extra network calls)
   * ------------------------------------------------------------------------- */
  window.syncUefiHudTelemetry = function (cpuPct, gpuPct, ramPct) {
    const cEl = byId("hud-cpu-val");
    const gEl = byId("hud-gpu-val");
    if (cEl && cpuPct != null && !isNaN(Number(cpuPct))) cEl.textContent = "CPU " + Math.round(Number(cpuPct)) + "%";
    if (gEl && gpuPct != null && !isNaN(Number(gpuPct))) gEl.textContent = "GPU " + Math.round(Number(gpuPct)) + "%";
  };

  window.toggleSidebarToolsPopover = function (ev) {
    if (ev && ev.stopPropagation) ev.stopPropagation();
    const pop = byId("avs-sidebar-tools-popover");
    if (!pop) return;
    const isOpen = pop.classList.contains("open");
    pop.classList.toggle("open", !isOpen);
  };

  document.addEventListener("click", function (ev) {
    const pop = byId("avs-sidebar-tools-popover");
    if (!pop || !pop.classList.contains("open")) return;
    const btn = byId("avs-sidebar-tools-btn");
    if (!pop.contains(ev.target) && (!btn || !btn.contains(ev.target))) {
      pop.classList.remove("open");
    }
  });
})();

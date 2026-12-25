/* fieldkit/ui/chat_core.js — Windshield v2.0 Streaming RAF Scheduler, Reply Swiping, Context Headroom SVG, Lore Pills & Compose Queue (UI-03, CORE-02, ECO-02) */
(function () {
  "use strict";

  const _rafTimers = {};
  const _pendingQueue = [];
  let _swipeState = {};

  function _esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  function scheduleRafRender(key, renderFn) {
    const k = String(key || "default");
    if (_rafTimers[k]) return;
    _rafTimers[k] = window.requestAnimationFrame(function () {
      delete _rafTimers[k];
      try {
        renderFn();
      } catch (_e) {}
    });
  }

  function estimateTokens(text) {
    const s = String(text || "");
    if (!s) return 0;
    return Math.max(1, Math.ceil(s.length / 4));
  }

  function buildContextHeadroomSvg(usedTokens, maxTokens) {
    const maxT = Math.max(256, Number(maxTokens || 4096));
    const usedT = Math.max(0, Number(usedTokens || 0));
    const pct = Math.min(100, Math.round((usedT / maxT) * 100));
    const col = pct >= 85 ? "#ef4444" : (pct >= 65 ? "#f59e0b" : "#ff6a00");
    return (
      '<div class="fk-context-headroom" title="Context window headroom">' +
        '<svg width="96" height="8" viewBox="0 0 96 8" aria-label="Context usage ' + pct + '%">' +
          '<rect x="0" y="1" width="96" height="6" rx="3" fill="rgba(255,255,255,0.12)"/>' +
          '<rect x="0" y="1" width="' + Math.round((96 * pct) / 100) + '" height="6" rx="3" fill="' + col + '"/>' +
        '</svg>' +
        '<span>' + usedT + ' / ' + maxT + ' tok (' + pct + '%)</span>' +
        (pct >= 70 ? '<button type="button" class="fk-lore-pill" onclick="window.FieldkitChatCore.triggerCrush()">Crush</button>' : '') +
      '</div>'
    );
  }

  function buildReplySwipeBar(msgId, variants) {
    const list = Array.isArray(variants) ? variants : [];
    if (list.length <= 1) return "";
    const cur = Math.max(0, Math.min(list.length - 1, Number(_swipeState[msgId] || 0)));
    return (
      '<span class="fk-swipe-bar" data-msg-id="' + _esc(msgId) + '" style="display:inline-flex;align-items:center;gap:4px;font-size:0.68rem;color:#94a3b8;">' +
        '<button type="button" class="fk-lore-pill" onclick="window.FieldkitChatCore.stepSwipe(\'' + _esc(msgId) + '\',-1,' + list.length + ')" aria-label="Previous reply">&#9664;</button>' +
        '<span>' + (cur + 1) + '/' + list.length + '</span>' +
        '<button type="button" class="fk-lore-pill" onclick="window.FieldkitChatCore.stepSwipe(\'' + _esc(msgId) + '\',1,' + list.length + ')" aria-label="Next reply">&#9654;</button>' +
      '</span>'
    );
  }

  function stepSwipe(msgId, delta, total) {
    const maxLen = Math.max(1, Number(total || 1));
    const cur = Number(_swipeState[msgId] || 0);
    _swipeState[msgId] = (cur + Number(delta || 0) + maxLen) % maxLen;
    if (typeof window.onFieldkitSwipeChanged === "function") {
      window.onFieldkitSwipeChanged(msgId, _swipeState[msgId]);
    }
    return _swipeState[msgId];
  }

  function buildTriggeredLorePills(entries) {
    const list = Array.isArray(entries) ? entries.slice(0, 8) : [];
    if (!list.length) return "";
    return '<div class="fk-triggered-lore" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;">' +
      list.map(function (ent) {
        const lbl = typeof ent === "string" ? ent : String(ent.name || ent.id || "Lore");
        return '<button type="button" class="fk-lore-pill" onclick="if(window.openLoreEntryModal)window.openLoreEntryModal(\'' + _esc(lbl) + '\')">' + _esc(lbl) + '</button>';
      }).join("") +
    '</div>';
  }

  function enqueueMessage(text) {
    const clean = String(text || "").trim();
    if (!clean) return _pendingQueue.length;
    _pendingQueue.push({ text: clean, ts: Date.now() });
    return _pendingQueue.length;
  }

  function drainNextMessage() {
    return _pendingQueue.length ? _pendingQueue.shift() : null;
  }

  function queueSize() {
    return _pendingQueue.length;
  }

  function windowedSlice(messages, windowSize) {
    const list = Array.isArray(messages) ? messages : [];
    const cap = Math.max(20, Number(windowSize || 48));
    if (list.length <= cap) return { hiddenCount: 0, items: list };
    return { hiddenCount: list.length - cap, items: list.slice(list.length - cap) };
  }

  function triggerCrush() {
    if (typeof window.crushCurrentContextUI === "function") window.crushCurrentContextUI();
    else if (typeof window.showStudioToast === "function") window.showStudioToast("Context crush requested — trim older history or toggle compact mode.", "info");
  }

  let _lastEscTs = 0;
  window.addEventListener("keydown", function (ev) {
    if (ev.key !== "Escape") return;
    const atPop = document.getElementById("at-command-popup") || document.getElementById("avs-at-palette");
    if (atPop && atPop.style.display && atPop.style.display !== "none") {
      atPop.style.display = "none";
      return;
    }
    const mb = document.getElementById("mobile-drawer-backdrop");
    if (mb && mb.style.display && mb.style.display !== "none" && typeof window.closeAllMobileSidebars === "function") {
      window.closeAllMobileSidebars();
      return;
    }
    if (!window._fkGenerating) return;
    const now = Date.now();
    if (now - _lastEscTs <= 800) {
      _lastEscTs = 0;
      if (typeof window.stopGeneration === "function") window.stopGeneration();
      try { fetch("/stop_generation", { method: "POST", keepalive: true }); } catch (_e) {}
      if (typeof window.showStudioToast === "function") window.showStudioToast("Double-Esc kill-switch triggered — generation stopped.", "warn");
    } else {
      _lastEscTs = now;
    }
  });

  window.addEventListener("resize", function () {
    if (window.innerWidth > 960 && typeof window.closeAllMobileSidebars === "function") {
      const mb = document.getElementById("mobile-drawer-backdrop");
      if (mb && mb.style.display && mb.style.display !== "none") window.closeAllMobileSidebars();
    }
  });

  window.fkSafeJson = async function (res, fallbackObj) {
    const fb = fallbackObj !== undefined ? fallbackObj : { ok: false };
    try {
      const text = await res.text();
      if (!text || !text.trim()) {
        return Object.assign({}, fb, { ok: Boolean(res && res.ok), status: res ? res.status : 0, error: res && res.ok ? "" : ("Empty HTTP " + (res ? res.status : 0) + " response") });
      }
      const parsed = JSON.parse(text);
      if (parsed && typeof parsed === "object" && !res.ok && parsed.ok === undefined) {
        parsed.ok = false;
        parsed.error = parsed.error || parsed.detail || ("HTTP " + res.status);
      }
      return parsed;
    } catch (_e) {
      return Object.assign({}, fb, { ok: false, status: res ? res.status : 0, error: "Server returned non-JSON response (HTTP " + (res ? res.status : 0) + ")" });
    }
  };

  const LOADER_STYLES = [
    { id: "beacon_bar", label: "Horizon Beam", desc: "Smooth sweeping glow bar" },
    { id: "orbital_ring", label: "Orbital Ring", desc: "Adaptive progress ring" },
    { id: "pulse_dots", label: "Harmonic Dots", desc: "Three staggered dots" },
    { id: "waveform", label: "Signal Equalizer", desc: "Oscillating audio bars" },
    { id: "matrix_grid", label: "Telemetry Matrix", desc: "3x3 staggered dot grid" },
    { id: "prism_shimmer", label: "Editorial Shimmer", desc: "Sleek content lines" },
  ];

  function _validLoaderId(id) {
    const s = String(id || "").trim().toLowerCase();
    return LOADER_STYLES.some(function (x) { return x.id === s; }) ? s : "beacon_bar";
  }

  function getActiveLoader() {
    const cfg = window.workspaceConfig || {};
    let saved = cfg.loading_animation || "";
    if (!saved) {
      try { saved = localStorage.getItem("fk_loading_animation") || ""; } catch (_e) {}
    }
    return _validLoaderId(saved || "beacon_bar");
  }

  function renderLoaderHtml(styleId, compact) {
    const id = _validLoaderId(styleId || getActiveLoader());
    const cls = "fk-loader" + (compact ? " fk-loader-compact" : "");
    if (id === "orbital_ring") {
      return '<span class="' + cls + '" data-loader="' + id + '"><progress class="fk-spinner-progress" aria-label="Loading"></progress></span>';
    }
    if (id === "pulse_dots") {
      return '<span class="' + cls + '" data-loader="' + id + '" aria-hidden="true"><span class="fk-loader-dots"><span></span><span></span><span></span></span></span>';
    }
    if (id === "waveform") {
      return '<span class="' + cls + '" data-loader="' + id + '" aria-hidden="true"><span class="fk-loader-wave"><span></span><span></span><span></span><span></span><span></span></span></span>';
    }
    if (id === "matrix_grid") {
      return '<span class="' + cls + '" data-loader="' + id + '" aria-hidden="true"><span class="fk-loader-matrix"><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span></span></span>';
    }
    if (id === "prism_shimmer") {
      return '<span class="' + cls + '" data-loader="' + id + '" aria-hidden="true"><span class="fk-loader-shimmer"><span></span><span></span><span></span></span></span>';
    }
    return '<span class="' + cls + '" data-loader="beacon_bar" aria-hidden="true"><span class="fk-loader-beacon"></span></span>';
  }

  function applyLoaderPreference(styleId) {
    const active = _validLoaderId(styleId || getActiveLoader());
    if (document.body) document.body.setAttribute("data-loader-style", active);
    document.querySelectorAll(".fk-live-loader-slot").forEach(function (el) {
      const compact = el.getAttribute("data-compact") === "1";
      el.innerHTML = renderLoaderHtml(active, compact);
    });
    document.querySelectorAll(".fk-loader-tile").forEach(function (btn) {
      const on = btn.getAttribute("data-loader-id") === active;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function renderLoaderPicker(containerId) {
    const host = document.getElementById(containerId || "fk-loader-picker-grid");
    if (!host) return;
    const active = getActiveLoader();
    host.innerHTML = LOADER_STYLES.map(function (st) {
      const on = st.id === active;
      return '<button type="button" class="fk-loader-tile' + (on ? " active" : "") + '" data-loader-id="' + _esc(st.id) + '" aria-pressed="' + (on ? "true" : "false") + '" onclick="window.FieldkitLoaders.select(\'' + _esc(st.id) + '\')">'
        + '<span class="fk-loader-tile-stage">' + renderLoaderHtml(st.id, false) + '</span>'
        + '<span class="fk-loader-tile-name">' + _esc(st.label) + '</span>'
        + '<span class="fk-loader-tile-desc">' + _esc(st.desc) + '</span>'
        + '</button>';
    }).join("");
  }

  async function selectLoader(styleId) {
    const active = _validLoaderId(styleId);
    window.workspaceConfig = window.workspaceConfig || {};
    window.workspaceConfig.loading_animation = active;
    try { localStorage.setItem("fk_loading_animation", active); } catch (_e) {}
    applyLoaderPreference(active);
    try {
      await fetch("/config/update", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ loading_animation: active }),
      });
    } catch (_e) {}
    const meta = LOADER_STYLES.find(function (x) { return x.id === active; });
    if (typeof window.showToast === "function") {
      window.showToast("Loading animation set to " + (meta ? meta.label : active));
    }
  }

  window.FieldkitLoaders = {
    ANIMATIONS: LOADER_STYLES,
    getActive: getActiveLoader,
    render: renderLoaderHtml,
    applyAll: applyLoaderPreference,
    renderPicker: renderLoaderPicker,
    select: selectLoader,
  };

  window.FieldkitChatCore = {
    scheduleRafRender: scheduleRafRender,
    estimateTokens: estimateTokens,
    buildContextHeadroomSvg: buildContextHeadroomSvg,
    buildReplySwipeBar: buildReplySwipeBar,
    stepSwipe: stepSwipe,
    buildTriggeredLorePills: buildTriggeredLorePills,
    enqueueMessage: enqueueMessage,
    drainNextMessage: drainNextMessage,
    queueSize: queueSize,
    windowedSlice: windowedSlice,
    triggerCrush: triggerCrush,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", function () {
      applyLoaderPreference();
      renderLoaderPicker("fk-loader-picker-grid");
    });
  } else {
    applyLoaderPreference();
    renderLoaderPicker("fk-loader-picker-grid");
  }
})();

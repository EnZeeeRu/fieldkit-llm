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
      try { fetch("/stop", { method: "POST" }); } catch (_e) {}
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
})();

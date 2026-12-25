/* fieldkit/ui/telegram.js — Separated Telegram Mirror (+ Fork to Web Chat), Live Status, Guided 3-Step Setup & Stickers (v7.15 Lamppost) */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  window.activeTgMirrorSession = "";
  window.tgStickersConfig = { enabled: true, cooldown_turns: 3, stickers: [] };

  function _esc(s) {
    return typeof escapeHtml === "function"
      ? escapeHtml(String(s == null ? "" : s))
      : String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  window.filterWebSessionsOnly = function (sessions) {
    return (sessions || []).filter(s => !String(s.id || "").startsWith("telegram_") && !String(s.id || "").startsWith("bsky_"));
  };

  window.filterTelegramSessionsOnly = function (sessions) {
    return (sessions || []).filter(s => String(s.id || "").startsWith("telegram_"));
  };

  window.renderTelegramMirror = async function (selectSid, forceFresh) {
    const listEl = document.getElementById("tg-mirror-list");
    const feedEl = document.getElementById("tg-mirror-feed");
    const hdrEl = document.getElementById("tg-mirror-title");
    const statusPill = document.getElementById("tg-mirror-status-pill");
    if (!listEl || !feedEl) return;

    let latestStatus = null;
    if (forceFresh || !Array.isArray(window.latestAllSessions) || !window.latestAllSessions.length) {
      try {
        const sr = await fetch("/status");
        latestStatus = await _safeJson(sr);
        if (latestStatus && Array.isArray(latestStatus.sessions)) {
          window.latestAllSessions = latestStatus.sessions;
        }
      } catch (e) {}
    }

    if (statusPill) {
      const cfg = (latestStatus && latestStatus.config) || window.workspaceConfig || {};
      const hasTok = Boolean(cfg.telegram_bot_token || (latestStatus && latestStatus.telegram_active));
      const isLive = Boolean((latestStatus && latestStatus.telegram_active) || cfg.telegram_enabled);
      statusPill.innerText = isLive ? "🟢 Bot Connected" : (hasTok ? "🟡 Bot Configured (Paused)" : "⚪ Bot Not Linked");
      statusPill.style.borderColor = isLive ? "#10b981" : (hasTok ? "#f59e0b" : "var(--border)");
      statusPill.style.color = isLive ? "#a7f3d0" : (hasTok ? "#fde68a" : "#9ca3af");
    }

    const allSessions = window.latestAllSessions || [];
    const tgSessions = window.filterTelegramSessionsOnly(allSessions);
    if (!tgSessions.length) {
      listEl.innerHTML = '<div style="font-size:0.78rem;color:#9ca3af;padding:8px;">No Telegram threads yet.<br>Link your bot in <b>⚙️ Bot &amp; Stickers Setup</b> and message <code>/start</code> on your phone!</div>';
      feedEl.innerHTML = `<div class="avs-welcome-stage">
        <h3 style="margin-bottom:6px;">✈️ Telegram Mirror (Read-Only)</h3>
        <p style="font-size:0.82rem;color:#cbd5e1;margin:0 0 12px 0;">Telegram bot conversations stay neatly separated from your desktop chats. Pair your bot in 3 clicks, send voice notes or photos from your phone, or receive packed Coding Agent <code>.zip</code> builds straight in Telegram.</p>
        <div style="display:flex;gap:8px;flex-wrap:wrap;justify-content:center;">
          <button class="small-btn" onclick="openStudioModal('tab-integrations')">🔌 Open Guided Telegram Setup</button>
          <button class="secondary small-btn" onclick="renderTelegramMirror('', true)">🔄 Refresh Threads</button>
        </div>
      </div>`;
      return;
    }

    const active = selectSid || (tgSessions.some(s => s.id === window.activeTgMirrorSession) ? window.activeTgMirrorSession : tgSessions[0].id);
    window.activeTgMirrorSession = active;
    listEl.innerHTML = tgSessions.map(s => `
      <button class="cloud-root-btn ${s.id === active ? "active" : ""}" onclick="renderTelegramMirror('${_esc(s.id)}', false)">
        <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">✈️ ${_esc((s.title || s.id).replace(/^📱\s*/, ""))}</span>
      </button>`).join("");

    const activeObj = tgSessions.find(s => s.id === active) || tgSessions[0];
    if (hdrEl) hdrEl.innerText = `✈️ ${activeObj.title || activeObj.id} (Read-Only Mirror)`;

    feedEl.innerHTML = '<div style="color:#9ca3af;padding:12px;">⏳ Loading Telegram conversation...</div>';
    try {
      const res = await fetch(`/session/${encodeURIComponent(active)}`);
      const data = await _safeJson(res);
      const msgs = data.messages || [];
      feedEl.innerHTML = msgs.map(m => {
        const isU = m.role === "user";
        const tr = m.thought_trace || null;
        const imgHtml = (tr && tr.image_url) ? `<br><img src="${_esc(tr.image_url)}" class="chat-img">` : "";
        const audHtml = (tr && tr.audio_url) ? `<br><audio src="${_esc(tr.audio_url)}" controls style="width:100%;max-width:340px;margin-top:6px;"></audio>` : "";
        const bodyHtml = typeof renderMarkdownAndArtifacts === "function" ? renderMarkdownAndArtifacts(m.content || "") : _esc(m.content || "");
        return `
          <div class="msg-row ${isU ? "user-row" : "assistant-row"}" style="margin-bottom:10px;">
            <div class="msg ${isU ? "user" : "assistant"}">
              <div class="msg-reply-text">${bodyHtml}</div>${imgHtml}${audHtml}
            </div>
          </div>`;
      }).join("") || '<div style="color:#9ca3af;padding:12px;">No messages in this thread yet.</div>';
      feedEl.scrollTop = feedEl.scrollHeight;
    } catch (e) {
      feedEl.innerHTML = `<div class="issue-alert">Could not load Telegram thread: ${_esc(String(e))}</div>`;
    }
  };

  window.forkActiveTelegramChat = async function () {
    const sid = window.activeTgMirrorSession;
    if (!sid) return alert("Select a Telegram thread first.");
    try {
      const res = await fetch("/api/telegram/fork_session", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sid }),
      });
      const d = await _safeJson(res);
      if (d && d.ok && d.session_id) {
        if (typeof window.switchMainView === "function") window.switchMainView("chat");
        if (typeof loadSession === "function") await loadSession(d.session_id);
        if (typeof refreshStatus === "function") await refreshStatus();
      } else {
        alert((d && d.error) || "Could not fork Telegram chat.");
      }
    } catch (e) {
      alert("Fork failed: " + e);
    }
  };

  window.testTelegramBotToken = async function () {
    const tok = ((document.getElementById("cfg-tg-token") || {}).value || "").trim();
    const box = document.getElementById("tg-wizard-status");
    if (box) { box.style.display = "block"; box.innerText = "⏳ Testing connection with Telegram getMe..."; }
    try {
      const res = await fetch("/api/telegram/test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ bot_token: tok }),
      });
      const d = await _safeJson(res);
      if (box) {
        box.innerHTML = d.ok
          ? `✅ <b style="color:#a7f3d0;">${_esc(d.message)}</b> — Now click <b>🎯 Detect My Chat ID</b> or save settings!`
          : `⚠️ <span style="color:#fca5a5;">${_esc(d.error || "Token check failed")}</span>`;
      }
    } catch (e) {
      if (box) box.innerText = "❌ " + e;
    }
  };

  window.detectTelegramChatId = async function () {
    const tok = ((document.getElementById("cfg-tg-token") || {}).value || "").trim();
    const box = document.getElementById("tg-wizard-status");
    if (box) { box.style.display = "block"; box.innerText = "🎯 Listening! Open Telegram and send /start to your bot now..."; }
    try {
      const res = await fetch("/api/telegram/detect_id", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ bot_token: tok }),
      });
      const d = await _safeJson(res);
      if (d.chat_id) {
        const inp = document.getElementById("cfg-tg-chatid");
        if (inp) inp.value = d.chat_id;
        if (box) box.innerHTML = `✅ <b style="color:#a7f3d0;">Detected Chat ID: ${_esc(d.chat_id)}!</b> Filled automatically — hit Save Integration Settings to lock your bot to you.`;
        return;
      }
    } catch (e) {
      if (box) box.innerText = "❌ " + e;
      return;
    }
    let tries = 0;
    const poller = setInterval(async () => {
      tries++;
      if (tries > 25) { clearInterval(poller); return; }
      try {
        const sr = await fetch("/status");
        const sd = await _safeJson(sr);
        if (sd.telegram_detected_chat_id) {
          clearInterval(poller);
          const inp = document.getElementById("cfg-tg-chatid");
          if (inp) inp.value = sd.telegram_detected_chat_id;
          if (box) box.innerHTML = `✅ <b style="color:#a7f3d0;">Paired Chat ID: ${_esc(sd.telegram_detected_chat_id)}!</b> Click Save to lock bot to only you.`;
        }
      } catch (e) {}
    }, 2000);
  };

  window.loadTelegramStickersUI = async function () {
    try {
      const res = await fetch("/api/telegram/stickers");
      const d = await _safeJson(res);
      if (d.ok && d.config) {
        window.tgStickersConfig = d.config;
        const en = document.getElementById("cfg-tg-stickers-enabled");
        const cd = document.getElementById("cfg-tg-sticker-cooldown");
        if (en) en.checked = d.config.enabled !== false;
        if (cd) cd.value = String(d.config.cooldown_turns ?? 3);
        renderStickerRows();
      }
    } catch (e) {}
  };

  function renderStickerRows() {
    const list = document.getElementById("tg-stickers-list");
    if (!list) return;
    const items = (window.tgStickersConfig.stickers || []);
    if (!items.length) {
      list.innerHTML = '<div style="font-size:0.74rem;color:#9ca3af;">No stickers configured yet. Paste a <code>t.me/addstickers/PackName</code> link above or send <code>/addsticker smug</code> to your bot!</div>';
      return;
    }
    list.innerHTML = items.map((s, idx) => `
      <div class="item-row" style="gap:6px;">
        <input type="checkbox" ${s.enabled !== false ? "checked" : ""} onchange="tgStickersConfig.stickers[${idx}].enabled=this.checked; saveTelegramStickersUI()">
        <span style="font-size:1rem;">${_esc(s.emoji || "✨")}</span>
        <input value="${_esc(s.mood || "")}" placeholder="mood (e.g. smug)" style="width:115px;padding:3px 6px;font-size:0.74rem;" onchange="tgStickersConfig.stickers[${idx}].mood=this.value; saveTelegramStickersUI()">
        <span style="flex:1;font-family:monospace;font-size:0.68rem;color:#9ca3af;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${_esc(s.pack || "custom")} · ${_esc((s.file_id || "").slice(0, 14))}…</span>
        <span class="del-btn" onclick="tgStickersConfig.stickers.splice(${idx},1); saveTelegramStickersUI()">✖</span>
      </div>`).join("");
  }

  window.saveTelegramStickersUI = async function () {
    try {
      const en = document.getElementById("cfg-tg-stickers-enabled");
      const cd = document.getElementById("cfg-tg-sticker-cooldown");
      window.tgStickersConfig.enabled = en ? en.checked : true;
      window.tgStickersConfig.cooldown_turns = cd ? parseInt(cd.value, 10) : 3;
      const res = await fetch("/api/telegram/stickers/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(window.tgStickersConfig),
      });
      const d = await _safeJson(res);
      if (d.ok && d.config) { window.tgStickersConfig = d.config; renderStickerRows(); }
    } catch (e) {}
  };

  window.importTelegramStickerPack = async function () {
    const pack = ((document.getElementById("tg-sticker-pack-input") || {}).value || "").trim();
    const tok = ((document.getElementById("cfg-tg-token") || {}).value || "").trim();
    const box = document.getElementById("tg-wizard-status");
    if (!pack) return alert("Paste a Telegram sticker pack link (t.me/addstickers/...) or pack name first!");
    if (box) { box.style.display = "block"; box.innerText = `⏳ Importing sticker pack '${pack}' from Telegram...`; }
    try {
      const res = await fetch("/api/telegram/stickers/import_pack", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pack, bot_token: tok }),
      });
      const d = await _safeJson(res);
      if (d.ok) {
        window.tgStickersConfig = d.config;
        renderStickerRows();
        if (box) box.innerHTML = `✅ <b style="color:#a7f3d0;">${_esc(d.message)}</b>`;
      } else if (box) {
        box.innerHTML = `⚠️ <span style="color:#fca5a5;">${_esc(d.error || "Import failed")}</span>`;
      }
    } catch (e) {
      if (box) box.innerText = "❌ " + e;
    }
  };

  window.armTelegramStickerCapture = async function () {
    const mood = prompt("Enter the mood/emotion tag for the next sticker you send to your bot (e.g. smug, laugh, facepalm, hype):", "smug");
    if (!mood || !mood.trim()) return;
    try {
      await fetch("/api/telegram/stickers/capture_mode", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mood: mood.trim() }),
      });
      alert(`🎯 Armed! Open Telegram and send any sticker to your bot — it will automatically save under '${mood.trim()}'.`);
    } catch (e) {
      alert("Error: " + e);
    }
  };

  window.showQuickTip = function (title, text) {
    if (typeof upsertPersistentToast === "function") {
      upsertPersistentToast("quick_tip", "toast-working", `💡 ${_esc(title)}`, `${_esc(text)} <i>(Click ✖ to dismiss)</i>`, false);
    }
  };
})();

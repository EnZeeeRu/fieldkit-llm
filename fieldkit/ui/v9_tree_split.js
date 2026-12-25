/* fieldkit/ui/v9_tree_split.js — Branching Conversation Tree, Inline Edit, Split-Chat Diff & RPC Viewer */
(function () {
  "use strict";


  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  const _esc = function (v) { return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v); };

  window.refreshBranchTreeUI = async function (sessionId) {
    const sid = sessionId || window.currentSessionId || "session_main";
    const bar = document.getElementById("avs-branch-bar");
    const sel = document.getElementById("avs-branch-select");
    const info = document.getElementById("avs-branch-info");
    try {
      const r = await fetch("/api/chat/tree/" + encodeURIComponent(sid));
      const d = await _safeJson(r);
      const branches = d.branches || [];
      if (bar) bar.style.display = branches.length > 1 ? "flex" : "none";
      if (sel) {
        sel.innerHTML = branches.map(function (b) {
          return "<option value='" + _esc(b.branch_id) + "'>" + _esc(b.label || b.branch_id) + "</option>";
        }).join("");
      }
      if (info) info.innerText = branches.length + " branch(es)";
    } catch (_) {}
  };

  window.loadBranchTimelineUI = async function (sessionId, branchId) {
    if (!sessionId || !branchId) return;
    try {
      const r = await fetch("/api/chat/tree/" + encodeURIComponent(sessionId) + "/branch/" + encodeURIComponent(branchId));
      const d = await _safeJson(r);
      const box = document.getElementById("chat-box");
      if (!box || !Array.isArray(d.messages)) return;
      box.innerHTML = "";
      d.messages.forEach(function (m) {
        if (typeof window.appendBubble === "function") {
          window.appendBubble(m.role, m.content, null, null, m.id, m.thought_trace || null);
        }
      });
    } catch (_) {}
  };

  window.editSingleChatMessageUI = async function (messageId, newContent) {
    const r = await fetch("/chat/message/update", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message_id: Number(messageId), content: String(newContent || "") }),
    });
    return await _safeJson(r);
  };

  window.openSplitChatModal = function () {
    const m = document.getElementById("avs-split-eval-modal");
    if (m) m.style.display = "flex";
  };

  window.closeSplitChatModal = function () {
    const m = document.getElementById("avs-split-eval-modal");
    if (m) m.style.display = "none";
  };

  window.toggleSplitCustomFields = function () {
    ["left", "right"].forEach(function (side) {
      const sel = document.getElementById("avs-split-" + side + "-preset");
      const box = document.getElementById("avs-split-" + side + "-custom");
      if (sel && box) box.style.display = sel.value === "custom" ? "flex" : "none";
    });
  };

  function _readSplitSide(side) {
    const sel = document.getElementById("avs-split-" + side + "-preset");
    if (!sel || sel.value !== "custom") return { preset: "local_gguf" };
    return {
      preset: "custom",
      label: document.getElementById("avs-split-" + side + "-label") ? document.getElementById("avs-split-" + side + "-label").value.trim() : side,
      provider: document.getElementById("avs-split-" + side + "-provider") ? document.getElementById("avs-split-" + side + "-provider").value.trim() : "openai",
      base_url: document.getElementById("avs-split-" + side + "-url") ? document.getElementById("avs-split-" + side + "-url").value.trim() : "",
      model: document.getElementById("avs-split-" + side + "-model") ? document.getElementById("avs-split-" + side + "-model").value.trim() : "",
      api_key: document.getElementById("avs-split-" + side + "-key") ? document.getElementById("avs-split-" + side + "-key").value.trim() : "",
    };
  }

  window.runSplitChatCompareUI = async function () {
    const out = document.getElementById("avs-split-results");
    const promptTxt = document.getElementById("avs-split-prompt") ? document.getElementById("avs-split-prompt").value.trim() : "";
    if (!promptTxt) return;
    if (out) { out.style.display = "block"; out.innerHTML = "⏳ Running concurrent side-by-side evaluation..."; }
    try {
      const r = await fetch("/api/chat/split_eval", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          session_id: window.currentSessionId || "session_main",
          prompt: promptTxt,
          system_prompt: document.getElementById("avs-split-system") ? document.getElementById("avs-split-system").value.trim() : "",
          save_branches: document.getElementById("avs-split-save-branches") ? document.getElementById("avs-split-save-branches").checked : true,
          left: _readSplitSide("left"),
          right: _readSplitSide("right"),
        }),
      });
      const d = await _safeJson(r);
      if (!out) return;
      if (!d.ok) {
        out.innerHTML = "<span class='avs-pill-red'>⚠️ " + _esc(d.error || "Split compare failed") + "</span>";
        return;
      }
      const L = d.left || {};
      const R = d.right || {};
      const btnL = L.branch_id ? "<div style='margin-top:8px;'><button class='secondary small-btn' onclick=\"continueFromSplitBranchUI('" + _esc(L.branch_id) + "')\">⑂ Continue from Left Branch</button></div>" : "";
      const btnR = R.branch_id ? "<div style='margin-top:8px;'><button class='secondary small-btn' onclick=\"continueFromSplitBranchUI('" + _esc(R.branch_id) + "')\">⑂ Continue from Right Branch</button></div>" : "";
      out.innerHTML = "<div class='form-grid'>"
        + "<div class='avs-v9-card'><b>" + _esc(L.label || "Left") + "</b> <span class='avs-pill-green'>" + _esc(L.tokens_per_sec || 0) + " tok/s · " + _esc(L.latency_ms || 0) + "ms</span><div style='margin-top:6px;white-space:pre-wrap;font-size:0.76rem;'>" + _esc(L.reply || L.error || "") + "</div>" + btnL + "</div>"
        + "<div class='avs-v9-card'><b>" + _esc(R.label || "Right") + "</b> <span class='avs-pill-green'>" + _esc(R.tokens_per_sec || 0) + " tok/s · " + _esc(R.latency_ms || 0) + "ms</span><div style='margin-top:6px;white-space:pre-wrap;font-size:0.76rem;'>" + _esc(R.reply || R.error || "") + "</div>" + btnR + "</div>"
        + "</div>";
      window.refreshBranchTreeUI(window.currentSessionId);
    } catch (e) {
      if (out) out.innerHTML = "<span class='avs-pill-red'>❌ " + _esc(e) + "</span>";
    }
  };

  window.inspectRpcContractsUI = async function () {
    const pre = document.getElementById("avs-rpc-contracts-preview");
    if (!pre) return;
    pre.style.display = "block";
    pre.textContent = "Loading /api/rpc/contracts...";
    try {
      const r = await fetch("/api/rpc/contracts");
      const d = await _safeJson(r);
      const localCount = window.AVS_RPC_CONTRACTS ? Object.keys(window.AVS_RPC_CONTRACTS.methods || {}).length : 0;
      pre.textContent = "Schema v" + (d.schema_version || "1.0.0")
        + " | Server RPCs: " + Object.keys(d.methods || {}).length
        + " | Client AVS_RPC_CONTRACTS: " + localCount
        + " | Error Codes: " + Object.keys(d.error_codes || {}).length;
    } catch (e) {
      pre.textContent = "Failed to load RPC contracts: " + e;
    }
  };

  window.refreshChatTreeState = async function (sessionId) {
    return window.refreshBranchTreeUI(sessionId);
  };

  window.forkFromMessageUI = async function (messageId, role) {
    const sid = window.currentSessionId || "session_main";
    if (!messageId) return;
    const label = window.prompt("New branch label (optional):", "Branch from #" + messageId);
    if (label === null) return;
    try {
      const r = await fetch("/api/chat/tree/" + encodeURIComponent(sid) + "/fork", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fork_from_message_id: Number(messageId), label: String(label || "").trim(), role: role || "" }),
      });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("⑂ Created branch " + (d.branch_id || "")) : ("⚠️ " + (d.error || "Fork failed")));
      }
      await window.refreshBranchTreeUI(sid);
      if (d.ok && d.branch_id) await window.loadBranchTimelineUI(sid, d.branch_id);
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Fork error: " + e);
    }
  };

  window.switchSiblingTurnUI = async function (targetMessageId) {
    const sid = window.currentSessionId || "session_main";
    if (!targetMessageId) return;
    try {
      const r = await fetch("/api/chat/tree/" + encodeURIComponent(sid));
      const d = await _safeJson(r);
      const branches = d.branches || [];
      const hit = branches.find(function (b) {
        return Number(b.head_message_id) === Number(targetMessageId) || (Array.isArray(b.message_ids) && b.message_ids.indexOf(Number(targetMessageId)) >= 0);
      });
      if (hit && hit.branch_id) {
        const sel = document.getElementById("avs-branch-select");
        if (sel) sel.value = hit.branch_id;
        await window.loadBranchTimelineUI(sid, hit.branch_id);
      }
    } catch (_) {}
  };

  window.inlineEditMessageUI = async function (messageId, rawText, containerEl) {
    if (!messageId) return;
    const updated = window.prompt("Edit this single message in SQLite (later turns stay intact):", String(rawText || ""));
    if (updated === null || updated === rawText) return;
    try {
      const d = await window.editSingleChatMessageUI(messageId, updated);
      if (d && d.ok) {
        if (containerEl) {
          const bodyEl = containerEl.querySelector(".msg-text, .markdown-body");
          if (bodyEl) bodyEl.innerText = updated;
        }
        if (typeof window.showToast === "function") window.showToast("📝 Updated message #" + messageId + " in-place.");
        if (typeof window.loadSession === "function" && window.currentSessionId) window.loadSession(window.currentSessionId);
      } else if (typeof window.showToast === "function") {
        window.showToast("⚠️ " + ((d && d.error) || "Inline edit failed"));
      }
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Inline edit error: " + e);
    }
  };

  window.continueFromSplitBranchUI = async function (branchId) {
    if (!branchId) return;
    window.closeSplitChatModal();
    await window.loadBranchTimelineUI(branchId);
    if (typeof window.showToast === "function") window.showToast("⑂ Switched chat timeline to branch: " + branchId);
  };
})();

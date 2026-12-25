/* fieldkit/ui/v9_workspace_mcp.js — Workspaces RAG, Bundled Presets & MCP 2026-07-28 Client Bridge */
(function () {
  "use strict";


  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  const _esc = function (v) { return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v); };
  let _lastStdioGatePayload = null;

  window.refreshWorkspacesUI = async function () {
    try {
      const r = await fetch("/api/workspaces");
      const d = await _safeJson(r);
      const wsList = d.workspaces || [];
      const active = d.active_workspace || "default";
      ["quick-workspace-select", "avs-ws-target-select", "avs-preset-workspace"].forEach(function (selId) {
        const sel = document.getElementById(selId);
        if (!sel) return;
        sel.innerHTML = wsList.map(function (w) {
          const wid = _esc(w.workspace_id);
          const lbl = _esc((selId === "quick-workspace-select" ? "🗂️ " : "") + (w.name || w.workspace_id));
          return "<option value='" + wid + "'" + (w.workspace_id === active ? " selected" : "") + ">" + lbl + "</option>";
        }).join("");
      });
      const listEl = document.getElementById("avs-ws-list");
      if (listEl) {
        listEl.innerHTML = wsList.map(function (w) {
          const wid = _esc(w.workspace_id);
          const isAct = w.workspace_id === active;
          return "<div class='avs-v9-card' style='padding:7px 9px;display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;'>"
            + "<div><b>" + _esc(w.name || w.workspace_id) + "</b> <code>" + wid + "</code> <span style='font-size:0.7rem;color:#94a3b8;'>(" + (w.doc_count || 0) + " docs · " + (w.chunk_count || 0) + " chunks)</span></div>"
            + "<div style='display:flex;gap:5px;'>"
            + (isAct ? "<span class='avs-pill-green'>Active</span>" : "<button class='secondary small-btn' onclick=\"switchActiveWorkspaceUI('" + wid + "')\">Switch</button>")
            + (w.workspace_id !== "default" ? "<button class='secondary small-btn' onclick=\"deleteWorkspaceUI('" + wid + "')\">🗑️</button>" : "")
            + "</div></div>";
        }).join("");
      }
    } catch (_) {}
  };

  window.switchActiveWorkspaceUI = async function (wid) {
    if (!wid) return;
    await fetch("/config/update", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ active_workspace: wid }),
    });
    if (window.workspaceConfig) window.workspaceConfig.active_workspace = wid;
    if (typeof window.showToast === "function") window.showToast("🗂️ Active workspace -> " + wid);
    window.refreshWorkspacesUI();
  };

  window.createWorkspaceUI = async function () {
    const wid = document.getElementById("avs-ws-new-id") ? document.getElementById("avs-ws-new-id").value.trim() : "";
    const name = document.getElementById("avs-ws-new-name") ? document.getElementById("avs-ws-new-name").value.trim() : "";
    const desc = document.getElementById("avs-ws-new-desc") ? document.getElementById("avs-ws-new-desc").value.trim() : "";
    const r = await fetch("/api/workspaces/create", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ workspace_id: wid, name: name, description: desc }),
    });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") window.showToast(d.ok ? ("✅ Created workspace " + d.workspace_id) : ("⚠️ " + (d.error || "Failed")));
    window.refreshWorkspacesUI();
  };

  window.deleteWorkspaceUI = async function (wid) {
    if (!wid) return;
    await fetch("/api/workspaces/" + encodeURIComponent(wid), { method: "DELETE" });
    window.refreshWorkspacesUI();
  };

  window.ingestWorkspaceDocUI = async function () {
    const wid = document.getElementById("avs-ws-target-select") ? document.getElementById("avs-ws-target-select").value : "default";
    const docName = document.getElementById("avs-ws-doc-name") ? document.getElementById("avs-ws-doc-name").value.trim() : "note.md";
    const content = document.getElementById("avs-ws-doc-content") ? document.getElementById("avs-ws-doc-content").value : "";
    const r = await fetch("/api/workspaces/" + encodeURIComponent(wid) + "/ingest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ doc_name: docName, content: content }),
    });
    const d = await _safeJson(r);
    const out = document.getElementById("avs-ws-rag-output");
    if (out) {
      out.style.display = "block";
      out.innerHTML = d.ok ? ("<span class='avs-pill-green'>✅ Indexed " + d.chunk_count + " chunk(s) into " + _esc(wid) + "</span>") : ("<span class='avs-pill-red'>⚠️ " + _esc(d.error) + "</span>");
    }
    window.refreshWorkspacesUI();
  };

  window.queryWorkspaceRagUI = async function () {
    const wid = document.getElementById("avs-ws-target-select") ? document.getElementById("avs-ws-target-select").value : "default";
    const query = document.getElementById("avs-ws-query-input") ? document.getElementById("avs-ws-query-input").value.trim() : "";
    const r = await fetch("/api/workspaces/" + encodeURIComponent(wid) + "/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: query, top_k: 5 }),
    });
    const d = await _safeJson(r);
    const out = document.getElementById("avs-ws-rag-output");
    if (!out) return;
    out.style.display = "block";
    const hits = d.results || [];
    if (!hits.length) {
      out.innerHTML = "<span class='avs-pill-amber'>0 matches in workspace " + _esc(wid) + "</span>";
      return;
    }
    out.innerHTML = hits.map(function (h) {
      return "<div class='avs-v9-card' style='padding:5px 8px;margin-top:4px;'><b>" + _esc(h.doc_name) + " #" + h.chunk_index + "</b> (score " + h.score + ")<div style='color:#cbd5e1;'>" + _esc(String(h.content || "").slice(0, 220)) + "</div></div>";
    }).join("");
  };

  /* Bundled Model Presets */
  window.refreshModelPresetsUI = async function () {
    try {
      const r = await fetch("/api/presets");
      const d = await _safeJson(r);
      const listEl = document.getElementById("avs-presets-list");
      if (!listEl) return;
      const items = d.presets || [];
      if (!items.length) {
        listEl.innerHTML = "<div style='font-size:0.72rem;color:#94a3b8;'>No saved model presets yet.</div>";
        return;
      }
      listEl.innerHTML = items.map(function (p) {
        const pid = _esc(p.id);
        return "<div class='avs-v9-card' style='padding:7px 9px;display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;'>"
          + "<div><b>" + _esc(p.name || p.id) + "</b> <span style='font-size:0.7rem;color:#94a3b8;'>ws:" + _esc(p.workspace_id || "default") + " · " + _esc(p.workspace_mode || "assistant") + "</span></div>"
          + "<div style='display:flex;gap:5px;'>"
          + "<button class='small-btn' onclick=\"applyModelPresetUI('" + pid + "')\">⚡ Apply</button>"
          + "<button class='secondary small-btn' onclick=\"exportModelPresetUI('" + pid + "')\">📤 Export</button>"
          + "<button class='secondary small-btn' onclick=\"deleteModelPresetUI('" + pid + "')\">🗑️</button>"
          + "</div></div>";
      }).join("");
    } catch (_) {}
  };

  window.saveModelPresetUI = async function () {
    const payload = {
      name: document.getElementById("avs-preset-name") ? document.getElementById("avs-preset-name").value.trim() : "",
      workspace_id: document.getElementById("avs-preset-workspace") ? document.getElementById("avs-preset-workspace").value : "default",
      workspace_mode: document.getElementById("avs-preset-mode") ? document.getElementById("avs-preset-mode").value : "assistant",
      temperature: Number(document.getElementById("avs-preset-temp") ? document.getElementById("avs-preset-temp").value : 0.72),
      max_tokens: Number(document.getElementById("avs-preset-maxtok") ? document.getElementById("avs-preset-maxtok").value : 1024),
      n_ctx: Number(document.getElementById("avs-preset-ctx") ? document.getElementById("avs-preset-ctx").value : 4096),
      allowed_tools: document.getElementById("avs-preset-tools") ? document.getElementById("avs-preset-tools").value : "",
      system_prompt: document.getElementById("avs-preset-sysprompt") ? document.getElementById("avs-preset-sysprompt").value : "",
    };
    const r = await fetch("/api/presets/save", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") window.showToast(d.ok ? ("💾 Saved preset " + d.preset_id) : ("⚠️ " + (d.error || "Save failed")));
    window.refreshModelPresetsUI();
  };

  window.applyModelPresetUI = async function (pid) {
    const r = await fetch("/api/presets/" + encodeURIComponent(pid) + "/apply", { method: "POST" });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") window.showToast(d.ok ? ("⚡ Applied preset " + pid) : ("⚠️ " + (d.error || "Failed")));
    if (typeof window.refreshStatus === "function") window.refreshStatus();
    window.refreshWorkspacesUI();
  };

  window.exportModelPresetUI = async function (pid) {
    const r = await fetch("/api/presets/" + encodeURIComponent(pid) + "/export");
    const d = await _safeJson(r);
    if (d.ok && d.json_text && navigator.clipboard) {
      await navigator.clipboard.writeText(d.json_text);
      if (typeof window.showToast === "function") window.showToast("📋 Secret-stripped preset JSON copied.");
    }
  };

  window.importModelPresetUI = async function () {
    const txt = document.getElementById("avs-preset-import-json") ? document.getElementById("avs-preset-import-json").value.trim() : "";
    const r = await fetch("/api/presets/import", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ json_text: txt }) });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") window.showToast(d.ok ? ("📥 Imported preset " + d.preset_id) : ("⚠️ " + (d.error || "Import failed")));
    window.refreshModelPresetsUI();
  };

  window.deleteModelPresetUI = async function (pid) {
    await fetch("/api/presets/" + encodeURIComponent(pid), { method: "DELETE" });
    window.refreshModelPresetsUI();
  };

  /* Hardened MCP 2026-07-28 Client Bridge */
  window.refreshMcpClientBridgeUI = async function () {
    if (typeof window.refreshMcpInboundStatusUI === 'function') window.refreshMcpInboundStatusUI();
    try {
      const r = await fetch("/api/mcp/status");
      const d = await _safeJson(r);
      const sList = document.getElementById("avs-mcp-servers-list");
      const tList = document.getElementById("avs-mcp-pinned-tools-list");
      const servers = d.servers || [];
      const tools = d.pinned_tools || [];
      if (sList) {
        sList.innerHTML = servers.length ? servers.map(function (s) {
          const sid = _esc(s.server_id || s.id);
          return "<div class='avs-v9-card' style='padding:6px 9px;display:flex;justify-content:space-between;align-items:center;gap:6px;'>"
            + "<div><b>" + sid + "</b> <span class='avs-pill-green'>" + _esc(s.transport || "http") + "</span></div>"
            + "<button class='secondary small-btn' onclick=\"discoverMcpToolsUI('" + sid + "')\">🔍 Discover</button></div>";
        }).join("") : "<div style='font-size:0.72rem;color:#94a3b8;'>No external MCP servers registered yet.</div>";
      }
      if (tList) {
        tList.innerHTML = tools.map(function (t) {
          const qn = _esc(t.qualified_name || t.name);
          return "<div class='avs-v9-card' style='padding:5px 8px;display:flex;justify-content:space-between;align-items:center;'>"
            + "<code>" + qn + "</code>"
            + "<button class='secondary small-btn' onclick=\"callMcpToolQuickUI('" + qn + "')\">▶ Call</button></div>";
        }).join("");
      }
    } catch (_) {}
  };

  window.discoverMcpToolsUI = async function (serverId) {
    const out = document.getElementById("avs-mcp-bridge-out");
    const r = await fetch("/api/mcp/servers/" + encodeURIComponent(serverId) + "/discover", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    const d = await _safeJson(r);
    if (out) { out.style.display = "block"; out.textContent = JSON.stringify(d, null, 2); }
    window.refreshMcpClientBridgeUI();
  };

  window.callMcpToolQuickUI = async function (qualifiedName) {
    const out = document.getElementById("avs-mcp-bridge-out");
    const r = await fetch("/api/mcp/tools/call", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ qualified_name: qualifiedName, arguments: {} }),
    });
    const d = await _safeJson(r);
    if (out) { out.style.display = "block"; out.textContent = JSON.stringify(d, null, 2); }
  };

  window.registerMcpHttpServerUI = async function () {
    const out = document.getElementById("avs-mcp-bridge-out");
    const payload = {
      server_id: document.getElementById("avs-mcp-http-id") ? document.getElementById("avs-mcp-http-id").value.trim() : "",
      url: document.getElementById("avs-mcp-http-url") ? document.getElementById("avs-mcp-http-url").value.trim() : "",
      bearer_token: document.getElementById("avs-mcp-http-token") ? document.getElementById("avs-mcp-http-token").value.trim() : "",
      allow_private_lan: document.getElementById("avs-mcp-http-lan") ? document.getElementById("avs-mcp-http-lan").checked : false,
    };
    const r = await fetch("/api/mcp/servers/http", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const d = await _safeJson(r);
    if (out) { out.style.display = "block"; out.textContent = JSON.stringify(d, null, 2); }
    window.refreshMcpClientBridgeUI();
  };

  window.inspectMcpStdioGateUI = async function () {
    const prev = document.getElementById("avs-mcp-stdio-gate-preview");
    const btn = document.getElementById("avs-mcp-stdio-approve-btn");
    const payload = {
      server_id: document.getElementById("avs-mcp-stdio-id") ? document.getElementById("avs-mcp-stdio-id").value.trim() : "",
      command: document.getElementById("avs-mcp-stdio-cmd") ? document.getElementById("avs-mcp-stdio-cmd").value.trim() : "",
      args: (document.getElementById("avs-mcp-stdio-args") ? document.getElementById("avs-mcp-stdio-args").value.trim() : "").split(/\s+/).filter(Boolean),
    };
    const r = await fetch("/api/mcp/servers/stdio/inspect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    const d = await _safeJson(r);
    _lastStdioGatePayload = d.ok ? payload : null;
    if (btn) btn.disabled = !d.ok;
    if (prev) {
      prev.style.display = "block";
      prev.innerHTML = d.ok
        ? ("<span class='avs-pill-green'>✅ Gate Inspected</span> Binary: <code>" + _esc(d.resolved_binary || payload.command) + "</code>")
        : ("<span class='avs-pill-red'>⚠️ Blocked: " + _esc(d.error || "Invalid command") + "</span>");
    }
  };

  window.registerMcpStdioServerUI = async function () {
    if (!_lastStdioGatePayload) return;
    const out = document.getElementById("avs-mcp-bridge-out");
    const r = await fetch("/api/mcp/servers/stdio", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ approved: true }, _lastStdioGatePayload)),
    });
    const d = await _safeJson(r);
    if (out) { out.style.display = "block"; out.textContent = JSON.stringify(d, null, 2); }
    window.refreshMcpClientBridgeUI();
  };

  window.loadMcpAuditFramesUI = async function () {
    const out = document.getElementById("avs-mcp-bridge-out");
    const r = await fetch("/api/mcp/audit?limit=30");
    const d = await _safeJson(r);
    if (out) { out.style.display = "block"; out.textContent = JSON.stringify(d.frames || [], null, 2); }
  };

  window.generateMcpOauthPkceUI = async function () {
    const out = document.getElementById("avs-mcp-bridge-out");
    const r = await fetch("/api/mcp/oauth/pkce", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    const d = await _safeJson(r);
    if (out) { out.style.display = "block"; out.textContent = JSON.stringify(d, null, 2); }
  };

  function _renderMcpInboundCard(d) {
    const sel = document.getElementById("mcp-inb-scope-select");
    const chk = document.getElementById("mcp-inb-paused");
    const pill = document.getElementById("mcp-inb-status-pill");
    const line = document.getElementById("mcp-inb-tools-line");
    const tier = (d && d.scope_tier) || "read_only";
    const paused = Boolean(d && d.paused);
    const lblMap = { read_only: "Read-Only", workspace_write: "Workspace Write", full_operator: "Full Operator" };
    if (sel) sel.value = tier;
    if (chk) chk.checked = paused;
    if (pill) {
      pill.textContent = paused ? "Paused" : (lblMap[tier] || tier);
      pill.style.borderColor = paused ? "#f59e0b" : (tier === "full_operator" ? "#ef4444" : (tier === "workspace_write" ? "#38bdf8" : "#10b981"));
    }
    if (line) {
      const tools = Array.isArray(d && d.tools) ? d.tools : [];
      line.textContent = paused
        ? "Inbound /mcp is paused — external clients receive HTTP 503 until resumed."
        : (tools.length + " tool(s) exposed on " + ((d && d.endpoint) || (window.location.origin + "/mcp")));
    }
  }

  window.refreshMcpInboundStatusUI = async function () {
    try {
      const r = await fetch("/api/mcp/inbound/status");
      const d = await _safeJson(r);
      if (d && d.ok) _renderMcpInboundCard(d);
    } catch (_) {}
  };

  window.saveMcpInboundScopeUI = async function () {
    const sel = document.getElementById("mcp-inb-scope-select");
    const chk = document.getElementById("mcp-inb-paused");
    const payload = {
      scope_tier: sel ? sel.value : "read_only",
      paused: Boolean(chk && chk.checked),
    };
    try {
      const r = await fetch("/api/mcp/inbound/scope", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const d = await _safeJson(r);
      if (d && d.ok) {
        _renderMcpInboundCard(d);
        if (typeof window.showToast === "function") window.showToast("Updated inbound /mcp access policy.");
      } else if (typeof window.showToast === "function") {
        window.showToast("Could not update /mcp policy: " + ((d && d.error) || "Unknown error"));
      }
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("Failed to update /mcp policy: " + e);
    }
  };

  window.copyMcpClientSnippetUI = async function () {
    const tokEl = document.getElementById("cfg-mcp-token");
    const urlEl = document.getElementById("cfg-mcp-url");
    const tok = (tokEl && tokEl.value.trim()) || "<YOUR_MCP_AUTH_TOKEN>";
    const url = (urlEl && urlEl.value.trim()) || (window.location.origin + "/mcp");
    const cfg = { mcpServers: { fieldkit: { url: url, headers: { Authorization: "Bearer " + tok } } } };
    const text = JSON.stringify(cfg, null, 2);
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
        if (typeof window.showToast === "function") window.showToast("Copied MCP client JSON snippet.");
        return;
      }
    } catch (_) {}
    const out = document.getElementById("avs-mcp-bridge-out");
    if (out) { out.style.display = "block"; out.textContent = text; }
    if (typeof window.showToast === "function") window.showToast("Snippet displayed below (clipboard unavailable).");
  };
})();

/* fieldkit/ui/artifacts.js — Sandboxed Live Artifacts Side-Pane & File Action Undo Drawer (v11.1.0) */
(function () {
  "use strict";


  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  const _esc = function (v) { return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v); };
  let _activeLang = "html";
  let _activeCode = "";
  let _activeTitle = "Live Artifact";
  let _activeView = "preview";

  function _buildPreviewSrcdoc(code, lang) {
    const l = String(lang || "html").toLowerCase();
    if (l === "html" || l === "htm") return code;
    if (l === "svg" || l === "xml") {
      return "<!DOCTYPE html><html><body style='margin:0;background:#090b12;color:#e2e8f0;display:flex;align-items:center;justify-content:center;min-height:100vh;padding:16px;box-sizing:border-box;'>" + code + "</body></html>";
    }
    if (l === "mermaid") {
      return "<!DOCTYPE html><html><body style='margin:0;padding:16px;background:#090b12;color:#e2e8f0;font-family:ui-monospace,Consolas,monospace;'><div style='color:#38bdf8;font-weight:700;margin-bottom:8px;'>Mermaid Diagram Source (Offline Safe Preview)</div><pre style='white-space:pre-wrap;background:#111827;padding:12px;border-radius:8px;border:1px solid #334155;'>" + _esc(code) + "</pre></body></html>";
    }
    if (l === "markdown" || l === "md") {
      const rendered = _esc(code)
        .replace(/^### (.+)$/gm, "<h3 style='color:#c4b5fd;'>$1</h3>")
        .replace(/^## (.+)$/gm, "<h2 style='color:#a78bfa;'>$1</h2>")
        .replace(/^# (.+)$/gm, "<h1 style='color:#e9d5ff;'>$1</h1>")
        .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
        .replace(/`([^`\n]+)`/g, "<code style='background:#1e293b;padding:1px 5px;border-radius:4px;'>$1</code>")
        .replace(/\n/g, "<br>");
      return "<!DOCTYPE html><html><body style='margin:0;padding:18px;background:#0b0e17;color:#e2e8f0;font-family:system-ui,sans-serif;line-height:1.55;'>" + rendered + "</body></html>";
    }
    return "<!DOCTYPE html><html><body style='margin:0;padding:16px;background:#090b12;color:#a7f3d0;font-family:ui-monospace,Consolas,monospace;'><pre style='white-space:pre-wrap;'>" + _esc(code) + "</pre></body></html>";
  }

  function _syncArtifactModeUI() {
    const frame = document.getElementById("artifact-iframe");
    const rawPre = document.getElementById("artifact-raw-pre");
    const btnPrev = document.getElementById("artifact-tab-preview");
    const btnRaw = document.getElementById("artifact-tab-raw");
    const regBtn = document.getElementById("artifact-register-tool-btn");
    if (btnPrev) btnPrev.classList.toggle("active", _activeView === "preview");
    if (btnRaw) btnRaw.classList.toggle("active", _activeView === "raw");
    if (frame) frame.style.display = (_activeView === "preview") ? "block" : "none";
    if (rawPre) {
      rawPre.style.display = (_activeView === "raw") ? "block" : "none";
      rawPre.textContent = _activeCode;
    }
    if (regBtn) {
      const isTool = (_activeLang === "python" || _activeLang === "py" || _activeLang === "css");
      regBtn.style.display = isTool ? "inline-flex" : "none";
      regBtn.textContent = (_activeLang === "css") ? "🎨 Save as Custom Theme" : "🧩 Save as Custom Tool";
    }
  }

  window.switchArtifactTabUI = function (mode) {
    _activeView = (mode === "raw") ? "raw" : "preview";
    _syncArtifactModeUI();
  };

  window.openLiveArtifact = function (code, lang, title) {
    _activeCode = String(code || "");
    _activeLang = String(lang || "html").toLowerCase();
    _activeTitle = String(title || ("Live Artifact (" + _activeLang.toUpperCase() + ")"));
    window.lastArtifactCode = _activeCode;
    window.lastArtifactLang = _activeLang;

    const drawer = document.getElementById("artifact-drawer");
    const frame = document.getElementById("artifact-iframe");
    const titleEl = document.getElementById("artifact-title");
    if (!drawer || !frame) return;
    if (titleEl) titleEl.textContent = "✨ " + _activeTitle;
    frame.removeAttribute("src");
    frame.srcdoc = _buildPreviewSrcdoc(_activeCode, _activeLang);
    _activeView = (_activeLang === "python" || _activeLang === "py") ? "raw" : "preview";
    _syncArtifactModeUI();
    drawer.style.display = "flex";
    drawer.classList.add("open");
  };

  window.openArtifactFromCode = function (blockId, langHint) {
    const el = document.getElementById(blockId);
    if (!el) return;
    const raw = el.innerText || el.textContent || "";
    const lang = langHint || el.getAttribute("data-lang") || "html";
    window.openLiveArtifact(raw, lang, "Live Artifact · " + String(lang).toUpperCase());
  };

  window.copyCurrentArtifactUI = async function () {
    if (!_activeCode) return;
    try {
      await navigator.clipboard.writeText(_activeCode);
      if (typeof window.showToast === "function") window.showToast("📋 Artifact code copied!");
    } catch (_) {}
  };

  window.saveCurrentArtifactToVaultUI = async function (kindOverride) {
    if (!_activeCode) return;
    const extMap = { html: "html", htm: "html", svg: "svg", xml: "svg", mermaid: "mmd", markdown: "md", md: "md", python: "py", py: "py", css: "css", json: "json" };
    const ext = extMap[_activeLang] || "txt";
    const kind = kindOverride || ((_activeLang === "css") ? "custom_theme" : "vault_file");
    const defName = (kind === "custom_tool" ? "my_artifact_tool.py" : (kind === "custom_theme" ? "my_artifact_theme.css" : ("artifact_" + Date.now() + "." + ext)));
    const fname = prompt("Save artifact filename (" + kind + "):", defName);
    if (!fname) return;
    try {
      const r = await fetch("/api/artifacts/save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: fname, content: _activeCode, kind: kind }),
      });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("💾 " + (d.message || "Saved!")) : ("⚠️ " + (d.error || "Save failed")));
      }
      if (d.ok) window.refreshUndoTimelineBadgeUI();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("⚠️ Artifact save error: " + e);
    }
  };

  window.refreshUndoTimelineBadgeUI = async function () {
    const bead = document.getElementById("avs-undo-timeline-bead");
    if (!bead) return;
    try {
      const r = await fetch("/api/undo/timeline?limit=25");
      const d = await _safeJson(r);
      const active = (d.items || []).filter(function (x) { return !x.rolled_back; });
      bead.style.display = active.length ? "inline-flex" : "none";
      const ico = (typeof window.fkIcon === "function") ? window.fkIcon("undo", "avs-svg-ico-sm") : "";
      bead.innerHTML = ico + "<span>" + active.length + " file change" + (active.length === 1 ? "" : "s") + "</span>";
    } catch (_) {}
  };

  window.openUndoTimelineDrawerUI = async function () {
    const modal = document.getElementById("avs-undo-drawer");
    const body = document.getElementById("avs-undo-drawer-body");
    if (!modal || !body) return;
    modal.style.display = "flex";
    body.innerHTML = "<div style='color:#94a3b8;font-size:0.78rem;'>Loading file action timeline...</div>";
    try {
      const r = await fetch("/api/undo/timeline?limit=25");
      const d = await _safeJson(r);
      const items = d.items || [];
      if (!items.length) {
        body.innerHTML = "<div style='color:#a7f3d0;font-size:0.78rem;'>✅ No tracked file modifications yet in this session.</div>";
        return;
      }
      body.innerHTML = items.map(function (it) {
        const rbTag = it.rolled_back
          ? "<span class='avs-pill-green'>↩️ Rolled Back</span>"
          : "<button type='button' class='secondary small-btn' style='border-color:#f59e0b;color:#fde68a;' onclick=\"rollbackUndoEntryUI('" + _esc(it.id) + "')\">↩️ Rollback File</button>";
        return "<div class='avs-v9-card' style='margin-bottom:8px;padding:9px 11px;'>"
          + "<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;'>"
          + "<div><strong style='color:#e2e8f0;font-size:0.79rem;'>" + _esc(it.rel_path) + "</strong> "
          + "<span style='color:#94a3b8;font-size:0.7rem;'>(" + _esc(it.action) + " · " + _esc(it.timestamp) + ")</span></div>"
          + rbTag + "</div>"
          + (it.diff ? "<pre class='debug-pre' style='margin-top:6px;max-height:135px;font-size:0.69rem;color:#bae6fd;'>" + _esc(it.diff) + "</pre>" : "")
          + "</div>";
      }).join("");
    } catch (e) {
      body.innerHTML = "<div style='color:#fca5a5;font-size:0.78rem;'>⚠️ Could not load timeline: " + _esc(e) + "</div>";
    }
  };

  window.closeUndoTimelineDrawerUI = function () {
    const modal = document.getElementById("avs-undo-drawer");
    if (modal) modal.style.display = "none";
  };

  window.rollbackUndoEntryUI = async function (entryId) {
    try {
      const r = await fetch("/api/undo/rollback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ entry_id: entryId }),
      });
      const d = await _safeJson(r);
      if (typeof window.showToast === "function") {
        window.showToast(d.ok ? ("↩️ " + (d.message || "File restored!")) : ("⚠️ " + (d.error || "Rollback failed")));
      }
      window.refreshUndoTimelineBadgeUI();
      window.openUndoTimelineDrawerUI();
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("⚠️ Rollback error: " + e);
    }
  };

  window.addEventListener("DOMContentLoaded", function () {
    setTimeout(function () { window.refreshUndoTimelineBadgeUI(); }, 900);
  });
})();

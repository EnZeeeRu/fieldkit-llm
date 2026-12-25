/* fieldkit/ui/v9_lang_proofread.js — LanguageTool-Style Proofreader, Drop-In Locales & Portable Browser */
(function () {
  "use strict";

  const _esc = function (v) { return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v); };
  const _safeJson = function (r) {
    return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; });
  };

  window.closeProofreadPopover = function () {
    const pop = document.getElementById("avs-proofread-popover");
    if (pop) pop.style.display = "none";
  };

  window.runLanguageToolProofreadUI = async function () {
    const inp = document.getElementById("user-input");
    const pop = document.getElementById("avs-proofread-popover");
    const body = document.getElementById("avs-proofread-body");
    const pill = document.getElementById("avs-proofread-header-pill");
    if (!inp || !pop || !body) return;
    const text = inp.value.trim();
    if (!text) {
      if (typeof window.showToast === "function") window.showToast("Type something in the composer first.");
      return;
    }
    pop.style.display = "block";
    if (pill) pill.innerText = "Checking...";
    body.innerHTML = "<div style='font-size:0.74rem;color:#94a3b8;'>Scanning spelling, grammar &amp; style (Lore-safe)...</div>";
    try {
      const r = await fetch("/api/lang/proofread", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: text }),
      });
      const d = await _safeJson(r);
      if (!r.ok && d.ok === false) {
        if (pill) { pill.className = "avs-pill-red"; pill.innerText = "Error"; }
        body.innerHTML = "<span class='avs-pill-red'>Proofread error: " + _esc(d.error || ("HTTP " + r.status)) + "</span>";
        return;
      }
      const issues = d.issues || [];
      if (pill) {
        pill.className = issues.length ? "avs-pill-amber" : "avs-pill-green";
        pill.innerText = issues.length + " suggestion(s) · " + (d.language || "auto");
      }
      if (!issues.length) {
        body.innerHTML = "<div style='font-size:0.75rem;color:#a7f3d0;margin-top:4px;'>Looks clean — zero spelling, grammar, or style issues detected.</div>";
        return;
      }
      body.innerHTML = issues.slice(0, 12).map(function (it) {
        const tok = _esc(it.token || it.matched_text || "");
        const sug = (it.suggestions || [])[0] || "";
        return "<div class='avs-v9-card' style='padding:6px 8px;margin-top:5px;display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;'>"
          + "<div style='font-size:0.73rem;'><b>[" + _esc(it.category || "style") + "]</b> " + _esc(it.message || "") + (sug ? (" -> <code>" + _esc(sug) + "</code>") : "") + "</div>"
          + "<div style='display:flex;gap:4px;'>"
          + (tok ? "<button class='secondary small-btn' onclick=\"addLoreWordFromProofreadUI('" + tok + "')\">+ Lore Dict</button>" : "")
          + "</div></div>";
      }).join("");
    } catch (e) {
      body.innerHTML = "<span class='avs-pill-red'>Proofread error: " + _esc(e) + "</span>";
    }
  };

  window.addLoreWordFromProofreadUI = async function (word) {
    if (!word) return;
    await fetch("/api/lang/dictionary/add", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ word: word }),
    });
    if (typeof window.showToast === "function") window.showToast("Added '" + word + "' to Lore Dictionary.");
    window.runLanguageToolProofreadUI();
  };

  window.saveLanguageToolUrlUI = async function () {
    const val = document.getElementById("cfg-languagetool-url") ? document.getElementById("cfg-languagetool-url").value.trim() : "";
    await fetch("/config/update", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ languagetool_url: val }),
    });
    if (typeof window.showToast === "function") window.showToast(val ? "Saved local LanguageTool URL." : "Switched proofreader to 100% offline mode.");
  };

  window.refreshAvailableLocalesUI = async function () {
    try {
      const r = await fetch("/api/lang/locales");
      const d = await _safeJson(r);
      const locs = d.locales || [];
      ["quick-lang-select", "cfg-ui-lang"].forEach(function (selId) {
        const sel = document.getElementById(selId);
        if (!sel || !locs.length) return;
        const cur = sel.value;
        sel.innerHTML = locs.map(function (loc) {
          const code = _esc(loc.code);
          const lbl = selId === "quick-lang-select" ? code.toUpperCase() : (_esc(loc.name || loc.code) + " (" + code + ")");
          return "<option value='" + code + "'" + (loc.code === cur ? " selected" : "") + ">" + lbl + "</option>";
        }).join("");
      });
      if (typeof window.showToast === "function") window.showToast("Loaded " + locs.length + " locale pack(s).");
    } catch (_) {}
  };

  window.exportLocaleTemplateUI = async function () {
    try {
      const r = await fetch("/api/lang/template");
      const d = await _safeJson(r);
      if (!r.ok && d.ok === false) return;
      const txt = JSON.stringify(d.template || d, null, 2);
    const blob = new Blob([txt], { type: "application/json;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "avs_locale_template.json";
    document.body.appendChild(a);
    a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (_) {}
  };

  window.savePortableBrowserPathUI = async function () {
    const val = document.getElementById("cfg-portable-browser-path") ? document.getElementById("cfg-portable-browser-path").value.trim() : "";
    await fetch("/config/update", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ portable_browser_path: val }),
    });
    if (typeof window.showToast === "function") window.showToast("🌐 Saved Portable Browser path.");
  };
})();

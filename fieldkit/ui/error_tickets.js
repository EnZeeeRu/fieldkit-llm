/* fieldkit/ui/error_tickets.js — Unified Error Hub & Fork-Friendly Opt-In Bug Reporter (v10.0.0 Ether) */
(function () {
  "use strict";


  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  let _projectName = "Fieldkit LLM";
  let _supportEmail = "enzeeeru@proton.me";
  let _githubIssuesUrl = "https://github.com/EnZeeeRu/fieldkit-llm/issues/new";
  let _relayConfigured = false;
  const _esc = function (v) { return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v); };

  fetch("/api/wmw/plug", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (plug) {
    if (!plug) return;
    if (plug.modules && plug.modules.project_name) _projectName = plug.modules.project_name;
    if (plug.github && plug.github.issues_url) _githubIssuesUrl = plug.github.issues_url;
    else if (plug.github && plug.github.repo) _githubIssuesUrl = "https://github.com/" + plug.github.repo + "/issues/new";
  }).catch(function () {});

  async function fetchTicketBundle(ticketId, userNote, category, targetComponent) {
    const r = await fetch("/api/errors/ticket_bundle", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ticket_id: ticketId || "",
        user_note: userNote || "",
        category: category || "general_bug",
        target_component: targetComponent || "",
      }),
    });
    const d = await _safeJson(r);
    if (d.support_email) _supportEmail = d.support_email;
    if (d.github_issue_url) _githubIssuesUrl = d.github_issue_url;
    if (typeof d.relay_configured === "boolean") _relayConfigured = d.relay_configured;
    return d;
  }

  function renderTicketBadgeHtml(issue) {
    if (!issue || !issue.ticket_id) return "";
    const tid = _esc(issue.ticket_id);
    return "<span class='avs-tkt-chip' onclick=\"openSupportTicketDrawer('" + tid + "')\" title='Inspect scrubbed support ticket'>🎫 " + tid + "</span>";
  }

  let _lastNotifiedTicketId = "";

  window.notifyErrorTicketToast = function (ticketId, title, autoCopy) {
    const tid = String(ticketId || "").trim();
    if (!tid || (!autoCopy && tid === _lastNotifiedTicketId)) return;
    _lastNotifiedTicketId = tid;
    if (autoCopy !== false && navigator.clipboard && document.hasFocus && document.hasFocus()) {
      navigator.clipboard.writeText(tid).catch(function () {});
    }
    if (typeof window.showToast === "function") {
      const lbl = title ? (" — " + String(title).slice(0, 48)) : "";
      window.showToast("🎫 " + tid + " copied" + lbl + " (open Diagnostics -> Tickets)");
    }
  };

  window.AvsErrorTickets = {
    get supportEmail() { return _supportEmail; },
    get relayConfigured() { return _relayConfigured; },
    fetchTicketBundle: fetchTicketBundle,
    renderTicketBadgeHtml: renderTicketBadgeHtml,
  };

  window.openSupportTicketDrawer = function (ticketId) {
    if (typeof window.openStudioModal === "function") window.openStudioModal("tab-diagnostics");
    const inp = document.getElementById("avs-ticket-id-input");
    if (inp && ticketId) inp.value = ticketId;
    window.refreshSupportTicketsUI();
  };

  window.refreshSupportTicketsUI = async function () {
    const listEl = document.getElementById("avs-ticket-recent-list");
    const pill = document.getElementById("avs-ticket-status-pill");
    try {
      const r = await fetch("/api/errors/recent?limit=25");
      const d = await _safeJson(r);
      if (d.support_email) _supportEmail = d.support_email;
      if (d.github_issues_url) _githubIssuesUrl = d.github_issues_url;
      _relayConfigured = Boolean(d.relay_configured);
      const errs = d.error_history || d.errors || [];
      if (pill) {
        pill.className = errs.length > 0 ? "avs-pill-amber" : "avs-pill-green";
        pill.innerText = errs.length + " error(s) · " + _supportEmail;
      }
      if (!listEl) return;
      if (!errs.length) {
        listEl.innerHTML = "<div style='font-size:0.72rem;color:#a7f3d0;'>✅ Zero recent runtime errors logged.</div>";
        return;
      }
      listEl.innerHTML = errs.slice(0, 8).map(function (e) {
        const tid = _esc(e.ticket_id || "");
        return "<div class='avs-v9-card' style='padding:6px 9px;display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;'>"
          + "<div style='font-size:0.72rem;'><b>[" + _esc(e.code || "ERR") + "]</b> " + _esc((e.title || e.message || "").slice(0, 90)) + "</div>"
          + "<span class='avs-tkt-chip' onclick=\"document.getElementById('avs-ticket-id-input').value='" + tid + "'\">🎫 " + tid + "</span>"
          + "</div>";
      }).join("");
    } catch (_) {}
  };

  function _readReportInputs() {
    return {
      ticket_id: document.getElementById("avs-ticket-id-input") ? document.getElementById("avs-ticket-id-input").value.trim() : "",
      user_note: document.getElementById("avs-ticket-user-note") ? document.getElementById("avs-ticket-user-note").value.trim() : "",
      category: document.getElementById("avs-ticket-category") ? document.getElementById("avs-ticket-category").value : "general_bug",
      target_component: document.getElementById("avs-ticket-component") ? document.getElementById("avs-ticket-component").value.trim() : "",
    };
  }

  async function _buildAndPreview() {
    const inp = _readReportInputs();
    const d = await fetchTicketBundle(inp.ticket_id, inp.user_note, inp.category, inp.target_component);
    const pre = document.getElementById("avs-ticket-bundle-preview");
    if (pre && d.bundle_text) {
      pre.style.display = "block";
      pre.textContent = d.bundle_text;
    }
    return d;
  }

  window.copySupportTicketBundleUI = async function () {
    const d = await _buildAndPreview();
    if (d.bundle_text && navigator.clipboard) {
      await navigator.clipboard.writeText(d.bundle_text);
      if (typeof window.showToast === "function") window.showToast("📋 Scrubbed support ticket copied to clipboard.");
    }
  };

  window.downloadSupportTicketBundleUI = async function () {
    const d = await _buildAndPreview();
    if (!d.bundle_text) return;
    const blob = new Blob([d.bundle_text], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = (d.ticket_id || "FK-TKT-REPORT") + ".txt";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  window.emailSupportTicketBundleUI = async function () {
    const d = await _buildAndPreview();
    if (d.mailto_uri) {
      window.location.href = d.mailto_uri;
      return;
    }
    const to = d.support_email || _supportEmail;
    const subj = encodeURIComponent("[" + _projectName + "] Support Ticket " + (d.ticket_id || ""));
    const body = encodeURIComponent((d.bundle_text || "").slice(0, 1800));
    window.location.href = "mailto:" + to + "?subject=" + subj + "&body=" + body;
  };

  window.openGithubIssueReportUI = async function () {
    const d = await _buildAndPreview();
    const url = d.github_issue_url || _githubIssuesUrl;
    window.open(url, "_blank", "noopener");
  };

  window.sendBugReportNowUI = async function (deliveryMode) {
    const inp = _readReportInputs();
    const pre = document.getElementById("avs-ticket-bundle-preview");
    try {
      const r = await fetch("/api/errors/send_report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.assign({ delivery: deliveryMode || "auto" }, inp)),
      });
      const d = await _safeJson(r);
      if (pre && d.bundle_text) {
        pre.style.display = "block";
        pre.textContent = d.bundle_text;
      }
      if (typeof window.showToast === "function") {
        window.showToast(d.delivered ? ("📨 " + (d.message || "Bug report sent!")) : ("ℹ️ " + (d.message || d.error || "Ready for mailto/GitHub dispatch.")));
      }
      if (!d.delivered && d.ok && d.mailto_uri && deliveryMode === "mailto") {
        window.location.href = d.mailto_uri;
      }
      return d;
    } catch (e) {
      if (typeof window.showToast === "function") window.showToast("❌ Bug report dispatch error: " + e);
      return { ok: false, error: String(e) };
    }
  };
})();

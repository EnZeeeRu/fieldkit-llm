/* fieldkit/ui/file_hosts.js — Windshield Explorer 2.0: Multi-Host Share, Remote Mounts & Active Drops (v10.0.0 Ether) */
(function () {
  "use strict";

  const _esc = function (v) {
    return window.AvsDom ? window.AvsDom.escHtml(v) : String(v == null ? "" : v).replace(/[&<>"']/g, function (c) {
      return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c];
    });
  };
  const _safeJson = function (r) {
    return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; });
  };

  let _shareTarget = { rootId: "", relPath: "", name: "", size: 0 };
  let _cachedHosts = [];
  let _activeMount = { hostId: "", folderId: "" };

  function _fmtBytes(b) {
    const n = Number(b || 0);
    if (!n) return "0 B";
    if (n < 1024) return n + " B";
    if (n < 1048576) return (n / 1024).toFixed(1) + " KB";
    if (n < 1073741824) return (n / 1048576).toFixed(1) + " MB";
    return (n / 1073741824).toFixed(2) + " GB";
  }

  function _fmtCountdown(sec) {
    if (sec == null) return "Permanent";
    const s = Math.max(0, Number(sec));
    if (s < 60) return s + "s left";
    if (s < 3600) return Math.floor(s / 60) + "m left";
    if (s < 86400) return Math.floor(s / 3600) + "h " + Math.floor((s % 3600) / 60) + "m left";
    return Math.floor(s / 86400) + "d " + Math.floor((s % 86400) / 3600) + "h left";
  }

  /* Pure-JS deterministic offline SVG visual matrix badge (zero external QR API calls) */
  function _buildOfflineShareBadgeSvg(urlText) {
    const s = String(urlText || "");
    let h = 2166136261;
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    const cells = 15;
    const cellPx = 6;
    const pad = 6;
    const size = cells * cellPx + pad * 2;
    let rects = "<rect width='" + size + "' height='" + size + "' rx='6' fill='#ffffff'/>";
    function _finder(ox, oy) {
      rects += "<rect x='" + (pad + ox * cellPx) + "' y='" + (pad + oy * cellPx) + "' width='" + (3 * cellPx) + "' height='" + (3 * cellPx) + "' fill='#0f172a'/>";
      rects += "<rect x='" + (pad + (ox + 1) * cellPx) + "' y='" + (pad + (oy + 1) * cellPx) + "' width='" + cellPx + "' height='" + cellPx + "' fill='#ffffff'/>";
    }
    _finder(0, 0);
    _finder(cells - 3, 0);
    _finder(0, cells - 3);
    let seed = h || 1337;
    for (let r = 0; r < cells; r++) {
      for (let c = 0; c < cells; c++) {
        if ((r < 4 && c < 4) || (r < 4 && c >= cells - 4) || (r >= cells - 4 && c < 4)) continue;
        seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
        if ((seed >>> 29) & 1) {
          rects += "<rect x='" + (pad + c * cellPx) + "' y='" + (pad + r * cellPx) + "' width='" + cellPx + "' height='" + cellPx + "' fill='#0f172a'/>";
        }
      }
    }
    return "<svg xmlns='http://www.w3.org/2000/svg' width='" + size + "' height='" + size + "' viewBox='0 0 " + size + " " + size + "' role='img' aria-label='Offline share visual badge'>" + rects + "</svg>";
  }

  /* 1. Settings -> Integrations -> Cloud & File Hosts Cards */
  window.refreshFileHostsSettingsUI = async function () {
    const box = document.getElementById("fh-settings-hosts-list");
    if (!box) return;
    box.innerHTML = "<div style='font-size:0.74rem;color:#94a3b8;'>Loading 11 file hosting providers...</div>";
    try {
      const r = await fetch("/api/file_hosts/hosts");
      const d = await _safeJson(r);
      const hosts = d.hosts || [];
      _cachedHosts = hosts;
      box.innerHTML = hosts.map(function (h) {
        const hid = _esc(h.id);
        const pillCls = h.connected ? "avs-pill-green" : (h.guest_supported ? "avs-pill-amber" : "avs-pill-red");
        const tierLbl = h.connected ? ("Connected · " + _esc(h.tier)) : (h.guest_supported ? "Guest Ready" : "Account Required");
        const fields = (h.credential_fields || []).map(function (fk) {
          const masked = (h.credentials_masked && h.credentials_masked[fk]) ? String(h.credentials_masked[fk]) : "";
          if (fk === "allow_private_lan") {
            const chk = h.credentials_masked && h.credentials_masked[fk] ? " checked" : "";
            return "<label style='font-size:0.71rem;display:flex;align-items:center;gap:5px;'><input type='checkbox' id='fh-cred-" + hid + "-" + _esc(fk) + "'" + chk + "> Allow Private LAN (NAS/MinIO; loopback/metadata stay blocked)</label>";
          }
          const isSec = /token|key|secret|password|userhash/i.test(fk);
          return "<input id='fh-cred-" + hid + "-" + _esc(fk) + "' type='" + (isSec ? "password" : "text") + "' placeholder='" + _esc(fk) + (masked ? (" (" + _esc(masked) + ")") : "") + "' value='" + (isSec ? "" : _esc(masked)) + "' style='font-size:0.72rem;padding:4px 7px;'>";
        }).join("");
        const credBtns = (h.credential_fields || []).length
          ? "<button class='small-btn' onclick=\"saveFileHostCredsUI('" + hid + "')\">💾 Save</button>"
            + "<button class='secondary small-btn' onclick=\"clearFileHostCredsUI('" + hid + "')\">🧹 Clear</button>"
          : "";
        return "<div class='avs-v9-card fh-host-card'>"
          + "<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;'>"
          + "<div><b>" + _esc(h.icon) + " " + _esc(h.name) + "</b> <span class='" + pillCls + "'>" + tierLbl + "</span> <span style='font-size:0.69rem;color:#94a3b8;'>max " + _fmtBytes(h.max_file_bytes) + "</span></div>"
          + "<div style='display:flex;gap:4px;'>" + credBtns + "<button class='secondary small-btn' onclick=\"probeFileHostUI('" + hid + "')\">🔍 Probe</button></div>"
          + "</div>"
          + "<div style='font-size:0.7rem;color:#9ca3af;'>" + _esc(h.probe_detail || h.notes || "") + "</div>"
          + (fields ? "<div class='fh-cred-grid'>" + fields + "</div>" : "")
          + "</div>";
      }).join("");
    } catch (e) {
      box.innerHTML = "<span class='avs-pill-red'>❌ Failed to load file hosts: " + _esc(e) + "</span>";
    }
  };

  window.saveFileHostCredsUI = async function (hostId) {
    const host = _cachedHosts.find(function (x) { return x.id === hostId; });
    if (!host) return;
    const payload = {};
    (host.credential_fields || []).forEach(function (fk) {
      const el = document.getElementById("fh-cred-" + hostId + "-" + fk);
      if (!el) return;
      if (el.type === "checkbox") payload[fk] = Boolean(el.checked);
      else if (el.value.trim()) payload[fk] = el.value.trim();
    });
    const r = await fetch("/api/file_hosts/" + encodeURIComponent(hostId) + "/credentials", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") {
      window.showToast(d.ok ? ("💾 Saved " + host.name + " credentials to api_keys_vault.json") : ("⚠️ " + (d.error || "Save failed")));
    }
    window.refreshFileHostsSettingsUI();
    window.refreshFileHostsMountsRail();
  };

  window.clearFileHostCredsUI = async function (hostId) {
    const r = await fetch("/api/file_hosts/" + encodeURIComponent(hostId) + "/credentials", { method: "DELETE" });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") window.showToast(d.ok ? ("🧹 Cleared credentials for " + hostId) : ("⚠️ " + (d.error || "Clear failed")));
    window.refreshFileHostsSettingsUI();
    window.refreshFileHostsMountsRail();
  };

  window.probeFileHostUI = async function (hostId) {
    if (typeof window.showToast === "function") window.showToast("🔍 Probing " + hostId + " tier & capabilities...");
    const r = await fetch("/api/file_hosts/" + encodeURIComponent(hostId) + "/probe", { method: "POST" });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") {
      window.showToast(d.ok ? ("✅ " + (d.detail || (hostId + " ready (" + d.tier + ")"))) : ("⚠️ " + (d.error || "Probe failed")));
    }
    window.refreshFileHostsSettingsUI();
    window.refreshFileHostsMountsRail();
  };

  /* 2. Per-File "☁️ Share Online" Smart Popover Modal */
  window.openFileHostShareModal = async function (rootId, relPath, fileName, fileSize) {
    _shareTarget = { rootId: String(rootId || ""), relPath: String(relPath || ""), name: String(fileName || ""), size: Number(fileSize || 0) };
    const modal = document.getElementById("fh-share-modal");
    const titleEl = document.getElementById("fh-share-file-label");
    const sel = document.getElementById("fh-share-host-select");
    const resBox = document.getElementById("fh-share-result-box");
    if (titleEl) titleEl.innerText = _shareTarget.name + " (" + _fmtBytes(_shareTarget.size) + ")";
    if (resBox) { resBox.style.display = "none"; resBox.innerHTML = ""; }
    if (modal) modal.style.display = "flex";
    if (!sel) return;
    sel.innerHTML = "<option value='auto'>⚡ Auto-Pick Best Host</option>";
    try {
      const r = await fetch("/api/file_hosts/hosts?file_size_bytes=" + encodeURIComponent(_shareTarget.size));
      const d = await _safeJson(r);
      const hosts = d.hosts || [];
      _cachedHosts = hosts;
      hosts.forEach(function (h) {
        const opt = document.createElement("option");
        opt.value = h.id;
        opt.disabled = !h.fits_file;
        opt.textContent = h.icon + " " + h.name + " (" + h.tier + ")" + (h.fits_file ? "" : (" — " + (h.gate_reason || "Unavailable")));
        sel.appendChild(opt);
      });
    } catch (_) {}
  };

  window.closeFileHostShareModal = function () {
    const modal = document.getElementById("fh-share-modal");
    if (modal) modal.style.display = "none";
  };

  window.executeFileHostShareUI = async function () {
    const resBox = document.getElementById("fh-share-result-box");
    const hostId = document.getElementById("fh-share-host-select") ? document.getElementById("fh-share-host-select").value : "auto";
    const expire = document.getElementById("fh-share-expire-select") ? document.getElementById("fh-share-expire-select").value : "24h";
    const password = document.getElementById("fh-share-password-input") ? document.getElementById("fh-share-password-input").value.trim() : "";
    const guest = document.getElementById("fh-share-guest-check") ? document.getElementById("fh-share-guest-check").checked : false;
    if (resBox) {
      resBox.style.display = "block";
      resBox.innerHTML = "<span class='avs-pill-amber'>⏳ Uploading " + _esc(_shareTarget.name) + "...</span>";
    }
    const relPath = String(_shareTarget.relPath || _shareTarget.name || "").replace(/^\/+/, "");
    const rootId = String(_shareTarget.rootId || "vault_files");
    try {
      const r = await fetch("/api/file_hosts/share", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: rootId, path: relPath, host: hostId, expire: expire, password: password, guest: guest }),
      });
      const d = await _safeJson(r);
      if (!resBox) return;
      if (d.ok && d.queued && d.job_id) {
        resBox.innerHTML = "<span class='avs-pill-amber'>⚙️ Queued large upload job <code>" + _esc(d.job_id) + "</code> — tracking progress...</span>";
        if (window.AvsVisibilityPoller) {
          window.AvsVisibilityPoller.register("fh_upload_" + d.job_id, async function () {
            try {
              const jr = await fetch("/api/jobs/" + encodeURIComponent(d.job_id));
              const jd = await _safeJson(jr);
              const job = jd.job || {};
              if (job.status === "completed") {
                window.AvsVisibilityPoller.unregister("fh_upload_" + d.job_id);
                const out = job.result || {};
                resBox.innerHTML = _renderShareSuccessHtml(out);
                window.refreshActiveDropsUI();
              } else if (job.status === "failed" || job.status === "cancelled") {
                window.AvsVisibilityPoller.unregister("fh_upload_" + d.job_id);
                resBox.innerHTML = "<span class='avs-pill-red'>❌ Upload " + _esc(job.status) + ": " + _esc(job.error || "") + "</span>";
              }
            } catch (_) {}
          }, 1500, false);
        }
        return;
      }
      if (!d.ok) {
        resBox.innerHTML = "<span class='avs-pill-red'>⚠️ " + _esc(d.error || "Upload failed") + "</span>";
        return;
      }
      resBox.innerHTML = _renderShareSuccessHtml(d);
      window.refreshActiveDropsUI();
    } catch (e) {
      if (resBox) resBox.innerHTML = "<span class='avs-pill-red'>❌ Upload error: " + _esc(e) + "</span>";
    }
  };

  function _renderShareSuccessHtml(d) {
    const url = String(d.share_url || d.direct_url || "");
    const safeUrl = _esc(url);
    return "<div style='display:flex;gap:10px;align-items:center;flex-wrap:wrap;'>"
      + "<div style='flex:1;min-width:180px;'>"
      + "<div class='avs-pill-green' style='margin-bottom:5px;'>✅ Shared via " + _esc(d.host_name || d.host_id || "Host") + "</div>"
      + "<input readonly value='" + safeUrl + "' onclick='this.select()' style='width:100%;font-size:0.74rem;padding:5px 7px;'>"
      + "<div style='display:flex;gap:5px;margin-top:6px;flex-wrap:wrap;'>"
      + "<button class='small-btn' onclick=\"navigator.clipboard && navigator.clipboard.writeText('" + safeUrl + "')\">📋 Copy Link</button>"
      + "<button class='secondary small-btn' onclick=\"insertFileHostLinkIntoChatUI('" + safeUrl + "', '" + _esc(d.file_name || _shareTarget.name || "Shared File") + "')\">💬 Send to Chat</button>"
      + "<a href='" + safeUrl + "' target='_blank' rel='noopener'><button class='secondary small-btn'>🔗 Open</button></a>"
      + "</div></div>"
      + "<div>" + _buildOfflineShareBadgeSvg(url) + "</div>"
      + "</div>";
  }

  /* 3. Explorer Left Rail: 🌐 Remote Mounts & 🕒 Active Drops Ledger */
  window.refreshFileHostsMountsRail = async function () {
    const rail = document.getElementById("fh-mounts-rail");
    if (!rail) return;
    try {
      const r = await fetch("/api/file_hosts/mounts");
      const d = await _safeJson(r);
      const mounts = d.mounts || [];
      if (!mounts.length) {
        rail.innerHTML = "<div style='font-size:0.7rem;color:#94a3b8;padding:4px 2px;'>No remote mounts yet.<br><button class='secondary small-btn' style='margin-top:4px;width:100%;' onclick=\"openStudioModal('tab-integrations'); refreshFileHostsSettingsUI();\">➕ Connect S3 / WebDAV / Gofile</button></div>";
        return;
      }
      rail.innerHTML = mounts.map(function (m) {
        const hid = _esc(m.host_id);
        return "<button class='secondary small-btn' style='justify-content:flex-start;text-align:left;' onclick=\"browseRemoteMountUI('" + hid + "', '')\">"
          + _esc(m.icon || "🌐") + " " + _esc(m.label || m.host_id)
          + "</button>";
      }).join("");
    } catch (_) {}
  };

  window.browseRemoteMountUI = async function (hostId, folderId) {
    _activeMount = { hostId: String(hostId || ""), folderId: String(folderId || "") };
    const box = document.getElementById("cloud-entries-box");
    const bc = document.getElementById("cloud-breadcrumbs");
    if (bc) {
      bc.innerHTML = "<span class='avs-pill-green'>🌐 Remote: " + _esc(hostId) + (folderId ? (" / " + _esc(folderId)) : "") + "</span>"
        + " <button class='secondary small-btn' onclick=\"loadCloudDir('vault_files', '')\">⬅️ Local Roots</button>";
    }
    if (box) {
      box.className = "";
      box.innerHTML = "<div style='padding:16px;color:#94a3b8;'>⏳ Browsing remote mount " + _esc(hostId) + "...</div>";
    }
    try {
      const r = await fetch("/api/file_hosts/mounts/" + encodeURIComponent(hostId) + "/browse", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ folder_id: folderId || "" }),
      });
      const d = await _safeJson(r);
      if (!box) return;
      if (!d.ok) {
        box.innerHTML = "<div class='issue-alert'>⚠️ " + _esc(d.error || "Browse failed") + "</div>";
        return;
      }
      const items = d.items || [];
      if (!items.length) {
        box.innerHTML = "<div style='padding:20px;text-align:center;color:#94a3b8;'>📂 Remote folder is empty.</div>";
        return;
      }
      box.innerHTML = "<div style='display:flex;flex-direction:column;gap:6px;'>" + items.map(function (it) {
        const iid = _esc(it.id || "");
        const nm = _esc(it.name || iid);
        const sUrl = _esc(it.share_url || "");
        const act = it.is_dir
          ? "<button class='secondary small-btn' onclick=\"browseRemoteMountUI('" + _esc(hostId) + "', '" + iid + "')\">📂 Open</button>"
          : (sUrl ? "<button class='small-btn' onclick=\"pullRemoteFileUI('" + _esc(hostId) + "', '" + nm + "', '" + sUrl + "')\">⬇️ Pull to Vault</button>" : "");
        return "<div class='cloud-list-row'>"
          + "<div style='flex:1;min-width:0;'><span>" + (it.is_dir ? "📁" : "📄") + "</span> <b>" + nm + "</b></div>"
          + "<span style='font-size:0.72rem;color:#94a3b8;'>" + (it.is_dir ? "Folder" : _fmtBytes(it.size)) + "</span>"
          + "<div>" + act + "</div></div>";
      }).join("") + "</div>";
    } catch (e) {
      if (box) box.innerHTML = "<div class='issue-alert'>❌ Remote browse error: " + _esc(e) + "</div>";
    }
  };

  window.pullRemoteFileUI = async function (hostId, fileName, url) {
    if (typeof window.showToast === "function") window.showToast("⬇️ Pulling " + fileName + " to vault_files/...");
    const r = await fetch("/api/file_hosts/pull", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ host: hostId, filename: fileName, url: url, dest_root: "vault_files" }),
    });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") {
      window.showToast(d.ok ? ("✅ Pulled " + fileName + " into vault_files/") : ("⚠️ " + (d.error || "Pull failed")));
    }
  };

  window.refreshActiveDropsUI = async function () {
    const box = document.getElementById("cloud-entries-box");
    const bc = document.getElementById("cloud-breadcrumbs");
    const badge = document.getElementById("fh-active-drops-count");
    try {
      const r = await fetch("/api/file_hosts/drops?status=active");
      const d = await _safeJson(r);
      const drops = d.drops || [];
      if (badge) badge.innerText = String(drops.length);
      if (!box || box.getAttribute("data-fh-drops-view") !== "1") return;
      if (bc) {
        bc.innerHTML = "<span class='avs-pill-amber'>🕒 Active Drops (" + drops.length + ")</span>"
          + " <button class='secondary small-btn' onclick=\"exitActiveDropsViewUI()\">⬅️ Local Roots</button>";
      }
      if (!drops.length) {
        box.innerHTML = "<div style='padding:24px;text-align:center;color:#94a3b8;'>🕒 No active online drops yet. Click <b>☁️</b> on any file to share it!</div>";
        return;
      }
      box.innerHTML = "<div style='display:flex;flex-direction:column;gap:6px;'>" + drops.map(function (dr) {
        const did = _esc(dr.drop_id);
        const surl = _esc(dr.share_url || "");
        return "<div class='cloud-list-row'>"
          + "<div style='flex:1;min-width:0;'><b>" + _esc(dr.file_name) + "</b> <span class='avs-pill-green'>" + _esc(dr.host_id) + "</span> <span style='font-size:0.7rem;color:#fde68a;'>" + _fmtCountdown(dr.seconds_remaining) + "</span></div>"
          + "<div style='display:flex;gap:4px;'>"
          + "<button class='small-btn' onclick=\"navigator.clipboard && navigator.clipboard.writeText('" + surl + "')\">📋 Copy</button>"
          + "<button class='secondary small-btn' onclick=\"insertFileHostLinkIntoChatUI('" + surl + "', '" + _esc(dr.file_name || "file") + "')\" title='Insert share link into Chat'>💬</button>"
          + "<a href='" + surl + "' target='_blank' rel='noopener'><button class='secondary small-btn'>🔗</button></a>"
          + "<button class='secondary small-btn' onclick=\"deleteActiveDropUI('" + did + "')\" title='Delete drop'>🗑️</button>"
          + "</div></div>";
      }).join("") + "</div>";
    } catch (_) {}
  };

  window.openActiveDropsViewUI = function () {
    const box = document.getElementById("cloud-entries-box");
    if (box) {
      box.className = "";
      box.setAttribute("data-fh-drops-view", "1");
    }
    window.refreshActiveDropsUI();
  };

  window.exitActiveDropsViewUI = function () {
    const box = document.getElementById("cloud-entries-box");
    if (box) box.removeAttribute("data-fh-drops-view");
    if (typeof window.loadCloudDir === "function") window.loadCloudDir("vault_files", "");
  };

  window.deleteActiveDropUI = async function (dropId) {
    const r = await fetch("/api/file_hosts/drops/" + encodeURIComponent(dropId) + "?remote=true", { method: "DELETE" });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") {
      window.showToast(d.ok ? ("🗑️ Deleted drop " + dropId) : ("⚠️ " + (d.error || "Delete failed")));
    }
    window.refreshActiveDropsUI();
  };

  window.insertFileHostLinkIntoChatUI = function (shareUrl, fileName) {
    if (!shareUrl) return;
    window.closeFileHostShareModal();
    if (typeof window.switchMainView === "function") window.switchMainView("chat");
    const inp = document.getElementById("user-input");
    if (inp) {
      const prefix = inp.value.trim() ? (inp.value.trim() + "\n") : "";
      inp.value = prefix + "Shared file (" + String(fileName || "file") + "): " + shareUrl;
      inp.focus();
      inp.dispatchEvent(new Event("input", { bubbles: true }));
    }
    if (typeof window.showToast === "function") window.showToast("💬 Share link inserted into Chat!");
  };
})();

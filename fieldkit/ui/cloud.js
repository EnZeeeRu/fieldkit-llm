/* fieldkit/ui/cloud.js — Modular Computer & Vault Multimedia Explorer Controller (v7.15 Lamppost) */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  window.cloudState = {
    rootId: "vault_files",
    relPath: "",
    parentRelPath: "",
    viewMode: "grid",
    kindFilter: "all",
    sortBy: "name",
    sortDir: "asc",
    isLocalClient: true,
    roots: [],
    entries: [],
    counts: {},
    dlna: { enabled: false },
    cloudEnabled: true,
    lanUrl: window.location.origin,
  };

  function _esc(s) {
    return typeof escapeHtml === "function"
      ? escapeHtml(String(s == null ? "" : s))
      : String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function _escArg(s) {
    return String(s == null ? "" : s).replace(/\\/g, "\\\\").replace(/'/g, "\\'").replace(/\r|\n/g, "");
  }

  function fmtSize(b) {
    const n = Number(b || 0);
    if (n < 1024) return n + " B";
    if (n < 1024 * 1024) return (n / 1024).toFixed(1) + " KB";
    if (n < 1024 * 1024 * 1024) return (n / (1024 * 1024)).toFixed(1) + " MB";
    return (n / (1024 * 1024 * 1024)).toFixed(2) + " GB";
  }

  function fmtDate(ts) {
    if (!ts) return "";
    try {
      const d = new Date(Number(ts) * 1000);
      return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
    } catch (e) {
      return "";
    }
  }

  function iconForKind(kind, ext) {
    if (kind === "folder") return "📁";
    if (kind === "image") return "🖼️";
    if (kind === "video") return "🎬";
    if (kind === "audio") return "🎵";
    if (ext === ".pdf") return "📕";
    if (kind === "code" || ext === ".py" || ext === ".js" || ext === ".html") return "💻";
    if (ext === ".zip" || ext === ".7z" || ext === ".rar" || ext === ".tar") return "📦";
    if (ext === ".md" || ext === ".txt") return "📝";
    return "📄";
  }

  window.refreshCloudView = async function () {
    try {
      const r = await fetch("/api/cloud_files/roots");
      const d = await r.json().catch(() => null);
      if (!r.ok) {
        throw new Error((d && d.error) || `HTTP ${r.status}`);
      }
      if (d && d.ok) {
        window.cloudState.roots = d.roots || [];
        window.cloudState.dlna = d.dlna || { enabled: false };
        window.cloudState.cloudEnabled = Boolean(d.enabled);
        window.cloudState.lanUrl = d.lan_url || window.location.origin;
        window.cloudState.isLocalClient = Boolean(d.is_local_client !== false);
        renderCloudRootsAndSwitches();
      if (typeof window.refreshFileHostsMountsRail === "function") window.refreshFileHostsMountsRail();
      if (typeof window.refreshActiveDropsUI === "function") window.refreshActiveDropsUI();
      }
    } catch (e) {
      if (typeof showToast === "function") showToast("⚠️ Could not load Explorer roots: " + e);
    }
    await window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
  };

  function renderCloudRootsAndSwitches() {
    const rootsBox = document.getElementById("cloud-roots-list");
    const dlnaChk = document.getElementById("cloud-dlna-toggle");
    const cloudChk = document.getElementById("cloud-server-toggle");
    const dlnaBadge = document.getElementById("cloud-dlna-status-pill");
    if (dlnaChk) dlnaChk.checked = Boolean(window.cloudState.dlna.enabled);
    if (cloudChk) cloudChk.checked = Boolean(window.cloudState.cloudEnabled);
    if (dlnaBadge) {
      dlnaBadge.innerText = window.cloudState.dlna.enabled
        ? `📺 DLNA ON (${window.cloudState.dlna.friendly_name || "Fieldkit Media"})`
        : "📺 DLNA OFF (0% CPU)";
      dlnaBadge.style.borderColor = window.cloudState.dlna.enabled ? "#10b981" : "var(--border)";
      dlnaBadge.style.color = window.cloudState.dlna.enabled ? "#a7f3d0" : "#9ca3af";
    }
    if (!rootsBox) return;

    const allR = window.cloudState.roots || [];
    const vaultR = allR.filter(r => r.section === "vault" || (!r.section && r.builtin && !r.computer_wide));
    const mountR = allR.filter(r => r.section === "mounted" || (!r.builtin && !r.computer_wide));
    const pcR = allR.filter(r => r.section === "computer" || r.computer_wide);

    const renderItem = (r) => {
      const active = r.id === window.cloudState.rootId ? "active" : "";
      const rmBtn = !r.builtin
        ? `<span class="del-btn" onclick="event.stopPropagation(); removeCloudRoot('${_escArg(r.id)}')" title="Unmount folder">✖</span>`
        : "";
      const dlnaTag = r.dlna ? '<span title="Shared over DLNA (Roku/VLC)" style="font-size:0.68rem;">📺</span>' : "";
      return `
        <button class="cloud-root-btn ${active}" onclick="loadCloudDir('${_escArg(r.id)}', '')" title="${_esc(r.path || "")}">
          <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${_esc(r.icon || "📁")} ${_esc(r.label)}</span>
          <span style="display:flex;align-items:center;gap:4px;">${dlnaTag}${rmBtn}</span>
        </button>`;
    };

    let html = `<div class="cloud-sec-hdr">Vault &amp; Downloaded</div>` + vaultR.map(renderItem).join("");
    if (mountR.length) html += `<div class="cloud-sec-hdr">Mounted Shares</div>` + mountR.map(renderItem).join("");
    if (pcR.length) html += `<div class="cloud-sec-hdr">This Computer (Local)</div>` + pcR.map(renderItem).join("");
    rootsBox.innerHTML = html;
  }

  window.toggleCloudServices = async function () {
    const dlnaEn = Boolean((document.getElementById("cloud-dlna-toggle") || {}).checked);
    const cloudEn = Boolean((document.getElementById("cloud-server-toggle") || {}).checked);
    try {
      const res = await fetch("/api/dlna/toggle", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dlna_enabled: dlnaEn, cloud_enabled: cloudEn }),
      });
      const d = await _safeJson(res);
      if (d && d.ok) {
        window.cloudState.dlna = d.dlna || { enabled: dlnaEn };
        window.cloudState.cloudEnabled = Boolean(d.cloud_enabled);
        renderCloudRootsAndSwitches();
        if (cloudEn) await window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
        if (typeof refreshStatus === "function") refreshStatus();
      } else {
        if (typeof showToast === "function") showToast("⚠️ " + ((d && d.error) || "Could not update Cloud/DLNA state."));
      }
    } catch (e) {
      if (typeof showToast === "function") showToast("⚠️ Cloud/DLNA toggle failed: " + e);
    }
  };

  window.addCustomCloudRoot = async function () {
    let picked = "";
    try {
      const br = await fetch("/workspace/browse_folder");
      const bd = await _safeJson(br);
      if (bd.ok && bd.path) picked = bd.path;
    } catch (e) {}
    if (!picked) picked = prompt("Enter a PC folder path to mount into Explorer & DLNA (e.g. D:/Movies or C:/Users/You/Pictures):");
    if (!picked || !picked.trim()) return;
    try {
      const res = await fetch("/api/cloud_files/roots/add", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path: picked.trim(), cloud: true, dlna: true }),
      });
      const d = await _safeJson(res);
      if (!d.ok) return alert(d.error || "Could not add folder");
      await window.refreshCloudView();
    } catch (e) {
      alert("Mount error: " + e);
    }
  };

  window.removeCloudRoot = async function (rid) {
    if (!confirm("Unmount this PC folder from Explorer / DLNA? (Does NOT delete any files on disk.)")) return;
    try {
      await fetch("/api/cloud_files/roots/remove", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: rid }),
      });
      if (window.cloudState.rootId === rid) window.cloudState.rootId = "vault_files";
      await window.refreshCloudView();
    } catch (e) {
      if (typeof showToast === "function") showToast("⚠️ Unmount failed: " + e);
    }
  };

  window.setCloudViewMode = function (mode) {
    window.cloudState.viewMode = mode === "list" ? "list" : "grid";
    window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
  };

  window.setCloudSort = function (val) {
    const parts = String(val || "name:asc").split(":");
    window.cloudState.sortBy = parts[0] || "name";
    window.cloudState.sortDir = parts[1] || "asc";
    window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
  };

  window.goCloudParentDir = function () {
    if (!window.cloudState.relPath) return;
    window.loadCloudDir(window.cloudState.rootId, window.cloudState.parentRelPath || "");
  };

  window.openCloudEntryByIndex = function (idx) {
    const it = (window.cloudState.entries || [])[idx];
    if (!it) return;
    if (it.is_dir) {
      window.loadCloudDir(window.cloudState.rootId, it.rel_path);
      return;
    }
    if (typeof window.explorerOpenMediaPreview === "function") {
      window.explorerOpenMediaPreview(window.cloudState.rootId, it.rel_path, it.name, it.kind, it.stream_url, Boolean(it.can_edit));
    } else {
      window.open(it.stream_url, "_blank");
    }
  };

  window.previewCloudEntry = function (rootId, relPath, name, kind, streamUrl) {
    if (typeof window.explorerOpenMediaPreview === "function") {
      window.explorerOpenMediaPreview(rootId, relPath, name, kind, streamUrl, false);
    } else {
      window.open(streamUrl, "_blank");
    }
  };

  window.loadCloudDir = async function (rootId, relPath) {
    const _eb = document.getElementById("cloud-entries-box");
    if (_eb) _eb.removeAttribute("data-fh-drops-view");
    window.cloudState.rootId = rootId || "vault_files";
    window.cloudState.relPath = relPath || "";
    renderCloudRootsAndSwitches();
    const q = ((document.getElementById("cloud-search-input") || {}).value || "").trim();
    const box = document.getElementById("cloud-entries-box");
    const crumbsEl = document.getElementById("cloud-breadcrumbs");
    const statsEl = document.getElementById("cloud-folder-stats");
    const upBtn = document.getElementById("cloud-up-btn");
    if (!box) return;
    box.innerHTML = '<div style="color:#9ca3af;padding:12px;">⏳ Loading files...</div>';

    try {
      const params = new URLSearchParams({
        root_id: String(window.cloudState.rootId || ""),
        path: String(window.cloudState.relPath || ""),
        search: String(q || ""),
        kind: String(window.cloudState.kindFilter || "all"),
        sort_by: String(window.cloudState.sortBy || "name"),
        sort_dir: String(window.cloudState.sortDir || "asc"),
      });
      const res = await fetch(`/api/cloud_files/list?${params.toString()}`);
      const d = await res.json().catch(() => null);
      if (!res.ok || !d || !d.ok) {
        box.innerHTML = `<div class="issue-alert">${_esc((d && d.error) || (!res.ok ? `HTTP ${res.status}` : "Explorer unavailable"))}</div>`;
        return;
      }

      window.cloudState.entries = d.entries || [];
      window.cloudState.counts = d.counts || {};
      window.cloudState.parentRelPath = d.parent_rel_path || "";
      if (upBtn) upBtn.disabled = !window.cloudState.relPath;

      if (crumbsEl) {
        crumbsEl.innerHTML = (d.breadcrumbs || []).map((c, idx) =>
          `${idx > 0 ? '<span style="color:#6b7280;"> / </span>' : ""}<button class="secondary small-btn" onclick="loadCloudDir('${_escArg(window.cloudState.rootId)}', '${_escArg(c.rel_path)}')">${_esc(c.label)}</button>`
        ).join("");
      }

      if (statsEl) {
        const c = d.counts || {};
        const bits = [];
        if (c.folders) bits.push(`📁 ${c.folders}`);
        if (c.image) bits.push(`🖼️ ${c.image}`);
        if (c.video) bits.push(`🎬 ${c.video}`);
        if (c.audio) bits.push(`🎵 ${c.audio}`);
        if (c.doc) bits.push(`📄 ${c.doc}`);
        if (c.code) bits.push(`💻 ${c.code}`);
        statsEl.innerText = bits.length ? `${d.total || 0} item(s) · ` + bits.join(" · ") : `${d.total || 0} item(s)`;
      }

      const items = window.cloudState.entries;
      if (!items.length) {
        box.className = "";
        box.innerHTML = '<div style="color:#9ca3af;padding:28px;text-align:center;">📂 Folder is empty (or no files match your filter) — drag &amp; drop files anywhere here or click <b>⬆️ Upload</b>!</div>';
        return;
      }

      const rid = _escArg(window.cloudState.rootId);
      if (window.cloudState.viewMode === "list") {
        box.className = "";
        box.innerHTML = `<div style="display:flex;flex-direction:column;gap:6px;">` + items.map((it, idx) => {
          const rp = _escArg(it.rel_path);
          const nm = _escArg(it.name);
          const su = _escArg(it.stream_url);
          const loreBtns = it.can_lore
            ? `<button class="secondary small-btn" onclick="event.stopPropagation(); pinCloudFileToLore('${rid}', '${rp}', 'core')" title="Pin as 24/7 CORE">🟣</button>
               <button class="secondary small-btn" onclick="event.stopPropagation(); pinCloudFileToLore('${rid}', '${rp}', 'lore')" title="Add to LORE RAG">🟢</button>`
            : "";
          const imgListBtns = it.can_visual_asset
            ? `<button class="secondary small-btn" onclick="event.stopPropagation(); setCloudImageAsAsset('${rid}', '${rp}', 'avatar')" title="Set as Avatar (Lossless)">👤</button>
               <button class="secondary small-btn" onclick="event.stopPropagation(); setCloudImageAsAsset('${rid}', '${rp}', 'wallpaper')" title="Set as Wallpaper (Lossless)">🌄</button>`
            : "";
          const revListBtn = window.cloudState.isLocalClient
            ? `<button class="secondary small-btn" onclick="event.stopPropagation(); revealCloudEntryInExplorer('${rid}', '${rp}')" title="Open / Reveal in File Explorer">📂</button>`
            : "";
          const renBtn = `<button class="secondary small-btn" onclick="event.stopPropagation(); renameCloudEntry('${rid}', '${rp}', '${nm}')" title="Rename">✏️</button>`;
          const chatBtn = !it.is_dir
            ? `<button class="small-btn" onclick="event.stopPropagation(); attachCloudFileToChat('${rid}', '${rp}', '${nm}', '${_escArg(it.kind)}', '${su}')" title="Attach to Chat">💬</button>
               ${imgListBtns}${revListBtn}${renBtn}
               <button class="secondary small-btn" onclick="event.stopPropagation(); openFileHostShareModal('${rid}', '${rp}', '${nm}', ${Number(it.size || 0)})" title="Share Online (Multi-Host)">☁️</button>
               <a href="${_esc(it.stream_url)}?download=1" onclick="event.stopPropagation()"><button class="secondary small-btn" title="Download">⬇️</button></a>`
            : `${revListBtn}${renBtn}`;
          return `
            <div class="cloud-list-row" onclick="openCloudEntryByIndex(${idx})" style="cursor:pointer;">
              <div style="display:flex;align-items:center;gap:8px;min-width:0;flex:1;">
                <span>${iconForKind(it.kind, it.ext)}</span>
                <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:600;" title="${_esc(it.name)}">${_esc(it.name)}</span>
              </div>
              <span style="color:#9ca3af;font-size:0.72rem;white-space:nowrap;">${fmtDate(it.mtime)}</span>
              <span style="color:#9ca3af;font-size:0.74rem;white-space:nowrap;min-width:62px;text-align:right;">${it.is_dir ? "Folder" : fmtSize(it.size)}</span>
              <div style="display:flex;gap:4px;">${chatBtn}${loreBtns}<button class="secondary small-btn" onclick="event.stopPropagation(); deleteCloudEntry('${rid}', '${rp}')" title="Move to Trash">🗑️</button></div>
            </div>`;
        }).join("") + `</div>`;
      } else {
        box.className = "cloud-grid";
        box.innerHTML = items.map((it, idx) => {
          const rp = _escArg(it.rel_path);
          const nm = _escArg(it.name);
          const su = _escArg(it.stream_url);
          let thumb = `<span>${iconForKind(it.kind, it.ext)}</span>`;
          if (!it.is_dir && it.kind === "image") {
            thumb = `<img src="${_esc(it.stream_url)}" loading="lazy" alt="${_esc(it.name)}">`;
          } else if (!it.is_dir && it.kind === "video") {
            thumb = `<div class="cloud-media-badge">🎬<span class="cloud-play-pill">▶ Play</span></div>`;
          } else if (!it.is_dir && it.kind === "audio") {
            thumb = `<div class="cloud-media-badge">🎵<span class="cloud-play-pill">▶ Listen</span></div>`;
          }
          const imgBtns = it.can_visual_asset
            ? `<button class="secondary small-btn" style="padding:3px 6px;" onclick="setCloudImageAsAsset('${rid}', '${rp}', 'avatar')" title="Set as Companion Avatar (Lossless)">👤</button>
               <button class="secondary small-btn" style="padding:3px 6px;" onclick="setCloudImageAsAsset('${rid}', '${rp}', 'wallpaper')" title="Set as Background Wallpaper (Lossless)">🌄</button>`
            : "";
          const revealBtn = window.cloudState.isLocalClient
            ? `<button class="secondary small-btn" style="padding:3px 6px;" onclick="revealCloudEntryInExplorer('${rid}', '${rp}')" title="Open / Reveal in File Explorer">📂</button>`
            : "";
          const renBtn = `<button class="secondary small-btn" style="padding:3px 6px;" onclick="renameCloudEntry('${rid}', '${rp}', '${nm}')" title="Rename">✏️</button>`;
          const actions = it.is_dir
            ? `<div style="display:flex;gap:4px;margin-top:2px;" onclick="event.stopPropagation()">${revealBtn}${renBtn}</div>`
            : `<div style="display:flex;gap:4px;margin-top:2px;flex-wrap:wrap;" onclick="event.stopPropagation()">
                 <button class="small-btn" style="flex:1;" onclick="attachCloudFileToChat('${rid}', '${rp}', '${nm}', '${_escArg(it.kind)}', '${su}')" title="Attach to Chat">💬</button>
                 <button class="secondary small-btn" style="padding:3px 6px;" onclick="openFileHostShareModal('${rid}', '${rp}', '${nm}', ${Number(it.size || 0)})" title="Share Online (Multi-Host)">☁️</button>
                 ${imgBtns}
                 ${it.can_lore ? `<button class="secondary small-btn" style="padding:3px 6px;" onclick="pinCloudFileToLore('${rid}', '${rp}', 'lore')" title="Pin to LORE">🟢</button>` : ""}
                 ${revealBtn}${renBtn}
               </div>`;
          return `
            <div class="cloud-card" onclick="openCloudEntryByIndex(${idx})">
              <div class="cloud-thumb">${thumb}</div>
              <div style="font-size:0.78rem;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${_esc(it.name)}">${_esc(it.name)}</div>
              <div style="font-size:0.69rem;color:#9ca3af;display:flex;justify-content:space-between;">
                <span>${it.is_dir ? "Folder" : fmtSize(it.size)}</span>
                <span class="del-btn" onclick="event.stopPropagation(); deleteCloudEntry('${rid}', '${rp}')" title="Move to Trash">🗑️</span>
              </div>
              ${actions}
            </div>`;
        }).join("");
      }
    } catch (e) {
      box.innerHTML = `<div class="issue-alert">Error loading Explorer: ${_esc(String(e))}</div>`;
    }
  };

  window.uploadCloudFilesList = async function (files) {
    const arr = Array.from(files || []);
    if (!arr.length) return;
    await runWithActivityFeedback("cloud_up", `Uploading ${arr.length} file(s) to Explorer`, async () => {
      for (const f of arr) {
        const fd = new FormData();
        fd.append("file", f);
        await fetch(`/api/cloud_files/upload?root_id=${encodeURIComponent(window.cloudState.rootId)}&rel_path=${encodeURIComponent(window.cloudState.relPath)}`, {
          method: "POST",
          body: fd,
        });
      }
      await window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
    });
  };

  window.createCloudFolder = async function () {
    const name = prompt("New folder name:");
    if (!name || !name.trim()) return;
    try {
      const r = await fetch("/api/cloud_files/mkdir", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: window.cloudState.rootId, rel_path: window.cloudState.relPath, name: name.trim() }),
      });
      const d = await _safeJson(r);
      if (!d.ok && typeof showToast === "function") showToast("⚠️ " + (d.error || "Could not create folder"));
      await window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
    } catch (e) {
      if (typeof showToast === "function") showToast("⚠️ Folder error: " + e);
    }
  };

  window.renameCloudEntry = async function (rootId, relPath, currentName) {
    const nextName = prompt("Rename to:", currentName || "");
    if (!nextName || !nextName.trim() || nextName.trim() === currentName) return;
    try {
      const r = await fetch("/api/cloud_files/rename", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: rootId, rel_path: relPath, new_name: nextName.trim() }),
      });
      const d = await _safeJson(r);
      if (!d.ok) {
        alert(d.error || "Rename failed");
      } else if (typeof showToast === "function") {
        showToast(`✏️ Renamed to '${d.new_name}'`);
      }
      await window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
    } catch (e) {
      alert("Rename error: " + e);
    }
  };

  window.deleteCloudEntry = async function (rootId, relPath) {
    if (!confirm(`Move '${relPath}' to Trash / Recycle Bin?`)) return;
    try {
      const r = await fetch("/api/cloud_files/delete", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: rootId, rel_path: relPath }),
      });
      const d = await _safeJson(r);
      if (!d.ok && typeof showToast === "function") showToast("⚠️ " + (d.error || "Delete failed"));
      await window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
    } catch (e) {
      if (typeof showToast === "function") showToast("⚠️ Delete error: " + e);
    }
  };

  window.pinCloudFileToLore = async function (rootId, relPath, mode) {
    await runWithActivityFeedback("cloud_lore", `Pinning to ${mode.toUpperCase()}`, async () => {
      const res = await fetch("/api/cloud_files/to_lore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: rootId, rel_path: relPath, mode }),
      });
      const d = await _safeJson(res);
      if (!d.ok) throw new Error(d.error || "Failed");
      window.lastPdfStateHash = "";
      if (typeof refreshStatus === "function") await refreshStatus();
    });
  };

  window.showPhoneConnectModal = function () {
    const url = window.cloudState.lanUrl || window.currentLanUrl || window.location.origin;
    const m3u = url.replace(/\/$/, "") + "/cloud/playlist.m3u";
    const modal = document.getElementById("cloud-preview-modal");
    const titleEl = document.getElementById("cloud-prev-title");
    const bodyEl = document.getElementById("cloud-prev-body");
    const dlEl = document.getElementById("cloud-prev-dl");
    if (!modal || !bodyEl) return;
    if (titleEl) titleEl.innerText = "📱 Connect Any Phone, VLC or Roku TV on Wi-Fi";
    if (dlEl) { dlEl.style.display = "inline-block"; dlEl.href = m3u; dlEl.download = "Fieldkit_Media.m3u"; }
    bodyEl.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:12px;font-size:0.84rem;">
        <div class="card">
          <b>1. iPhone (Safari) &amp; Android (Chrome / Firefox)</b>
          <div style="margin-top:6px;">Connect to the same Wi-Fi and open:</div>
          <div style="display:flex;gap:6px;margin-top:6px;">
            <input readonly value="${_esc(url)}" style="flex:1;font-family:monospace;color:#38bdf8;">
            <button class="small-btn" onclick="navigator.clipboard && navigator.clipboard.writeText('${_escArg(url)}')">📋 Copy</button>
          </div>
        </div>
        <div class="card">
          <b>2. Roku TV (Roku Media Player) &amp; VLC Local Network</b>
          <div style="margin-top:6px;color:#cbd5e1;">Flip <b>📺 DLNA ON</b> in Explorer (or ask your companion <i>"turn on DLNA"</i>). Open <b>Roku Media Player</b> on your TV or <b>VLC → Local Network → UPnP</b> and pick <b>Fieldkit Media</b>!</div>
          <div style="font-size:0.74rem;color:#fde68a;margin-top:6px;">Tip: On Windows, set your Wi-Fi network profile to <b>Private</b> so Windows Firewall allows local SSDP multicast (UDP 1900).</div>
        </div>
        <div class="card">
          <b>3. VLC Direct Playlist Fallback (.m3u — works even if a router blocks multicast)</b>
          <div style="display:flex;gap:6px;margin-top:6px;">
            <input readonly value="${_esc(m3u)}" style="flex:1;font-family:monospace;color:#a7f3d0;">
            <button class="small-btn" onclick="navigator.clipboard && navigator.clipboard.writeText('${_escArg(m3u)}')">📋 Copy .M3U</button>
          </div>
        </div>
      </div>`;
    modal.style.display = "flex";
  };

  window.setCloudKindFilter = function (kind) {
    window.cloudState.kindFilter = kind || "all";
    document.querySelectorAll(".cloud-kind-pill").forEach(b => b.classList.toggle("active", b.getAttribute("data-kind") === window.cloudState.kindFilter));
    window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
  };

  window.setCloudImageAsAsset = async function (rootId, relPath, kind) {
    const fname = String(relPath || "").split("/").pop() || (kind === "avatar" ? "avatar.png" : "wallpaper.png");
    if (typeof window.openAssetCropPopup === "function") {
      await window.openAssetCropPopup(kind, { rootId, relPath, filename: fname });
      return;
    }
    try {
      const r = await fetch("/api/cloud_files/set_as_asset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: rootId, rel_path: relPath, kind }),
      });
      const d = await _safeJson(r);
      if (d && d.ok) {
        if (d.config) window.workspaceConfig = Object.assign({}, window.workspaceConfig || {}, d.config);
        const cfg = window.workspaceConfig || {};
        if (typeof applyThemeObject === "function") {
          applyThemeObject(cfg.theme_colors, cfg.wallpaper_url, cfg.wallpaper_opacity, cfg.avatar_url, cfg.ai_name);
        }
        if (typeof refreshStatus === "function") refreshStatus();
        if (typeof showToast === "function") showToast(`✨ ${d.message || ("Applied as " + kind)}`);
      } else {
        alert((d && d.error) || "Could not set image.");
      }
    } catch (e) {
      alert("Error applying image: " + e);
    }
  };

  window.revealCloudEntryInExplorer = async function (rootId, relPath) {
    try {
      const r = await fetch("/api/cloud_files/reveal", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: rootId, rel_path: relPath || "" }),
      });
      const d = await _safeJson(r);
      if (typeof showToast === "function") showToast(d.ok ? `📂 ${d.message}` : `⚠️ ${d.error || "Failed"}`);
    } catch (e) {
      if (typeof showToast === "function") showToast("⚠️ Reveal failed: " + e);
    }
  };
})();

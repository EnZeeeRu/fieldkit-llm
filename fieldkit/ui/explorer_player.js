/* fieldkit/ui/explorer_player.js — Modular Multimedia Player, Docked Audio Bar, Video Studio & Doc/Code Editor (v7.15 Lamppost) */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  window.explorerMediaState = {
    audioQueue: [],
    audioIndex: -1,
    audioLoop: false,
    videoQueue: [],
    videoIndex: -1,
    imageQueue: [],
    imageIndex: -1,
    activeEditor: null,
  };

  function _esc(s) {
    return typeof escapeHtml === "function"
      ? escapeHtml(String(s == null ? "" : s))
      : String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  function _fmtTime(sec) {
    const n = Number(sec || 0);
    if (!isFinite(n) || n < 0) return "0:00";
    const m = Math.floor(n / 60);
    const s = Math.floor(n % 60);
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  function _getEntries() {
    return (window.cloudState && Array.isArray(window.cloudState.entries)) ? window.cloudState.entries : [];
  }

  function ensureAudioDock() {
    let dock = document.getElementById("explorer-audio-dock");
    if (dock) return dock;
    dock = document.createElement("div");
    dock.id = "explorer-audio-dock";
    dock.className = "explorer-audio-dock";
    dock.innerHTML = `
      <audio id="exp-audio-el" preload="metadata"></audio>
      <div class="exp-audio-info">
        <span class="exp-audio-badge">🎵</span>
        <div style="min-width:0;">
          <div id="exp-audio-title" class="exp-audio-title">No track loaded</div>
          <div id="exp-audio-sub" class="exp-audio-sub">Explorer Audio Deck</div>
        </div>
      </div>
      <div class="exp-audio-controls">
        <button class="secondary small-btn" onclick="explorerAudioStep(-1)" title="Previous track">⏮</button>
        <button class="small-btn" id="exp-audio-playbtn" onclick="explorerAudioTogglePlay()" title="Play / Pause">▶</button>
        <button class="secondary small-btn" onclick="explorerAudioStep(1)" title="Next track">⏭</button>
        <span id="exp-audio-time" class="exp-audio-time">0:00 / 0:00</span>
        <input type="range" id="exp-audio-seek" min="0" max="100" value="0" step="0.2" class="exp-audio-seek">
        <button class="secondary small-btn" id="exp-audio-loopbtn" onclick="explorerAudioToggleLoop()" title="Toggle Loop">🔁</button>
        <input type="range" id="exp-audio-vol" min="0" max="1" step="0.05" value="0.9" class="exp-audio-vol" title="Volume">
        <a id="exp-audio-dl" href="#" download><button class="secondary small-btn" title="Download Track">⬇️</button></a>
        <button class="secondary small-btn" onclick="explorerAudioClose()" title="Close Player">✖</button>
      </div>`;
    document.body.appendChild(dock);

    const aud = document.getElementById("exp-audio-el");
    const seek = document.getElementById("exp-audio-seek");
    const vol = document.getElementById("exp-audio-vol");
    const playBtn = document.getElementById("exp-audio-playbtn");
    const timeEl = document.getElementById("exp-audio-time");

    if (aud) {
      aud.volume = 0.9;
      aud.addEventListener("timeupdate", () => {
        if (!aud.duration || !isFinite(aud.duration)) return;
        if (seek) seek.value = String((aud.currentTime / aud.duration) * 100);
        if (timeEl) timeEl.innerText = `${_fmtTime(aud.currentTime)} / ${_fmtTime(aud.duration)}`;
      });
      aud.addEventListener("play", () => { if (playBtn) playBtn.innerText = "⏸"; });
      aud.addEventListener("pause", () => { if (playBtn) playBtn.innerText = "▶"; });
      aud.addEventListener("ended", () => {
        if (window.explorerMediaState.audioLoop) {
          aud.currentTime = 0;
          aud.play().catch(() => {});
        } else {
          window.explorerAudioStep(1);
        }
      });
    }
    if (seek && aud) {
      seek.addEventListener("input", () => {
        if (aud.duration && isFinite(aud.duration)) {
          aud.currentTime = (parseFloat(seek.value) / 100) * aud.duration;
        }
      });
    }
    if (vol && aud) {
      vol.addEventListener("input", () => { aud.volume = parseFloat(vol.value); });
    }
    return dock;
  }

  window.explorerPlayAudioEntry = function (rootId, relPath, name, streamUrl) {
    const dock = ensureAudioDock();
    const aud = document.getElementById("exp-audio-el");
    const titleEl = document.getElementById("exp-audio-title");
    const subEl = document.getElementById("exp-audio-sub");
    const dlEl = document.getElementById("exp-audio-dl");

    const allAudios = _getEntries().filter(e => !e.is_dir && e.kind === "audio");
    if (allAudios.length) {
      window.explorerMediaState.audioQueue = allAudios.map(e => ({
        rootId: (window.cloudState && window.cloudState.rootId) || rootId,
        relPath: e.rel_path, name: e.name, streamUrl: e.stream_url,
      }));
      const idx = window.explorerMediaState.audioQueue.findIndex(x => x.relPath === relPath);
      window.explorerMediaState.audioIndex = idx >= 0 ? idx : 0;
    } else {
      window.explorerMediaState.audioQueue = [{ rootId, relPath, name, streamUrl }];
      window.explorerMediaState.audioIndex = 0;
    }

    const qLen = window.explorerMediaState.audioQueue.length;
    const qPos = window.explorerMediaState.audioIndex + 1;
    if (titleEl) titleEl.innerText = name || "Audio Track";
    if (subEl) subEl.innerText = `Track ${qPos} of ${qLen} · ${rootId}`;
    if (dlEl) { dlEl.href = streamUrl + "?download=1"; dlEl.download = name || "audio"; }
    dock.classList.add("open");
    if (aud) {
      aud.src = streamUrl;
      aud.play().catch(() => {});
    }
  };

  window.explorerAudioTogglePlay = function () {
    const aud = document.getElementById("exp-audio-el");
    if (!aud) return;
    if (aud.paused) aud.play().catch(() => {});
    else aud.pause();
  };

  window.explorerAudioToggleLoop = function () {
    window.explorerMediaState.audioLoop = !window.explorerMediaState.audioLoop;
    const btn = document.getElementById("exp-audio-loopbtn");
    if (btn) btn.style.borderColor = window.explorerMediaState.audioLoop ? "var(--accent-soft)" : "";
  };

  window.explorerAudioStep = function (delta) {
    const q = window.explorerMediaState.audioQueue || [];
    if (!q.length) return;
    const nextIdx = (window.explorerMediaState.audioIndex + delta + q.length) % q.length;
    window.explorerMediaState.audioIndex = nextIdx;
    const trk = q[nextIdx];
    const aud = document.getElementById("exp-audio-el");
    const titleEl = document.getElementById("exp-audio-title");
    const subEl = document.getElementById("exp-audio-sub");
    const dlEl = document.getElementById("exp-audio-dl");
    if (titleEl) titleEl.innerText = trk.name;
    if (subEl) subEl.innerText = `Track ${nextIdx + 1} of ${q.length} · ${trk.rootId}`;
    if (dlEl) { dlEl.href = trk.streamUrl + "?download=1"; dlEl.download = trk.name; }
    if (aud) { aud.src = trk.streamUrl; aud.play().catch(() => {}); }
  };

  window.explorerAudioClose = function () {
    const aud = document.getElementById("exp-audio-el");
    const dock = document.getElementById("explorer-audio-dock");
    if (aud) { aud.pause(); aud.removeAttribute("src"); }
    if (dock) dock.classList.remove("open");
  };

  window.explorerOpenImageGallery = function (rootId, relPath, name, streamUrl) {
    const imgs = _getEntries().filter(e => !e.is_dir && e.kind === "image").map(e => ({
      rootId: (window.cloudState && window.cloudState.rootId) || rootId,
      relPath: e.rel_path,
      title: e.name,
      src: e.stream_url,
    }));
    let idx = imgs.findIndex(x => x.relPath === relPath);
    if (idx < 0) {
      imgs.unshift({ rootId, relPath, title: name, src: streamUrl });
      idx = 0;
    }
    window.explorerMediaState.imageQueue = imgs;
    window.explorerMediaState.imageIndex = idx;
    if (typeof window.openMediaLightbox === "function") {
      window.openMediaLightbox(streamUrl, name, { rootId, relPath, gallery: imgs, index: idx });
    } else {
      window.open(streamUrl, "_blank");
    }
  };

  window.explorerSetVideoSpeed = function (rate) {
    const v = document.getElementById("exp-video-player");
    if (v) v.playbackRate = Number(rate || 1);
    document.querySelectorAll(".exp-vspeed-btn").forEach(b => {
      b.classList.toggle("active", Number(b.getAttribute("data-rate")) === Number(rate));
    });
  };

  window.explorerVideoPiP = async function () {
    const v = document.getElementById("exp-video-player");
    if (!v) return;
    try {
      if (document.pictureInPictureElement) await document.exitPictureInPicture();
      else if (v.requestPictureInPicture) await v.requestPictureInPicture();
    } catch (e) {
      if (typeof showToast === "function") showToast("⚠️ Picture-in-Picture unavailable in this browser.");
    }
  };

  window.explorerStepVideo = function (delta) {
    const q = window.explorerMediaState.videoQueue || [];
    if (q.length <= 1) return;
    const nextIdx = (window.explorerMediaState.videoIndex + delta + q.length) % q.length;
    window.explorerMediaState.videoIndex = nextIdx;
    const item = q[nextIdx];
    window.explorerOpenMediaPreview(item.rootId, item.relPath, item.name, "video", item.streamUrl, false);
  };

  window.explorerSaveEditedText = async function () {
    const ed = window.explorerMediaState.activeEditor;
    const ta = document.getElementById("exp-text-editor-area");
    const st = document.getElementById("exp-text-editor-status");
    if (!ed || !ta) return;
    if (st) st.innerText = "⏳ Saving file...";
    try {
      const r = await fetch("/api/cloud_files/save_text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ root_id: ed.rootId, rel_path: ed.relPath, content: ta.value }),
      });
      const d = await _safeJson(r);
      if (d.ok) {
        if (st) st.innerHTML = `<span style="color:#a7f3d0;">✅ ${_esc(d.message || "Saved!")}</span>`;
        if (typeof showToast === "function") showToast("💾 " + (d.message || "File saved!"));
        if (typeof window.loadCloudDir === "function" && window.cloudState) {
          window.loadCloudDir(window.cloudState.rootId, window.cloudState.relPath);
        }
      } else {
        if (st) st.innerHTML = `<span style="color:#fca5a5;">⚠️ ${_esc(d.error || "Save failed")}</span>`;
      }
    } catch (e) {
      if (st) st.innerHTML = `<span style="color:#fca5a5;">❌ ${_esc(String(e))}</span>`;
    }
  };

  window.explorerCopyPreviewText = function () {
    const ta = document.getElementById("exp-text-editor-area");
    const pre = document.getElementById("exp-text-preview-pre");
    const txt = ta ? ta.value : (pre ? pre.innerText : "");
    if (navigator.clipboard && txt) {
      navigator.clipboard.writeText(txt).then(() => {
        if (typeof showToast === "function") showToast("📋 Copied file content to clipboard!");
      }).catch(() => {});
    }
  };

  window.explorerOpenMediaPreview = function (rootId, relPath, name, kind, streamUrl, canEdit) {
    if (kind === "image") {
      window.explorerOpenImageGallery(rootId, relPath, name, streamUrl);
      return;
    }
    if (kind === "audio") {
      window.explorerPlayAudioEntry(rootId, relPath, name, streamUrl);
      return;
    }

    const modal = document.getElementById("cloud-preview-modal");
    const titleEl = document.getElementById("cloud-prev-title");
    const bodyEl = document.getElementById("cloud-prev-body");
    const dlEl = document.getElementById("cloud-prev-dl");
    if (!modal || !bodyEl) {
      window.open(streamUrl, "_blank");
      return;
    }
    if (titleEl) titleEl.innerText = name || "Preview";
    if (dlEl) {
      dlEl.style.display = "inline-block";
      dlEl.href = streamUrl + "?download=1";
      dlEl.download = name || "download";
    }

    const lowName = String(name || "").toLowerCase();
    const isHtml = lowName.endsWith(".html") || lowName.endsWith(".htm") || lowName.endsWith(".svg");

    if (kind === "video") {
      const vids = _getEntries().filter(e => !e.is_dir && e.kind === "video").map(e => ({
        rootId: (window.cloudState && window.cloudState.rootId) || rootId,
        relPath: e.rel_path, name: e.name, streamUrl: e.stream_url,
      }));
      if (vids.length) {
        window.explorerMediaState.videoQueue = vids;
        const vIdx = vids.findIndex(x => x.relPath === relPath);
        window.explorerMediaState.videoIndex = vIdx >= 0 ? vIdx : 0;
      }
      const navHtml = vids.length > 1
        ? `<button class="secondary small-btn" onclick="explorerStepVideo(-1)">⏮ Prev</button>
           <button class="secondary small-btn" onclick="explorerStepVideo(1)">Next ⏭</button>`
        : "";
      bodyEl.innerHTML = `
        <video id="exp-video-player" src="${_esc(streamUrl)}" controls playsinline autoplay style="width:100%;max-height:66vh;border-radius:10px;background:#000;"></video>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-top:10px;">
          <div style="display:flex;gap:4px;align-items:center;flex-wrap:wrap;">
            ${navHtml}
            <span style="font-size:0.72rem;color:#9ca3af;margin-left:4px;">Speed:</span>
            ${[0.75, 1, 1.25, 1.5, 2].map(r => `<button class="secondary small-btn exp-vspeed-btn ${r === 1 ? "active" : ""}" data-rate="${r}" onclick="explorerSetVideoSpeed(${r})">${r}x</button>`).join("")}
            <button class="secondary small-btn" onclick="explorerVideoPiP()" title="Picture-in-Picture">📺 PiP</button>
          </div>
          <div style="display:flex;gap:5px;">
            <button class="small-btn" onclick="attachCloudFileToChat('${_esc(rootId)}', '${_esc(relPath)}', '${_esc(name)}', 'video', '${_esc(streamUrl)}')">💬 Send to Chat</button>
            <button class="secondary small-btn" onclick="revealCloudEntryInExplorer('${_esc(rootId)}', '${_esc(relPath)}')">📂 Reveal</button>
          </div>
        </div>
        <div style="font-size:0.72rem;color:#9ca3af;margin-top:6px;">HTTP 206 Byte-Range stream active — scrub instantly on desktop, iPhone Safari, Android &amp; Roku/VLC.</div>`;
    } else if (lowName.endsWith(".pdf")) {
      bodyEl.innerHTML = `
        <iframe src="${_esc(streamUrl)}" style="width:100%;height:70vh;border:none;border-radius:8px;background:#fff;"></iframe>
        <div style="display:flex;justify-content:flex-end;gap:6px;margin-top:8px;">
          <button class="secondary small-btn" onclick="pinCloudFileToLore('${_esc(rootId)}', '${_esc(relPath)}', 'core')">🟣 Pin CORE</button>
          <button class="secondary small-btn" onclick="pinCloudFileToLore('${_esc(rootId)}', '${_esc(relPath)}', 'lore')">🟢 Add LORE</button>
          <button class="small-btn" onclick="attachCloudFileToChat('${_esc(rootId)}', '${_esc(relPath)}', '${_esc(name)}', 'doc', '${_esc(streamUrl)}')">💬 Attach to Chat</button>
        </div>`;
    } else {
      window.explorerMediaState.activeEditor = canEdit ? { rootId, relPath, name } : null;
      bodyEl.innerHTML = '<div style="color:#9ca3af;padding:14px;">⏳ Loading file preview...</div>';
      fetch(streamUrl)
        .then(r => {
          if (!r.ok) throw new Error("HTTP " + r.status);
          return r.text();
        })
        .then(txt => {
          const previewBtn = isHtml
            ? `<button class="secondary small-btn" onclick="window.open('${_esc(streamUrl)}', '_blank')">✨ Live Browser View</button>`
            : "";
          const loreBtns = (lowName.endsWith(".md") || lowName.endsWith(".txt"))
            ? `<button class="secondary small-btn" onclick="pinCloudFileToLore('${_esc(rootId)}', '${_esc(relPath)}', 'core')">🟣 CORE</button>
               <button class="secondary small-btn" onclick="pinCloudFileToLore('${_esc(rootId)}', '${_esc(relPath)}', 'lore')">🟢 LORE</button>`
            : "";
          if (canEdit) {
            bodyEl.innerHTML = `
              <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;flex-wrap:wrap;margin-bottom:8px;">
                <span id="exp-text-editor-status" style="font-size:0.74rem;color:#9ca3af;">Inline Editor · ${txt.length.toLocaleString()} chars</span>
                <div style="display:flex;gap:5px;flex-wrap:wrap;">
                  <button class="small-btn" onclick="explorerSaveEditedText()">💾 Save Changes</button>
                  <button class="secondary small-btn" onclick="explorerCopyPreviewText()">📋 Copy</button>
                  ${previewBtn}${loreBtns}
                  <button class="secondary small-btn" onclick="attachCloudFileToChat('${_esc(rootId)}', '${_esc(relPath)}', '${_esc(name)}', '${_esc(kind)}', '${_esc(streamUrl)}')">💬 Chat</button>
                </div>
              </div>
              <textarea id="exp-text-editor-area" spellcheck="false" style="width:100%;height:62vh;background:#07080d;color:#e5e7eb;border:1px solid var(--border);border-radius:8px;padding:12px;font-family:Consolas,monospace;font-size:0.78rem;line-height:1.45;resize:vertical;"></textarea>`;
            const ta = document.getElementById("exp-text-editor-area");
            if (ta) ta.value = txt.slice(0, 180000);
          } else {
            bodyEl.innerHTML = `
              <div style="display:flex;justify-content:flex-end;gap:5px;margin-bottom:8px;">
                <button class="secondary small-btn" onclick="explorerCopyPreviewText()">📋 Copy</button>
                ${previewBtn}${loreBtns}
              </div>
              <pre id="exp-text-preview-pre" style="max-height:66vh;overflow:auto;background:#07080d;padding:12px;border-radius:8px;color:#e5e7eb;font-size:0.78rem;white-space:pre-wrap;">${_esc(txt.slice(0, 60000))}</pre>`;
          }
        })
        .catch(() => {
          bodyEl.innerHTML = '<div style="color:#fca5a5;padding:12px;">Preview unavailable for this binary file — click <b>⬇️ Download</b> above.</div>';
        });
    }
    modal.style.display = "flex";
  };

  window.closeCloudPreviewModal = function () {
    const modal = document.getElementById("cloud-preview-modal");
    const vid = document.getElementById("exp-video-player");
    if (vid) { try { vid.pause(); } catch (e) {} }
    if (modal) modal.style.display = "none";
  };
})();

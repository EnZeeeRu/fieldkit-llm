/* fieldkit/ui/media.js — Full-Res Media Lightbox, Multi-File Staging Tray, Drag-Drop & Lossless Cropper */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  window.pendingAttachments = [];

  function syncLegacyPendingAttachment() {
    const list = window.pendingAttachments || [];
    if (!list.length) {
      window.pendingAttachment = { name: "", text: "", previewDataUrl: null, mediaUrls: [] };
    } else {
      window.pendingAttachment = {
        name: list.map(a => a.name).join(", "),
        text: list.map(a => a.text || `[Attached: ${a.name}]`).join("\n\n---\n\n"),
        previewDataUrl: (list.find(a => a.mediaUrl || a.previewDataUrl) || {}).mediaUrl
          || (list.find(a => a.previewDataUrl) || {}).previewDataUrl || null,
        mediaUrls: list.filter(a => a.mediaUrl).map(a => a.mediaUrl),
      };
    }
    renderComposerMediaTray();
  }

  function formatBytesShort(b) {
    const n = Number(b || 0);
    if (!n) return "";
    if (n < 1024) return n + " B";
    if (n < 1024 * 1024) return (n / 1024).toFixed(1) + " KB";
    return (n / (1024 * 1024)).toFixed(2) + " MB";
  }

  window.renderComposerMediaTray = function () {
    const tray = document.getElementById("composer-media-tray");
    const legacyBar = document.getElementById("attach-bar");
    if (legacyBar) legacyBar.style.display = "none";
    if (!tray) return;
    const list = window.pendingAttachments || [];
    if (!list.length) {
      tray.style.display = "none";
      tray.innerHTML = "";
      return;
    }
    tray.style.display = "flex";
    tray.innerHTML = list.map((item, idx) => {
      const thumb = item.isImage
        ? `<img src="${escapeHtml(item.mediaUrl || item.previewDataUrl || '')}" alt="${escapeHtml(item.name)}" onclick="openMediaLightbox('${escapeHtml(item.mediaUrl || item.previewDataUrl || '')}', '${escapeHtml(item.name)}')">`
        : `<div class="staging-chip-icon">${item.name.endsWith('.pdf') ? '📕' : (item.name.endsWith('.py') ? '🐍' : '📄')}</div>`;
      const sub = item.parsing
        ? "⏳ Parsing..."
        : (item.isImage
            ? `${item.width && item.height ? item.width + '×' + item.height + 'px' : 'Full-Res Image'}${item.size ? ' · ' + formatBytesShort(item.size) : ''}`
            : `${(item.text || '').length} chars${item.size ? ' · ' + formatBytesShort(item.size) : ''}`);
      return `
        <div class="staging-chip">
          ${thumb}
          <div class="staging-chip-meta">
            <span class="staging-chip-name" title="${escapeHtml(item.name)}">${escapeHtml(item.name)}</span>
            <span class="staging-chip-sub">${escapeHtml(sub)}</span>
          </div>
          <button class="staging-chip-rm" onclick="removePendingAttachment(${idx})" title="Remove">✖</button>
        </div>`;
    }).join("");
  };

  window.removePendingAttachment = function (idx) {
    window.pendingAttachments.splice(idx, 1);
    syncLegacyPendingAttachment();
  };

  window.clearAttachment = function () {
    window.pendingAttachments = [];
    syncLegacyPendingAttachment();
  };

  window.attachFileObject = function (file) {
    if (!file) return;
    const item = {
      name: file.name || ("pasted_" + Date.now() + ".png"),
      size: file.size || 0,
      isImage: (file.type || "").startsWith("image/") || /\.(png|jpe?g|webp|gif|bmp|avif)$/i.test(file.name || ""),
      previewDataUrl: null,
      mediaUrl: null,
      width: 0,
      height: 0,
      text: "",
      parsing: true,
    };
    window.pendingAttachments.push(item);
    syncLegacyPendingAttachment();

    const reader = new FileReader();
    reader.onload = async () => {
      if (item.isImage) item.previewDataUrl = reader.result;
      renderComposerMediaTray();
      try {
        const res = await fetch("/parse_attachment", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ filename: item.name, data_base64: reader.result }),
        });
        const data = await _safeJson(res);
        item.text = data.text || `[Attached: ${item.name}]`;
        if (data.media_url) item.mediaUrl = data.media_url;
        if (data.width) item.width = data.width;
        if (data.height) item.height = data.height;
      } catch (e) {
        item.text = `[Attached: ${item.name}]`;
      } finally {
        item.parsing = false;
        syncLegacyPendingAttachment();
      }
    };
    reader.readAsDataURL(file);
  };

  window.attachCloudFileToChat = async function (rootId, relPath, fileName, kind, streamUrl) {
    if (typeof window.switchMainView === "function") window.switchMainView("chat");
    const item = {
      name: fileName,
      size: 0,
      isImage: kind === "image",
      previewDataUrl: kind === "image" ? streamUrl : null,
      mediaUrl: kind === "image" ? streamUrl : null,
      width: 0,
      height: 0,
      text: `[Vault Cloud File: ${rootId}/${relPath}]`,
      parsing: true,
    };
    window.pendingAttachments.push(item);
    syncLegacyPendingAttachment();
    try {
      const resp = await fetch(streamUrl);
      const blob = await resp.blob();
      item.size = blob.size;
      const b64 = await new Promise((resolve) => {
        const r = new FileReader();
        r.onload = () => resolve(r.result);
        r.readAsDataURL(blob);
      });
      const pr = await fetch("/parse_attachment", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: fileName, data_base64: b64 }),
      });
      const pd = await _safeJson(pr);
      item.text = pd.text || item.text;
      if (pd.media_url) item.mediaUrl = pd.media_url;
      if (pd.width) item.width = pd.width;
      if (pd.height) item.height = pd.height;
    } catch (e) {}
    item.parsing = false;
    syncLegacyPendingAttachment();
  };

  window.handleAttachment = function (inputEl) {
    const files = Array.from((inputEl && inputEl.files) || []);
    files.forEach(f => window.attachFileObject(f));
    if (inputEl) inputEl.value = "";
  };

  window._lbActiveMeta = null;
  window.openMediaLightbox = function (src, title, metaObj) {
    window._lbActiveMeta = Object.assign({ src, title }, metaObj || {});
    const lb = document.getElementById("avs-lightbox");
    const img = document.getElementById("lb-img");
    const meta = document.getElementById("lb-meta");
    const dl = document.getElementById("lb-dl-link");
    const prevBtn = document.getElementById("lb-prev-btn");
    const nextBtn = document.getElementById("lb-next-btn");
    if (!lb || !img || !src) return;
    const gal = Array.isArray(window._lbActiveMeta.gallery) ? window._lbActiveMeta.gallery : [];
    const hasNav = gal.length > 1;
    if (prevBtn) prevBtn.style.display = hasNav ? "flex" : "none";
    if (nextBtn) nextBtn.style.display = hasNav ? "flex" : "none";
    const posTag = hasNav ? `[${(window._lbActiveMeta.index || 0) + 1}/${gal.length}] ` : "";
    img.classList.remove("zoomed");
    img.src = src;
    if (dl) { dl.href = src; dl.download = title || "fieldkit_image.png"; }
    if (meta) meta.innerText = posTag + (title || "Full-Resolution Preview");
    img.onload = () => {
      if (meta) meta.innerText = `${posTag}${title || "Image"} — ${img.naturalWidth} × ${img.naturalHeight} px (Original Resolution)`;
    };
    lb.classList.add("open");
  };

  window.stepMediaLightbox = function (delta) {
    const info = window._lbActiveMeta || {};
    const gal = Array.isArray(info.gallery) ? info.gallery : [];
    if (gal.length <= 1) return;
    const nextIdx = ((info.index || 0) + delta + gal.length) % gal.length;
    const item = gal[nextIdx];
    window.openMediaLightbox(item.src, item.title, {
      rootId: item.rootId, relPath: item.relPath, gallery: gal, index: nextIdx,
    });
  };

  window.sendLightboxImageToChat = function () {
    const info = window._lbActiveMeta || {};
    if (info.rootId && info.relPath && typeof window.attachCloudFileToChat === "function") {
      window.closeMediaLightbox();
      window.attachCloudFileToChat(info.rootId, info.relPath, info.title || "image.png", "image", info.src);
    }
  };

  window.closeMediaLightbox = function () {
    const lb = document.getElementById("avs-lightbox");
    if (lb) lb.classList.remove("open");
  };

  window.toggleLightboxZoom = function () {
    const img = document.getElementById("lb-img");
    if (img) img.classList.toggle("zoomed");
  };

  document.addEventListener("click", (e) => {
    const img = e.target && e.target.closest ? e.target.closest(".chat-img") : null;
    if (img && img.src) window.openMediaLightbox(img.src, img.alt || "Chat Image");
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      const cp = document.getElementById("avs-asset-crop-modal");
      if (cp && cp.style.display === "flex" && typeof window.closeAssetCropPopup === "function") {
        window.closeAssetCropPopup(false);
        return;
      }
    }
    const lb = document.getElementById("avs-lightbox");
    if (lb && lb.classList.contains("open")) {
      if (e.key === "Escape") { window.closeMediaLightbox(); return; }
      if (e.key === "ArrowLeft") { window.stepMediaLightbox(-1); return; }
      if (e.key === "ArrowRight") { window.stepMediaLightbox(1); return; }
    }
    if (e.key === "Escape") {
      const pm = document.getElementById("cloud-preview-modal");
      if (pm && pm.style.display === "flex" && typeof window.closeCloudPreviewModal === "function") {
        window.closeCloudPreviewModal();
        return;
      }
      document.querySelectorAll(".leo-popover.open").forEach(p => p.classList.remove("open"));
    }
  });

  let dragDepth = 0;
  window.addEventListener("dragenter", (e) => {
    if (!(e.dataTransfer && Array.from(e.dataTransfer.types || []).includes("Files"))) return;
    e.preventDefault();
    dragDepth++;
    const ov = document.getElementById("global-drop-overlay");
    if (ov) ov.classList.add("visible");
  });
  window.addEventListener("dragover", (e) => {
    if (e.dataTransfer && Array.from(e.dataTransfer.types || []).includes("Files")) e.preventDefault();
  });
  window.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) {
      const ov = document.getElementById("global-drop-overlay");
      if (ov) ov.classList.remove("visible");
    }
  });
  window.addEventListener("drop", (e) => {
    dragDepth = 0;
    const ov = document.getElementById("global-drop-overlay");
    if (ov) ov.classList.remove("visible");
    const files = Array.from((e.dataTransfer && e.dataTransfer.files) || []);
    if (!files.length) return;
    e.preventDefault();
    const cloudView = document.getElementById("view-cloud");
    if (cloudView && cloudView.classList.contains("active") && typeof window.uploadCloudFilesList === "function") {
      window.uploadCloudFilesList(files);
    } else {
      files.forEach(f => window.attachFileObject(f));
    }
  });

  window.uploadOriginalAsset = async function (type) {
    const st = (window.cropState || {})[type];
    if (!st || !st.dataUrl) return alert("Choose an image first!");
    const indEl = document.getElementById(type === "avatar" ? "av-file-indicator" : "wall-file-indicator");
    if (indEl) indEl.innerText = `⏳ Saving untouched original ${st.filename}...`;
    const data = await runWithActivityFeedback("orig_" + type, `Saving Lossless Original ${type.toUpperCase()}`, async () => {
      const res = await fetch("/upload_asset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ asset_type: type, filename: st.filename, data_base64: st.dataUrl, use_original: true }),
      });
      return await _safeJson(res);
    });
    if (data && data.ok) {
      if (indEl) indEl.innerHTML = `✨ <b style="color:#a7f3d0;">Applied Original (Lossless): ${escapeHtml(st.filename)}!</b>`;
      window.workspaceConfig = data.config;
      applyThemeObject(data.config.theme_colors, data.config.wallpaper_url, data.config.wallpaper_opacity, data.config.avatar_url, data.config.ai_name);
      refreshStatus();
    }
  };

  const _origRenderCrop = window.renderCropPreview;
  if (typeof _origRenderCrop === "function") {
    window.renderCropPreview = function (type) {
      const canvas = document.getElementById(type === "avatar" ? "av-crop-canvas" : "wall-crop-canvas");
      if (canvas) {
        const ctx = canvas.getContext("2d");
        if (ctx) { ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high"; }
      }
      const origBtn = document.getElementById(type === "avatar" ? "av-orig-btn" : "wall-orig-btn");
      if (origBtn && window.cropState && window.cropState[type] && window.cropState[type].dataUrl) {
        origBtn.disabled = false;
      }
      return _origRenderCrop(type);
    };
  }


  // =========================================================================
  // v7.12 UNIVERSAL INTERACTIVE CROP & POSITION POPUP (USES KNOWN-WORKING /upload_asset)
  // =========================================================================
  window._assetCropPop = {
    kind: "avatar",
    img: null,
    dataUrl: "",
    filename: "image.png",
    cropRect: { x: 0, y: 0, w: 1, h: 1 },
    prevWallOpacity: null,
    dragging: false,
    dragStartX: 0,
    dragStartY: 0,
    dragInitPanX: 50,
    dragInitPanY: 50,
    dragBound: false,
  };

  function _encodeCloudPath(rootId, relPath) {
    const parts = String(relPath || "").replace(/\\/g, "/").split("/").filter(Boolean).map(encodeURIComponent);
    return `/cloud/stream/${encodeURIComponent(rootId)}/${parts.join("/")}`;
  }

  function _bindCropCanvasDragOnce() {
    const st = window._assetCropPop;
    if (st.dragBound) return;
    const frame = document.getElementById("crop-pop-frame");
    if (!frame) return;
    st.dragBound = true;
    frame.addEventListener("pointerdown", (e) => {
      if (!st.img) return;
      st.dragging = true;
      st.dragStartX = e.clientX;
      st.dragStartY = e.clientY;
      st.dragInitPanX = parseInt((document.getElementById("crop-pop-x") || {}).value || "50", 10);
      st.dragInitPanY = parseInt((document.getElementById("crop-pop-y") || {}).value || "50", 10);
      frame.style.cursor = "grabbing";
      try { frame.setPointerCapture(e.pointerId); } catch (err) {}
    });
    frame.addEventListener("pointermove", (e) => {
      if (!st.dragging) return;
      const dx = e.clientX - st.dragStartX;
      const dy = e.clientY - st.dragStartY;
      const nx = Math.max(0, Math.min(100, Math.round(st.dragInitPanX - dx * 0.45)));
      const ny = Math.max(0, Math.min(100, Math.round(st.dragInitPanY - dy * 0.45)));
      const xEl = document.getElementById("crop-pop-x");
      const yEl = document.getElementById("crop-pop-y");
      if (xEl) xEl.value = String(nx);
      if (yEl) yEl.value = String(ny);
      window.renderAssetCropPopup();
    });
    const endDrag = () => {
      st.dragging = false;
      frame.style.cursor = "grab";
    };
    frame.addEventListener("pointerup", endDrag);
    frame.addEventListener("pointercancel", endDrag);
  }

  window.resetAssetCropPopup = function () {
    const zEl = document.getElementById("crop-pop-zoom");
    const xEl = document.getElementById("crop-pop-x");
    const yEl = document.getElementById("crop-pop-y");
    if (zEl) zEl.value = "100";
    if (xEl) xEl.value = "50";
    if (yEl) yEl.value = "50";
    window.renderAssetCropPopup();
  };

  window.previewAssetCropOpacity = function (val) {
    const num = Math.max(0.05, Math.min(0.90, parseFloat(val) || 0.38));
    const lbl = document.getElementById("crop-pop-op-val");
    if (lbl) lbl.innerText = Math.round(num * 100) + "%";
    document.documentElement.style.setProperty("--wall-opacity", String(num));
  };

  window.renderAssetCropPopup = function () {
    const st = window._assetCropPop;
    const canvas = document.getElementById("crop-pop-canvas");
    if (!st.img || !canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const zoomPct = parseInt((document.getElementById("crop-pop-zoom") || {}).value || "100", 10) || 100;
    const panX = (parseInt((document.getElementById("crop-pop-x") || {}).value || "50", 10) || 0) / 100;
    const panY = (parseInt((document.getElementById("crop-pop-y") || {}).value || "50", 10) || 0) / 100;

    const zLbl = document.getElementById("crop-pop-zoom-val");
    const xLbl = document.getElementById("crop-pop-x-val");
    const yLbl = document.getElementById("crop-pop-y-val");
    if (zLbl) zLbl.innerText = zoomPct + "%";
    if (xLbl) xLbl.innerText = Math.round(panX * 100) + "%";
    if (yLbl) yLbl.innerText = Math.round(panY * 100) + "%";

    const iw = st.img.naturalWidth || st.img.width;
    const ih = st.img.naturalHeight || st.img.height;
    const targetAspect = canvas.width / canvas.height;
    const scaleFrac = zoomPct / 100;

    let cropW = iw * scaleFrac;
    let cropH = cropW / targetAspect;
    if (cropH > ih * scaleFrac) {
      cropH = ih * scaleFrac;
      cropW = cropH * targetAspect;
    }

    const maxLeft = Math.max(0, iw - cropW);
    const maxTop = Math.max(0, ih - cropH);
    const left = maxLeft * panX;
    const top = maxTop * panY;

    st.cropRect = { x: left / iw, y: top / ih, w: cropW / iw, h: cropH / ih };
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(st.img, left, top, cropW, cropH, 0, 0, canvas.width, canvas.height);
  };

  window.closeAssetCropPopup = function (keepOpacity) {
    const modal = document.getElementById("avs-asset-crop-modal");
    const st = window._assetCropPop;
    if (modal) modal.style.display = "none";
    if (!keepOpacity && st.kind === "wallpaper" && st.prevWallOpacity !== null) {
      document.documentElement.style.setProperty("--wall-opacity", String(st.prevWallOpacity));
    }
    st.prevWallOpacity = null;
  };

  window.openAssetCropPopup = async function (kind, sourceObj) {
    const modal = document.getElementById("avs-asset-crop-modal");
    const frame = document.getElementById("crop-pop-frame");
    const canvas = document.getElementById("crop-pop-canvas");
    const titleEl = document.getElementById("crop-pop-title");
    const statusEl = document.getElementById("crop-pop-status");
    const opRow = document.getElementById("crop-pop-opacity-row");
    const opInp = document.getElementById("crop-pop-opacity");
    const opLbl = document.getElementById("crop-pop-op-val");
    const applyBtn = document.getElementById("crop-pop-apply-btn");
    const origBtn = document.getElementById("crop-pop-orig-btn");
    if (!modal || !canvas || !frame) return;

    const isAv = (String(kind || "avatar").toLowerCase() !== "wallpaper");
    const st = window._assetCropPop;
    st.kind = isAv ? "avatar" : "wallpaper";
    st.img = null;
    st.dataUrl = "";
    st.filename = (sourceObj && sourceObj.filename) || (isAv ? "avatar.png" : "wallpaper.png");
    st.cropRect = { x: 0, y: 0, w: 1, h: 1 };

    const curOp = Number((window.workspaceConfig || {}).wallpaper_opacity) || 0.38;
    const initOp = curOp < 0.25 ? 0.38 : curOp;
    st.prevWallOpacity = curOp;

    if (titleEl) titleEl.innerText = isAv ? "🖼️ Adjust & Crop Companion Profile Pic" : "🌌 Adjust & Crop Background Wallpaper";
    if (applyBtn) { applyBtn.disabled = true; applyBtn.innerText = isAv ? "✂️ Crop & Apply Profile Pic" : "✂️ Crop & Apply Wallpaper"; }
    if (origBtn) origBtn.disabled = true;

    if (isAv) {
      frame.style.width = "220px";
      frame.style.height = "220px";
      frame.style.borderRadius = "50%";
      canvas.width = 220;
      canvas.height = 220;
      if (opRow) opRow.style.display = "none";
    } else {
      frame.style.width = "360px";
      frame.style.height = "210px";
      frame.style.borderRadius = "10px";
      canvas.width = 360;
      canvas.height = 210;
      if (opRow) opRow.style.display = "block";
      if (opInp) opInp.value = String(initOp);
      if (opLbl) opLbl.innerText = Math.round(initOp * 100) + "%";
    }

    const zEl = document.getElementById("crop-pop-zoom");
    const xEl = document.getElementById("crop-pop-x");
    const yEl = document.getElementById("crop-pop-y");
    if (zEl) zEl.value = "100";
    if (xEl) xEl.value = "50";
    if (yEl) yEl.value = "50";

    const ctx = canvas.getContext("2d");
    if (ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (statusEl) statusEl.innerText = "⏳ Loading full-resolution image into cropper...";
    modal.style.display = "flex";
    _bindCropCanvasDragOnce();

    try {
      let dataUrl = (sourceObj && sourceObj.dataUrl) || "";
      let fetchUrl = "";

      if (!dataUrl) {
        if (sourceObj && sourceObj.rootId && sourceObj.relPath) {
          fetchUrl = _encodeCloudPath(sourceObj.rootId, sourceObj.relPath);
          if (!sourceObj.filename) st.filename = String(sourceObj.relPath).split("/").pop() || st.filename;
        } else if (sourceObj && sourceObj.url) {
          const rawU = String(sourceObj.url).trim();
          const isSameOrigin = rawU.startsWith("/") || rawU.startsWith(window.location.origin + "/");
          if (isSameOrigin) {
            fetchUrl = rawU.startsWith("/") ? rawU : rawU.slice(window.location.origin.length);
          } else if (/^https?:\/\//i.test(rawU)) {
            if (statusEl) statusEl.innerText = "⏳ Downloading web image into Downloaded Media before cropping...";
            const dr = await fetch("/api/web_search/download_media", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ url: rawU, filename: st.filename, set_as: "" }),
            });
            const dd = await _safeJson(dr);
            if (!dd || !dd.ok || !dd.stream_url) {
              throw new Error((dd && dd.error) || "Could not download remote image.");
            }
            fetchUrl = dd.stream_url;
            if (dd.filename) st.filename = dd.filename;
          }
        }

        if (!fetchUrl) throw new Error("No valid image source provided.");
        const resp = await fetch(fetchUrl);
        if (!resp.ok) throw new Error("HTTP " + resp.status + " while loading image.");
        const blob = await resp.blob();
        dataUrl = await new Promise((resolve, reject) => {
          const reader = new FileReader();
          reader.onload = () => resolve(reader.result);
          reader.onerror = () => reject(new Error("Could not read image bytes."));
          reader.readAsDataURL(blob);
        });
      }

      const img = await new Promise((resolve, reject) => {
        const im = new Image();
        im.onload = () => resolve(im);
        im.onerror = () => reject(new Error("Unsupported or corrupted image file."));
        im.src = dataUrl;
      });

      st.img = img;
      st.dataUrl = dataUrl;
      if (statusEl) {
        statusEl.innerHTML = `✅ Loaded <b style="color:#a7f3d0;">${escapeHtml(st.filename)}</b> (${img.naturalWidth || img.width}×${img.naturalHeight || img.height}px) — drag or use sliders to position:`;
      }
      if (applyBtn) applyBtn.disabled = false;
      if (origBtn) origBtn.disabled = false;
      window.renderAssetCropPopup();
    } catch (e) {
      if (statusEl) statusEl.innerHTML = `<span style="color:#fca5a5;">❌ ${escapeHtml(String(e.message || e))}</span>`;
    }
  };

  window.applyAssetCropPopup = async function (useOriginal) {
    const st = window._assetCropPop;
    const statusEl = document.getElementById("crop-pop-status");
    const applyBtn = document.getElementById("crop-pop-apply-btn");
    const origBtn = document.getElementById("crop-pop-orig-btn");
    if (!st.dataUrl) return;

    if (applyBtn) applyBtn.disabled = true;
    if (origBtn) origBtn.disabled = true;
    if (statusEl) statusEl.innerText = `⏳ Saving ${useOriginal ? "lossless original" : "cropped"} ${st.kind} via /upload_asset...`;

    const payload = {
      asset_type: st.kind,
      filename: st.filename,
      data_base64: st.dataUrl,
      crop: useOriginal ? undefined : st.cropRect,
      use_original: Boolean(useOriginal),
    };
    if (st.kind === "wallpaper") {
      const opInp = document.getElementById("crop-pop-opacity");
      if (opInp) payload.wallpaper_opacity = parseFloat(opInp.value) || 0.38;
    }

    try {
      const res = await fetch("/upload_asset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await _safeJson(res);
      if (!data || !data.ok) throw new Error((data && data.detail) || (data && data.error) || "Upload failed");

      window.workspaceConfig = Object.assign({}, window.workspaceConfig || {}, data.config || {});
      const cfg = window.workspaceConfig;
      if (typeof applyThemeObject === "function") {
        applyThemeObject(cfg.theme_colors, cfg.wallpaper_url, cfg.wallpaper_opacity, cfg.avatar_url, cfg.ai_name);
      }
      const cfgOpInp = document.getElementById("cfg-wall-opacity");
      const cfgOpPct = document.getElementById("wall-opacity-pct");
      if (st.kind === "wallpaper" && cfg.wallpaper_opacity !== undefined) {
        if (cfgOpInp) cfgOpInp.value = String(cfg.wallpaper_opacity);
        if (cfgOpPct) cfgOpPct.innerText = Math.round(Number(cfg.wallpaper_opacity) * 100) + "%";
      }
      window.closeAssetCropPopup(true);
      if (typeof window.closeMediaLightbox === "function") window.closeMediaLightbox();
      if (typeof refreshStatus === "function") refreshStatus();
      if (typeof showToast === "function") {
        showToast(`✨ Applied ${st.filename} as ${st.kind === "avatar" ? "Profile Pic" : "Background Wallpaper"}!`);
      }
    } catch (e) {
      if (statusEl) statusEl.innerHTML = `<span style="color:#fca5a5;">❌ ${escapeHtml(String(e.message || e))}</span>`;
      if (applyBtn) applyBtn.disabled = false;
      if (origBtn) origBtn.disabled = false;
    }
  };

  window.applyLightboxImageAsAsset = async function (kind) {
    const info = window._lbActiveMeta || {};
    if (info.rootId && info.relPath) {
      await window.openAssetCropPopup(kind, {
        rootId: info.rootId,
        relPath: info.relPath,
        filename: info.title || String(info.relPath).split("/").pop() || "image.png",
      });
      return;
    }
    const rawSrc = String(info.src || "").trim();
    if (rawSrc) {
      await window.openAssetCropPopup(kind, { url: rawSrc, filename: info.title || "image.png" });
      return;
    }
    if (typeof showToast === "function") showToast("⚠️ Could not resolve image source to crop.");
  };
})();

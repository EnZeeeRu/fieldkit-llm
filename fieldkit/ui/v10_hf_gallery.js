/* fieldkit/ui/v10_hf_gallery.js — Fieldkit LLM "Hugging Face Everything Box" Live Gallery & Media Studio Picker */
(function () {
  "use strict";

  function byId(id) { return document.getElementById(id); }
  function escHtml(s) {
    return (window.AvsDom && typeof window.AvsDom.escHtml === "function")
      ? window.AvsDom.escHtml(s)
      : String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function _safeJson(r) {
    return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; });
  }

  window.populateGroupedModelSelects = function (modelBag, specialistBag) {
    const bagSel = byId("bag-select");
    if (bagSel && Array.isArray(modelBag) && bagSel.dataset.avsGrouped !== "1") {
      bagSel.dataset.avsGrouped = "1";
      bagSel.innerHTML = "<option value=''>📦 Curated Open-Source LLMs by Ecosystem...</option>";
      const byEco = {};
      modelBag.forEach(function (b) {
        const eco = b.ecosystem || "Open-Source Models";
        if (!byEco[eco]) byEco[eco] = [];
        byEco[eco].push(b);
      });
      Object.keys(byEco).forEach(function (eco) {
        const grp = document.createElement("optgroup");
        grp.label = eco;
        byEco[eco].forEach(function (b) {
          const opt = document.createElement("option");
          opt.value = JSON.stringify(b);
          opt.textContent = b.name;
          grp.appendChild(opt);
        });
        bagSel.appendChild(grp);
      });
    }

    const specSel = byId("specialist-select");
    if (specSel && Array.isArray(specialistBag) && specSel.dataset.avsGrouped !== "1") {
      specSel.dataset.avsGrouped = "1";
      specSel.innerHTML = "<option value=''>🎨/🎵 Curated Image &amp; Music Models...</option>";
      const byEco = {};
      specialistBag.forEach(function (s) {
        const eco = s.ecosystem || (s.type === "music" ? "🎵 Music & Audio" : "🎨 Image Generation");
        if (!byEco[eco]) byEco[eco] = [];
        byEco[eco].push(s);
      });
      Object.keys(byEco).forEach(function (eco) {
        const grp = document.createElement("optgroup");
        grp.label = eco;
        byEco[eco].forEach(function (s) {
          const opt = document.createElement("option");
          opt.value = JSON.stringify(s);
          opt.textContent = s.name;
          grp.appendChild(opt);
        });
        specSel.appendChild(grp);
      });
    }
  };

  window.refreshHfEverythingBoxUI = async function () {
    if (typeof window.refreshKilnStatusUI === 'function') window.refreshKilnStatusUI();
    const imgSel = byId("avs-active-image-model");
    const loraSel = byId("avs-active-lora-model");
    const musSel = byId("avs-active-music-model");
    const countsEl = byId("avs-media-studio-counts");
    try {
      const r = await fetch("/api/hf/gallery");
      const d = await _safeJson(r);
      if (!d || !d.ok) return;
      const inv = d.installed_media || {};
      const imgs = inv.image_models || [];
      const loras = inv.loras || [];
      const mus = inv.music_models || [];

      if (countsEl) {
        countsEl.textContent = "🎨 " + imgs.length + " Image · 🧩 " + loras.length + " LoRA · 🎵 " + mus.length + " Music";
      }
      if (imgSel) {
        imgSel.innerHTML = "<option value=''>Auto (First Installed / SD Bridge / Canvas)</option>"
          + imgs.map(function (m) {
            const tag = m.format === "single_file" ? (" [.safetensors " + (m.arch_guess || "").toUpperCase() + "]") : " [Diffusers]";
            const sel = (d.active_image_model === m.id) ? " selected" : "";
            return "<option value='" + escHtml(m.id) + "'" + sel + ">" + escHtml(m.name + tag) + "</option>";
          }).join("");
      }
      if (loraSel) {
        loraSel.innerHTML = "<option value=''>None (Base Model Only)</option>"
          + loras.map(function (l) {
            const sel = (d.active_lora_model === l.id) ? " selected" : "";
            return "<option value='" + escHtml(l.id) + "'" + sel + ">" + escHtml(l.name + " (" + l.size_mb + " MB)") + "</option>";
          }).join("");
      }
      if (musSel) {
        musSel.innerHTML = "<option value=''>Auto (First Installed / Built-in Synth)</option>"
          + mus.map(function (m) {
            const sel = (d.active_music_model === m.id) ? " selected" : "";
            return "<option value='" + escHtml(m.id) + "'" + sel + ">" + escHtml(m.name + " [" + (m.arch || "audio") + "]") + "</option>";
          }).join("");
      }
    } catch (_) {}
  };

  window.saveActiveMediaModelsUI = async function () {
    const payload = {
      active_image_model: byId("avs-active-image-model") ? byId("avs-active-image-model").value : "",
      active_lora_model: byId("avs-active-lora-model") ? byId("avs-active-lora-model").value : "",
      active_music_model: byId("avs-active-music-model") ? byId("avs-active-music-model").value : "",
    };
    try {
      await fetch("/api/media/models/select", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (typeof window.showToast === "function") window.showToast("🎨/🎵 Saved active Media Studio models (FieldOS synced)!");
    } catch (_) {}
  };

  window.searchHfGalleryUI = async function () {
    const q = byId("hf-gallery-query") ? byId("hf-gallery-query").value.trim() : "";
    const cat = byId("hf-gallery-cat") ? byId("hf-gallery-cat").value : "all";
    const out = byId("hf-gallery-results");
    if (!out) return;
    out.style.display = "flex";
    out.innerHTML = "<div style='font-size:0.74rem;color:#94a3b8;'>⏳ Searching Hugging Face Hub (" + escHtml(cat) + ")...</div>";
    try {
      const r = await fetch("/api/hf/search?q=" + encodeURIComponent(q) + "&category=" + encodeURIComponent(cat) + "&limit=18");
      const d = await _safeJson(r);
      if (!d || !d.ok) {
        out.innerHTML = "<div class='avs-pill-red'>⚠️ " + escHtml((d && d.error) || "Search failed") + "</div>";
        return;
      }
      const list = d.models || [];
      if (!list.length) {
        out.innerHTML = "<div style='font-size:0.74rem;color:#94a3b8;'>No models found for that query.</div>";
        return;
      }
      out.innerHTML = list.map(function (m) {
        const icon = m.type === "image" ? "🎨" : (m.type === "music" ? "🎵" : (m.type === "lora" ? "🧩" : (m.type === "voice" ? "🗣️" : "🧠")));
        const safeRepo = escHtml(m.repo);
        const safeType = escHtml(m.type);
        return "<div class='avs-v9-card' style='padding:7px 9px;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;'>"
          + "<div style='min-width:0;flex:1;'>"
          + "<div style='font-size:0.77rem;font-weight:700;word-break:break-all;'>" + icon + " " + safeRepo + "</div>"
          + "<div style='font-size:0.68rem;color:#94a3b8;'>⬇️ " + escHtml(m.downloads) + " · ❤️ " + escHtml(m.likes) + " · " + escHtml(m.pipeline_tag || m.type) + " · " + escHtml(m.license) + "</div>"
          + "</div>"
          + "<div style='display:flex;gap:5px;flex-shrink:0;'>"
          + "<button class='secondary small-btn' onclick=\"inspectHfGalleryRepoUI('" + safeRepo + "', '" + safeType + "')\">🔍 Files</button>"
          + (m.type === "image" || m.type === "music" ? "<button class='small-btn' onclick=\"pullHfGalleryRepoUI('" + safeRepo + "', '" + safeType + "', '')\">⬇️ Pull Repo</button>" : "")
          + "</div>"
          + "</div>";
      }).join("");
    } catch (e) {
      out.innerHTML = "<div class='avs-pill-red'>❌ " + escHtml(e) + "</div>";
    }
  };

  window.inspectHfGalleryRepoUI = async function (repoId, mtype) {
    const out = byId("hf-gallery-files");
    if (!out) return;
    out.style.display = "block";
    out.innerHTML = "<div style='font-size:0.73rem;color:#bae6fd;'>⏳ Inspecting downloadable weights in <code>" + escHtml(repoId) + "</code>...</div>";
    try {
      const r = await fetch("/api/hf/inspect?repo=" + encodeURIComponent(repoId));
      const d = await _safeJson(r);
      if (!d || !d.ok) {
        out.innerHTML = "<span class='avs-pill-red'>⚠️ " + escHtml((d && d.error) || "Inspect failed") + "</span>";
        return;
      }
      const files = (d.files || []).filter(function (f) {
        const fn = String(f.filename || "").toLowerCase();
        return fn.endsWith(".gguf") || fn.endsWith(".safetensors") || fn.endsWith(".ckpt") || fn.endsWith(".onnx");
      });
      if (!files.length) {
        out.innerHTML = "<div style='font-size:0.73rem;color:#fde68a;'>No standalone single-file weights (.gguf/.safetensors) found — use <b>⬇️ Pull Repo</b> above to fetch the full Diffusers/Transformers folder!</div>";
        return;
      }
      out.innerHTML = "<div style='font-size:0.73rem;font-weight:700;color:#7dd3fc;margin-bottom:5px;'>Files in <code>" + escHtml(repoId) + "</code>:</div>"
        + files.slice(0, 20).map(function (f) {
          const fn = escHtml(f.filename);
          const sz = f.size_mb ? (f.size_mb + " MB") : "";
          const dlType = (mtype === "image" || mtype === "lora" || mtype === "music") ? mtype : (fn.toLowerCase().endsWith(".gguf") ? (f.is_vision ? "vision" : "llm") : (mtype || "image"));
          const szGb = f.size_mb ? (Number(f.size_mb) / 1024).toFixed(2) : "0";
          return "<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;padding:4px 0;border-bottom:1px solid rgba(148,163,184,0.12);font-size:0.72rem;'>"
            + "<span style='word-break:break-all;'><code>" + fn + "</code> <span style='color:#94a3b8;'>" + escHtml(sz) + "</span></span>"
            + "<span style='display:inline-flex;gap:4px;flex-shrink:0;'>"
            + "<button class='secondary small-btn' onclick=\"bookmarkHfModelUI('" + escHtml(repoId) + "', '" + escHtml(dlType) + "', '" + fn + "', " + szGb + ")\" title='Save 0-MB bookmark to models/catalog.json'>📌 Save</button>"
            + "<button class='small-btn' onclick=\"pullHfGalleryRepoUI('" + escHtml(repoId) + "', '" + escHtml(dlType) + "', '" + fn + "')\">⬇️ Get</button>"
            + "</span>"
            + "</div>";
        }).join("");
    } catch (e) {
      out.innerHTML = "<span class='avs-pill-red'>❌ " + escHtml(e) + "</span>";
    }
  };

  window.pullHfGalleryRepoUI = async function (repoId, mtype, filename) {
    const dlBox = byId("hf-gallery-dl-box");
    const dlTitle = byId("hf-gallery-dl-title");
    const dlStats = byId("hf-gallery-dl-stats");
    const dlBar = byId("hf-gallery-dl-bar");
    const lbl = filename || repoId;
    if (dlBox) {
      dlBox.style.display = "block";
      dlBox.style.borderColor = "#38bdf8";
      if (dlTitle) dlTitle.innerHTML = "⬇️ Connecting to Hugging Face for <b>" + escHtml(lbl) + "</b>...";
      if (dlBar) dlBar.style.width = "3%";
      if (dlStats) dlStats.innerText = "Checking disk headroom & resolving CDN...";
    }
    try {
      const r = await fetch("/download_specialist_model", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repo_id: repoId, type: mtype || "image", filename: filename || "" }),
      });
      const d = await _safeJson(r);
      if (!d.ok) {
        if (dlBox) dlBox.style.borderColor = "#ef4444";
        if (dlTitle) dlTitle.innerText = "⚠️ Download Could Not Start";
        if (dlStats) dlStats.innerText = d.error || "Download failed";
        if (typeof window.upsertPersistentToast === "function") {
          window.upsertPersistentToast("dl_status", "toast-error", "⚠️ Download Blocked / Failed", escHtml(d.error || "Download failed"), false);
        }
      } else if (typeof window.upsertPersistentToast === "function") {
        window.upsertPersistentToast("dl_status", "toast-working", "⬇️ Downloading: " + escHtml(lbl), "Streaming from Hugging Face into /models/" + escHtml(mtype || "image") + "...", true);
      }
      if (typeof window.refreshStatus === "function") window.refreshStatus();
    } catch (e) {
      if (dlBox) dlBox.style.borderColor = "#ef4444";
      if (dlStats) dlStats.innerText = "Download error: " + e;
    }
  };

  window.refreshKilnStatusUI = async function () {
    const sdB = byId("kiln-sd-badge");
    const scB = byId("kiln-sidecar-badge");
    const listEl = byId("kiln-catalog-list");
    try {
      const r = await fetch("/api/kiln/status");
      const d = await _safeJson(r);
      if (!d || !d.ok) return;
      if (sdB) {
        sdB.textContent = d.sd_cli_installed ? "Vulkan sd-cli: Ready" : "Vulkan sd-cli: Not Installed";
        sdB.style.color = d.sd_cli_installed ? "#6ee7b7" : "#fde68a";
      }
      if (scB) {
        const llmCnt = (d.local_llms || []).length;
        scB.textContent = d.llama_installed ? ("Tag Forger llama.cpp: Ready (" + llmCnt + " GGUF)") : "Tag Forger llama.cpp: Not Installed";
        scB.style.color = d.llama_installed ? "#6ee7b7" : "#fde68a";
      }
      const st = d.settings || {};
      if (byId("kiln-cfg-vae-cpu")) byId("kiln-cfg-vae-cpu").checked = Boolean(st.kiln_vae_on_cpu);
      if (byId("kiln-cfg-hires")) byId("kiln-cfg-hires").checked = Boolean(st.kiln_hires_fix);
      if (byId("kiln-cfg-url") && document.activeElement !== byId("kiln-cfg-url")) byId("kiln-cfg-url").value = st.kiln_url || "http://127.0.0.1:7865";
      if (listEl) {
        const items = d.catalog || [];
        if (!items.length) {
          listEl.innerHTML = "<div style='opacity:0.7;'>📌 Saved Pullable Catalog (0 bookmarks) — click <b>📌 Save</b> on any Hugging Face file to bookmark without using SSD space!</div>";
        } else {
          listEl.innerHTML = "<div style='color:#7dd3fc;font-weight:700;'>📌 Saved 0-MB Pullable Model Bookmarks (" + items.length + ") — bundled in Unified .avspack.zip exports:</div>"
            + items.map(function (c) {
              const rep = escHtml(c.repo_id || "");
              const fn = escHtml(c.filename || "");
              const al = escHtml(c.alias || "");
              const mt = escHtml(c.model_type || "image");
              return "<div style='display:flex;justify-content:space-between;align-items:center;gap:6px;padding:3px 6px;border-radius:6px;background:rgba(0,0,0,0.22);'>"
                + "<span style='word-break:break-all;'><b>" + al + "</b> · <code>" + rep + (fn ? ("/" + fn) : "") + "</code>" + (c.size_gb ? (" (" + c.size_gb + " GB)") : "") + "</span>"
                + "<span style='display:inline-flex;gap:4px;flex-shrink:0;'>"
                + "<button class='small-btn' style='padding:2px 7px;font-size:0.68rem;' onclick=\"pullHfGalleryRepoUI('" + rep + "', '" + mt + "', '" + fn + "')\">⬇️ Pull</button>"
                + "<button class='secondary small-btn' style='padding:2px 7px;font-size:0.68rem;' onclick=\"removeKilnCatalogUI('" + al + "')\">✕</button>"
                + "</span></div>";
            }).join("");
        }
      }
    } catch (_) {}
  };

  window.installKilnLlamaEngineUI = async function () {
    const r = await fetch('/api/kiln/install-llama', { method: 'POST' });
    const d = await _safeJson(r);
    if (typeof window.showToast === 'function') window.showToast(d && d.ok ? (d.message || 'Downloading CPU llama.cpp...') : ('⚠️ ' + ((d && d.message) || 'Install failed')));
  };

  window.installKilnVulkanEngineUI = async function () {
    const r = await fetch("/api/kiln/install_sd", { method: "POST" });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") {
      window.showToast(d && d.ok ? "⬇️ Downloading latest Vulkan stable-diffusion.cpp engine..." : ("⚠️ " + ((d && d.error) || "Install failed")));
    }
    if (typeof window.refreshStatus === "function") window.refreshStatus();
  };

  window.saveKilnSettingsUI = async function () {
    const payload = {
      kiln_vae_on_cpu: Boolean(byId("kiln-cfg-vae-cpu") && byId("kiln-cfg-vae-cpu").checked),
      kiln_hires_fix: Boolean(byId("kiln-cfg-hires") && byId("kiln-cfg-hires").checked),
      kiln_url: (byId("kiln-cfg-url") && byId("kiln-cfg-url").value) || "http://127.0.0.1:7865",
    };
    await fetch("/api/kiln/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
    window.refreshKilnStatusUI();
  };

  window.bookmarkHfModelUI = async function (repoId, mtype, filename, sizeGb) {
    const r = await fetch("/api/kiln/catalog/save", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ repo_id: repoId, type: mtype || "image", filename: filename || "", size_gb: Number(sizeGb || 0) }),
    });
    const d = await _safeJson(r);
    if (typeof window.showToast === "function") {
      window.showToast(d && d.ok ? ("📌 Saved 0-MB bookmark '" + d.alias + "' to models/catalog.json!") : ("⚠️ " + ((d && d.error) || "Bookmark failed")));
    }
    window.refreshKilnStatusUI();
  };

  window.removeKilnCatalogUI = async function (alias) {
    await fetch("/api/kiln/catalog/remove", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ alias: alias }) });
    window.refreshKilnStatusUI();
  };
})();

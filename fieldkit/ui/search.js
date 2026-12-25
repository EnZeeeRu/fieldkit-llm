/* fieldkit/ui/search.js — Multi-Engine Search (Google/DDG/Bing/Yahoo/Brave/Wiki), AI Overview, Safe Mini-Browser, Inline Source Chips & Config Search */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  window.webSearchState = {
    query: "",
    mode: "web",
    engine: "auto",
    results: [],
    currentIndex: -1,
    viewMode: "clean", // "clean" (SSRF-safe sanitized interactive reader) | "frame" (locked-down sandboxed iframe)
    history: [],
    histPos: -1,
    activePage: null,
  };

  window.setSearchEngine = function (eng) {
    window.webSearchState.engine = eng || "auto";
    document.querySelectorAll(".engine-pill[data-engine]").forEach(b => {
      b.classList.toggle("active", b.getAttribute("data-engine") === window.webSearchState.engine);
    });
    const q = ((document.getElementById("web-search-input") || {}).value || "").trim();
    if (q) window.runOnlineWebSearch();
  };

  window.setSearchModeTab = function (mode) {
    window.webSearchState.mode = mode || "web";
    const sel = document.getElementById("web-search-mode");
    if (sel) sel.value = window.webSearchState.mode;
    document.querySelectorAll(".engine-pill[data-mode]").forEach(b => {
      b.classList.toggle("active", b.getAttribute("data-mode") === window.webSearchState.mode);
    });
    const q = ((document.getElementById("web-search-input") || {}).value || "").trim();
    if (q) window.runOnlineWebSearch();
  };

  window.upgradeDdgsFromSearch = async function () {
    const diagBox = document.getElementById("web-search-diag-banner");
    if (diagBox) { diagBox.style.display = "block"; diagBox.innerText = "⏳ Upgrading 'ddgs' metasearch library in portable .venv..."; }
    try {
      const res = await fetch("/api/web_search/upgrade_ddgs", { method: "POST" });
      const d = await _safeJson(res);
      if (diagBox) {
        diagBox.innerHTML = d.ok
          ? `✅ <b style="color:#a7f3d0;">${escapeHtml(d.message)}</b> <button class="small-btn" style="margin-left:8px;" onclick="triggerBackendRestart()">⚡ Restart Backend Now</button>`
          : `⚠️ <span style="color:#fca5a5;">${escapeHtml(d.error || d.output || "Upgrade failed")}</span>`;
      }
    } catch (e) {
      if (diagBox) diagBox.innerText = "❌ Upgrade failed: " + e;
    }
  };

  window.quickSearchFromComposer = function () {
    const inp = document.getElementById("user-input");
    const q = (inp && inp.value || "").trim();
    if (typeof window.switchMainView === "function") window.switchMainView("search");
    const sInp = document.getElementById("web-search-input");
    if (sInp) {
      if (q) { sInp.value = q; window.runOnlineWebSearch(); }
      else sInp.focus();
    }
  };

  window.runOnlineWebSearch = async function () {
    const inp = document.getElementById("web-search-input");
    const modeSel = document.getElementById("web-search-mode");
    const aiChk = document.getElementById("web-search-ai-toggle");
    const q = (inp && inp.value || "").trim();
    if (!q) return;

    const mode = (modeSel && modeSel.value) || window.webSearchState.mode || "web";
    const engine = window.webSearchState.engine || "auto";
    const wantAi = (aiChk ? aiChk.checked : true) && (mode === "web" || mode === "news");
    const ovCard = document.getElementById("web-ai-overview-card");
    const ovBody = document.getElementById("web-ai-overview-body");
    const ovMeta = document.getElementById("web-ai-overview-meta");
    const diagBox = document.getElementById("web-search-diag-banner");
    const listBox = document.getElementById("web-results-list");
    const counter = document.getElementById("mini-browser-counter");

    if (diagBox) diagBox.style.display = "none";
    if (ovCard) ovCard.style.display = wantAi ? "block" : "none";
    if (ovMeta) ovMeta.innerText = `⏳ Searching ${engine.toUpperCase()} (${mode})...`;
    if (ovBody) {
      const _ldr = window.FieldkitLoaders ? window.FieldkitLoaders.render(null, true) : '<span class="fk-loader" aria-hidden="true"><span class="fk-loader-beacon"></span></span>';
      ovBody.innerHTML = `<div style="display:flex;align-items:center;gap:10px;color:#cbd5e1;">${_ldr}<span>Fetching live search results &amp; synthesizing cited overview...</span></div>`;
    }
    if (listBox) listBox.innerHTML = `<div style="padding:14px;color:#9ca3af;font-size:0.8rem;">🔍 Querying <b>${escapeHtml(engine.toUpperCase())}</b> (${escapeHtml(mode)})...</div>`;

    try {
      const res = await fetch("/api/web_search/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, mode, engine, ai_overview: wantAi, max_results: 12 }),
      });
      const d = await _safeJson(res);

      if (diagBox && (d.needs_ddgs_upgrade || (!d.ok && d.error) || (d.diagnostics && d.diagnostics.length && !d.results.length))) {
        diagBox.style.display = "flex";
        diagBox.innerHTML = `
          <span style="flex:1;">⚠️ ${escapeHtml(d.error || (d.diagnostics || []).join(" | ") || "Search engine returned limited results.")}</span>
          <button class="small-btn" onclick="upgradeDdgsFromSearch()">⬆️ Install / Upgrade ddgs</button>`;
      }

      if (!d.ok) {
        if (ovCard) ovCard.style.display = "none";
        if (listBox) listBox.innerHTML = `<div class="issue-alert">${escapeHtml(d.error || "Search returned no results — try switching engines above (Google / Bing / Yahoo / DuckDuckGo) or click Upgrade ddgs.")}</div>`;
        return;
      }

      window.webSearchState.query = q;
      window.webSearchState.mode = mode;
      window.webSearchState.results = d.results || [];
      window.webSearchState.currentIndex = -1;

      if (ovCard) ovCard.style.display = (wantAi && d.overview) ? "block" : "none";
      if (ovMeta) ovMeta.innerText = `✨ ${d.overview_source || "AI Overview"} · ${d.engine || engine} · ${d.elapsed_sec || 0}s`;
      if (ovBody && d.overview) {
        let rendered = (typeof renderMarkdownAndArtifacts === "function")
          ? renderMarkdownAndArtifacts(d.overview)
          : escapeHtml(d.overview).replace(/\n/g, "<br>");
        rendered = rendered.replace(/\[(\d{1,2})\]/g, (_, numStr) => {
          const idx = parseInt(numStr, 10) - 1;
          return `<button class="web-cite-pill" onclick="openSearchResultIndex(${idx})" title="Open source #${numStr} in mini-browser">[${numStr}]</button>`;
        });
        ovBody.innerHTML = rendered;
      }

      renderSearchResultsList();
      if (counter) counter.innerText = window.webSearchState.results.length ? `1 / ${window.webSearchState.results.length}` : "0 / 0";
      if (window.webSearchState.results.length > 0 && mode !== "images") {
        window.openSearchResultIndex(0);
      }
    } catch (e) {
      if (ovBody) ovBody.innerHTML = `<div class="issue-alert">Search error: ${escapeHtml(String(e))}</div>`;
    }
  };

  function renderSearchResultsList() {
    const listBox = document.getElementById("web-results-list");
    if (!listBox) return;
    const res = window.webSearchState.results || [];
    if (!res.length) {
      listBox.innerHTML = '<div style="padding:14px;color:#9ca3af;font-size:0.8rem;">No results found. Try switching engines above (Google, DuckDuckGo, Bing, Yahoo, Brave).</div>';
      return;
    }
    if (window.webSearchState.mode === "images") {
      listBox.innerHTML = `<div class="web-img-grid">` + res.map((r) => {
        const imgSrc = r.thumbnail || r.url;
        const safeSrc = escapeHtml(imgSrc).replace(/'/g, "&#39;");
        const safeTitle = escapeHtml(r.title).replace(/'/g, "&#39;");
        return `
          <div class="web-img-card" onclick="openMediaLightbox('${safeSrc}', '${safeTitle}')">
            <img src="${escapeHtml(imgSrc)}" loading="lazy" alt="${escapeHtml(r.title)}">
            <div class="web-img-cap" title="${escapeHtml(r.title)}">${escapeHtml(r.title)}</div>
            <div style="display:flex;gap:3px;padding:0 5px 5px 5px;" onclick="event.stopPropagation()">
              <button class="small-btn" style="flex:1;padding:2px 4px;font-size:0.65rem;" onclick="downloadSearchMedia('${safeSrc}', '${safeTitle}', '')" title="Save to Downloaded Media">⬇️</button>
              <button class="secondary small-btn" style="padding:2px 5px;font-size:0.65rem;" onclick="downloadSearchMedia('${safeSrc}', '${safeTitle}', 'avatar')" title="Save &amp; Set as Avatar">👤</button>
              <button class="secondary small-btn" style="padding:2px 5px;font-size:0.65rem;" onclick="downloadSearchMedia('${safeSrc}', '${safeTitle}', 'wallpaper')" title="Save &amp; Set as Wallpaper">🌄</button>
              <button class="secondary small-btn" style="padding:2px 5px;font-size:0.65rem;" onclick="downloadSearchMediaAndAttach('${safeSrc}', '${safeTitle}')" title="Save &amp; Send to Chat">💬</button>
            </div>
          </div>`;
      }).join("") + `</div>`;
      return;
    }
    listBox.innerHTML = res.map((r, idx) => {
      const act = idx === window.webSearchState.currentIndex ? "active" : "";
      const safeU = escapeHtml(r.url).replace(/'/g, "&#39;");
      const fav = r.favicon ? `<img src="${escapeHtml(r.favicon)}" style="width:14px;height:14px;border-radius:3px;" alt="" onerror="this.style.display='none'">` : "";
      const thumb = (r.thumbnail && window.webSearchState.mode === "videos")
        ? `<img src="${escapeHtml(r.thumbnail)}" style="width:100%;max-height:110px;object-fit:cover;border-radius:7px;margin:5px 0;" loading="lazy">` : "";
      return `
        <div class="web-result-card ${act}" onclick="openSearchResultIndex(${idx})">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
            <span class="web-domain-tag" style="display:inline-flex;align-items:center;gap:5px;">${fav}[${r.index}] ${escapeHtml(r.domain || r.source || "web")}${r.date ? ' · ' + escapeHtml(r.date) : ''}</span>
            <button class="secondary small-btn" style="padding:1px 6px;font-size:0.66rem;" onclick="event.stopPropagation(); openUrlInDefaultBrowser('${safeU}')" title="Open in Default Browser">↗️</button>
          </div>
          ${thumb}
          <div class="web-result-title">${escapeHtml(r.title)}</div>
          <div class="web-result-snip">${escapeHtml(r.snippet || "")}</div>
        </div>`;
    }).join("");
  }

  // Inline AI Sources Renderer (Web links -> Mini-Browser; Local Files & Lore -> Clean Preview Modal)
  window.renderMessageSourcesStrip = function (sources) {
    if (!Array.isArray(sources) || !sources.length) return null;
    const strip = document.createElement("div");
    strip.className = "avs-sources-strip";
    const lbl = document.createElement("span");
    lbl.className = "avs-sources-lbl";
    lbl.innerText = "Sources";
    strip.appendChild(lbl);

    sources.slice(0, 8).forEach((s) => {
      const btn = document.createElement("button");
      btn.className = "avs-source-chip";
      const kind = s.kind || "web";
      if (kind === "web" && s.url) {
        const dom = s.domain || "";
        const fav = typeof window.fkDomainBadge === "function"
          ? window.fkDomainBadge(dom)
          : (typeof window.fkIcon === "function" ? window.fkIcon("globe", "avs-svg-ico-sm") : "");
        btn.innerHTML = `${fav}<span>${escapeHtml(dom || s.title)}</span>`;
        btn.title = `${s.title}\n${s.url} (Click to open in Safe Mini-Browser)`;
        btn.onclick = () => {
          if (typeof window.switchMainView === "function") window.switchMainView("search");
          if (typeof window.loadMiniBrowserUrl === "function") window.loadMiniBrowserUrl(s.url, true);
        };
      } else {
        const icoName = kind === "lore" ? "book" : (kind === "chat" ? "chat" : "file");
        const ico = typeof window.fkIcon === "function" ? window.fkIcon(icoName, "avs-svg-ico-sm") : "";
        btn.innerHTML = `${ico}<span>${escapeHtml(s.title || s.path || "Source")}</span>`;
        btn.title = `Preview ${s.path || s.title}`;
        btn.onclick = () => window.openLocalSourcePreview(kind, s.path || s.title, s.title || s.path);
      }
      strip.appendChild(btn);
    });
    return strip;
  };

  window.openLocalSourcePreview = async function (kind, path, title) {
    const modal = document.getElementById("cloud-preview-modal");
    const titleEl = document.getElementById("cloud-prev-title");
    const bodyEl = document.getElementById("cloud-prev-body");
    const dlEl = document.getElementById("cloud-prev-dl");
    if (!modal || !bodyEl) return;
    if (titleEl) titleEl.innerText = `${kind === "lore" ? "🟣 Lore Source" : "📄 File Source"}: ${title || path}`;
    if (dlEl) dlEl.style.display = "none";
    bodyEl.innerHTML = '<div style="color:#9ca3af;">Loading source excerpt...</div>';
    modal.style.display = "flex";
    try {
      const r = await fetch(`/api/source_preview?kind=${encodeURIComponent(kind)}&path=${encodeURIComponent(path)}`);
      const d = await _safeJson(r);
      if (d.ok) {
        bodyEl.innerHTML = `<pre style="max-height:68vh;overflow:auto;background:#07080d;padding:12px;border-radius:8px;color:#e5e7eb;font-size:0.78rem;white-space:pre-wrap;">${escapeHtml(d.content || "")}</pre>`;
      } else {
        bodyEl.innerHTML = `<div class="issue-alert">${escapeHtml(d.error || "Could not load preview.")}</div>`;
      }
    } catch (e) {
      bodyEl.innerText = "Preview error: " + e;
    }
  };

  window.openSearchResultIndex = function (idx) {
    const res = window.webSearchState.results || [];
    if (!res.length) return;
    const clamped = ((idx % res.length) + res.length) % res.length;
    window.webSearchState.currentIndex = clamped;
    const item = res[clamped];
    renderSearchResultsList();
    const counter = document.getElementById("mini-browser-counter");
    if (counter) counter.innerText = `${clamped + 1} / ${res.length}`;
    window.loadMiniBrowserUrl(item.url, true);
  };

  window.shuffleSearchResult = function (delta) {
    const res = window.webSearchState.results || [];
    if (!res.length) return;
    const base = window.webSearchState.currentIndex < 0 ? 0 : window.webSearchState.currentIndex;
    window.openSearchResultIndex(base + delta);
  };

  window.setMiniBrowserViewMode = function (mode) {
    window.webSearchState.viewMode = (mode === "frame") ? "frame" : "clean";
    const cBtn = document.getElementById("mb-mode-clean");
    const fBtn = document.getElementById("mb-mode-frame");
    if (cBtn) cBtn.classList.toggle("active", window.webSearchState.viewMode === "clean");
    if (fBtn) fBtn.classList.toggle("active", window.webSearchState.viewMode === "frame");
    const curUrl = (document.getElementById("mini-browser-url") || {}).value || "";
    if (curUrl) window.loadMiniBrowserUrl(curUrl, false);
  };

  window.loadMiniBrowserUrl = async function (rawUrl, pushHist = true) {
    let raw = (rawUrl || "").trim();
    if (!raw) return;
    // Smart Omnibox: if user types a search query (spaces or no dot), run Multi-Engine Search automatically!
    if (!/^https?:\/\//i.test(raw) && (/\s/.test(raw) || !raw.includes("."))) {
      const sInp = document.getElementById("web-search-input");
      if (sInp) sInp.value = raw;
      window.runOnlineWebSearch();
      return;
    }
    let url = /^https?:\/\//i.test(raw) ? raw : ("https://" + raw);

    const urlInp = document.getElementById("mini-browser-url");
    const frame = document.getElementById("mini-browser-frame");
    const statusEl = document.getElementById("mini-browser-status");
    if (urlInp) urlInp.value = url;

    if (pushHist) {
      window.webSearchState.history = window.webSearchState.history.slice(0, window.webSearchState.histPos + 1);
      window.webSearchState.history.push(url);
      window.webSearchState.histPos = window.webSearchState.history.length - 1;
    }

    if (window.webSearchState.viewMode === "frame") {
      if (statusEl) statusEl.innerText = `🌐 Live Proxy Mode (${url}) — isolated sandbox with X-Frame-Options bypass!`;
      if (frame) {
        frame.removeAttribute("srcdoc");
        frame.src = "/api/web_search/proxy?url=" + encodeURIComponent(url);
      }
      window.webSearchState.activePage = { url, title: url, plain_text: `[Live Web URL: ${url}]` };
      return;
    }

    if (statusEl) statusEl.innerText = `⏳ Loading ${url}...`;
    if (frame) {
      frame.removeAttribute("src");
      frame.srcdoc = `<body style="background:#0b0e17;color:#cbd5e1;font-family:system-ui;padding:24px;">⏳ Fetching clean view of <b>${escapeHtml(url)}</b>...</body>`;
    }
    try {
      const res = await fetch("/api/web_search/page", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const d = await _safeJson(res);
      if (!d.ok) {
        if (statusEl) statusEl.innerText = `⚠️ ${d.error || "Could not fetch page"} — click ↗️ Open in Default Browser.`;
        if (frame) {
          frame.srcdoc = `<body style="background:#0b0e17;color:#fca5a5;font-family:system-ui;padding:24px;"><h3>⚠️ Page blocked direct fetch</h3><p>${escapeHtml(d.error || "")}</p><p style="color:#9ca3af;">Click <b>↗️ Open in Default Browser</b> in the toolbar above to view it directly.</p></body>`;
        }
        return;
      }
      window.webSearchState.activePage = d;
      if (urlInp && d.final_url) urlInp.value = d.final_url;
      if (statusEl) statusEl.innerText = `📖 ${d.domain || ""} · ${d.word_count || 0} words · Click any link inside to keep browsing!`;
      if (frame) frame.srcdoc = d.clean_html || "";
      window.renderMiniBrowserMediaTray(d.media || []);
    } catch (e) {
      if (statusEl) statusEl.innerText = `❌ Fetch error: ${e}`;
    }
  };

  window.miniBrowserNavHistory = function (delta) {
    const h = window.webSearchState.history || [];
    const next = window.webSearchState.histPos + delta;
    if (next < 0 || next >= h.length) return;
    window.webSearchState.histPos = next;
    window.loadMiniBrowserUrl(h[next], false);
  };

  window.openUrlInDefaultBrowser = async function (overrideUrl) {
    const url = (overrideUrl || (document.getElementById("mini-browser-url") || {}).value || "").trim();
    if (!url) return;
    // Open immediately in browser tab (works on phones & desktop) + also notify host OS if on localhost
    window.open(url, "_blank", "noopener,noreferrer");
    try {
      await fetch("/api/web_search/open_external", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
    } catch (e) {}
  };

  window.sendMiniBrowserPageToChat = function () {
    const pg = window.webSearchState.activePage;
    if (!pg) return alert("Open a search result page first!");
    if (typeof window.switchMainView === "function") window.switchMainView("chat");
    const inp = document.getElementById("user-input");
    const snippet = (pg.plain_text || "").slice(0, 4500);
    if (window.pendingAttachments) {
      window.pendingAttachments.push({
        name: (pg.domain || "webpage") + ".txt",
        size: snippet.length,
        isImage: false,
        text: `[Web Page: ${pg.title || pg.url} (${pg.final_url || pg.url})]\n${snippet}`,
        parsing: false,
      });
      if (typeof window.renderComposerMediaTray === "function") {
        window.pendingAttachment = {
          name: window.pendingAttachments.map(a => a.name).join(", "),
          text: window.pendingAttachments.map(a => a.text).join("\n\n---\n\n"),
          previewDataUrl: null,
          mediaUrls: [],
        };
        window.renderComposerMediaTray();
      }
    }
    if (inp) {
      inp.value = inp.value.trim() || `Summarize and discuss this webpage (${pg.title || pg.domain}):`;
      inp.focus();
    }
    if (typeof window.showToast === "function") window.showToast(`💬 Attached '${pg.title || pg.domain}' to Chat!`);
  };

  window.continueSearchOverviewInChat = function () {
    const q = window.webSearchState.query || "";
    const ov = (document.getElementById("web-ai-overview-body") || {}).innerText || "";
    if (!q && !ov) return;
    if (typeof window.switchMainView === "function") window.switchMainView("chat");
    const inp = document.getElementById("user-input");
    if (inp) {
      inp.value = `Let's dig deeper into my web search "${q}". Here's the overview we found:\n${ov.slice(0, 1200)}\n\nWhat else should I know?`;
      if (typeof autoResizeChatInput === "function") autoResizeChatInput(inp);
      inp.focus();
    }
  };

  // Intercept link clicks inside Clean Mini-Browser iframe via postMessage!
  window.addEventListener("message", (evt) => {
    if (evt && evt.data && evt.data.type === "avs_mini_nav" && evt.data.url) {
      window.loadMiniBrowserUrl(evt.data.url, true);
    }
  });

  // =========================================================================
  // WINDOWS-SETTINGS-STYLE GLOBAL CONFIG SEARCH BAR (#studio-config-search)
  // =========================================================================
  const CONFIG_SYNONYMS = [
    { tab: "tab-identity", elId: "modal-user-card-section", title: "User Profile Card, Handle & OpenStreetMap Pin", keys: "user card name handle city location zip map pin weather coordinates leaflet" },
    { tab: "tab-identity", elId: "cfg-ai-name", title: "Companion Identity, AI Name, Greeting & Core Persona", keys: "companion ai name greeting personality core_persona lore character" },
    { tab: "tab-theme", elId: "av-crop-canvas", title: "Avatar Cropper (512x512) & Use Original Lossless", keys: "avatar portrait picture crop blurry lossless original image pfp" },
    { tab: "tab-theme", elId: "wall-crop-canvas", title: "Background Wallpaper, Opacity & Use Original", keys: "wallpaper background opacity crop lossless original image" },
    { tab: "tab-theme", elId: "col-bg", title: "Custom Theme Colors & Color Palette", keys: "theme colors palette dark light accent violet cyan emerald crimson" },
    { tab: "tab-backup", elId: "export-include-keys", title: "Export & Import Portable Workspace .ZIP (All Custom Data)", keys: "zip export import backup migrate stickers skills custom tools vault files api keys" },
    { tab: "tab-backup", elId: "legacy-folder-input", title: "Import Legacy Workspace Folder", keys: "folder import migrate legacy prototype" },
    { tab: "tab-advanced", elId: "adv-speed-presets", title: "Speed Presets (Balanced / Evergreen Raw / Full) & 4K/8K Context", keys: "speed fast slow evergreen raw balanced guardrails context vram 4096 8192 kv prefix delirium referee" },
    { tab: "tab-smartapi", elId: "smartapi-gateway-card", title: "NVIDIA NIM BYOK, Cerebras, SambaNova & Anthropic /v1/messages Gateway", keys: "nvidia nim cerebras sambanova claude code anthropic messages gateway proxy byok fcc" },
    { tab: "tab-theme", elId: "appearance-special-themes", title: "Special Themes (Vaporwave, Frutiger Aero, Crystal Glass) & Transparent Window", keys: "vaporwave frutiger aero crystal glass transparent window opacity mica acrylic dwm theme" },
    { tab: "tab-advanced", elId: "adv-client-runtime", title: "Native pywebview Client, Firefox, Ungoogled Chromium, Context Crusher & Daemon", keys: "pywebview webview native ungoogled chromium firefox headroom context crusher ccr design craft daemon" },
    { tab: "tab-advanced", elId: "adv-search-engine", title: "Search Engine Defaults (Google, DDG, Bing, Yahoo, Brave, SearXNG)", keys: "search engine google duckduckgo bing yahoo brave wikipedia searxng mini browser ddgs" },
    { tab: "tab-smartapi", elId: "modal-brain-mode", title: "Brain Mode (Local GGUF / Hybrid / Smart API) & Failsafe", keys: "brain mode local gguf hybrid smart api failsafe quota gemma" },
    { tab: "tab-smartapi", elId: "new-api-provider", title: "Add BYOK API Keys (Gemini, Groq, Hugging Face, OpenRouter)", keys: "api key ring gemini groq huggingface openrouter deepseek mistral openai custom lan" },
    { tab: "tab-integrations", elId: "cfg-ui-lang", title: "Multi-Language (EN/ES), Offline Spellcheck & Argos Translate", keys: "language spanish english espanol mic microphone spellcheck argos translate offline" },
    { tab: "tab-integrations", elId: "cfg-mcp-url", title: "MCP Server Bridge (/mcp JSON-RPC 2.0) & Auth Token", keys: "mcp server bridge gemini cli token json rpc" },
    { tab: "tab-integrations", elId: "cfg-osworld-enabled", title: "OSWorld Desktop GUI & PC Control Agent", keys: "osworld desktop screenshot mouse keyboard windows control" },
    { tab: "tab-integrations", elId: "cfg-cs-provider", title: "Cloud Lore Vault Sync (Nextcloud / WebDAV, Google Drive, Mirror)", keys: "cloud sync nextcloud webdav google drive gdrive lore mirror pull url" },
    { tab: "tab-integrations", elId: "cfg-tg-token", title: "Guided Telegram Bot Setup, Typing Animations & /cancel", keys: "telegram bot token botfather chat id detect typing animation cancel stop miniapp" },
    { tab: "tab-integrations", elId: "tg-sticker-pack-input", title: "Telegram Emotion Stickers & Anti-Spam Cooldown", keys: "telegram stickers pack mood emotion cooldown addsticker spam" },
    { tab: "tab-integrations", elId: "cfg-bsky-handle", title: "Bluesky AT Protocol Bridge", keys: "bluesky atproto handle app password mentions post" },
    { tab: "tab-integrations", elId: "cfg-sp-id", title: "Spotify Web API & OAuth Connection", keys: "spotify music oauth client id secret playback" },
    { tab: "tab-integrations", elId: "new-root-input", title: "Indexed Local PC & Drive Directories", keys: "pc roots drives folders steam scan files" },
    { tab: "tab-terminal", elId: "ota-version-pill", title: "Check for Updates, Full GitHub Update Download & Restart", keys: "ota update check updates full download github pull restart reload version release bootstrapper" },
    { tab: "tab-terminal", elId: "web-term-input", title: "Live Studio Web Terminal (/status, /dlna, /cloud, /py)", keys: "terminal console command py dlna cloud roku vlc tunnel" },
    { tab: "tab-commands", elId: "commands-search-input", title: "Searchable Commands Cheat Sheet (/help, vault.*, Telegram)", keys: "commands cheat sheet help hotkeys workbench shortcuts vault" },
    { tab: "tab-diagnostics", elId: "gauntlet-modal-badge", title: "Step-by-Step Live Tool Gauntlet & Self-Test", keys: "gauntlet test diagnostics benchmark tools" },
    { tab: "tab-diagnostics", elId: "selfheal-target-file", title: "Anti-Ouroboros Self-Heal, Golden Rollback & Python Sandbox", keys: "self heal bugfix rollback golden backup sandbox error log err" },
    { tab: "tab-manual", elId: "manual-search-input", title: "Visual Interactive Manual & Illustrated PDF (EN/ES)", keys: "manual pdf guide documentation diagram help" },
    { tab: "tab-about", elId: "about-release-emblem", title: "About Fieldkit LLM, Version Lineage & Licenses", keys: "about license mit copyright credits version emblem granite fieldkit" },
  ];

  let cfgSearchSelIdx = -1;
  let cfgSearchMatches = [];

  function buildDynamicSettingsIndex() {
    const items = CONFIG_SYNONYMS.map(x => ({ ...x }));
    const seen = new Set(items.map(x => x.tab + ":" + x.elId));
    document.querySelectorAll("#studio-modal .tab-pane").forEach(pane => {
      const tabId = pane.id;
      pane.querySelectorAll(".card").forEach((card, cIdx) => {
        const h3 = card.querySelector("h3");
        const title = h3 ? h3.innerText.trim() : "";
        if (!title) return;
        const targetId = card.id || (card.querySelector("[id]") ? card.querySelector("[id]").id : "");
        const keySig = tabId + ":" + (targetId || cIdx);
        if (seen.has(keySig)) return;
        seen.add(keySig);
        const labels = Array.from(card.querySelectorAll("label, button")).map(el => el.innerText).join(" ");
        items.push({ tab: tabId, elId: targetId, cardEl: card, title, keys: (title + " " + labels).toLowerCase() });
      });
    });
    return items;
  }

  window.filterStudioConfigSearch = function (rawQuery) {
    const drop = document.getElementById("cfg-search-results");
    if (!drop) return;
    const q = (rawQuery || "").trim().toLowerCase();
    if (!q) {
      drop.style.display = "none";
      cfgSearchMatches = [];
      cfgSearchSelIdx = -1;
      return;
    }
    const tokens = q.split(/\s+/).filter(Boolean);
    const catalog = buildDynamicSettingsIndex();
    cfgSearchMatches = catalog.filter(it => {
      const hay = (it.title + " " + it.keys + " " + it.tab).toLowerCase();
      return tokens.every(tk => hay.includes(tk));
    }).slice(0, 9);
    cfgSearchSelIdx = cfgSearchMatches.length ? 0 : -1;

    if (!cfgSearchMatches.length) {
      drop.style.display = "block";
      drop.innerHTML = `<div style="padding:10px 12px;font-size:0.78rem;color:#9ca3af;">No settings matched "<b>${escapeHtml(rawQuery)}</b>". Try: stream, telegram, stickers, dlna, zip, theme, spotify, api...</div>`;
      return;
    }
    renderCfgSearchDropdown();
  };

  function renderCfgSearchDropdown() {
    const drop = document.getElementById("cfg-search-results");
    if (!drop) return;
    drop.style.display = "block";
    const tabLabels = {
      "tab-identity": "Persona & Card", "tab-theme": "Cropper & Theme", "tab-backup": ".ZIP & Import",
      "tab-smartapi": "Smart API & Keys", "tab-integrations": "Bridges & Language", "tab-terminal": "Terminal & OTA",
      "tab-commands": "Commands", "tab-diagnostics": "Diagnostics", "tab-manual": "Visual Manual", "tab-about": "About",
    };
    drop.innerHTML = cfgSearchMatches.map((m, idx) => `
      <div class="cfg-search-item ${idx === cfgSearchSelIdx ? 'selected' : ''}" onmousedown="jumpToConfigResult(${idx})">
        <span style="font-weight:600;color:#fff;">${escapeHtml(m.title)}</span>
        <span class="gear-pill" style="font-size:0.65rem;padding:1px 7px;">${escapeHtml(tabLabels[m.tab] || m.tab)}</span>
      </div>`).join("");
  }

  window.handleConfigSearchKeydown = function (e) {
    if (!cfgSearchMatches.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      cfgSearchSelIdx = (cfgSearchSelIdx + 1) % cfgSearchMatches.length;
      renderCfgSearchDropdown();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      cfgSearchSelIdx = (cfgSearchSelIdx - 1 + cfgSearchMatches.length) % cfgSearchMatches.length;
      renderCfgSearchDropdown();
    } else if (e.key === "Enter" && cfgSearchSelIdx >= 0) {
      e.preventDefault();
      window.jumpToConfigResult(cfgSearchSelIdx);
    } else if (e.key === "Escape") {
      const drop = document.getElementById("cfg-search-results");
      if (drop) drop.style.display = "none";
    }
  };

  window.jumpToConfigResult = function (idx) {
    const item = cfgSearchMatches[idx];
    const drop = document.getElementById("cfg-search-results");
    if (drop) drop.style.display = "none";
    if (!item) return;
    const tabBtn = document.querySelector(`.tab-btn[onclick*="${item.tab}"]`);
    if (typeof switchModalTab === "function") switchModalTab(item.tab, tabBtn);
    setTimeout(() => {
      const target = (item.elId && document.getElementById(item.elId)) || item.cardEl;
      if (!target) return;
      const highlightBox = target.closest(".card") || target;
      highlightBox.scrollIntoView({ behavior: "smooth", block: "center" });
      highlightBox.classList.remove("cfg-search-pulse");
      void highlightBox.offsetWidth;
      highlightBox.classList.add("cfg-search-pulse");
      if (target.tagName === "INPUT" || target.tagName === "SELECT" || target.tagName === "TEXTAREA") {
        target.focus();
      }
    }, 90);
  };

  window.toggleMiniBrowserMediaTray = function () {
    const tray = document.getElementById("mini-browser-media-tray");
    if (tray) tray.style.display = (tray.style.display === "block") ? "none" : "block";
  };

  window.renderMiniBrowserMediaTray = function (mediaList) {
    const btn = document.getElementById("mb-media-tray-btn");
    const tray = document.getElementById("mini-browser-media-tray");
    const arr = Array.isArray(mediaList) ? mediaList : [];
    if (btn) btn.innerText = `🎬 Media (${arr.length})`;
    if (!tray) return;
    if (!arr.length) {
      tray.innerHTML = '<div style="font-size:0.75rem;color:#9ca3af;padding:6px;">No downloadable media detected on this page yet.</div>';
      return;
    }
    tray.innerHTML = `<div style="display:flex;gap:8px;overflow-x:auto;padding:4px 0;">` + arr.slice(0, 20).map((m) => {
      const su = escapeHtml(m.url).replace(/'/g, "&#39;");
      const st = escapeHtml(m.title || m.kind).replace(/'/g, "&#39;");
      const prev = m.kind === "image"
        ? `<img src="${escapeHtml(m.url)}" style="width:100%;height:72px;object-fit:cover;border-radius:6px;cursor:pointer;" onclick="openMediaLightbox('${su}', '${st}')" onerror="this.style.display='none'">`
        : `<div style="height:72px;display:flex;align-items:center;justify-content:center;font-size:1.7rem;background:#090c14;border-radius:6px;">${m.kind === 'video' ? '🎬' : '🎵'}</div>`;
      return `<div style="min-width:146px;max-width:146px;background:var(--bg);border:1px solid var(--border);border-radius:9px;padding:6px;display:flex;flex-direction:column;gap:4px;">
        ${prev}
        <div style="font-size:0.69rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;" title="${escapeHtml(m.title)}">${escapeHtml(m.title)}</div>
        <div style="display:flex;gap:3px;">
          <button class="small-btn" style="flex:1;padding:2px 4px;font-size:0.65rem;" onclick="downloadSearchMedia('${su}', '${st}', '')" title="Save to Downloaded Media">⬇️</button>
          <button class="secondary small-btn" style="padding:2px 5px;font-size:0.65rem;" onclick="downloadSearchMediaAndAttach('${su}', '${st}')" title="Save &amp; Send to Chat">💬</button>
          ${m.kind === "image" ? `<button class="secondary small-btn" style="padding:2px 5px;font-size:0.65rem;" onclick="downloadSearchMedia('${su}', '${st}', 'avatar')" title="Set as Avatar">👤</button><button class="secondary small-btn" style="padding:2px 5px;font-size:0.65rem;" onclick="downloadSearchMedia('${su}', '${st}', 'wallpaper')" title="Set as Wallpaper">🌄</button>` : ""}
        </div>
      </div>`;
    }).join("") + `</div>`;
  };

  window.downloadSearchMedia = async function (url, title, setAs) {
    // When setting as Avatar or Wallpaper from Web Search, open the Interactive Crop & Position Popup (which downloads safely & uses /upload_asset!)
    if ((setAs === "avatar" || setAs === "wallpaper") && typeof window.openAssetCropPopup === "function") {
      await window.openAssetCropPopup(setAs, { url, filename: title || (setAs + ".png") });
      return { ok: true };
    }
    if (typeof showToast === "function") showToast("⏳ Downloading media into Downloaded Media...");
    try {
      const r = await fetch("/api/web_search/download_media", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, filename: title || "", set_as: setAs || "" }),
      });
      const d = await _safeJson(r);
      if (d.ok) {
        if (typeof showToast === "function") showToast(`✅ ${d.message}`);
        if (setAs && typeof refreshStatus === "function") refreshStatus();
      } else {
        if (typeof showToast === "function") showToast(`⚠️ ${d.error || "Download failed"}`);
      }
      return d;
    } catch (e) {
      if (typeof showToast === "function") showToast("❌ Download error: " + e);
      return { ok: false };
    }
  };

  window.downloadSearchMediaAndAttach = async function (url, title) {
    const d = await window.downloadSearchMedia(url, title, "");
    if (d && d.ok && typeof window.attachCloudFileToChat === "function") {
      await window.attachCloudFileToChat("downloaded_media", d.rel_path, d.filename, d.kind, d.stream_url);
    }
  };
})();

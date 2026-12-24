/* custom_ui/_template_wmw/fieldos_client.js — ArVOS Industrial WMW Socket SDK (MIT License, v1.2.0) */
(function (global) {
  "use strict";

  function _readBootToken() {
    const meta = document.querySelector('meta[name="avs-token"]');
    return meta ? String(meta.getAttribute("content") || "").trim() : "";
  }

  class ArVOSClient {
    constructor(baseUrl) {
      this.baseUrl = String(baseUrl || "").replace(/\/+$/, "");
      this.token = _readBootToken();
    }

    async ensureToken() {
      if (this.token) return this.token;
      try {
        const r = await fetch(this.baseUrl + "/api/auth/token");
        if (r.ok) {
          const d = await r.json();
          if (d && d.token) this.token = String(d.token).trim();
        }
      } catch (_) {}
      return this.token;
    }

    _headers(isJson) {
      const h = {};
      if (isJson) h["Content-Type"] = "application/json";
      if (this.token) h["X-Fieldkit-Token"] = this.token;
      return h;
    }

    async get(path) {
      await this.ensureToken();
      const r = await fetch(this.baseUrl + path, { headers: this._headers(false) });
      return r.json();
    }

    async post(path, body) {
      await this.ensureToken();
      const r = await fetch(this.baseUrl + path, {
        method: "POST",
        headers: this._headers(true),
        body: JSON.stringify(body || {}),
      });
      return r.json();
    }

    // --- Core Status, Health & Discovery ---
    plug() { return this.get("/api/wmw/plug"); }
    listThemes() { return this.get("/api/themes"); }
    listModes() { return this.get("/api/modes"); }
    personaStatus() { return this.get("/api/persona/status"); }
    setPersonaMode(mode, vibeEnabled) { return this.post("/api/persona/mode", { mode: mode, vibe_enabled: Boolean(vibeEnabled) }); }
    resetPersonaVibe() { return this.post("/api/persona/vibe/reset", {}); }
    specpulseWard(model, sizeGb) { const q = []; if (model) q.push("model=" + encodeURIComponent(model)); if (sizeGb) q.push("size_gb=" + encodeURIComponent(sizeGb)); return this.get("/api/specpulse/ward" + (q.length ? "?" + q.join("&") : "")); }
    vramPreflight(model, sizeGb) { const q = []; if (model) q.push("model=" + encodeURIComponent(model)); if (sizeGb) q.push("size_gb=" + encodeURIComponent(sizeGb)); return this.get("/api/vram/preflight" + (q.length ? "?" + q.join("&") : "")); }
    listExplorerRoots() { return this.get("/api/cloud_files/roots"); }
    listExplorerFiles(rootId, relPath) { return this.get("/api/cloud_files/list?root_id=" + encodeURIComponent(rootId || "vault_files") + "&path=" + encodeURIComponent(relPath || "")); }
    checkOta(force) { return this.get("/api/ota/check" + (force ? "?force=1" : "")); }
    runOtaUpdate(opts) { return this.post("/api/ota/update", opts || {}); }
    capabilities() { return this.get("/api/capabilities/summary"); }
    status() { return this.get("/status"); }
    layerHealth() { return this.get("/api/system/layer_health"); }
    listShells() { return this.get("/api/ui/shells"); }
    listCustomTools() { return this.get("/api/custom_tools"); }
    hfGallery() { return this.get("/api/hf/gallery"); }

    // --- Brain, Models & BYOK Control (works identically on Full AVS & MYOF Mini-Runtime!) ---
    selectModel(filename) { return this.post("/select_model", { filename: String(filename || "") }); }
    unloadModel() { return this.post("/unload_model", {}); }
    downloadModel(repoId, filename) { return this.post("/download_model", { repo_id: String(repoId || ""), filename: String(filename || "") }); }
    setBrainMode(brainMode) { return this.post("/brain/mode", { brain_mode: String(brainMode || "local_only") }); }
    saveApiSlot(slot) { return this.post("/api_vault/slot/save", slot || {}); }

    // --- Presets, Policies, File Hosts, World Pulse & Bug Reporter ---
    listPresets() { return this.get("/api/presets"); }
    applyPreset(presetId) { return this.post("/api/presets/" + encodeURIComponent(presetId) + "/apply", {}); }
    resetPreset(presetId) { return this.post("/api/presets/" + encodeURIComponent(presetId || "everyday_companion") + "/reset", {}); }
    listPolicies() { return this.get("/api/policy/profiles"); }
    listFileHosts() { return this.get("/api/file_hosts/hosts"); }
    worldBriefing(opts) { return this.post("/api/world/briefing", opts || {}); }
    sendBugReport(payload) { return this.post("/api/errors/send_report", payload || {}); }

    /**
     * Streams NDJSON chat events from `/chat_stream`.
     * Accepts BOTH calling styles cleanly:
     *   1) arvos.streamChat("session_main", "Hello", (ev) => ...)
     *   2) arvos.streamChat({ session_id: "session_main", message: "Hello" }, (ev) => ...)
     * Normalizes event shapes across both Full AVS (`type: token|step|done|issue`) and custom runtimes.
     */
    async streamChat(arg1, arg2, arg3) {
      let payload;
      let onEvent;
      if (arg1 && typeof arg1 === "object" && !Array.isArray(arg1)) {
        payload = Object.assign({ session_id: "session_main", message: "" }, arg1);
        onEvent = typeof arg2 === "function" ? arg2 : arg3;
      } else {
        payload = { session_id: String(arg1 || "session_main"), message: String(arg2 || "") };
        onEvent = arg3;
      }
      await this.ensureToken();
      const resp = await fetch(this.baseUrl + "/chat_stream", {
        method: "POST",
        headers: this._headers(true),
        body: JSON.stringify(payload),
      });
      if (!resp.ok || !resp.body) {
        throw new Error("ArVOS /chat_stream HTTP " + resp.status);
      }
      const reader = resp.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let buf = "";
      function _emit(rawLine) {
        const line = String(rawLine || "").trim();
        if (!line) return;
        try {
          const ev = JSON.parse(line);
          if (!ev || typeof ev !== "object") return;
          // Normalize legacy or custom fields into canonical ArVOS event format
          if (!ev.type) {
            if (ev.token) { ev.type = "token"; ev.text = String(ev.token); }
            else if (ev.done || ev.reply) { ev.type = "done"; }
            else if (ev.error) { ev.type = "error"; }
          } else if (ev.type === "final") {
            ev.type = "done";
          }
          if (typeof onEvent === "function") onEvent(ev);
        } catch (_) {}
      }
      while (true) {
        const chunk = await reader.read();
        if (chunk.done) break;
        buf += decoder.decode(chunk.value, { stream: true });
        const lines = buf.split("\n");
        buf = lines.pop() || "";
        for (let i = 0; i < lines.length; i++) _emit(lines[i]);
      }
      if (buf.trim()) _emit(buf);
    }
  }

  global.ArVOSClient = ArVOSClient;
  global.FieldOSClient = ArVOSClient;
})(typeof window !== "undefined" ? window : globalThis);

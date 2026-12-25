/* fieldkit/ui/plugins.js — Fieldkit LLM: Plugins Tab, Tier 1 Config Popup & Opt-In Vibe Inspector */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  let _pluginsCache = {};
  let _activeConfigPlugin = null;
  let _installedModelsCache = [];

  function _esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  async function _refreshModelsList() {
    try {
      const r = await fetch('/status');
      if (r.ok) {
        const d = await _safeJson(r);
        _installedModelsCache = Array.isArray(d.models) ? d.models : [];
      }
    } catch (e) {}
  }

  window.loadCustomPluginsTab = async function (rescan) {
    const listEl = document.getElementById('plugins-cards-list');
    const pillEl = document.getElementById('plugins-count-pill');
    if (!listEl) return;
    listEl.innerHTML = '<div style="font-size:0.78rem;color:#9ca3af;padding:10px;">⏳ Scanning custom_tools/...</div>';
    try {
      const url = rescan ? '/api/custom_tools?reload=1' : '/api/custom_tools';
      const r = await fetch(url);
      const data = await _safeJson(r);
      _pluginsCache = (data && data.plugins) || {};
      const counts = (data && data.counts) || {};
      if (pillEl) {
        pillEl.textContent = 'Active: ' + (counts.active || 0) + ' · Disabled: ' + (counts.disabled || 0) + ' · Errors: ' + (counts.errors || 0) + ' · Tools: ' + (counts.tools || 0);
      }
      if (typeof window.refreshAtCustomScripts === 'function') window.refreshAtCustomScripts(false);
      const names = Object.keys(_pluginsCache).sort();
      if (!names.length) {
        listEl.innerHTML = '<div style="font-size:0.78rem;color:#9ca3af;padding:12px;background:var(--bg);border:1px dashed var(--border);border-radius:10px;">No custom plugins found in <code>custom_tools/</code> yet. Copy <code>_template_tool.py</code> to get started!</div>';
        return;
      }
      listEl.innerHTML = names.map(pname => {
        const p = _pluginsCache[pname] || {};
        const ok = !!p.ok;
        const enabled = !!p.enabled;
        const badgeColor = !ok ? '#ef4444' : (enabled ? '#10b981' : '#9ca3af');
        const badgeText = !ok ? 'Error' : (enabled ? 'Loaded' : 'Disabled');
        const tierBadge = p.trust_tier === 'full_pc'
          ? '<span class="gear-pill" style="border-color:#f59e0b;color:#fde68a;font-size:0.68rem;">🔓 full_pc</span>'
          : '<span class="gear-pill" style="border-color:#38bdf8;color:#bae6fd;font-size:0.68rem;">🛡️ safe_auto</span>';
        const tools = Array.isArray(p.tools) ? p.tools : [];
        const toolsHtml = tools.length
          ? '<div id="plugin-tools-' + _esc(pname) + '" style="display:none;margin-top:8px;padding:8px;background:var(--bg);border:1px solid var(--border);border-radius:8px;font-size:0.74rem;">' +
              tools.map(t => '<div style="margin-bottom:5px;"><code>' + _esc(t.name) + '</code> ' + (t.at_cmd ? '<code style="color:#e9d5ff;">' + _esc(t.at_cmd) + '</code> ' : '') + (t.slash_cmd ? '<code style="color:#a7f3d0;">' + _esc(t.slash_cmd) + '</code> ' : '') + '<span style="color:#9ca3af;">(' + _esc(t.timeout || 15) + 's · ' + _esc(t.trust_tier || 'safe_auto') + ')</span> — ' + _esc(t.description) + '</div>').join('') +
            '</div>'
          : '';
        const errHtml = !ok && p.error
          ? '<div style="margin-top:6px;padding:6px 8px;background:rgba(239,68,68,0.12);border:1px solid rgba(239,68,68,0.4);border-radius:6px;font-size:0.72rem;color:#fca5a5;">' + _esc(p.error) + '</div>'
          : '';
        const shield = p.script_shield || {};
        const sTier = String(p.warning_tier || shield.warning_tier || (ok ? 'green' : 'red')).toLowerCase();
        const sBadge = sTier === 'red'
          ? '<span class="gear-pill" style="border-color:#ef4444;color:#fca5a5;font-size:0.66rem;">Shield: Quarantined</span>'
          : (sTier === 'yellow'
            ? '<span class="gear-pill" style="border-color:#f59e0b;color:#fde68a;font-size:0.66rem;">Shield: Modifies System</span>'
            : '<span class="gear-pill" style="border-color:#10b981;color:#a7f3d0;font-size:0.66rem;">Shield: Verified</span>');
        const capEsc = Array.isArray(p.added_capabilities || shield.added_capabilities) ? (p.added_capabilities || shield.added_capabilities) : [];
        const capEscHtml = capEsc.length
          ? '<div style="margin-top:6px;padding:6px 8px;background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.45);border-radius:6px;font-size:0.72rem;color:#fde68a;">SHIELD-CAPABILITY-ESCALATION: Added capabilities require re-approval: <code>' + _esc(capEsc.join(', ')) + '</code></div>'
          : '';
        return (
          '<div class="card" style="margin-bottom:10px;padding:12px;">' +
            '<div style="display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap;">' +
              '<div style="min-width:200px;flex:1;">' +
                '<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">' +
                  '<strong style="font-size:0.9rem;color:#fff;">' + _esc(p.title || pname) + '</strong>' +
                  (p.codename ? '<span class="gear-pill" style="border-color:#ec4899;color:#f9a8d4;font-size:0.68rem;">' + _esc(p.codename) + '</span>' : '') +
                  (p.at_cmd ? '<span class="gear-pill" style="border-color:#a855f7;color:#e9d5ff;font-size:0.68rem;font-family:Consolas,monospace;" title="Chat @ tag trigger">' + _esc(p.at_cmd) + '</span>' : '') +
                  (p.slash_cmd ? '<span class="gear-pill" style="border-color:#10b981;color:#a7f3d0;font-size:0.68rem;font-family:Consolas,monospace;" title="Direct /codename execution in Chat &amp; Web Terminal">' + _esc(p.slash_cmd) + '</span>' : '') +
                  '<span style="font-size:0.7rem;color:#9ca3af;">v' + _esc(p.version || '1.0.0') + ' · <code>' + _esc(p.file || (pname + '.py')) + '</code></span>' +
                  '<span class="gear-pill" style="border-color:' + badgeColor + ';color:' + badgeColor + ';font-size:0.68rem;">' + badgeText + '</span>' +
                  sBadge +
                  tierBadge +
                '</div>' +
                '<div style="font-size:0.76rem;color:#cbd5e1;margin-top:4px;">' + _esc(p.description || '') + '</div>' +
              '</div>' +
              '<div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap;">' +
                '<label style="font-size:0.74rem;cursor:pointer;display:inline-flex;align-items:center;gap:4px;background:var(--panel);padding:4px 8px;border-radius:7px;border:1px solid var(--border);">' +
                  '<input type="checkbox" ' + (enabled ? 'checked' : '') + ' onchange="toggleCustomPlugin(\'' + _esc(pname) + '\', this.checked)"> Enabled' +
                '</label>' +
                (p.has_config ? '<button class="small-btn" onclick="openPluginConfigPopup(\'' + _esc(pname) + '\')">Configure</button>' : '') +
                '<button class="secondary small-btn" onclick="testCustomPlugin(\'' + _esc(pname) + '\')">Test</button>' +
                (tools.length ? '<button class="secondary small-btn" onclick="togglePluginToolsDrawer(\'' + _esc(pname) + '\')">Tools (' + tools.length + ')</button>' : '') +
              '</div>' +
            '</div>' +
            capEscHtml +
            errHtml +
            toolsHtml +
            '<div id="plugin-test-out-' + _esc(pname) + '" style="display:none;margin-top:6px;padding:6px 8px;background:var(--bg);border:1px solid var(--border);border-radius:6px;font-size:0.73rem;color:#a7f3d0;"></div>' +
          '</div>'
        );
      }).join('');
    } catch (e) {
      listEl.innerHTML = '<div style="font-size:0.78rem;color:#fca5a5;">Failed to load plugins: ' + _esc(e.message || e) + '</div>';
    }
  };

  window.togglePluginToolsDrawer = function (pname) {
    const el = document.getElementById('plugin-tools-' + pname);
    if (el) el.style.display = (el.style.display === 'none') ? 'block' : 'none';
  };

  window.toggleCustomPlugin = async function (pname, enabled) {
    try {
      const r = await fetch('/api/custom_tools/' + encodeURIComponent(pname) + '/toggle', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({enabled: !!enabled})
      });
      const d = await _safeJson(r);
      if (d && d.ok) {
        if (typeof showToast === 'function') showToast((enabled ? '✅ Enabled ' : '⏸️ Disabled ') + pname, 'info');
        window.loadCustomPluginsTab(false);
      }
    } catch (e) {}
  };

  window.testCustomPlugin = async function (pname) {
    const outEl = document.getElementById('plugin-test-out-' + pname);
    if (outEl) { outEl.style.display = 'block'; outEl.style.color = '#bae6fd'; outEl.textContent = '🧪 Running isolated sandbox test...'; }
    try {
      const r = await fetch('/api/custom_tools/' + encodeURIComponent(pname) + '/test', {method: 'POST'});
      const d = await _safeJson(r);
      if (outEl) {
        outEl.style.color = d.ok ? '#a7f3d0' : '#fca5a5';
        outEl.textContent = d.ok ? ('✅ ' + (d.output || 'Passed')) : ('❌ ' + (d.error || 'Failed'));
      }
    } catch (e) {
      if (outEl) { outEl.style.color = '#fca5a5'; outEl.textContent = '❌ ' + (e.message || e); }
    }
  };

  window.testAllCustomPlugins = async function () {
    for (const pname of Object.keys(_pluginsCache)) {
      await window.testCustomPlugin(pname);
    }
  };

  window.openPluginConfigPopup = async function (pname) {
    const modal = document.getElementById('avs-plugin-config-modal');
    const titleEl = document.getElementById('plugin-cfg-title');
    const bodyEl = document.getElementById('plugin-cfg-fields');
    const statusEl = document.getElementById('plugin-cfg-status');
    if (!modal || !bodyEl) return;
    _activeConfigPlugin = pname;
    await _refreshModelsList();
    const p = _pluginsCache[pname] || {};
    if (titleEl) titleEl.textContent = '⚙️ Configure ' + (p.title || pname) + (p.codename ? (' [' + p.codename + ']') : '');
    if (statusEl) statusEl.textContent = 'Loading saved configuration...';
    bodyEl.innerHTML = '';
    modal.style.display = 'flex';
    try {
      const r = await fetch('/api/custom_tools/' + encodeURIComponent(pname) + '/config');
      const d = await _safeJson(r);
      const schema = (d && d.schema) || p.config_schema || [];
      const vals = (d && d.values) || {};
      if (statusEl) statusEl.textContent = schema.length ? 'Non-secret settings save to custom_tools_config.json; secrets save masked in api_keys_vault.json.' : 'No configurable fields declared.';
      bodyEl.innerHTML = schema.map(f => {
        const k = f.key;
        const val = vals[k] !== undefined ? vals[k] : (f.default !== undefined ? f.default : '');
        const desc = f.description ? '<div style="font-size:0.7rem;color:#9ca3af;margin-top:2px;">' + _esc(f.description) + '</div>' : '';
        const inputId = 'pcfg-field-' + _esc(k);
        let ctrl = '';
        if (f.type === 'toggle') {
          ctrl = '<label style="display:flex;align-items:center;gap:8px;cursor:pointer;font-size:0.82rem;"><input type="checkbox" id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="toggle" ' + (val ? 'checked' : '') + '> <span>' + _esc(f.label) + '</span></label>';
        } else if (f.type === 'slider') {
          ctrl = '<label style="display:flex;justify-content:space-between;font-size:0.78rem;"><span>' + _esc(f.label) + '</span><strong id="' + inputId + '-v">' + _esc(val) + '</strong></label>' +
            '<input type="range" id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="slider" min="' + _esc(f.min != null ? f.min : 0) + '" max="' + _esc(f.max != null ? f.max : 10) + '" step="' + _esc(f.step != null ? f.step : 1) + '" value="' + _esc(val) + '" oninput="document.getElementById(\'' + inputId + '-v\').textContent=this.value" style="width:100%;">';
        } else if (f.type === 'number') {
          ctrl = '<label style="font-size:0.78rem;">' + _esc(f.label) + '</label>' +
            '<input type="number" id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="number" ' + (f.min != null ? 'min="' + _esc(f.min) + '" ' : '') + (f.max != null ? 'max="' + _esc(f.max) + '" ' : '') + 'value="' + _esc(val) + '" style="width:100%;">';
        } else if (f.type === 'textarea') {
          ctrl = '<label style="font-size:0.78rem;">' + _esc(f.label) + '</label>' +
            '<textarea id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="textarea" rows="3" style="width:100%;">' + _esc(val) + '</textarea>';
        } else if (f.type === 'select') {
          const opts = (f.options || []).map(o => '<option value="' + _esc(o.value) + '" ' + (String(val) === String(o.value) ? 'selected' : '') + '>' + _esc(o.label) + '</option>').join('');
          ctrl = '<label style="font-size:0.78rem;">' + _esc(f.label) + '</label><select id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="select" style="width:100%;">' + opts + '</select>';
        } else if (f.type === 'model_picker') {
          const mOpts = [
            {value: 'auto_assistant', label: '⚡ Auto (Assistant Pin)'},
            {value: 'auto_roleplay', label: '🎭 Auto (Roleplay Pin)'},
            {value: 'auto', label: '🤖 Active Loaded Model'}
          ].concat(_installedModelsCache.map(m => ({value: m, label: m})));
          const opts = mOpts.map(o => '<option value="' + _esc(o.value) + '" ' + (String(val) === String(o.value) ? 'selected' : '') + '>' + _esc(o.label) + '</option>').join('');
          ctrl = '<label style="font-size:0.78rem;">' + _esc(f.label) + '</label><select id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="model_picker" style="width:100%;">' + opts + '</select>';
        } else if (f.type === 'secret') {
          ctrl = '<label style="font-size:0.78rem;">🔐 ' + _esc(f.label) + '</label>' +
            '<input type="password" id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="secret" value="' + _esc(val) + '" placeholder="Leave blank to clear or keep masked value" style="width:100%;">';
        } else {
          ctrl = '<label style="font-size:0.78rem;">' + _esc(f.label) + '</label>' +
            '<input type="text" id="' + inputId + '" data-pcfg-key="' + _esc(k) + '" data-pcfg-type="' + _esc(f.type) + '" value="' + _esc(val) + '" placeholder="' + _esc(f.placeholder || '') + '" style="width:100%;">';
        }
        return '<div class="form-group" style="margin-bottom:8px;">' + ctrl + desc + '</div>';
      }).join('');
    } catch (e) {
      if (statusEl) statusEl.textContent = 'Failed to load config: ' + (e.message || e);
    }
  };

  window.closePluginConfigPopup = function () {
    const modal = document.getElementById('avs-plugin-config-modal');
    if (modal) modal.style.display = 'none';
    _activeConfigPlugin = null;
  };

  window.savePluginConfigPopup = async function () {
    if (!_activeConfigPlugin) return;
    const statusEl = document.getElementById('plugin-cfg-status');
    const bodyEl = document.getElementById('plugin-cfg-fields');
    if (!bodyEl) return;
    const payload = {};
    bodyEl.querySelectorAll('[data-pcfg-key]').forEach(el => {
      const k = el.getAttribute('data-pcfg-key');
      const t = el.getAttribute('data-pcfg-type');
      if (t === 'toggle') payload[k] = !!el.checked;
      else if (t === 'number' || t === 'slider') payload[k] = Number(el.value);
      else payload[k] = el.value;
    });
    try {
      const r = await fetch('/api/custom_tools/' + encodeURIComponent(_activeConfigPlugin) + '/config', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({values: payload})
      });
      const d = await _safeJson(r);
      if (d && d.ok) {
        if (statusEl) statusEl.textContent = '✅ Saved configuration cleanly!';
        if (typeof showToast === 'function') showToast('✅ Saved settings for ' + _activeConfigPlugin, 'success');
        window.loadCustomPluginsTab(false);
        setTimeout(window.closePluginConfigPopup, 500);
      } else if (statusEl) {
        statusEl.textContent = '❌ ' + ((d && d.error) || 'Save failed');
      }
    } catch (e) {
      if (statusEl) statusEl.textContent = '❌ ' + (e.message || e);
    }
  };

  // --- Phase 3: Opt-In Roleplay Character-State / Vibe Inspector ---
  window.refreshVibeInspector = async function () {
    const cb = document.getElementById('cfg-vibe-enabled');
    const barsEl = document.getElementById('vibe-drives-readout');
    const cueEl = document.getElementById('vibe-active-cue');
    try {
      const r = await fetch('/api/vibe/state');
      if (!r.ok) return;
      const d = await _safeJson(r);
      if (cb) cb.checked = !!d.enabled;
      const drv = (d.state && d.state.drives) || {};
      if (barsEl) {
        const keys = [
          ['energy', '⚡ Energy', '#f59e0b'],
          ['warmth', '🔥 Warmth', '#ec4899'],
          ['curiosity', '🔭 Curiosity', '#38bdf8'],
          ['tension', '🎯 Tension (capped)', '#a855f7']
        ];
        barsEl.innerHTML = keys.map(([k, lbl, col]) => {
          const pct = Math.round(Math.max(0, Math.min(1, Number(drv[k] != null ? drv[k] : 0.5))) * 100);
          return '<div style="margin-bottom:5px;">' +
            '<div style="display:flex;justify-content:space-between;font-size:0.72rem;color:#cbd5e1;"><span>' + lbl + '</span><strong>' + pct + '%</strong></div>' +
            '<div style="height:6px;background:rgba(255,255,255,0.08);border-radius:999px;overflow:hidden;"><div style="height:100%;width:' + pct + '%;background:' + col + ';border-radius:999px;transition:width 0.25s;"></div></div>' +
          '</div>';
        }).join('');
      }
      if (cueEl) {
        cueEl.textContent = d.enabled
          ? (d.active_cue ? ('Active Cue: ' + d.active_cue) : 'At calm neutral baseline (0 extra prompt tokens injected).')
          : 'OFF by default — strictly Roleplay-only when enabled; bypassed in Assistant/Tool mode.';
      }
    } catch (e) {}
  };

  window.toggleVibeStateModule = async function (enabled) {
    try {
      const r = await fetch('/api/vibe/state', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({enabled: !!enabled})
      });
      const d = await _safeJson(r);
      if (d && d.ok) {
        if (typeof showToast === 'function') showToast(enabled ? '♈ Roleplay Vibe Module ON (Roleplay-only, auto-decaying)' : '♈ Roleplay Vibe Module OFF', 'info');
        window.refreshVibeInspector();
      }
    } catch (e) {}
  };

  window.resetVibeStateNow = async function () {
    try {
      const r = await fetch('/api/vibe/reset', {method: 'POST'});
      const d = await _safeJson(r);
      if (d && d.ok) {
        if (typeof showToast === 'function') showToast('↺ Vibe drives reset to calm baseline.', 'info');
        window.refreshVibeInspector();
      }
    } catch (e) {}
  };
})();


/* === TOOLSET FORGE VISUAL PLUGIN BUILDER (v9.1.0 Compass) === */
window.toggleToolsetForge = function (forceState) {
  const panel = document.getElementById("toolset-forge-panel");
  if (!panel) return;
  const open = typeof forceState === "boolean" ? forceState : (panel.style.display === "none" || !panel.style.display);
  panel.style.display = open ? "block" : "none";
};

window.scaffoldToolsetForgeCode = function () {
  const name = (document.getElementById("tf-filename") ? document.getElementById("tf-filename").value.trim() : "") || "my_tool";
  const title = (document.getElementById("tf-title") ? document.getElementById("tf-title").value.trim() : "") || name;
  const icon = (document.getElementById("tf-icon") ? document.getElementById("tf-icon").value.trim() : "") || "🛠️";
  const codename = (document.getElementById("tf-codename") ? document.getElementById("tf-codename").value.trim() : "") || name;
  const tag = (document.getElementById("tf-tag") ? document.getElementById("tf-tag").value.trim() : "") || name.toLowerCase();
  const tier = document.getElementById("tf-tier") ? document.getElementById("tf-tier").value : "safe_auto";
  const param = (document.getElementById("tf-param") ? document.getElementById("tf-param").value.trim() : "") || "query";
  const desc = (document.getElementById("tf-desc") ? document.getElementById("tf-desc").value.trim() : "") || "Custom Fieldkit LLM plugin tool.";
  const aiInstr = document.getElementById("tf-ai-instructions") ? document.getElementById("tf-ai-instructions").value.trim() : "";
  const code = '"""' + title + ' — Fieldkit LLM Custom Tool."""\n'
    + 'from fieldkit.tool_sdk import fieldkit_tool\n\n'
    + 'PLUGIN_META = {\n'
    + '    "title": ' + JSON.stringify(title) + ',\n'
    + '    "codename": ' + JSON.stringify(codename) + ',\n'
    + '    "tag": ' + JSON.stringify(tag) + ',\n'
    + '    "icon": ' + JSON.stringify(icon) + ',\n'
    + '    "version": "1.0.0",\n'
    + '    "description": ' + JSON.stringify(desc) + ',\n'
    + '}\n\n'
    + '@fieldkit_tool(\n'
    + '    name=' + JSON.stringify(tag) + ',\n'
    + '    description=' + JSON.stringify(desc) + ',\n'
    + '    trust_tier=' + JSON.stringify(tier) + ',\n'
    + '    tag=' + JSON.stringify(tag) + ',\n'
    + '    ai_instructions=' + JSON.stringify(aiInstr) + ',\n'
    + ')\n'
    + 'def run_' + tag.replace(/[^a-z0-9_]/g, "_") + '(' + param.replace(/[^a-z0-9_]/g, "_") + ': str = "") -> str:\n'
    + '    return f"' + icon + ' ' + title + ': {' + param.replace(/[^a-z0-9_]/g, "_") + '}"\n';
  const ta = document.getElementById("tf-code");
  if (ta) ta.value = code;
};

window.saveToolsetForgePlugin = async function () {
  const name = document.getElementById("tf-filename") ? document.getElementById("tf-filename").value.trim() : "";
  const code = document.getElementById("tf-code") ? document.getElementById("tf-code").value : "";
  const out = document.getElementById("tf-status-out");
  if (out) { out.style.display = "block"; out.textContent = "⏳ Running Script Shield + Sandbox verification..."; }
  const r = await fetch("/api/custom_tools/save", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: name, code: code }),
  });
  const d = await _safeJson(r);
  if (out) out.textContent = d.ok ? ("✅ Saved & Hot-Reloaded " + d.file) : ("❌ " + (d.error || "Save failed"));
  if (d.ok && typeof window.loadCustomPluginsTab === "function") window.loadCustomPluginsTab(true);
};

window.deleteToolsetForgePlugin = async function () {
  const name = document.getElementById("tf-filename") ? document.getElementById("tf-filename").value.trim() : "";
  if (!name) return;
  await fetch("/api/custom_tools/" + encodeURIComponent(name), { method: "DELETE" });
  if (typeof window.loadCustomPluginsTab === "function") window.loadCustomPluginsTab(true);
};

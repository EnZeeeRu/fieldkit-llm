/* fieldkit/ui/lan_server.js — Desktop LAN Model Server, SillyTavern Pairing, Dual PFP & Messenger Chat Controls (v11.2.5) */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  'use strict';

  function _byId(id) { return document.getElementById(id); }
  function _esc(s) {
    return String(s || '').replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  function _copyText(txt, label) {
    if (!txt) return;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(function () {
        if (typeof window.showStudioToast === 'function') window.showStudioToast('Copied ' + (label || 'text') + ' to clipboard.', 'ok');
      }).catch(function () {});
    }
  }

  window._fkLanLastState = null;

  function renderLanServerCard(st) {
    window._fkLanLastState = st || {};
    var pill = _byId('lan-srv-status-pill');
    var chkEn = _byId('lan-srv-enabled');
    var chkNoAuth = _byId('lan-srv-trusted-noauth');
    var chkWf = _byId('lan-srv-expose-waterfall');
    var slotsSel = _byId('lan-srv-parallel-slots');
    var urlEl = _byId('lan-srv-base-url');
    var keyEl = _byId('lan-srv-key-display');
    var fwEl = _byId('lan-srv-fw-cmd');
    var metaEl = _byId('lan-srv-meta-line');
    var revBox = _byId('lan-srv-reveal-box');
    var revVal = _byId('lan-srv-reveal-val');
    if (pill) {
      pill.textContent = st.lan_api_enabled ? 'LAN API Active' : 'Disabled';
      pill.style.borderColor = st.lan_api_enabled ? '#10b981' : '#64748b';
      pill.style.color = st.lan_api_enabled ? '#a7f3d0' : '#cbd5e1';
    }
    if (chkEn) chkEn.checked = Boolean(st.lan_api_enabled);
    if (chkNoAuth) chkNoAuth.checked = Boolean(st.lan_api_allow_trusted_no_auth);
    if (chkWf) chkWf.checked = Boolean(st.lan_api_expose_waterfall);
    if (slotsSel) slotsSel.value = String(st.lan_api_parallel_slots || 1);
    if (urlEl) urlEl.value = st.base_url || '';
    if (keyEl) keyEl.textContent = st.has_lan_key ? (st.lan_key_masked || 'Configured') : 'Not generated yet';
    if (fwEl) fwEl.textContent = st.firewall_cmd_win || '';
    if (metaEl) {
      metaEl.textContent = 'Engine: ' + (st.local_engine_mode || 'embedded_python') +
        ' | Active Model: ' + (st.active_model || 'None loaded') +
        ' | Endpoints: /v1/chat/completions, /v1/completions, /v1/embeddings, /v1/messages, /v1/models';
    }
    if (revBox && revVal && st.revealed_token) {
      revVal.value = st.revealed_token;
      revBox.style.display = 'block';
    }
    if (typeof window.renderLanPairingBadgeSvg === 'function') {
      window.renderLanPairingBadgeSvg('lan-srv-qr-box');
    }
  }

  window.refreshLanServerStatusUI = async function () {
    try {
      var res = await fetch('/api/lan_server/status');
      if (!res.ok) {
        var pe = _byId('lan-srv-probe-out');
        if (pe) pe.textContent = 'LAN Server status unavailable (HTTP ' + res.status + ').';
        return;
      }
      var data = await _safeJson(res);
      if (data && data.ok) renderLanServerCard(data);
      else if (data && data.error) {
        var pe2 = _byId('lan-srv-probe-out');
        if (pe2) pe2.textContent = 'LAN Server error: ' + data.error;
      }
    } catch (_e) {}
  };

  window.saveLanServerConfigUI = async function (extraOpts) {
    var opts = extraOpts || {};
    var payload = {
      lan_api_enabled: Boolean(_byId('lan-srv-enabled') && _byId('lan-srv-enabled').checked),
      lan_api_allow_trusted_no_auth: Boolean(_byId('lan-srv-trusted-noauth') && _byId('lan-srv-trusted-noauth').checked),
      lan_api_expose_waterfall: Boolean(_byId('lan-srv-expose-waterfall') && _byId('lan-srv-expose-waterfall').checked),
      lan_api_parallel_slots: parseInt((_byId('lan-srv-parallel-slots') || {}).value || '1', 10) || 1
    };
    if (opts.rotate_key) payload.rotate_key = true;
    if (opts.clear_key) payload.clear_key = true;
    try {
      var res = await fetch('/api/lan_server/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      var data = await _safeJson(res);
      if (data && data.ok) {
        renderLanServerCard(data);
        if (window.workspaceConfig) {
          window.workspaceConfig.lan_api_enabled = data.lan_api_enabled;
          window.workspaceConfig.lan_api_allow_trusted_no_auth = data.lan_api_allow_trusted_no_auth;
          window.workspaceConfig.lan_api_expose_waterfall = data.lan_api_expose_waterfall;
          window.workspaceConfig.lan_api_parallel_slots = data.lan_api_parallel_slots;
        }
        if (typeof window.showStudioToast === 'function') {
          window.showStudioToast(data.lan_api_enabled ? 'Desktop LAN Model Server updated.' : 'Desktop LAN Model Server disabled.', 'ok');
        }
      }
    } catch (_e) {}
  };

  window.copyLanServerFieldUI = function (kind) {
    var st = window._fkLanLastState || {};
    if (kind === 'url') _copyText(st.base_url || (_byId('lan-srv-base-url') || {}).value || '', 'LAN /v1 Base URL');
    else if (kind === 'token') _copyText((_byId('lan-srv-reveal-val') || {}).value || '', 'LAN Bearer Token');
    else if (kind === 'fw') _copyText(st.firewall_cmd_win || '', 'Windows Firewall command');
    else if (kind === 'sillytavern') {
      var url = st.base_url || 'http://<DESKTOP_LAN_IP>:8000/v1';
      var snippet = [
        'SillyTavern -> API Connections:',
        '  Option A (Chat Completion): Source = Custom (OpenAI-compatible) | Endpoint = ' + url + ' | Streaming = ON',
        '  Option B (Text Completion): API = Custom / OpenAI-Compatible (/v1/completions) | URL = ' + url,
        '  API Key: Paste your fk_lan_... Bearer token (or leave blank if Trusted LAN No-Auth is checked).'
      ].join('\n');
      _copyText(snippet, 'SillyTavern connection setup');
    }
  };

  window.probeLanRigStatusUI = async function () {
    var out = _byId('lan-srv-probe-out');
    if (out) out.textContent = 'Probing /v1/fieldkit/rig_status...';
    try {
      var hdrs = {};
      var tok = (_byId('lan-srv-reveal-val') || {}).value || '';
      if (tok) hdrs['Authorization'] = 'Bearer ' + tok;
      var res = await fetch('/v1/fieldkit/rig_status', { headers: hdrs });
      var data = await _safeJson(res);
      if (out) {
        if (data && data.ok) {
          out.textContent = 'OK | Engine: ' + data.local_engine_mode + ' | Loaded: ' + (data.active_model || 'Idle') + ' | Models: ' + ((data.available_models || []).length);
        } else {
          out.textContent = 'Probe returned HTTP ' + res.status + ': ' + ((data && data.error && (data.error.message || data.error)) || 'Check token / LAN setting');
        }
      }
    } catch (e) {
      if (out) out.textContent = 'Probe failed: ' + String(e);
    }
  };

  window.copyRemoteAccessSnippetUI = function (provider) {
    var st = window._fkLanLastState || {};
    var port = st.port || 8000;
    var map = {
      tailscale: 'tailscale serve --https=443 http://127.0.0.1:' + port + '  # Recommended private mesh VPN (keeps Bearer fk_lan_... required)',
      cloudflare: 'cloudflared tunnel --url http://127.0.0.1:' + port + '  # Pair with Cloudflare Access + Authorization: Bearer fk_lan_...',
      ngrok: 'ngrok http ' + port + '  # Set FIELDKIT_TRUSTED_PROXIES=127.0.0.1 and keep Bearer fk_lan_... enforced',
      proxy: 'proxy_pass http://127.0.0.1:' + port + '; proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for; proxy_buffering off;'
    };
    _copyText(map[provider] || map.tailscale, String(provider || 'tunnel') + ' remote access snippet');
  };

  window.renderLanPairingBadgeSvg = function (targetId) {
    var hostEl = _byId(targetId || 'lan-srv-qr-box');
    var st = window._fkLanLastState || {};
    if (!hostEl) return;
    var url = String(st.base_url || 'http://127.0.0.1:8000/v1');
    var cells = [];
    var seed = 0;
    for (var i = 0; i < url.length; i++) seed = (seed * 31 + url.charCodeAt(i)) >>> 0;
    for (var r = 0; r < 11; r++) {
      for (var c = 0; c < 11; c++) {
        var isFinder = (r < 3 && c < 3) || (r < 3 && c > 7) || (r > 7 && c < 3);
        var on = isFinder || (((seed ^ (r * 73 + c * 151)) >>> ((r + c) % 16)) & 1) === 1;
        if (on) cells.push('<rect x="' + (c * 6 + 6) + '" y="' + (r * 6 + 6) + '" width="5" height="5" rx="1" fill="currentColor"/>');
      }
    }
    hostEl.innerHTML = '<div style="display:flex;align-items:center;gap:10px;padding:8px;border:1px solid var(--border);border-radius:10px;background:var(--bg);color:#ff9b42;">'
      + '<svg width="78" height="78" viewBox="0 0 78 78" aria-label="LAN Pairing Visual Key">' + cells.join('') + '</svg>'
      + '<div style="font-size:0.72rem;color:#cbd5e1;line-height:1.45;"><b>LAN Endpoint Key</b><br><code>' + _esc(url) + '</code><br>'
      + '<span style="color:#94a3b8;">Auth: Bearer fk_lan_... required outside private LAN</span></div></div>';
  };

  window.syncWorkspaceWithRigUI = async function (direction) {
    var out = _byId('lan-srv-probe-out');
    var rigUrl = String((_byId('lan-srv-rig-url') || {}).value || (_byId('lan-srv-base-url') || {}).value || '').replace(/\/v1\/?$/, '');
    var tok = String((_byId('lan-srv-reveal-val') || {}).value || '');
    if (!rigUrl) {
      if (out) out.textContent = 'Enter a Desktop Rig URL first.';
      return;
    }
    try {
      var hdrs = { 'Content-Type': 'application/json' };
      if (tok) hdrs['Authorization'] = 'Bearer ' + tok;
      if (direction === 'manifest') {
        var r = await fetch(rigUrl + '/v1/fieldkit/sync/manifest', { headers: hdrs });
        var d = await _safeJson(r);
        if (out) out.textContent = d && d.ok ? ('Sync manifest ready: ' + d.file_count + ' file(s), 0 secrets.') : ('Sync error HTTP ' + r.status);
      } else {
        var rp = await fetch(rigUrl + '/v1/fieldkit/sync/pull', { method: 'POST', headers: hdrs, body: JSON.stringify({}) });
        var dp = await _safeJson(rp);
        if (out) out.textContent = dp && dp.ok ? ('Pulled ' + dp.count + ' file(s) (' + Math.round((dp.total_bytes || 0) / 1024) + ' KB).') : ('Sync pull HTTP ' + rp.status);
      }
    } catch (e) {
      if (out) out.textContent = 'LAN sync failed: ' + String(e);
    }
  };

  window.applyGraniteVisualPreferences = function (cfg) {
    var c = cfg || window.workspaceConfig || {};
    var layout = String(c.chat_layout || 'editorial').trim().toLowerCase();
    if (['editorial', 'messenger', 'bubbles'].indexOf(layout) === -1) layout = 'editorial';
    var pfpMode = String(c.pfp_display_mode || 'agent_only').trim().toLowerCase();
    if (['off', 'agent_only', 'user_only', 'both'].indexOf(pfpMode) === -1) pfpMode = 'agent_only';

    document.body.setAttribute('data-chat-layout', layout);
    document.body.setAttribute('data-pfp-mode', pfpMode);

    var r = document.documentElement;
    var blurPx = Math.max(0, Math.min(24, Number(c.wallpaper_blur || 0)));
    var dimAmt = Math.max(0, Math.min(0.85, Number(c.wallpaper_dim !== undefined ? c.wallpaper_dim : 0.22)));
    var posX = Math.max(0, Math.min(100, Number(c.wallpaper_pos_x !== undefined ? c.wallpaper_pos_x : 50)));
    var posY = Math.max(0, Math.min(100, Number(c.wallpaper_pos_y !== undefined ? c.wallpaper_pos_y : 50)));
    r.style.setProperty('--wall-blur', blurPx + 'px');
    r.style.setProperty('--wall-dim', String(dimAmt));
    r.style.setProperty('--wall-pos-x', posX + '%');
    r.style.setProperty('--wall-pos-y', posY + '%');

    var cleanUserAv = String(c.user_avatar_url || '').replace(/^\/custom_assets\//, '/custom_asset/');
    var uName = String(c.user_name || 'U').trim() || 'U';
    document.querySelectorAll('#chat-box .user-avatar-circle').forEach(function (el) {
      if (cleanUserAv) {
        var img = el.querySelector('img');
        if (!img || img.getAttribute('src') !== cleanUserAv) {
          el.innerHTML = '<img src="' + _esc(cleanUserAv) + '" alt="User" onerror="this.onerror=null;this.parentElement.textContent=\'' + _esc(uName.charAt(0).toUpperCase()) + '\';">';
        }
      } else {
        el.textContent = uName.charAt(0).toUpperCase();
      }
    });

    var uPrev = _byId('user-av-preview-img');
    var uEmpty = _byId('user-av-preview-empty');
    if (uPrev && uEmpty) {
      if (cleanUserAv) {
        uPrev.src = cleanUserAv;
        uPrev.style.display = 'block';
        uEmpty.style.display = 'none';
      } else {
        uPrev.style.display = 'none';
        uEmpty.style.display = 'flex';
        uEmpty.textContent = uName.charAt(0).toUpperCase();
      }
    }

    var selLayout = _byId('cfg-chat-layout-mode');
    if (selLayout && selLayout.value !== layout) selLayout.value = layout;
    var selPfp = _byId('cfg-pfp-display-mode');
    if (selPfp && selPfp.value !== pfpMode) selPfp.value = pfpMode;
    var sBlur = _byId('cfg-wall-blur');
    if (sBlur) sBlur.value = String(blurPx);
    var lBlur = _byId('wall-blur-val');
    if (lBlur) lBlur.textContent = blurPx + 'px';
    var sDim = _byId('cfg-wall-dim');
    if (sDim) sDim.value = String(dimAmt);
    var lDim = _byId('wall-dim-val');
    if (lDim) lDim.textContent = Math.round(dimAmt * 100) + '%';
  };

  window.saveChatFramingPrefsUI = async function () {
    var layout = (_byId('cfg-chat-layout-mode') || {}).value || 'editorial';
    var pfpMode = (_byId('cfg-pfp-display-mode') || {}).value || 'agent_only';
    var blurPx = parseInt((_byId('cfg-wall-blur') || {}).value || '0', 10) || 0;
    var dimAmt = parseFloat((_byId('cfg-wall-dim') || {}).value || '0.22');
    if (isNaN(dimAmt)) dimAmt = 0.22;
    var payload = {
      chat_layout: layout,
      pfp_display_mode: pfpMode,
      wallpaper_blur: blurPx,
      wallpaper_dim: dimAmt
    };
    window.workspaceConfig = Object.assign({}, window.workspaceConfig || {}, payload);
    window.applyGraniteVisualPreferences(window.workspaceConfig);
    try {
      await fetch('/config/update', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
    } catch (_e) {}
  };

  window.uploadUserAvatarFileUI = function (inputEl, useOriginal) {
    var file = inputEl && inputEl.files && inputEl.files[0];
    if (!file) return;
    var ind = _byId('user-av-file-indicator');
    if (ind) ind.textContent = 'Uploading ' + file.name + '...';
    var reader = new FileReader();
    reader.onload = async function (ev) {
      try {
        var res = await fetch('/upload_asset', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            asset_type: 'user_avatar',
            filename: file.name,
            data_base64: ev.target.result,
            use_original: Boolean(useOriginal)
          })
        });
        var data = await _safeJson(res);
        if (data && data.ok && data.config) {
          window.workspaceConfig = data.config;
          window.applyGraniteVisualPreferences(data.config);
          if (ind) ind.textContent = 'Applied User PFP: ' + file.name;
          if (typeof window.showStudioToast === 'function') window.showStudioToast('User PFP updated.', 'ok');
        }
      } catch (_e) {
        if (ind) ind.textContent = 'Upload failed.';
      }
    };
    reader.readAsDataURL(file);
  };

  window.clearUserAvatarUI = async function () {
    try {
      var res = await fetch('/config/update', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_avatar_url: '' })
      });
      var data = await _safeJson(res);
      if (data && data.config) {
        window.workspaceConfig = data.config;
        window.applyGraniteVisualPreferences(data.config);
      }
      var ind = _byId('user-av-file-indicator');
      if (ind) ind.textContent = 'Cleared User PFP (using initial monogram).';
    } catch (_e) {}
  };

  window.addEventListener('DOMContentLoaded', function () {
    setTimeout(function () {
      if (window.workspaceConfig) window.applyGraniteVisualPreferences(window.workspaceConfig);
    }, 350);
  });
})();

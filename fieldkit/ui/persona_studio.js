/* fieldkit/ui/persona_studio.js — PersonaCore v2.0 Studio (Multi-Persona Cards, SillyTavern CCv2/v3 Import/Export, Automated Lorebook & Author's Note) */
(function () {
  function _safeJson(r) { return window.fkSafeJson ? window.fkSafeJson(r, { ok: false }) : r.json().catch(function () { return { ok: false, error: "Non-JSON response (HTTP " + (r ? r.status : 0) + ")" }; }); }
  'use strict';

  function _byId(id) { return document.getElementById(id); }
  function _esc(s) {
    return String(s || '').replace(/[&<>"']/g, function (c) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c];
    });
  }

  window._fkPersonaCards = [];
  window._fkActivePersonaId = '';
  window._fkEditingLoreEntries = [];

  function _renderCardsGrid(cards, activeId) {
    var box = _byId('pc-cards-grid');
    if (!box) return;
    if (!cards || !cards.length) {
      box.innerHTML = '<div style="font-size:0.74rem; color:#9ca3af; padding:6px 0;">No saved PersonaCore cards yet. Save your current companion as a card or import a SillyTavern .png / .json card above.</div>';
      return;
    }
    box.innerHTML = cards.map(function (c) {
      var isAct = c.id === activeId;
      var av = c.avatar_url
        ? '<img src="' + _esc(c.avatar_url) + '" alt="' + _esc(c.name) + '" style="width:100%;height:100%;object-fit:cover;">'
        : '<span style="font-weight:700;color:var(--accent-soft);">' + _esc((c.name || 'P').charAt(0).toUpperCase()) + '</span>';
      var loreCount = Array.isArray(c.lorebook_entries) ? c.lorebook_entries.length : 0;
      return (
        '<div style="display:flex;align-items:center;gap:10px;padding:8px;border-radius:9px;background:var(--bg);border:1px solid ' + (isAct ? 'var(--accent-soft)' : 'var(--border)') + ';">' +
          '<div style="width:44px;height:44px;border-radius:10px;overflow:hidden;border:1px solid var(--border);display:flex;align-items:center;justify-content:center;flex-shrink:0;background:var(--panel);">' + av + '</div>' +
          '<div style="flex:1;min-width:0;">' +
            '<div style="font-size:0.8rem;font-weight:700;display:flex;align-items:center;gap:6px;">' +
              '<span>' + _esc(c.name) + '</span>' +
              (isAct ? '<span class="gear-pill" style="font-size:0.62rem;border-color:#10b981;color:#a7f3d0;">Active</span>' : '') +
            '</div>' +
            '<div style="font-size:0.69rem;color:#9ca3af;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">Mode: ' + _esc(c.default_mode || 'roleplay') + ' | Lorebook: ' + loreCount + ' entries | Budget: ' + (c.lore_budget_pct || 20) + '%</div>' +
          '</div>' +
          '<div style="display:flex;gap:4px;flex-wrap:wrap;">' +
            '<button class="small-btn" onclick="activatePersonaCardUI(\'' + _esc(c.id) + '\')">' + (isAct ? 'Reload' : 'Activate') + '</button>' +
            '<button class="secondary small-btn" onclick="editPersonaCardLoreUI(\'' + _esc(c.id) + '\')">Lore</button>' +
            '<a class="secondary small-btn" href="/api/persona/cards/' + encodeURIComponent(c.id) + '/export_st?fmt=png" download style="text-decoration:none;display:inline-flex;align-items:center;">Export PNG</a>' +
            '<button class="secondary small-btn" onclick="deletePersonaCardUI(\'' + _esc(c.id) + '\')" style="color:#fca5a5;">Del</button>' +
          '</div>' +
        '</div>'
      );
    }).join('');
  }

  window.refreshPersonaCoreStudioUI = async function () {
    try {
      var res = await fetch('/api/persona/cards');
      var data = await _safeJson(res);
      if (!data || !data.ok) return;
      window._fkPersonaCards = data.cards || [];
      window._fkActivePersonaId = data.active_persona_id || '';
      var anEl = _byId('pc-author-note-input');
      var dpEl = _byId('pc-author-note-depth');
      if (anEl) anEl.value = data.author_note || '';
      if (dpEl) dpEl.value = String(data.author_note_depth || 2);
      _renderCardsGrid(window._fkPersonaCards, window._fkActivePersonaId);
    } catch (_e) {}
  };

  window.saveCurrentAsPersonaCardUI = async function () {
    var cfg = window.workspaceConfig || {};
    var name = (_byId('cfg-ai-name') || {}).value || cfg.ai_name || 'Fieldkit';
    var greeting = (_byId('cfg-greeting') || {}).value || cfg.greeting_message || '';
    var directive = (_byId('cfg-persona') || {}).value || cfg.persona_prompt || '';
    var an = (_byId('pc-author-note-input') || {}).value || '';
    var dp = parseInt((_byId('pc-author-note-depth') || {}).value || '2', 10) || 2;
    var existing = (window._fkPersonaCards || []).find(function (c) { return c.id === window._fkActivePersonaId; });
    var payload = {
      name: String(name).trim() || 'Fieldkit',
      first_mes: greeting,
      system_prompt: directive,
      author_note: an,
      author_note_depth: dp,
      default_mode: cfg.workspace_mode || 'roleplay',
      voice_profile: cfg.voice_profile || '',
      vibe_enabled: Boolean(cfg.vibe_state_enabled),
      avatar_url: cfg.avatar_url || '',
      lorebook_entries: existing ? (existing.lorebook_entries || []) : [],
      activate: true
    };
    try {
      var res = await fetch('/api/persona/cards/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      var data = await _safeJson(res);
      if (data && data.ok) {
        if (data.config) window.workspaceConfig = data.config;
        await window.refreshPersonaCoreStudioUI();
        if (typeof window.showStudioToast === 'function') window.showStudioToast('Saved PersonaCore card: ' + data.card.name, 'ok');
      }
    } catch (_e) {}
  };

  window.activatePersonaCardUI = async function (personaId) {
    try {
      var res = await fetch('/api/persona/cards/activate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: personaId })
      });
      var data = await _safeJson(res);
      if (data && data.ok && data.config) {
        window.workspaceConfig = data.config;
        if (typeof window.applyThemeObject === 'function') {
          window.applyThemeObject(data.config.theme_colors, data.config.wallpaper_url, data.config.wallpaper_opacity, data.config.avatar_url, data.config.ai_name);
        }
        if (typeof window.refreshStatus === 'function') window.refreshStatus();
        await window.refreshPersonaCoreStudioUI();
        if (typeof window.showStudioToast === 'function') window.showStudioToast('Activated Persona: ' + data.card.name, 'ok');
      }
    } catch (_e) {}
  };

  window.deletePersonaCardUI = async function (personaId) {
    if (!confirm('Delete saved PersonaCore card "' + personaId + '"?')) return;
    try {
      var res = await fetch('/api/persona/cards/' + encodeURIComponent(personaId), { method: 'DELETE' });
      var data = await _safeJson(res);
      if (data && data.ok) await window.refreshPersonaCoreStudioUI();
    } catch (_e) {}
  };

  window.importSillyTavernCardUI = function (inputEl) {
    var file = inputEl && inputEl.files && inputEl.files[0];
    if (!file) return;
    var stEl = _byId('pc-import-status');
    if (stEl) stEl.textContent = 'Importing ' + file.name + '...';
    var reader = new FileReader();
    reader.onload = async function (ev) {
      try {
        var res = await fetch('/api/persona/cards/import_st', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ filename: file.name, data_base64: ev.target.result, activate: true })
        });
        var data = await _safeJson(res);
        if (data && data.ok) {
          if (data.config) {
            window.workspaceConfig = data.config;
            if (typeof window.applyThemeObject === 'function') {
              window.applyThemeObject(data.config.theme_colors, data.config.wallpaper_url, data.config.wallpaper_opacity, data.config.avatar_url, data.config.ai_name);
            }
          }
          if (stEl) stEl.textContent = 'Imported "' + data.card.name + '" (' + (data.imported_lore_count || 0) + ' lorebook entries extracted).';
          await window.refreshPersonaCoreStudioUI();
          if (typeof window.refreshStatus === 'function') window.refreshStatus();
        } else {
          if (stEl) stEl.textContent = 'Import error: ' + ((data && data.error) || 'Invalid card file');
        }
      } catch (e) {
        if (stEl) stEl.textContent = 'Import failed: ' + String(e);
      }
      inputEl.value = '';
    };
    reader.readAsDataURL(file);
  };

  window.saveAuthorNoteUI = async function () {
    var note = (_byId('pc-author-note-input') || {}).value || '';
    var depth = parseInt((_byId('pc-author-note-depth') || {}).value || '2', 10) || 2;
    try {
      var res = await fetch('/api/persona/author_note', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ author_note: note, depth: depth, save_to_persona: true })
      });
      var data = await _safeJson(res);
      if (data && data.ok && typeof window.showStudioToast === 'function') {
        window.showStudioToast('Author\'s Note saved (depth ' + data.depth + ', KV-prefix safe).', 'ok');
      }
    } catch (_e) {}
  };

  window.editPersonaCardLoreUI = function (personaId) {
    var card = (window._fkPersonaCards || []).find(function (c) { return c.id === personaId; });
    if (!card) return;
    window._fkEditingLorePersonaId = card.id;
    window._fkEditingLoreEntries = (card.lorebook_entries || []).slice();
    var panel = _byId('pc-lore-editor-panel');
    var title = _byId('pc-lore-editor-title');
    if (title) title.textContent = 'World Info Lorebook: ' + card.name + ' (' + window._fkEditingLoreEntries.length + ' entries)';
    if (panel) panel.style.display = 'block';
    _renderLoreEditorList();
  };

  function _renderLoreEditorList() {
    var list = _byId('pc-lore-entries-list');
    if (!list) return;
    if (!window._fkEditingLoreEntries.length) {
      list.innerHTML = '<div style="font-size:0.72rem;color:#9ca3af;">No World Info entries yet. Add a keyword-triggered entry below.</div>';
      return;
    }
    list.innerHTML = window._fkEditingLoreEntries.map(function (e, i) {
      var keys = Array.isArray(e.keys) ? e.keys.join(', ') : String(e.keys || '');
      return (
        '<div style="padding:6px 8px;border-radius:6px;background:var(--panel);border:1px solid var(--border);margin-bottom:5px;font-size:0.72rem;">' +
          '<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">' +
            '<b>' + _esc(e.title) + '</b>' +
            '<span style="color:#9ca3af;">Keys: <code>' + _esc(keys || '(constant)') + '</code></span>' +
            '<button class="secondary small-btn" onclick="removeLoreEntryUI(' + i + ')" style="color:#fca5a5;">Remove</button>' +
          '</div>' +
          '<div style="color:#cbd5e1;margin-top:3px;">' + _esc(e.content).slice(0, 180) + '</div>' +
        '</div>'
      );
    }).join('');
  }

  window.addLoreEntryUI = async function () {
    var title = (_byId('pc-lore-new-title') || {}).value || '';
    var keys = (_byId('pc-lore-new-keys') || {}).value || '';
    var content = (_byId('pc-lore-new-content') || {}).value || '';
    var isConst = Boolean(_byId('pc-lore-new-const') && _byId('pc-lore-new-const').checked);
    if (!content.trim()) return;
    window._fkEditingLoreEntries.push({
      title: title.trim() || 'Lore Entry',
      keys: keys.split(',').map(function (s) { return s.trim(); }).filter(Boolean),
      content: content.trim(),
      constant: isConst,
      enabled: true,
      priority: 100
    });
    var card = (window._fkPersonaCards || []).find(function (c) { return c.id === window._fkEditingLorePersonaId; });
    if (card) {
      card.lorebook_entries = window._fkEditingLoreEntries.slice();
      await fetch('/api/persona/cards/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(card)
      });
      await window.refreshPersonaCoreStudioUI();
    }
    if (_byId('pc-lore-new-title')) _byId('pc-lore-new-title').value = '';
    if (_byId('pc-lore-new-keys')) _byId('pc-lore-new-keys').value = '';
    if (_byId('pc-lore-new-content')) _byId('pc-lore-new-content').value = '';
    _renderLoreEditorList();
  };

  window.removeLoreEntryUI = async function (idx) {
    window._fkEditingLoreEntries.splice(idx, 1);
    var card = (window._fkPersonaCards || []).find(function (c) { return c.id === window._fkEditingLorePersonaId; });
    if (card) {
      card.lorebook_entries = window._fkEditingLoreEntries.slice();
      await fetch('/api/persona/cards/save', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(card)
      });
      await window.refreshPersonaCoreStudioUI();
    }
    _renderLoreEditorList();
  };

  window.testLorebookTriggerUI = async function () {
    var q = (_byId('pc-lore-sim-input') || {}).value || '';
    var out = _byId('pc-lore-sim-output');
    if (out) out.textContent = 'Simulating...';
    try {
      var res = await fetch('/api/persona/lorebook/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ persona_id: window._fkEditingLorePersonaId || window._fkActivePersonaId, text: q })
      });
      var data = await _safeJson(res);
      if (out && data && data.ok) {
        var names = (data.triggered || []).map(function (t) { return t.title; });
        out.textContent = 'Triggered (' + names.length + ' | ~' + data.used_tokens_est + '/' + data.budget_tokens + ' tok): ' + (names.join(', ') || 'None');
      }
    } catch (e) {
      if (out) out.textContent = 'Error: ' + String(e);
    }
  };
})();

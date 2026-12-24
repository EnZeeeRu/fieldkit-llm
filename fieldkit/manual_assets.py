"""
fieldkit/manual_assets.py — Complete Stylized Visual Manual Content & Inline SVG Architecture Diagrams.
Powers the in-app Visual Interactive Manual (EN + ES) and AI self-orientation via vault.manual().
"""
from __future__ import annotations

SVG_ARCHITECTURE = """<svg viewBox="0 0 720 205" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Fieldkit LLM Layered Architecture">
  <defs>
    <linearGradient id="bgGrad1" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0b1020"/><stop offset="100%" stop-color="#17122b"/>
    </linearGradient>
    <linearGradient id="vioGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#7c3aed"/><stop offset="100%" stop-color="#a855f7"/>
    </linearGradient>
    <linearGradient id="cyaGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0284c7"/><stop offset="100%" stop-color="#38bdf8"/>
    </linearGradient>
    <linearGradient id="emGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#059669"/><stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
  </defs>
  <rect x="2" y="2" width="716" height="201" rx="12" fill="url(#bgGrad1)" stroke="#2e334d" stroke-width="1.5"/>
  <text x="20" y="26" fill="#a78bfa" font-family="Segoe UI,system-ui,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">FIELDKIT LLM v11.2.4 GRANITE (FieldOS v1.2.0) :: 3-LAYER PORTABLE ARCHITECTURE</text>

  <!-- Layer 1: Frozen Bootstrapper -->
  <rect x="18" y="42" width="196" height="142" rx="10" fill="#14182a" stroke="#7c3aed" stroke-width="1.5"/>
  <rect x="18" y="42" width="196" height="26" rx="10" fill="url(#vioGrad)"/>
  <text x="116" y="59" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="10.5" font-weight="700">1. FROZEN BOOTSTRAPPER</text>
  <text x="32" y="88" fill="#e5e7eb" font-family="Consolas,monospace" font-size="10">Launch.bat (Windows)</text>
  <text x="32" y="106" fill="#e5e7eb" font-family="Consolas,monospace" font-size="10">Launch.sh  (macOS/Linux)</text>
  <text x="32" y="124" fill="#c4b5fd" font-family="Consolas,monospace" font-size="10">manager.py (GUI + CLI)</text>
  <text x="32" y="148" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="9.2">• Auto-hydrates via manifest</text>
  <text x="32" y="163" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="9.2">• Builds portable .venv</text>
  <text x="32" y="177" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="9.2">• SHA-256 OTA Runtime Sync</text>

  <!-- Arrow 1->2 -->
  <line x1="216" y1="113" x2="248" y2="113" stroke="#38bdf8" stroke-width="2.2"/>
  <polygon points="248,108 258,113 248,118" fill="#38bdf8"/>

  <!-- Layer 2: Modular Runtime -->
  <rect x="260" y="42" width="222" height="142" rx="10" fill="#14182a" stroke="#0284c7" stroke-width="1.5"/>
  <rect x="260" y="42" width="222" height="26" rx="10" fill="url(#cyaGrad)"/>
  <text x="371" y="59" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="10.5" font-weight="700">2. LIVE STUDIO RUNTIME</text>
  <text x="274" y="88" fill="#bae6fd" font-family="Consolas,monospace" font-size="10">assistant_server.py (FastAPI)</text>
  <text x="274" y="105" fill="#e5e7eb" font-family="Consolas,monospace" font-size="10">ui_studio.html + locales/*.json</text>
  <rect x="272" y="114" width="198" height="60" rx="6" fill="#0c1120" stroke="#1e3a5f"/>
  <text x="280" y="129" fill="#38bdf8" font-family="Consolas,monospace" font-size="8.6">fieldkit/ (16 Routers + 74 Modules):</text>
  <text x="280" y="143" fill="#cbd5e1" font-family="Consolas,monospace" font-size="8.0">routers/ (16) • ui/ (20 SVG) • 84 RPCs</text>
  <text x="280" y="156" fill="#cbd5e1" font-family="Consolas,monospace" font-size="8.0">polyglot wb • lazy-gbnf • sidecar • kiln</text>
  <text x="280" y="169" fill="#cbd5e1" font-family="Consolas,monospace" font-size="8.0">strongbox v2 • pc ward • world eye 2.0</text>

  <!-- Arrow 2->3 -->
  <line x1="484" y1="113" x2="514" y2="113" stroke="#10b981" stroke-width="2.2"/>
  <polygon points="514,108 524,113 514,118" fill="#10b981"/>

  <!-- Layer 3: Portable Data Vaults -->
  <rect x="526" y="42" width="176" height="142" rx="10" fill="#14182a" stroke="#059669" stroke-width="1.5"/>
  <rect x="526" y="42" width="176" height="26" rx="10" fill="url(#emGrad)"/>
  <text x="614" y="59" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="10.5" font-weight="700">3. YOUR LOCAL VAULTS</text>
  <text x="538" y="88" fill="#a7f3d0" font-family="Consolas,monospace" font-size="9.5">memory_core.db (SQLite)</text>
  <text x="538" y="105" fill="#e5e7eb" font-family="Consolas,monospace" font-size="9.5">priority_pdfs/ (CORE/LORE)</text>
  <text x="538" y="122" fill="#e5e7eb" font-family="Consolas,monospace" font-size="9.5">models/ (GGUF &amp; Argos)</text>
  <text x="538" y="139" fill="#e5e7eb" font-family="Consolas,monospace" font-size="9.5">custom_tools/ (Plugins)</text>
  <text x="538" y="156" fill="#e5e7eb" font-family="Consolas,monospace" font-size="9.5">workspaces/ &amp; presets/</text>
  <text x="538" y="174" fill="#6ee7b7" font-family="Segoe UI,sans-serif" font-size="8.8">100% Private • Zero Cloud Lock</text>
</svg>"""

SVG_BRAIN_PIPELINE = """<svg viewBox="0 0 720 195" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Two-Gear Adaptive Brain and Zero-Drop Waterfall">
  <rect x="2" y="2" width="716" height="191" rx="12" fill="#0b1020" stroke="#2e334d" stroke-width="1.5"/>
  <text x="20" y="25" fill="#38bdf8" font-family="Segoe UI,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">TWO-GEAR ADAPTIVE BRAIN &amp; ZERO-DROP WATERFALL PIPELINE</text>

  <!-- Input -->
  <rect x="18" y="72" width="105" height="60" rx="9" fill="#1b1d2e" stroke="#a78bfa" stroke-width="1.5"/>
  <text x="70" y="97" text-anchor="middle" fill="#fff" font-family="Segoe UI,sans-serif" font-size="10.5" font-weight="700">User Turn</text>
  <text x="70" y="114" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.5">Web / Voice / TG</text>

  <line x1="123" y1="102" x2="152" y2="102" stroke="#a78bfa" stroke-width="2"/>
  <polygon points="152,97 162,102 152,107" fill="#a78bfa"/>

  <!-- Gear Triage -->
  <rect x="164" y="42" width="154" height="52" rx="8" fill="#162135" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="241" y="62" text-anchor="middle" fill="#38bdf8" font-family="Segoe UI,sans-serif" font-size="10" font-weight="700">GEAR 1 :: REFLEX</text>
  <text x="241" y="79" text-anchor="middle" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">Fast Chat • Auto-Web Rescue</text>

  <rect x="164" y="110" width="154" height="62" rx="8" fill="#1e1435" stroke="#a855f7" stroke-width="1.4"/>
  <text x="241" y="130" text-anchor="middle" fill="#d8b4fe" font-family="Segoe UI,sans-serif" font-size="10" font-weight="700">GEAR 2 :: DEEP / OPS</text>
  <text x="241" y="146" text-anchor="middle" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.4">Assistant: Workbench Only</text>
  <text x="241" y="160" text-anchor="middle" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.4">Roleplay: Full Lore + Voice</text>

  <line x1="318" y1="68" x2="352" y2="96" stroke="#38bdf8" stroke-width="1.8"/>
  <line x1="318" y1="140" x2="352" y2="110" stroke="#a855f7" stroke-width="1.8"/>

  <!-- Zero-Drop Brain Box -->
  <rect x="354" y="46" width="176" height="122" rx="10" fill="#11192c" stroke="#10b981" stroke-width="1.6"/>
  <text x="442" y="66" text-anchor="middle" fill="#34d399" font-family="Segoe UI,sans-serif" font-size="10" font-weight="700">ZERO-DROP DISPATCHER</text>
  <rect x="366" y="76" width="152" height="34" rx="6" fill="#0d2638" stroke="#0284c7"/>
  <text x="442" y="92" text-anchor="middle" fill="#e0f2fe" font-family="Segoe UI,sans-serif" font-size="9" font-weight="700">BYOK Cloud Waterfall</text>
  <text x="442" y="104" text-anchor="middle" fill="#7dd3fc" font-family="Segoe UI,sans-serif" font-size="8">Gemini • Groq • HF • OpenRouter</text>
  <text x="442" y="122" text-anchor="middle" fill="#fbbf24" font-family="Segoe UI,sans-serif" font-size="8.5" font-weight="700">↓ Auto-Failsafe if Offline/429 ↓</text>
  <rect x="366" y="128" width="152" height="30" rx="6" fill="#1c1534" stroke="#7c3aed"/>
  <text x="442" y="147" text-anchor="middle" fill="#ddd6fe" font-family="Segoe UI,sans-serif" font-size="9" font-weight="700">Local GGUF (Gemma 4 / Any)</text>

  <line x1="530" y1="106" x2="556" y2="106" stroke="#10b981" stroke-width="2"/>
  <polygon points="556,101 566,106 556,111" fill="#10b981"/>

  <!-- Guardrail Blender -->
  <rect x="568" y="46" width="134" height="122" rx="10" fill="#171628" stroke="#f59e0b" stroke-width="1.5"/>
  <text x="635" y="66" text-anchor="middle" fill="#fbbf24" font-family="Segoe UI,sans-serif" font-size="9.8" font-weight="700">GUARDRAIL BLENDER</text>
  <text x="578" y="88" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.6">• Strips &lt;think&gt; echoes</text>
  <text x="578" y="105" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.6">• Lore Referee Check</text>
  <text x="578" y="122" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.6">• Mode-Aware Polish</text>
  <text x="578" y="139" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.6">• Idle Sleep Watchdog</text>
  <text x="578" y="156" fill="#a7f3d0" font-family="Segoe UI,sans-serif" font-size="8.6">✓ Clean Streamed Reply</text>
</svg>"""

SVG_WORKBENCH = """<svg viewBox="0 0 720 185" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Python Workbench and Dual Trust Gate">
  <rect x="2" y="2" width="716" height="181" rx="12" fill="#0b1020" stroke="#2e334d" stroke-width="1.5"/>
  <text x="20" y="25" fill="#34d399" font-family="Segoe UI,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">LIVE PYTHON WORKBENCH (vault.*) &amp; TWO-TIER TRUST GATE</text>

  <rect x="18" y="42" width="212" height="124" rx="9" fill="#10221d" stroke="#10b981" stroke-width="1.5"/>
  <text x="124" y="62" text-anchor="middle" fill="#6ee7b7" font-family="Segoe UI,sans-serif" font-size="10.2" font-weight="700">SAFE AUTO TIER (Default)</text>
  <text x="30" y="82" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.web() / vault.weather()</text>
  <text x="30" y="98" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.spotify() / vault.pc_info()</text>
  <text x="30" y="114" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.spellcheck() / translate()</text>
  <text x="30" y="130" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">Desktop/Docs/Workspace I/O</text>
  <text x="30" y="150" fill="#fca5a5" font-family="Segoe UI,sans-serif" font-size="8.4">Blocks os.system &amp; raw clicks</text>

  <rect x="252" y="42" width="216" height="124" rx="9" fill="#261812" stroke="#f59e0b" stroke-width="1.5"/>
  <text x="360" y="62" text-anchor="middle" fill="#fcd34d" font-family="Segoe UI,sans-serif" font-size="10.2" font-weight="700">FULL PC CONTROL (Opt-In)</text>
  <text x="264" y="82" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.run_cmd('powershell')</text>
  <text x="264" y="98" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.osworld('click'|'type')</text>
  <text x="264" y="114" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">Full User Filesystem Ops</text>
  <text x="264" y="130" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.run_isolated(code, 15s)</text>
  <text x="264" y="150" fill="#fde68a" font-family="Segoe UI,sans-serif" font-size="8.4">Core Engine Files ALWAYS Guarded</text>

  <rect x="490" y="42" width="212" height="124" rx="9" fill="#181530" stroke="#8b5cf6" stroke-width="1.5"/>
  <text x="596" y="62" text-anchor="middle" fill="#c4b5fd" font-family="Segoe UI,sans-serif" font-size="10.2" font-weight="700">HOT-RELOAD PLUGINS</text>
  <text x="502" y="84" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">custom_tools/*.py</text>
  <text x="502" y="102" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.create_tool(name, code)</text>
  <text x="502" y="118" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">vault.plugins.&lt;mod&gt;.&lt;fn&gt;()</text>
  <text x="502" y="138" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.4">• Sandbox-tested before saving</text>
  <text x="502" y="153" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.4">• Zero server restart required</text>
</svg>"""

SVG_MULTILANG = """<svg viewBox="0 0 720 185" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Universal Multi-Language and Offline Spellcheck Pipeline">
  <rect x="2" y="2" width="716" height="181" rx="12" fill="#0b1020" stroke="#2e334d" stroke-width="1.5"/>
  <text x="20" y="25" fill="#38bdf8" font-family="Segoe UI,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">UNIVERSAL MULTI-LANGUAGE, LORE-SAFE SPELLCHECK &amp; ARGOS TRANSLATE</text>

  <rect x="18" y="42" width="160" height="122" rx="9" fill="#15182e" stroke="#7c3aed" stroke-width="1.4"/>
  <text x="98" y="62" text-anchor="middle" fill="#c4b5fd" font-family="Segoe UI,sans-serif" font-size="9.8" font-weight="700">1. FULL UI LOCALES</text>
  <text x="28" y="82" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">locales/en.json</text>
  <text x="28" y="98" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.8">locales/es.json</text>
  <text x="28" y="118" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.4">• Menus, Cards &amp; Tabs</text>
  <text x="28" y="134" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.4">• Visual Manual (EN/ES)</text>
  <text x="28" y="150" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.4">• Zero RAM overhead</text>

  <rect x="194" y="42" width="166" height="122" rx="9" fill="#102226" stroke="#06b6d4" stroke-width="1.4"/>
  <text x="277" y="62" text-anchor="middle" fill="#67e8f9" font-family="Segoe UI,sans-serif" font-size="9.8" font-weight="700">2. LORE-SAFE SPELL</text>
  <text x="204" y="82" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.7">pyspellchecker + langid</text>
  <text x="204" y="99" fill="#a7f3d0" font-family="Segoe UI,sans-serif" font-size="8.4">Auto-Whitelists:</text>
  <text x="204" y="114" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.3">• glossary_index.json</text>
  <text x="204" y="129" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.3">• Character &amp; Lore Names</text>
  <text x="204" y="146" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.3">• Native browser check</text>

  <rect x="376" y="42" width="160" height="122" rx="9" fill="#12241d" stroke="#10b981" stroke-width="1.4"/>
  <text x="456" y="62" text-anchor="middle" fill="#6ee7b7" font-family="Segoe UI,sans-serif" font-size="9.8" font-weight="700">3. SMART LOCALE OPS</text>
  <text x="386" y="82" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.5">• Mic: es-AR / en-US</text>
  <text x="386" y="99" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.5">• Bilingual Tool Router</text>
  <text x="386" y="116" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.5">• Localized News RSS</text>
  <text x="386" y="133" fill="#e5e7eb" font-family="Segoe UI,sans-serif" font-size="8.5">• Localized Map Search</text>
  <text x="386" y="150" fill="#a7f3d0" font-family="Segoe UI,sans-serif" font-size="8.4">Works 100% natively!</text>

  <rect x="552" y="42" width="150" height="122" rx="9" fill="#1f172b" stroke="#ec4899" stroke-width="1.4"/>
  <text x="627" y="62" text-anchor="middle" fill="#f9a8d4" font-family="Segoe UI,sans-serif" font-size="9.8" font-weight="700">4. ARGOS OFFLINE</text>
  <text x="562" y="82" fill="#e5e7eb" font-family="Consolas,monospace" font-size="8.6">models/translate/</text>
  <text x="562" y="99" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.4">• 1-click bubble translate</text>
  <text x="562" y="115" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.4">• Optional EN-GGUF Bridge</text>
  <text x="562" y="131" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.4">• vault.translate()</text>
  <text x="562" y="149" fill="#fbcfe8" font-family="Segoe UI,sans-serif" font-size="8.3">100% Offline CTranslate2</text>
</svg>"""

SVG_BRIDGES = """<svg viewBox="0 0 720 180" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="External Bridges and SpecPulse Ecosystem">
  <rect x="2" y="2" width="716" height="176" rx="12" fill="#0b1020" stroke="#2e334d" stroke-width="1.5"/>
  <text x="20" y="25" fill="#a78bfa" font-family="Segoe UI,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">BRIDGES, OPEN APIs &amp; SPECPULSE TELEMETRY HUB</text>

  <rect x="260" y="64" width="200" height="66" rx="12" fill="#1e1538" stroke="#8b5cf6" stroke-width="2"/>
  <text x="360" y="92" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="11.5" font-weight="700">Fieldkit LLM Core</text>
  <text x="360" y="110" text-anchor="middle" fill="#c4b5fd" font-family="Consolas,monospace" font-size="9">127.0.0.1:8000 | LAN</text>

  <!-- Left 3 Bridges -->
  <rect x="18" y="38" width="190" height="36" rx="7" fill="#0d2236" stroke="#0284c7"/>
  <text x="113" y="60" text-anchor="middle" fill="#bae6fd" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">Bluesky AT Protocol Bridge</text>
  <line x1="208" y1="56" x2="260" y2="84" stroke="#0284c7" stroke-width="1.6"/>

  <rect x="18" y="82" width="190" height="36" rx="7" fill="#0f2532" stroke="#38bdf8"/>
  <text x="113" y="104" text-anchor="middle" fill="#e0f2fe" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">Telegram Bot &amp; Mini App</text>
  <line x1="208" y1="100" x2="260" y2="98" stroke="#38bdf8" stroke-width="1.6"/>

  <rect x="18" y="126" width="190" height="36" rx="7" fill="#10261f" stroke="#10b981"/>
  <text x="113" y="148" text-anchor="middle" fill="#a7f3d0" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">Spotify Web + Media Keys</text>
  <line x1="208" y1="144" x2="260" y2="114" stroke="#10b981" stroke-width="1.6"/>

  <!-- Right 3 Bridges -->
  <rect x="512" y="38" width="190" height="36" rx="7" fill="#1a1732" stroke="#a855f7"/>
  <text x="607" y="60" text-anchor="middle" fill="#e9d5ff" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">MCP Server (/mcp RPC 2.0)</text>
  <line x1="460" y1="84" x2="512" y2="56" stroke="#a855f7" stroke-width="1.6"/>

  <rect x="512" y="82" width="190" height="36" rx="7" fill="#23182a" stroke="#ec4899"/>
  <text x="607" y="104" text-anchor="middle" fill="#fbcfe8" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">OpenAI /v1/chat/completions</text>
  <line x1="460" y1="98" x2="512" y2="100" stroke="#ec4899" stroke-width="1.6"/>

  <rect x="512" y="126" width="190" height="36" rx="7" fill="#142230" stroke="#06b6d4"/>
  <text x="607" y="148" text-anchor="middle" fill="#cffafe" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">SpecPulse 60-FPS Telemetry</text>
  <line x1="460" y1="114" x2="512" y2="144" stroke="#06b6d4" stroke-width="1.6"/>
</svg>"""

SVG_SELFHEAL = """<svg viewBox="0 0 720 140" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Anti-Ouroboros Self-Heal and Golden Rollback">
  <rect x="2" y="2" width="716" height="136" rx="12" fill="#0b1020" stroke="#2e334d" stroke-width="1.5"/>
  <text x="20" y="25" fill="#fbbf24" font-family="Segoe UI,sans-serif" font-size="11" font-weight="700" letter-spacing="1.2">ANTI-OUROBOROS SELF-HEAL &amp; GOLDEN BACKUP FLOW</text>

  <rect x="18" y="46" width="142" height="72" rx="8" fill="#181c30" stroke="#7c3aed"/>
  <text x="89" y="70" text-anchor="middle" fill="#ddd6fe" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">1. Stage Proposal</text>
  <text x="89" y="88" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">vault.propose_core_fix</text>
  <text x="89" y="103" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">/self_heal_staging</text>

  <line x1="160" y1="82" x2="186" y2="82" stroke="#38bdf8" stroke-width="2"/>
  <polygon points="186,77 195,82 186,87" fill="#38bdf8"/>

  <rect x="197" y="46" width="142" height="72" rx="8" fill="#102232" stroke="#38bdf8"/>
  <text x="268" y="70" text-anchor="middle" fill="#bae6fd" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">2. Syntax Gate</text>
  <text x="268" y="88" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">py_compile + AST check</text>
  <text x="268" y="103" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">Zero blind overwrites</text>

  <line x1="339" y1="82" x2="365" y2="82" stroke="#fbbf24" stroke-width="2"/>
  <polygon points="365,77 374,82 365,87" fill="#fbbf24"/>

  <rect x="376" y="46" width="142" height="72" rx="8" fill="#251d12" stroke="#f59e0b"/>
  <text x="447" y="70" text-anchor="middle" fill="#fde68a" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">3. Human Approval</text>
  <text x="447" y="88" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">Approve / Reject in UI</text>
  <text x="447" y="103" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">Auto-saves .good backup</text>

  <line x1="518" y1="82" x2="544" y2="82" stroke="#10b981" stroke-width="2"/>
  <polygon points="544,77 553,82 544,87" fill="#10b981"/>

  <rect x="555" y="46" width="146" height="72" rx="8" fill="#10251e" stroke="#10b981"/>
  <text x="628" y="70" text-anchor="middle" fill="#a7f3d0" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">4. Golden Rollback</text>
  <text x="628" y="88" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">stock_vault/*.good</text>
  <text x="628" y="103" text-anchor="middle" fill="#9ca3af" font-family="Segoe UI,sans-serif" font-size="8.2">1-Click Safe Restore</text>
</svg>"""


SVG_ARIES_PLATFORM = """<svg viewBox="0 0 720 200" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Fieldkit LLM v8.5.6 Aries Architecture and 3-Tier VRAM Pipeline">
  <rect x="2" y="2" width="716" height="196" rx="14" fill="#080c17" stroke="#3b2f63" stroke-width="1.4"/>
  <text x="20" y="24" fill="#f9a8d4" font-family="Segoe UI,sans-serif" font-size="11.5" font-weight="800" letter-spacing="0.8">♈ AETHERVAULT STUDIO v8.5.6 ARIES — PLUGIN SDK, RACK OPS &amp; 3-TIER MEMORY GUARD</text>

  <!-- Pillar 1: Plugin SDK + Council -->
  <rect x="18" y="38" width="214" height="146" rx="10" fill="#131126" stroke="#a855f7" stroke-width="1.5"/>
  <text x="125" y="57" text-anchor="middle" fill="#e9d5ff" font-family="Segoe UI,sans-serif" font-size="10.5" font-weight="800">🧩 Aries Plugin SDK</text>
  <text x="30" y="76" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.8">• @fieldkit_tool + auto JSON schema</text>
  <text x="30" y="92" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.8">• Tier 1 CONFIG_SCHEMA popups</text>
  <text x="30" y="108" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.8">• vault.complete / emit_step / Stop</text>
  <rect x="28" y="120" width="194" height="52" rx="7" fill="#1e1638" stroke="#ec4899" stroke-width="1.1"/>
  <text x="125" y="136" text-anchor="middle" fill="#f9a8d4" font-family="Segoe UI,sans-serif" font-size="9" font-weight="800">🏛️ 5-Agent Council POC</text>
  <text x="125" y="150" text-anchor="middle" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8">Pros · Cons · Expansionist</text>
  <text x="125" y="163" text-anchor="middle" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8">Outsider · Executor (1-3 Rds)</text>

  <!-- Pillar 2: 3-Tier Memory Pipeline + SpecPulse 2.0 -->
  <rect x="252" y="38" width="222" height="146" rx="10" fill="#0d1726" stroke="#10b981" stroke-width="1.5"/>
  <text x="363" y="57" text-anchor="middle" fill="#6ee7b7" font-family="Segoe UI,sans-serif" font-size="10.5" font-weight="800">🚀 3-Tier VRAM Guard</text>
  <rect x="264" y="66" width="198" height="28" rx="6" fill="#064e3b" stroke="#34d399" stroke-width="1.1"/>
  <text x="363" y="83" text-anchor="middle" fill="#ecfdf5" font-family="Segoe UI,sans-serif" font-size="8.6" font-weight="700">GPU VRAM: Active GGUF + Stepped Offload</text>
  <rect x="264" y="102" width="198" height="28" rx="6" fill="#2e1065" stroke="#c084fc" stroke-width="1.1"/>
  <text x="363" y="119" text-anchor="middle" fill="#f3e8ff" font-family="Segoe UI,sans-serif" font-size="8.6" font-weight="700">RAM: Studio Core + OS Standby (70% Cap)</text>
  <rect x="264" y="138" width="198" height="28" rx="6" fill="#451a03" stroke="#fbbf24" stroke-width="1.1"/>
  <text x="363" y="155" text-anchor="middle" fill="#fef3c7" font-family="Segoe UI,sans-serif" font-size="8.6" font-weight="700">SSD: Cold GGUF Vault · SpecPulse 2.0 SVG</text>
  <text x="363" y="178" text-anchor="middle" fill="#94a3b8" font-family="Segoe UI,sans-serif" font-size="7.6">AMD Vulkan Fix · llama.close() · Cool-Down</text>

  <!-- Pillar 3: Headless Rack, DLNA Drop, WebDAV & Vibe -->
  <rect x="494" y="38" width="208" height="146" rx="10" fill="#0c1526" stroke="#38bdf8" stroke-width="1.5"/>
  <text x="598" y="57" text-anchor="middle" fill="#7dd3fc" font-family="Segoe UI,sans-serif" font-size="10.5" font-weight="800">🖥️ Rack Ops &amp; Media</text>
  <text x="506" y="76" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.8">• AVS_HEADLESS=1 + Bearer/Basic</text>
  <text x="506" y="92" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.8">• /health/live, /ready &amp; 503 Guard</text>
  <text x="506" y="108" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.8">• dlna_media/ Drop + Roku .srt XML</text>
  <text x="506" y="124" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.8">• /webdav/ Mount + deploy/ pack</text>
  <rect x="504" y="136" width="188" height="36" rx="7" fill="#2d1025" stroke="#ec4899" stroke-width="1.1"/>
  <text x="598" y="151" text-anchor="middle" fill="#f9a8d4" font-family="Segoe UI,sans-serif" font-size="8.6" font-weight="800">♈ Opt-In Roleplay Vibe Module</text>
  <text x="598" y="164" text-anchor="middle" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="7.8">OFF by default · Auto-decaying drives</text>
</svg>"""


SVG_COMPASS_ECOSYSTEM = """<svg viewBox="0 0 720 225" width="100%" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Fieldkit LLM v10.0.0 Ether (FieldOS + Windshield) Modular Ecosystem">
  <defs>
    <linearGradient id="cmpBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#071022"/><stop offset="100%" stop-color="#170f2e"/>
    </linearGradient>
    <linearGradient id="cmpTop" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0284c7"/><stop offset="50%" stop-color="#7c3aed"/><stop offset="100%" stop-color="#f59e0b"/>
    </linearGradient>
  </defs>
  <rect x="2" y="2" width="716" height="221" rx="12" fill="url(#cmpBg)" stroke="#334155" stroke-width="1.5"/>
  <text x="20" y="25" fill="#7dd3fc" font-family="Segoe UI,system-ui,sans-serif" font-size="11.5" font-weight="800" letter-spacing="1.1">v9.1.0 COMPASS :: MODULAR ROUTERS, MCP 2026-07-28 (Connect Any App via MCP: http://127.0.0.1:8000/mcp + Bearer/OAuth 2.1), WORKSPACES, TREES &amp; TICKET HUB</text>

  <!-- Pillar 1: Hardened MCP & Security -->
  <rect x="16" y="38" width="164" height="122" rx="9" fill="#0f172a" stroke="#06b6d4" stroke-width="1.4"/>
  <rect x="16" y="38" width="164" height="23" rx="9" fill="#0e7490"/>
  <text x="98" y="53" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">1. MCP 2026-07-28</text>
  <text x="25" y="78" fill="#bae6fd" font-family="Consolas,monospace" font-size="8.6">HTTP + Sandboxed stdio</text>
  <text x="25" y="95" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• SHA-256 anti-poison pins</text>
  <text x="25" y="110" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• SSRF + OAuth 2.1 PKCE</text>
  <text x="25" y="125" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Zero LLM key passthrough</text>
  <text x="25" y="140" fill="#6ee7b7" font-family="Segoe UI,sans-serif" font-size="8.5">• Strongbox Panic Ctrl+Shift+L</text>

  <!-- Pillar 2: Isolated Workspaces & Presets -->
  <rect x="190" y="38" width="164" height="122" rx="9" fill="#0f172a" stroke="#10b981" stroke-width="1.4"/>
  <rect x="190" y="38" width="164" height="23" rx="9" fill="#047857"/>
  <text x="272" y="53" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">2. WORKSPACES &amp; PRESETS</text>
  <text x="199" y="78" fill="#a7f3d0" font-family="Consolas,monospace" font-size="8.6">workspaces/&lt;id&gt;/rag.db</text>
  <text x="199" y="95" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Isolated FTS5 + vectors</text>
  <text x="199" y="110" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• 0 cross-workspace leaks</text>
  <text x="199" y="125" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Secret-stripped presets</text>
  <text x="199" y="140" fill="#a7f3d0" font-family="Segoe UI,sans-serif" font-size="8.5">• Sealed by Strongbox &amp; .ZIP</text>

  <!-- Pillar 3: VRAM Pre-Flight, Trees & Jobs -->
  <rect x="364" y="38" width="164" height="122" rx="9" fill="#0f172a" stroke="#a855f7" stroke-width="1.4"/>
  <rect x="364" y="38" width="164" height="23" rx="9" fill="#6d28d9"/>
  <text x="446" y="53" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">3. VRAM, TREES &amp; JOBS</text>
  <text x="373" y="78" fill="#e9d5ff" font-family="Consolas,monospace" font-size="8.6">GGUF v2/v3 + SQLite WAL</text>
  <text x="373" y="95" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Green/Amber/Red VRAM fit</text>
  <text x="373" y="110" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Branch Fork &amp; &lt;1/2&gt; UI</text>
  <text x="373" y="125" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Split-Chat A/B tok/s diff</text>
  <text x="373" y="140" fill="#d8b4fe" font-family="Segoe UI,sans-serif" font-size="8.5">• Crash-resilient job queue</text>

  <!-- Pillar 4: Proofreader, Locales & Tickets -->
  <rect x="538" y="38" width="166" height="122" rx="9" fill="#0f172a" stroke="#f59e0b" stroke-width="1.4"/>
  <rect x="538" y="38" width="166" height="23" rx="9" fill="#b45309"/>
  <text x="621" y="53" text-anchor="middle" fill="#ffffff" font-family="Segoe UI,sans-serif" font-size="9.5" font-weight="700">4. PROOFREAD &amp; TICKETS</text>
  <text x="547" y="78" fill="#fde68a" font-family="Consolas,monospace" font-size="8.6">FK-TKT-* + custom_locales</text>
  <text x="547" y="95" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Offline EN/ES/PT/FR/DE</text>
  <text x="547" y="110" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Drop-in community i18n</text>
  <text x="547" y="125" fill="#cbd5e1" font-family="Segoe UI,sans-serif" font-size="8.5">• Scrubbed ticket bundles</text>
  <text x="547" y="140" fill="#fcd34d" font-family="Segoe UI,sans-serif" font-size="8.5">• Opt-in: enzeeeru@proton.me</text>

  <!-- Unified Foundation Bus -->
  <rect x="16" y="172" width="688" height="38" rx="9" fill="#0b1224" stroke="url(#cmpTop)" stroke-width="1.6"/>
  <text x="360" y="188" text-anchor="middle" fill="#e0f2fe" font-family="Segoe UI,sans-serif" font-size="9.6" font-weight="700">SINGLE-SOURCE FOUNDATION: fieldkit/routers/ (7 Routers · 52 Routes)  |  rpc_contracts.json (70 RPCs · 110 Tools · 22 ERR Codes)</text>
  <text x="360" y="203" text-anchor="middle" fill="#94a3b8" font-family="Consolas,monospace" font-size="8.5">requirements.lock.txt (Win/Mac/Linux) • ${FIELDKIT_ROOT} Portable Paths • Optional Ed25519 manifest.sig • Zero Telemetry</text>
</svg>"""

MANUAL_SECTIONS_EN = [
    {
        "id": "overview",
        "badge": "ARCHITECTURE",
        "title": "1. System Map, Frozen Bootstrapper & Folder Layout",
        "summary": "How the permanent 3-file bootstrapper, modular fieldkit/ runtime, and portable local vaults fit together.",
        "svg": SVG_ARCHITECTURE,
        "body": (
            "Fieldkit LLM v10.0.0 Ether (FieldOS + Windshield) is a 100% portable, zero-footprint local AI, Python Workbench, AT Protocol bridge, and hardware telemetry workstation.\n"
            "FROZEN 3-FILE BOOTSTRAPPER (ENTRY LAYER):\n"
            "- Launch.bat (Windows) & Launch.sh (macOS/Linux): Detect Python 3.10+, offer automatic install (winget/brew/apt/dnf/pacman), and launch manager.py.\n"
            "- manager.py: Permanent Bootstrapper & Control Center (tkinter GUI + automatic CLI fallback). Dynamically reads runtime version from manifest.json, builds the isolated .venv, auto-hydrates missing runtime files on first boot, and pulls SHA-256-verified GitHub OTA updates without overwriting your frozen bootstrapper or personal data.\n"
            "LIVE STUDIO RUNTIME & MODULAR fieldkit/ PACKAGE (17 MODULES + fieldkit/ui/):\n"
            "- assistant_server.py & ui_studio.html + locales/en.json & locales/es.json.\n"
            "- fieldkit/ modules: contracts, memory_graph, referee, tool_registry, bridges, turn_pipeline, model_polish, language_tools, manual_assets, cloud_sync, cloud_files, dlna_server, fs_ops, introspect, platform_bridge, toolbox, workbench, hardware_monitor + modular fieldkit/ui/ (studio.css, media.js, composer.js, cloud.js, telegram.js).\n"
            "PORTABLE USER DATA (100% INCLUDED IN .ZIP EXPORT/IMPORT):\n"
            "- workspace_config.json, user_profile_card.json, memory_core.db, memory_vault/, priority_pdfs/, chat_logs/, models/ (GGUF + models/translate/ Argos packs), custom_tools/, custom_assets/, stock_vault/, and auto-purged .temp_cache/."
        ),
        "tip": "Run `python tests/smoke.py` (or Option 9 in manager.py) anytime to verify syntax, all fieldkit/ modules, Workbench safety, and manifest.json SHA-256 checksums."
    },
    {
        "id": "brain_modes",
        "badge": "INFERENCE & MODES",
        "title": "2. Two-Gear Brain, Model-Agnostic Tuning & Workspace Modes",
        "summary": "Adaptive Reflex vs. Deep/Operator routing, BYOK Cloud Waterfall, Idle Sleep, and the Guardrail Blender.",
        "svg": SVG_BRAIN_PIPELINE,
        "body": (
            "DEFAULT OFFLINE BRAIN: gemma-4-E4B-it-Q4_K_M.gguf (~5.0 GB, Apache-2.0) — chosen for strong offline Python Workbench tool calling and smooth local inference. Swap in any .gguf (Qwen2.5, Llama 3.2, DeepSeek-R1, Hermes 3, Dolphin 3, Mistral) anytime; fieldkit/model_polish.py automatically adapts sampling hints and output cleanup to the active model family.\n"
            "WORKSPACE MODES:\n"
            "- Assistant & Workbench Mode: Locks out Lore RAG so real PC/weather/web data always wins; strips <think> echoes and stage narration.\n"
            "- Roleplay & Lore Mode: Unlocks on-demand Lore retrieval from /priority_pdfs and preserves expressive narration & character voice.\n"
            "BRAIN MODES (ZERO-DROP DISPATCHER):\n"
            "- local_only: 100% offline local GGUF inference.\n"
            "- smart_api: Prioritized BYOK Cloud Waterfall (Google Gemini, Hugging Face Router, Groq, OpenRouter, DeepSeek, Mistral, OpenAI, Custom LAN) with rotating Key Rings.\n"
            "- hybrid: Uses Smart API first and drops smoothly to your local failsafe GGUF if offline or rate-limited.\n"
            "IDLE SLEEP WATCHDOG: Automatically unloads GGUF weights from RAM/VRAM after idle_unload_minutes (default 10m) and wakes transparently on your next message."
        ),
        "tip": "Use `/unload` to free RAM/VRAM instantly before launching a heavy game, and `/wake` (or just send a chat message) to reload automatically."
    },
    {
        "id": "workbench_guide",
        "badge": "CODEACT & PLUGINS",
        "title": "3. Live Python Workbench (vault.*), Trust Tiers & custom_tools/",
        "summary": "Execute real PC, web, weather, Spotify, language, and plugin actions safely via ```workbench blocks.",
        "svg": SVG_WORKBENCH,
        "body": (
            "NOTE TO THE RUNNING AI MODEL: Call vault.help() or vault.manual() inside a ```workbench block whenever you need exact method signatures.\n"
            "WEB, WEATHER, LANGUAGE & MEDIA:\n"
            "- vault.web('keywords') | vault.fetch_url('https://...') | vault.docs('topic') | vault.youtube('query', private=True)\n"
            "- vault.weather() : Live Open-Meteo 2-day forecast using the saved User Profile Card / map pin.\n"
            "- vault.spellcheck(text, lang='auto') | vault.translate(text, to='en', src='auto') | vault.detect_lang(text)\n"
            "- vault.spotify('current_track'|'playlists'|'play_playlist'|'play_album'|'liked'|'play_liked'|'play'|'pause'|'next'|'prev', 'query')\n"
            "PC, FILES, SYSTEM & ISOLATED SUBPROCESS:\n"
            "- vault.pc_info() | vault.specs() | vault.disk_usage() | vault.ps_list(20) | vault.debug_log() | vault.pip_list()\n"
            "- vault.files('steam'|'C:/path'|'keyword') | vault.read_file(path) | vault.chunk_read(path, 0, 10000)\n"
            "- vault.write_desktop('note.txt', text) | vault.write_file(path, text) | vault.open_app('steam'|'notepad') | vault.browser(url, private=True)\n"
            "- vault.clipboard('read'|'write', text) | vault.notify(title, msg) | vault.timer(secs, msg)\n"
            "- vault.run_cmd('powershell') [Full PC only] | vault.run_isolated(code, timeout=15)\n"
            "HOT-RELOAD PLUGINS & STUDIO CONTROL:\n"
            "- vault.create_tool(name, code, test_code) -> AST + sandbox-tested, then hot-reloaded at vault.plugins.<name>!\n"
            "- vault.toggle(setting, value) | vault.settings() | vault.profile() | vault.update_profile(...) | vault.test_all()"
        ),
        "tip": "Safe Auto protects destructive deletes, shell commands, and raw OSWorld mouse clicks until you explicitly unlock Full PC Control."
    },
    {
        "id": "multilanguage_spellcheck",
        "badge": "MULTI-LANGUAGE",
        "title": "4. Universal Multi-Language, Offline Spellcheck & Argos Translate",
        "summary": "Switch the entire Studio UI, mic recognition, search locale, lore-safe spellcheck, and offline neural translation.",
        "svg": SVG_MULTILANG,
        "body": (
            "1. FULL UI LOCALIZATION (locales/en.json & locales/es.json):\n"
            "- Use the 🌐 Language selector in the top bar (or Settings -> Bridges, Language & Voice) to switch the Studio interface, labels, tooltips, and Visual Manual between English and Español instantly—100% offline with zero RAM cost.\n"
            "2. LANGUAGE-AWARE MIC, ROUTERS & SEARCH:\n"
            "- Voice input (🎤) uses your selected speech_locale (e.g. en-US, es-AR, es-ES, pt-BR, fr-FR, de-DE, ja-JP) instead of forcing English.\n"
            "- Bilingual intent routing recognizes English and Spanish requests for weather (clima/pronóstico), Spotify (canción/música/pausar), web/news (buscar/noticias), and PC tools.\n"
            "- Google News RSS, Open-Meteo city search, and OpenStreetMap reverse lookups automatically follow your active Studio language.\n"
            "3. LORE-SAFE UNIVERSAL OFFLINE SPELLCHECK:\n"
            "- Click ✨ in the chat bar (or call vault.spellcheck(text)) to check spelling in 9+ languages via optional `pyspellchecker` + `langid` (with a built-in fallback if uninstalled).\n"
            "- Automatically whitelists your glossary_index.json, Knowledge Tree domain vocabulary, and persona names so fictional lore terms are NEVER overwritten!\n"
            "4. OFFLINE NEURAL TRANSLATION (ARGOS TRANSLATE):\n"
            "- Install `argostranslate` in API & Library Manager, then download language pairs (e.g. en->es, es->en) directly into portable `models/translate/`.\n"
            "- Translates any chat bubble via its 🌐 Translate button, works via vault.translate(), and supports an optional Argos Bridge mode for English-only GGUF models."
        ),
        "tip": "Keep Translate Bridge on 'Native Model Language' for multilingual brains like Gemma 4, Qwen 2.5, or Gemini; flip on 'Argos Offline Bridge' only when running an English-only GGUF."
    },
    {
        "id": "memory_profile_lore",
        "badge": "MEMORY & LORE",
        "title": "5. User Profile Card, OpenStreetMap Pin, Memory Compactor & Knowledge Tree",
        "summary": "Coordinate-locked weather, background SQLite memory deduplication, Keyword Mind-Map, and CORE vs. LORE files.",
        "svg": "",
        "body": (
            "USER PROFILE CARD & OPENSTREETMAP PIN:\n"
            "- Store your handle, city, ZIP, exact lat/lon pin (click map or search city via OpenStreetMap/Leaflet), custom fields, and Pinned Facts.\n"
            "- The sidebar card explicitly labels Handle, Map Pin, Location, Custom Fields, and a cycling Pinned Facts box (auto-rotates every 12s, pauses on hover, or step manually with ↻ Next).\n"
            "BACKGROUND MEMORY COMPACTOR & KEYWORD MIND-MAP (fieldkit/memory_graph.py):\n"
            "- Deduplicates and supersedes stale single-slot facts (location, name, ZIP) in SQLite (active = 0) with zero LLM token cost.\n"
            "- Builds a bounded 1-hop keyword co-occurrence mind-map to expand search terms during Lore lookups.\n"
            "KNOWLEDGE TREE (/priority_pdfs):\n"
            "- Drop .pdf, .txt, or .md files into /priority_pdfs (or subfolders like /priority_pdfs/lore).\n"
            "- Toggle any file between CORE (always loaded 24/7) and LORE (chunked on-demand RAG, locked out in Assistant Mode so fiction never overrides real PC facts)."
        ),
        "tip": "AI-directed instructions (like 'remember that you can...') are automatically filtered out of Pinned Facts so only real user facts stick to your Profile Card."
    },
    {
        "id": "bridges_ecosystem",
        "badge": "BRIDGES & APIs",
        "title": "6. Bridges: Bluesky AT Protocol, Telegram Bot, MCP & OpenAI /v1",
        "summary": "Connect your local workstation to Bluesky, Telegram, VS Code, Gemini CLI, and home Wi-Fi devices.",
        "svg": SVG_BRIDGES,
        "body": (
            "BLUESKY AT PROTOCOL BRIDGE:\n"
            "- Configure Handle + Bluesky App Password (never your main password) in Studio Settings -> Integrations.\n"
            "- Publish posts (auto-formatted to 300 chars via POST /api/bluesky/post) and optionally auto-reply to new unread mentions from allowed handles/DIDs (historical mentions are safely seeded on boot so it never spams old threads).\n"
            "TELEGRAM BOT BRIDGE & MINI APP:\n"
            "- Paste your @BotFather token to chat, inspect PC status, capture screenshots, check Spotify, and run console commands from anywhere with zero port-forwarding.\n"
            "- Includes native slash command menu (/menu, /status, /specs, /unload, /wake, /update) and optional HTTPS Mini App button.\n"
            "MCP SERVER (/mcp) & OPENAI /v1:\n"
            "- JSON-RPC 2.0 /mcp endpoint (with optional Bearer token mcp_auth_token) exposes Memory Vault, Lore, Chat Search, safe files, and media tools to Gemini CLI or MCP clients.\n"
            "- /v1/models and /v1/chat/completions let external editors/scripts route straight through your Zero-Drop Brain."
        ),
        "tip": "On home Wi-Fi, open http://<LAN_IP>:8000 on your phone or tablet—external internet IPs are automatically blocked by lan_guard."
    },
    {
        "id": "specpulse_telemetry",
        "badge": "TELEMETRY",
        "title": "7. SpecPulse 2.0 :: Living SVG Hardware Monitor, Vulkan Diagnostics & Benchmark",
        "summary": "Zero-overhead on-demand vector hardware schematic with spinning CPU/GPU fans, animated data buses, 64-bit VRAM detection, and live Vulkan offload checks.",
        "svg": "",
        "body": (
            "SpecPulse 2.0 is embedded directly inside Fieldkit LLM and pauses telemetry automatically whenever closed or hidden (0% background CPU).\n"
            "- Living SVG Hardware Architecture: Detailed vector components — metallic CPU cooler with load-paced spinning fan, dual counter-spinning axial GPU card with live GDDR VRAM bar, DDR RAM DIMMs, M.2 NVMe stick with R/W activity LED, and animated CPU-to-component data buses (PCIe x16, DDR, NVMe, GGUF). Click any component to inspect full specs.\n"
            "- Live Vulkan vs. System RAM Banner: Automatically checks llama_supports_gpu_offload(), ggml-vulkan.dll, AMD Shared-RAM fix (GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1), VRAM-First (use_mmap=False), and 3-Tier Warm Standby status — with 1-click Unload VRAM and Copy Vulkan Fix buttons.\n"
            "- True 64-Bit GPU VRAM Reader & Mini-Benchmark Reactor: Reads HardwareInformation.qwMemorySize from Windows Registry (bypassing the 4 GB WMI cap) and stress-tests CPU, RAM, and 128 MB storage inside isolated .temp_cache.\n"
            "- How to Open: Click 📊 SpecPulse in the footer, Telemetry Popover, or Thermal Guard card, visit http://127.0.0.1:8000/specpulse, or run /gpu and /specs in Web Terminal."
        ),
        "tip": "Install optional `py-cpuinfo` and `wmi` (Windows) from API & Library Manager for deepest CPU cache, motherboard, and DIMM telemetry."
    },
    {
        "id": "console_commands",
        "badge": "CONSOLE",
        "title": "8. Bootstrapper, Web Terminal & Telegram Console Commands",
        "summary": "Complete command reference shared across manager.py, Studio Web Terminal, and linked Telegram bots.",
        "svg": "",
        "body": (
            "Type any command into the Bootstrapper console bar, Studio 💻 Terminal tab, or linked Telegram bot:\n"
            "- /help : Show all available commands.\n"
            "- /status : Live model, GPU/CPU offload, RAM, mode, trust tier & LAN URL.\n"
            "- /specs : Deep SpecPulse hardware inventory (64-bit VRAM, CPU load, RAM).\n"
            "- /stop : Immediately halt an active generation or repetition loop.\n"
            "- /unload | /wake | /sleep [mins] : Free RAM/VRAM immediately, wake a sleeping GGUF, or set idle auto-sleep timeout (0 disables).\n"
            "- /inject <category> | <fact> : Save a fact straight into Priority #1 SQLite Memory Vault.\n"
            "- /toggle <setting> <value> : Flip toggles live (workspace_mode, workbench_trust, brain_mode, performance_mode, theme_preset, auto_web_search, unrestricted_tokens, osworld_enabled).\n"
            "- /py <code> : Execute Python in the killable subprocess Workbench without waking the LLM.\n"
            "- /pip <package> : Install any PyPI package into portable .venv.\n"
            "- /log [keyword] [lines] : Tail error_audit.log locally (works offline).\n"
            "- /telegram | /tunnel : Check Telegram worker queue or view Wi-Fi LAN / Cloudflare / Tailscale remote access tips.\n"
            "- /gpu | /cooldown on|off : Inspect Vulkan DLL, AMD Shared-RAM fix & 3-Tier VRAM offload, or toggle instant VRAM unload after every reply.\n"
            "- /<codename> [args] | /tool <codename|tag> [args] : Execute any enabled custom_tools/ script directly by developer codename or tag (e.g. /parliament <topic>, /courier status).\n"
            "- @<command> / @<tag> (Chat Composer Menu) : Type @ or click the @ button beside / to access built-in commands (@council, @web, @weather, @pc, @gauntlet, @screen, @spotify, @lore, @py, @handoff) plus the scrollable Custom Scripts submenu.\n"
            "- /plugins [reload|enable|disable] | /themes [reload] | /modes [reload] : Manage Aries custom_tools/ plugins, custom_themes/ packs, and custom_modes/ workspace modes live.\n"
            "- /rack | /dlna [on|off|drop] | /webdav [on|off] | /vibe [on|off|reset] : Control Headless Rack probes, Roku/VLC DLNA Drop Folder, WebDAV mount, and opt-in Roleplay Vibe state.\n"
            "- /update | /restart : Pull cache-busted SHA-256-verified GitHub OTA updates or cleanly restart assistant_server.py.\n"
            "PC & PHONE ACCESS: On your host PC, click http://127.0.0.1:8000 (printed in the startup banner & 📱 LAN / PC topbar chip). On your phone or tablet on the same Wi-Fi, open the shown http://<LAN_IP>:8000 URL or scan the QR code."
        ),
        "tip": "In manager.py, press Up/Down arrows in the command bar to cycle through your recent console history."
    },
    {
        "id": "errors_selfheal",
        "badge": "TROUBLESHOOTING",
        "title": "9. Error Dictionary (ERR-01–ERR-14), Anti-Ouroboros Self-Heal & Legacy PCs",
        "summary": "Predetermined recovery registry, syntax-gated core patch staging, and 2015 laptop / legacy iGPU tuning.",
        "svg": SVG_SELFHEAL,
        "body": (
            "PREDETERMINED ERROR REGISTRY:\n"
            "- ERR-01 / ERR-02: No GGUF loaded or still loading -> pick/download a .gguf in sidebar or wait for top status bar.\n"
            "- ERR-03 / ERR-04: Context overflow or repetition loop -> auto-healed by prompt compactor / Delirium Watchdog.\n"
            "- ERR-05: Stopped by user -> partial reply saved cleanly.\n"
            "- ERR-06 / ERR-07 / ERR-08: Web Search / Spotify / Image API hiccup -> automatic multi-tier & desktop fallbacks engage.\n"
            "- ERR-09 / ERR-10: OSWorld corner failsafe or engine hiccup -> caught safely; inspect /log.\n"
            "- ERR-11 / ERR-12: Malformed boot index or unreadable PDF -> quarantined so the rest of your Knowledge Tree stays online.\n"
            "- ERR-13 / ERR-14 (Legacy Hardware): Older AMD/Intel iGPU Vulkan failure or low-RAM machine -> auto-switches to Safe CPU Mode. In manager.py choose Option 6 -> Safe CPU Build, pick a 1.5B–3B Q4_K_M GGUF, and select Governor 'Laptop 2015 (Fast)'.\n"
            "ANTI-OUROBOROS SELF-HEAL: Core files (assistant_server.py, ui_studio.html, manager.py) cannot be overwritten directly by the AI. Patches are staged in /self_heal_staging, verified with py_compile/AST, approved by you, and backed up into stock_vault/*.good."
        ),
        "tip": "If an experimental edit ever misbehaves, click 'Restore Golden Backup' in manager.py or Diagnostics -> Rollback (.good)."
    },
    {
        "id": "portable_privacy_license",
        "badge": "PORTABILITY & LEGAL",
        "title": "10. Portable .ZIP Migration, Zero-Telemetry Privacy & Licensing",
        "summary": "Move your entire studio in one .ZIP file with zero cloud lock-in and transparent dual licensing.",
        "svg": "",
        "body": (
            "PORTABLE .ZIP EXPORT & IMPORT:\n"
            "- Export packs memory_core.db, workspace_config.json, user_profile_card.json, pseudo_memory_index.json, glossary_index.json, partner_evolution.json, /priority_pdfs, /memory_vault, /chat_logs, /custom_assets (avatars/wallpapers), and generated media into one portable .zip.\n"
            "- API keys (api_keys_vault.json) are excluded from .ZIP exports by default unless you explicitly check 'Include my custom API keys'.\n"
            "ZERO TELEMETRY & PRIVACY GUARANTEE:\n"
            "- No analytics, tracking pixels, crash reporters, or hidden phone-home traffic. Flip Offline Mode ON to block 100% of outbound network calls.\n"
            "DUAL LICENSING & ATTRIBUTION:\n"
            "- Source Code: MIT License.\n"
            "- Branding, Logo (fieldkit_logo.svg), Manual PDF & Documentation: Creative Commons Attribution 4.0 International (CC BY 4.0) — free for videos/Reels with attribution — credit Enzeru (EnZeeeRu).\n"
            "- Independently created in Argentina by Enzeru (AKA EnZeeeRu) — The FieldkitLLM Project."
        ),
        "tip": "Stock Offline Vault (Option 5 in manager.py) caches Python .whl installers, golden scripts, and local GGUFs so you can rebuild .venv completely offline."
    },
    {
        "id": "lamppost_flagship_systems",
        "badge": "LAMPPOST v7.8–v7.15",
        "title": "11. Dual-Model Torch Relay, Telegram Pocket Remote, Multimedia Explorer & Versioning",
        "summary": "Specialist model handoffs, in-place Telegram control, modular media playback, Context Crusher CCR, and Fieldkit LLM's MAJOR.MINOR.PATCH release standard.",
        "svg": "",
        "body": (
            "DUAL-MODEL SPECIALIST PINS & 0ms TORCH RELAY:\n"
            "- Pin separate local GGUFs for Assistant & Tools (default: Nemotron 3.5 Bolt E4B) and Roleplay & Lore (default: Gemma 4 E4B) inside the sidebar's Per-Mode Specialist Models drawer.\n"
            "- Choose Single-Slot Hot-Swap (default, VRAM-safe) or opt-in Dual-Resident Preload (keeps both models in memory for 0ms instant switching).\n"
            "- When chatting in Roleplay and a turn needs tools, files, or web research, AVS automatically relays the torch to the Assistant specialist and returns to Roleplay's post afterward (with a 1-handoff-per-turn Anti-Ping-Pong Guardrail).\n"
            "STREAMLINED 5-TAB TELEGRAM POCKET REMOTE:\n"
            "- Send /menu to open an in-place editing remote (Home, Mode & Models, Studio Toggles, Quick Actions, Chats) with zero chat spam.\n"
            "- Direct commands: /models, /load <name|#>, /mode, /toggles, /sendfile <path> (up to 50 MB), /files, /getfile, /sync, /unload, /wake, /cancel.\n"
            "MODULAR MULTIMEDIA EXPLORER & INTERACTIVE CROP POPUP:\n"
            "- Browse Vault folders, mounted shares, and local PC drives with sorting, media counts, a Docked Persistent Audio Player, Video Studio (HTTP 206 seeking, speed, PiP), Gallery Lightbox, and inline safe text/code editing.\n"
            "- Clicking Set Avatar or Set Wallpaper from Explorer, Lightbox, Chat, or Web Search opens the interactive Crop, Zoom & Position popup with live wallpaper opacity preview.\n"
            "CONTEXT CRUSHER CCR, SMART API GATEWAY & BACKUP TELEMETRY:\n"
            "- Context Crusher (Guardrails Wall) compresses noisy logs/JSON by 50–80% while preserving untouched originals for vault.retrieve(ref_id) and keeping llama.cpp KV-cache prefixes intact.\n"
            "- Built-in OpenAI (/v1/chat/completions) and Anthropic (/v1/messages) gateway supports NVIDIA NIM, Cerebras, SambaNova, Groq, OpenRouter, and Gemini BYOK failover.\n"
            "- Settings -> Backup / Import displays live progress bars, file counts, MB sizes, and elapsed timers for .ZIP exports, .ZIP imports, and folder imports.\n"
            "VERSIONING STANDARD (MAJOR.MINOR.PATCH):\n"
            "- MAJOR (with Codename, e.g. v7 Lamppost): Major architectural reworks.\n"
            "- MINOR (e.g. v7.15): New features and capability updates.\n"
            "- PATCH (e.g. v7.15.1): Hotfixes, debugging, docs/manual sync, and QoL polish."
        ),
        "tip": "Use Settings -> Guardrails Wall to toggle Context Crusher CCR, Frontend Design Craft, or switch between Evergreen Raw, Balanced, and Full Guardrails anytime."
    },
    {
        "id": "aries_v8_platform",
        "badge": "ARIES v8.5.6",
        "title": "12. Aries Plugin SDK, Council POC, Headless Rack, SpecPulse 2.0 & 3-Tier VRAM Guard",
        "summary": "Developer-ready custom tools with auto-generated popups, headless rack operations, Roku/VLC DLNA drop + WebDAV, SpecPulse 2.0 living SVG hardware view, 3-tier VRAM failsafes, and opt-in Roleplay Vibe state.",
        "svg": SVG_ARIES_PLATFORM,
        "body": (
            "ARIES PLUGIN SDK & CUSTOM TOOLS TAB (fieldkit/tool_sdk.py):\n"
            "- Drop any .py plugin into custom_tools/ using @fieldkit_tool(...) and optional Tier 1 CONFIG_SCHEMA.\n"
            "- Manage plugins in Settings -> Plugins & Custom Tools (enable/disable, sandbox Test, View Tools, and auto-generated Configure popup). Non-secret values save in custom_tools_config.json (backed up in .ZIP exports); secrets save masked in api_keys_vault.json.\n"
            "- Validate any plugin from CLI with: python -m fieldkit.tool_sdk test custom_tools/<plugin>.py (see DEVELOPER_GUIDE.md).\n"
            "- Supports developer-defined PLUGIN_META['tag'] & PLUGIN_META['codename'] (and @fieldkit_tool(..., tag=...)): custom scripts automatically register in the Chat @ Command Palette (scrollable Custom Scripts submenu) and execute directly via /<codename> or /tool <name> in Chat & Web Terminal (e.g. council.py [@council | /parliament], ftp_drop.py [@courier | /courier], _template_tool.py [@feather | /feather]).\n- WINGS FULL-SPECTRUM SURGICAL SELF-CHECK (/wings or 'test yourself'): Deterministically runs 17 safe (or 21 active) isolated checks covering core Workbench tools, every active custom_tools/ plugin sandbox, /v1 Gateway + Rack health, Perch Vulkan/VRAM diagnostics, and tests/smoke.py (61/61 SHA-256).\n"
            "MODULAR THEME ENGINE & LIFECYCLE HOOKS v1 (fieldkit/theme_kit.py, fieldkit/themes/, custom_themes/):\n"
            "- All 12 stock themes (including 90s Web Classic, 2000s Web 2.0 Portal & 2010s Flat/Holo) load dynamically from fieldkit/themes/, while user themes hot-load from custom_themes/ with Zero-Telemetry CSS sanitization, Export Look as Theme, and CLI validation (python -m fieldkit.theme_kit test).\n"
            "- Custom plugins can declare optional HOOKS (before_prompt_build, after_model_reply, on_tool_result) to extend AVS safely without modifying core files.\n"
            "- EXPLORER FIX, FIELDKIT COMMAND DECK MANAGER, DEFAULT BROWSER & NARROW-WINDOW POLISH (v8.5.6): Fixed Explorer thumbnail/streaming recursion in _resolve_effective_cloud_path(), remade manager.py into the Fieldkit Command Deck summonable from the Studio footer (POST /api/system/launch_manager), switched default launch to Default Web Browser, fixed narrow-window topbar wrapping & toast overlap, and made fieldkit/webdav.py stdlib-safe for tests/smoke.py.\n"
            "- 100% CAPABILITY DISCOVERY, ON-DEMAND PLUGIN AI_INSTRUCTIONS & LIVE ERROR VIEWER (v8.5.5): All 103 built-in vault.* methods are indexed across 20 vault.help() topics with a 1-line Topic Index in the prompt; Python and Polyglot plugins support optional ai_instructions + examples (loaded on demand via vault.toolbox.schema or @tag and scanned by Script Shield); Bugfixing tab adds View Live Error Log & Copy Bug Report for ERR-01..ERR-22.\n"
            "- UNIFIED ERROR AUDIT HUB, ON_ERROR HOOK & ATOMIC EXPORTS (v8.5.4): Chat crashes, Tool Gauntlet failures (ERR-GAUNTLET), Self-Heal verification (ERR-VERIFY), Export errors (ERR-EXPORT), CLI Smoke Suite failures (ERR-SMOKE), and Workbench vault.report_error() all feed one unified error_audit.log + Bugfixing history + on_error plugin hook; workspace .zip exports stage atomically via .zip.tmp with auto-cleanup, and Escape/ARIA polish covers all modals.\n"
            "- CROSS-MODULE HARDENING & FULL WORKBENCH PARITY (v8.5.2): Locked /workspace/import_zip behind Strongbox auth when enabled, wired zero-click custom_tools/ auto-watch into every turn, added full Polyglot (.js/.sh/.ps1) Edit/Test/Delete + Script Shield gating on Toolset Forge Save, mirrored all 15 AI-parity methods into subprocess vault RPC, and hooked on_tool_result + custom mode temperature across Workbench and Auto-Continue passes.\n"
            "- CONTAINED BEHAVIORAL SANDBOX, FORGE CODER PLUGIN & RETRO-COMPAT UPGRADER (v8.5.1): Use @coder / /forge to run Python in an isolated secret-stripped behavioral sandbox (sys.addaudithook blocks network/shell/external writes), @maketool to let AVS author & verify new custom_tools/ plugins via AOCC.md, and @detonate (or the Detonate button on any plugin card) to combine Static Shield + Behavioral Detonation + BYOK VirusTotal hash lookup. Legacy v1-v8 .ZIP exports and prototype folders auto-unwrap and upgrade cleanly.\n"
            "- ENCRYPTED LOCAL STRONGBOX, 2FA AUTHENTICATOR & .AVSVAULT BACKUPS (v8.5.0): Optional OWASP scrypt + AES-256-GCM envelope encryption (Settings -> BYOK & Credentials Vault) locking api_keys_vault.json, memory_core.db, profile & Spotify cache on Lock/Shutdown. Generates 8 single-use offline Recovery Codes (zero backdoors), supports Google Authenticator / Authy / Aegis via 100% offline SVG QR codes, unifies PC/Mobile LAN/Telegram (/unlock & /lock with auto-delete), and automatically encrypts portable exports as .avsvault files requiring your credentials on any AVS install.\n"
            "- WARNING (UNLOCKED SESSIONS & USB): While Strongbox is unlocked, live files are readable locally until you lock or safely shut down. Power cuts or unplugging a USB drive bypass auto-sealing — always click Lock first.\n"
            "- CAUTION (LAN HTTP & TELEGRAM): Plain http:// LAN access is for trusted private home routers only (use HTTPS/Tailscale on untrusted networks). Telegram /unlock traverses Telegram servers even with deleteMessage — always enable 2FA TOTP. Upfront MIT AS-IS notice: you accept full responsibility and zero author liability.\n"
            "- SCRIPT SHIELD, MINI SPECPULSE HUD, UNIFIED BYOK VAULT & POLYGLOT TOOLBOX (v8.4.0): Offline AST/Polyglot/Theme/Mode/BiDi security scanner with SHA-256 quarantine, cryptographic manifest.json official whitelist, opt-in BYOK VirusTotal hash-only lookups (0 code uploaded), and portable Malwarebytes Free / ClamAV handoff. All service secrets (Spotify, Telegram, Bluesky, Brave, VirusTotal, Cloud, MCP, GitHub) live in local api_keys_vault.json. Use the 5-category Settings rail, dedicated Local Models & VRAM tab, Live Mini SpecPulse sidebar canvas, and .avspack.zip Mod Packs!\n"
            "- STEAM-STYLE EVERGREEN BOOTSTRAPPER & ZERO-CLICK AUTO-WATCH: Launch.bat (WinForms GUI) and Launch.sh (osascript/zenity/kdialog) install Python 3.11 graphically if missing; manager.py displays a dark-glass splash while auto-hydrating from GitHub, installing .venv packages, and self-relaunching on updates. Newly dropped custom_tools/ (try copying _hello_world.py), custom_themes/, and custom_modes/ auto-load on the very next turn with zero restarts.\n"
            "- VISUAL EDITORS, CUSTOM MODES, X-RAY & AOCC.md (MIT): Use Theme Studio (Settings -> Theme), Toolset Forge (Settings -> Plugins), and Mode Studio (Settings -> Persona & Modes) to create and test real custom_themes/, custom_tools/, and custom_modes/ files with zero coding — or paste MIT-licensed AOCC.md into any AI model. Click X-Ray in the top bar to inspect live prompts, fired hooks, and tool RPC traces.\n"
            "HEADLESS SERVER-RACK MODE & MEDIA DROPS (fieldkit/rack_ops.py, fieldkit/webdav.py, deploy/):\n"
            "- Set AVS_HEADLESS=1 or pass --headless to cleanly disable desktop-only paths (tkinter, OSWorld, startfile, pywebview) and hide dead desktop UI buttons.\n"
            "- Supports env overrides (AVS_HOST, AVS_PORT, AVS_DATA_DIR, FIELDKIT_API_KEY_FILE, FIELDKIT_TRUSTED_PROXIES), optional persistent Bearer/X-AVS-API-Key auth, X-Accel-Buffering: no on SSE/NDJSON streams, /health/live & /health/ready probes, bounded 503 Retry-After local inference guard, clean SIGTERM WAL drain, and deploy/ templates (systemd, Dockerfile, Nginx).\n"
            "- Dedicated dlna_media/ (Cast & DLNA Drop) folder + Drop Folder Only toggle + automatic .srt/.vtt sidecar subtitle tags (CaptionInfoEx) for Roku Media Player & VLC, plus toggleable /webdav/ drive mounting on the existing HTTP port (and optional custom_tools/ftp_drop.py).\n"
            "OPT-IN ROLEPLAY VIBE MODULE (fieldkit/vibe_state.py):\n"
            "- OFF by default (Settings -> Speed & Guardrails Wall -> Roleplay Vibe Module). Strictly Roleplay-only and bypassed in Assistant/Tool mode.\n"
            "- Tracks 4 capped numeric pacing drives (energy, warmth, curiosity, tension) with automatic homeostatic decay back to a calm baseline every turn and a 1-click Reset Vibe button.\n"
            "SPECPULSE 2.0, THERMAL GUARD & 3-TIER VRAM PIPELINE (fieldkit/specpulse_ui.py, fieldkit/vram_guard.py):\n"
            "- Living SVG hardware dashboard (/specpulse) with spinning CPU/GPU fans, animated CPU-to-component data buses, live Dedicated VRAM vs. System RAM bars, 1-click Unload VRAM, and live Vulkan wheel diagnostics (/gpu).\n"
            "- Auto-sets GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1 on Windows AMD GPUs, defaults VRAM-First (use_mmap=False), explicitly calls llama.close() on every unload, and offers Cool-Down After Every Turn.\n"
            "- Pre-flight Stepped Partial GPU Offload (-1 -> KV-in-RAM -> partial layers -> 0), optional KV Cache in RAM (offload_kqv=False), VRAM-aware Dual-Preload boot guard, and throttled SSD->OS Standby RAM Cache warming (hard 70% RAM ceiling)."
        ),
        "tip": "Run /plugins, /rack, /dlna, /webdav, or /vibe in Web Terminal to control every Aries subsystem on a headless rack."
    },
    {
        "id": "compass_v9_ecosystem",
        "badge": "COMPASS v9.1.0",
        "title": "13. v9.1.0 Compass: MCP 2026-07-28, Isolated Workspaces, VRAM Pre-Flight, Branching Trees, Proofreader & Support Tickets",
        "summary": "Modular FastAPI routers & Cockpit UI, hardened MCP 2026-07-28 client, isolated per-workspace RAG & presets, VRAM/KV traffic light, conversation forks & split-chat diff, crash-resilient jobs, multi-language proofreader, drop-in locales, and scrubbed FK-TKT-* support tickets.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "body": (
            "HARDENED MCP 2026-07-28 CLIENT BRIDGE (Settings -> Integrations -> MCP Client Bridge):\n"
            "- Connect external HTTPS/loopback HTTP or local sandboxed stdio MCP servers routed through Script Shield.\n"
            "- Every tool definition is canonically SHA-256 pinned (1-byte description poisoning auto-quarantines), namespaced strictly as server_id::tool, protected by SSRF Guard + OAuth 2.1/PKCE S256 + RFC 8707/RFC 9207/CIMD, with Zero LLM Key Passthrough and an un-truncated stdio Launch Gate.\n"
            "ISOLATED PER-WORKSPACE RAG & BUNDLED MODEL PRESETS (Settings -> Models):\n"
            "- Switch isolated workspaces from the top bar; each workspace uses its own SQLite WAL/FTS5 + sparse vector store (workspaces/<id>/rag_index.db) sealed by Strongbox and backed up in .ZIP exports with zero cross-workspace leakage.\n"
            "- Bundle system prompt, samplers, tool allowlist, mode, and target workspace into exportable secret-stripped .avspreset.json files.\n"
            "VRAM + KV-CACHE PRE-FLIGHT ADVISOR & BACKGROUND JOBS (Settings -> Models & Diagnostics):\n"
            "- Pure-Python GGUF v2/v3 header parser + live Green/Amber/Red fit advisor against live free VRAM (FP16 / Q8_0 / Q4_0 KV cache) with 1-click Apply Recommended Layers / KV / Ctx.\n"
            "- Crash-resilient SQLite background job queue (fieldkit/job_queue.py) recovers interrupted RAG indexing, VT batch scans, and sandbox audits automatically with zero duplicate chunks.\n"
            "BRANCHING CONVERSATION TREES, INLINE EDIT & SPLIT-CHAT COMPARE:\n"
            "- Fork any turn (Fork button), switch sibling branches (< 1/2 > or Branch bar), edit any single turn in-place without deleting later history, and click Split in the top bar to compare two providers side-by-side (tok/s, TTFT, latency, tool-call diff).\n"
            "LANGUAGETOOL-STYLE PROOFREADER, DROP-IN LOCALES & PORTABLE BROWSER:\n"
            "- Click the Proofread button in the chat composer for offline multi-language spelling (Red), grammar (Amber), and style (Blue) checks across EN/ES/PT/FR/DE with permanent Lore Dictionary (+ optional local LanguageTool server).\n"
            "- Drop community translation JSON packs into custom_locales/ (export a starter template in Settings -> Integrations).\n"
            "- Optionally drop a portable Helium, Ungoogled Chromium, or Brave build into FIELDKIT_ROOT/portable_browser/ (Windows .exe, macOS .app, Linux .AppImage) — 100% optional; AVS works out of the box in your default browser.\n"
            "UNIFIED ERROR LOGS & SUPPORT TICKET CENTER (enzeeeru@proton.me):\n"
            "- Every error stamps a deterministic Ticket ID (FK-TKT-YYYYMMDD-XXXXXX) tied to its UUID correlation ID.\n"
            "- Open Settings -> Bugfixing & Diagnostics -> Support Ticket Center (or click Report Scrubbed Ticket on any alert) to inspect, copy, download (.txt), or email a 100% secret-scrubbed diagnostic bundle to enzeeeru@proton.me (zero automatic telemetry; keys, Strongbox secrets, chats, and personal files are strictly excluded)."
        ),
        "tip": "Press Ctrl+Shift+L anytime Strongbox is unlocked to trigger instant Panic Lock (zeros RAM keys & seals all vaults immediately)."
    },
{
        "id": "ether_v10",
        "badge": "ETHER v10.0.0",
        "title": "14. v10.0.0 Ether: FieldOS Kernel, Policy Engine, Multi-Host Explorer 2.0, World Pulse OSINT & Custom WMW Fork SDK",
        "subtitle": "AVS (Board) · FieldOS (OS Stage) · Windshield (WMW Frontend) — built for 4B-12B local models and effortless MIT forks.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "paragraphs": [
            "FieldOS (fieldkit/kernel.py) replaces verbose tool dumps with a ~250-token post-prefix KV-safe Dashboard, 7 shallow driver branches (files, cloud, search, memory, manager, media, system), on-demand toolbox.help(branch), and 1-line surgical self-repair hints.",
            "fieldkit/policy.py enforces deterministic permission profiles (chill, balanced, fortress, custom_experimental), unconditional secret denylists, canonical path jails, SSRF protection, and S1 -> S2 compositional exfiltration taint tracking across all native FieldOS toolbox.* calls.",
            "Explorer 2.0 (fieldkit/file_hosts.py) adds 11 file hosting providers (Gofile, Litterbox, Pixeldrain, storage.to, Filebin, BuzzHeavier, Catbox, tmpfiles, 1Fichier, pure-stdlib SigV4 S3, and RFC 4918 WebDAV) backed by Strongbox-sealed stock_vault/file_hosts.db and checkpointed job_queue.py streaming transfers.",
            "World Pulse (fieldkit/world_feeds.py + fieldkit/ui/world_pulse.js) adds a 0%-idle-CPU 2D Leaflet + optional 3D Globe public OSINT view (USGS Quakes, CelesTrak Satellites, adsb.fi Flights, GDELT 2.0 Events, Open-Meteo Weather) with Telegram /world parity and full source-owner credits.",
            "Forking under MIT takes 60 seconds: edit fieldkit/project_meta.py (GITHUB_REPO, SUPPORT_EMAIL, UI_SHELL, BUG_REPORT_RELAY_URL), drop a custom frontend in custom_ui/<name>/ using fieldos_client.js, or extend FieldOS via kernel.register_branch()."
        ],
        "bullets": [
            "Dual-Model Local Pairing: NVIDIA Nemotron-3.5-Bolt-E4B (temp 1.0, top_p 0.95) for tools & scripts + Google Gemma 4 E4B for general chat & roleplay.",
            "SillyTavern-Style Browser Launch: Opens your predefined default browser at localhost with prominent Phone / LAN Wi-Fi access and isolated Telegram sessions.",
            "Opt-In Bug Reporter: Secret-scrubbed FK-TKT-* reports with category picker, mailto:, pre-filled GitHub Issue, optional BYOK SMTP, and deploy/bug_report_worker.js."
        ],
    },
    {
        "id": "ether_v102",
        "badge": "ETHER v10.2.1",
        "title": "15. v10.2.1 Ether: Theme Engine 2.0, HF Everything Box, Scrollable HUD, MYOF & 3-Layer Diagnostics",
        "subtitle": "AVS Runtime v10.2.1 · FieldOS v1.0.0 · Windshield v1.0.0 · SpecPulse v2.0.0 — independent module versions, streamlined UX, and effortless MIT forking.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "paragraphs": [
            "Dynamic Theme Engine 2.0 (fieldkit/theme_kit.py) adds SillyTavern-style Window Shapes (editorial_pill, sharp_bevel, glossy_aero, flat_holo, neon_chamfer), Editorial vs. Bubble chat layouts, and an OWASP-hardened stdlib SVG sanitizer powering Vaporwave, Frutiger Aero, and custom theme backdrops.",
            "The Hugging Face Everything Box (fieldkit/model_gallery.py + fieldkit/ui/v10_hf_gallery.js) organizes 27 curated LLMs across 6 open-source ecosystems (NVIDIA Nemotron 3.5, Google Gemma 4, Alibaba Qwen 3.5, DeepSeek, Mistral/Devstral, Meta Llama), adds live HF Hub search, runs single-file .safetensors/.ckpt checkpoints + /models/loras/ LoRAs in Image Gen, and adds 7 Suno-class Music/Audio engines (ACE-Step 1.5, MusicGen, Stable Audio Open, YuE, Bark).",
            "Windshield v1.0.0 ships a zero-clip scrollable UEFI/Game HUD rail (< / > buttons + touch swipe + mouse wheel), a Gemini-style collapsible right sidebar, a streamlined 3-button footer + Tools popover, Ctrl+K Command Palette, and mobile iOS/Android touch polish.",
            "MYOF (Make Your Own Fork — MYOF_MANUAL.md) exposes 6 clean wires (fieldkit/project_meta.py, custom_ui/, fieldos_client.js, custom_tools/, custom_themes/, presets/) with fork-preserving runtime hydration in manager.py and GET /api/system/layer_health to isolate AVS Runtime vs. FieldOS vs. Windshield issues."
        ],
        "bullets": [
            "Independent Module Versions: AVS Runtime v10.2.1 | FieldOS v1.0.0 | Windshield v1.0.0 (plus dynamic custom wmw.json shell versions printed on boot and in /status).",
            "Minimal 10-File Hello World Fork (MYOF_HelloWorld_Debugger_v1.0.0.zip): Doubles as a zero-bloat fork starter AND a live 3-layer canary debugger.",
            "Dual License Clarity: 100% MIT License ('AS IS', zero warranty/liability) on source code; CC BY-NC 4.0 on personal brand artwork and manuals."
        ],
    },
    {
        "id": "granite_v11",
        "badge": "GRANITE v11.2.4",
        "title": "16. v11.2.4 Granite: Polyglot Workbench, Small-LLM Parity, Zero-CDN SVG UI, 16 Routers & MYOF v2.9.0",
        "summary": "AVS Runtime v11.2.4 (Granite) · FieldOS v1.2.0 · Windshield v1.1.0 · SpecPulse v2.0.0 · World Eye v2.0.0 · MYOF v2.9.0.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "body": (
            "Fieldkit LLM v11.2.4 Granite aligns every backend, UI, and MYOF module with the permanent offline-first, zero-telemetry Manifesto under NASA/JPL Power-of-10 safety gates:\n"
            "- 16 Modular FastAPI Routers (354 Locked OpenAPI Routes, 84 RPC Contracts, 122 Built-In Tools, 0 Cycles): 13 core routers plus 3 modular/cartridge routers (media_kiln_routes, lang_skills_routes, inference_routes), verified by scripts/release_check.py and tests/test_backend_wiring.py.\n"
            "- FieldOS v1.2.0 — Polyglot Workbench & Small-LLM Parity: Fixed subprocess vault.py shim (_rpc_long, web(engine, max_results), generate_image, generate_music, callable vault.coder), added REPL auto-print for small 2B-9B models, shipped polyglot execution (Python, Node/JS/TS via zero-dep vault.mjs, Bash, PowerShell, Ruby, PHP, Lua, Perl), bridged 3-dialect Lazy-GBNF JSON tool calls into extract_inline_tool_calls(), and hardened model_polish.py to preserve fenced code and math.\n"
            "- Windshield v1.1.0 — Zero-CDN Inline SVG UI: Eliminated eager unpkg.com Leaflet loads and Google favicon tracking URLs (opt-in lazy Leaflet with automatic offline 3D Vector Earth fallback + deterministic local SVG domain badges); shipped inline SVG sprite (fieldkit/ui/icons.js) across chrome, composer, HUD, all 13 Settings tabs & Hello-WMW with SVG-safe locale switching and bottom-anchored toasts.\n"
            "- SpecPulse v2.0.0 (PC Ward) + World Eye v2.0.0 + MYOF Fork Factory v2.9.0: GGUF MoE/OOM/disk circuit breaker, offline 3D Vector Earth with UTC solar terminator & adsb.fi v3 enrichment, and self-contained 47-file MYOF starter with myof_wizard.py, verify_my_fork.py, pack_bootstrapper.py, and scripts/myof_init.py."
        ),
        "tip": "Click any of the 5 color-coded layers in the Encarta schematic above to filter chapters, or press 'Copy AI Prompt' below to have your local coder model build a custom plugin, theme, or fork automatically!"
    },
]

MANUAL_SECTIONS_ES = [
    {
        "id": "overview",
        "badge": "ARQUITECTURA",
        "title": "1. Mapa del Sistema, Bootstrapper Congelado y Estructura de Carpetas",
        "summary": "Cómo se conectan el lanzador permanente de 3 archivos, el runtime modular fieldkit/ y tus bóvedas locales portables.",
        "svg": SVG_ARCHITECTURE,
        "body": (
            "Fieldkit LLM v10.0.0 Ether (FieldOS + Windshield) es una estación de trabajo 100% portable y sin rastros de IA local, Python Workbench, puente AT Protocol y telemetría de hardware.\n"
            "BOOTSTRAPPER DE 3 ARCHIVOS (CAPA DE ENTRADA CONGELADA):\n"
            "- Launch.bat (Windows) y Launch.sh (macOS/Linux): Detectan Python 3.10+, ofrecen instalación automática y ejecutan manager.py.\n"
            "- manager.py: Centro de Control permanente (GUI tkinter + modo CLI automático). Lee la versión del runtime desde manifest.json, arma el entorno aislado .venv, auto-hidrata archivos faltantes al arrancar y descarga actualizaciones OTA verificadas con SHA-256 sin pisar tus datos personales.\n"
            "RUNTIME MODULAR (13 MÓDULOS EN fieldkit/):\n"
            "- assistant_server.py, ui_studio.html, locales/en.json y locales/es.json.\n"
            "- Módulos fieldkit/: contracts, memory_graph, referee, tool_registry, bridges, turn_pipeline, model_polish, language_tools, manual_assets, platform_bridge, toolbox, workbench, hardware_monitor.\n"
            "DATOS PORTABLES DEL USUARIO (INCLUIDOS EN .ZIP):\n"
            "- workspace_config.json, user_profile_card.json, memory_core.db, memory_vault/, priority_pdfs/, chat_logs/, models/ (GGUF y paquetes Argos en models/translate/), custom_tools/, custom_assets/, stock_vault/ y .temp_cache/ (se limpia automáticamente)."
        ),
        "tip": "Ejecutá `python tests/smoke.py` (u Opción 9 en manager.py) en cualquier momento para verificar sintaxis, módulos fieldkit/, seguridad del Workbench y checksums SHA-256."
    },
    {
        "id": "brain_modes",
        "badge": "INFERENCIA Y MODOS",
        "title": "2. Cerebro de 2 Marchas, Afinación Multi-Modelo y Modos de Trabajo",
        "summary": "Enrutamiento Reflex vs. Profundo/Operador, Cascada BYOK Cloud, Idle Sleep y Guardrail Blender.",
        "svg": SVG_BRAIN_PIPELINE,
        "body": (
            "CEREBRO OFFLINE POR DEFECTO: gemma-4-E4B-it-Q4_K_M.gguf (~5.0 GB, Apache-2.0), elegido por su excelente precisión con herramientas del Workbench y fluidez local. Podés cambiar a cualquier .gguf (Qwen2.5, Llama 3.2, DeepSeek-R1, Hermes 3, Dolphin 3, Mistral); fieldkit/model_polish.py adapta automáticamente los parámetros y la limpieza de salida.\n"
            "MODOS DE ESPACIO DE TRABAJO:\n"
            "- Modo Asistente y Workbench: Bloquea el Lore RAG para que los datos reales de tu PC/clima/web siempre tengan prioridad; limpia ecos <think> y narración escénica.\n"
            "- Modo Roleplay y Lore: Desbloquea recuperación bajo demanda desde /priority_pdfs y conserva la voz expresiva del personaje.\n"
            "MODOS DE CEREBRO (ZERO-DROP):\n"
            "- local_only: 100% offline con GGUF local.\n"
            "- smart_api: Cascada priorizada BYOK (Gemini, HF Router, Groq, OpenRouter, DeepSeek, Mistral, OpenAI, LAN local) con rotación de claves.\n"
            "- hybrid: Usa Smart API primero y cae automáticamente a tu GGUF local de respaldo si te quedás sin internet o cuota.\n"
            "IDLE SLEEP: Descarga automáticamente el GGUF de la RAM/VRAM tras idle_unload_minutes (10 min por defecto) y lo despierta en tu próximo mensaje."
        ),
        "tip": "Usá `/unload` para liberar RAM/VRAM al instante antes de abrir un juego pesado, y `/wake` (o mandá un mensaje) para volver a cargarlo."
    },
    {
        "id": "workbench_guide",
        "badge": "WORKBENCH Y PLUGINS",
        "title": "3. Python Workbench en Vivo (vault.*), Niveles de Confianza y custom_tools/",
        "summary": "Ejecutá acciones reales en tu PC, web, clima, Spotify, idioma y plugins seguros mediante bloques ```workbench.",
        "svg": SVG_WORKBENCH,
        "body": (
            "WEB, CLIMA, IDIOMA Y MULTIMEDIA:\n"
            "- vault.web('palabras') | vault.fetch_url('https://...') | vault.docs('tema') | vault.youtube('búsqueda', private=True)\n"
            "- vault.weather() : Pronóstico en vivo Open-Meteo (2 días) usando tu Tarjeta de Perfil / pin del mapa.\n"
            "- vault.spellcheck(texto, lang='auto') | vault.translate(texto, to='es', src='auto') | vault.detect_lang(texto)\n"
            "- vault.spotify('current_track'|'playlists'|'play_playlist'|'play_album'|'liked'|'play_liked'|'play'|'pause'|'next'|'prev', 'consulta')\n"
            "PC, ARCHIVOS, SISTEMA Y SUBPROCESO AISLADO:\n"
            "- vault.pc_info() | vault.specs() | vault.disk_usage() | vault.ps_list(20) | vault.debug_log() | vault.pip_list()\n"
            "- vault.files('steam'|'C:/ruta'|'palabra') | vault.read_file(ruta) | vault.chunk_read(ruta, 0, 10000)\n"
            "- vault.write_desktop('nota.txt', texto) | vault.write_file(ruta, texto) | vault.open_app('steam'|'notepad') | vault.browser(url, private=True)\n"
            "- vault.clipboard('read'|'write', texto) | vault.notify(título, msg) | vault.timer(seg, msg)\n"
            "- vault.run_cmd('powershell') [Solo Full PC] | vault.run_isolated(código, timeout=15)\n"
            "PLUGINS HOT-RELOAD Y CONTROL DEL ESTUDIO:\n"
            "- vault.create_tool(nombre, código, test_code) -> Valida sintaxis y sandbox antes de recargar en vault.plugins.<nombre>.\n"
            "- vault.toggle(ajuste, valor) | vault.settings() | vault.profile() | vault.update_profile(...) | vault.test_all()"
        ),
        "tip": "Safe Auto bloquea borrados destructivos, comandos de consola y clics directos de OSWorld hasta que habilites explícitamente Full PC Control."
    },
    {
        "id": "multilanguage_spellcheck",
        "badge": "MULTI-IDIOMA",
        "title": "4. Multi-Idioma Universal, Corrector Ortográfico Offline y Argos Translate",
        "summary": "Cambiá toda la interfaz, el micrófono, búsquedas locales, corrector respetuoso con tu Lore y traducción neural offline.",
        "svg": SVG_MULTILANG,
        "body": (
            "1. LOCALIZACIÓN COMPLETA DE LA INTERFAZ (locales/en.json y locales/es.json):\n"
            "- Usá el selector 🌐 en la barra superior (o Ajustes -> Puentes, Idioma y Voz) para cambiar botones, tarjetas, pestañas y este Manual Visual entre Inglés y Español al instante, 100% offline.\n"
            "2. MICRÓFONO, ENRUTADORES Y BÚSQUEDAS CONSCIENTES DEL IDIOMA:\n"
            "- El micrófono (🎤) usa tu speech_locale configurado (es-AR, es-ES, en-US, pt-BR, fr-FR, de-DE, ja-JP).\n"
            "- El enrutador bilingüe reconoce pedidos en español e inglés para clima, Spotify, noticias, web y herramientas del PC.\n"
            "- Google News RSS, Open-Meteo y OpenStreetMap siguen automáticamente tu idioma activo.\n"
            "3. CORRECTOR ORTOGRÁFICO OFFLINE RESPETUOSO CON TU LORE:\n"
            "- Tocá ✨ en la barra de chat (o usá vault.spellcheck(texto)) para revisar ortografía en 9+ idiomas con `pyspellchecker` + `langid` (con respaldo integrado si no están instalados).\n"
            "- Incluye automáticamente en la lista blanca tu glossary_index.json, vocabulario de Lore y nombres de personajes para nunca arruinar términos inventados.\n"
            "4. TRADUCCIÓN NEURAL OFFLINE (ARGOS TRANSLATE):\n"
            "- Instalá `argostranslate` desde el Gestor de APIs y descargá pares (ej. en->es, es->en) directo en `models/translate/`.\n"
            "- Traducí cualquier burbuja con 🌐 Traducir, usá vault.translate() o activá el Puente Argos opcional para modelos GGUF solo en inglés."
        ),
        "tip": "Dejá el Puente de Traducción en 'Idioma Nativo del Modelo' para modelos multilingües como Gemma 4, Qwen 2.5 o Gemini; activá 'Puente Argos Offline' solo para GGUFs solo-inglés."
    },
    {
        "id": "memory_profile_lore",
        "badge": "MEMORIA Y LORE",
        "title": "5. Tarjeta de Perfil, Mapa OpenStreetMap, Compactador de Memoria y Árbol de Conocimiento",
        "summary": "Clima por coordenadas exactas, deduplicación SQLite en segundo plano, Mapa Mental de palabras clave y archivos CORE vs. LORE.",
        "svg": "",
        "body": (
            "TARJETA DE PERFIL Y PIN OPENSTREETMAP:\n"
            "- Guardá tu nombre/alias, ciudad, código postal, pin exacto (lat/lon) en mapa interactivo, campos personalizados y Datos Fijados.\n"
            "- La tarjeta lateral etiqueta claramente Usuario, Pin Mapa, Ubicación, Campos Personalizados y un bloque rotativo de Datos Fijados (cambia cada 12s, se pausa al pasar el cursor y tiene botón ↻ Sig.).\n"
            "COMPACTADOR EN SEGUNDO PLANO Y MAPA MENTAL (fieldkit/memory_graph.py):\n"
            "- Fusiona duplicados y reemplaza datos obsoletos de ranura única (ubicación, nombre, CP) en SQLite (active = 0) sin gastar tokens del LLM.\n"
            "- Construye un mapa mental de co-ocurrencia de 1 salto para potenciar la búsqueda de Lore.\n"
            "ÁRBOL DE CONOCIMIENTO (/priority_pdfs):\n"
            "- Arrastrá archivos .pdf, .txt o .md y cambiá cada uno entre CORE (cargado 24/7) y LORE (RAG bajo demanda, bloqueado en Modo Asistente)."
        ),
        "tip": "Las instrucciones dirigidas a la IA (como 'acordate de que podés...') se filtran automáticamente para no ensuciar tus Datos Fijados."
    },
    {
        "id": "bridges_ecosystem",
        "badge": "PUENTES Y APIs",
        "title": "6. Puentes: Bluesky AT Protocol, Bot de Telegram, MCP y OpenAI /v1",
        "summary": "Conectá tu estación local con Bluesky, Telegram, VS Code, Gemini CLI y tus dispositivos por Wi-Fi.",
        "svg": SVG_BRIDGES,
        "body": (
            "PUENTE BLUESKY (AT PROTOCOL):\n"
            "- Configurá tu Handle y App Password en Ajustes -> Puentes para publicar (máx. 300 caracteres vía POST /api/bluesky/post) y opcionalmente responder menciones nuevas de cuentas permitidas.\n"
            "BOT DE TELEGRAM Y MINI APP:\n"
            "- Pegá tu token de @BotFather para chatear, sacar capturas, controlar Spotify y ejecutar comandos desde cualquier lugar sin abrir puertos.\n"
            "SERVIDOR MCP (/mcp) Y OPENAI /v1:\n"
            "- Endpoint JSON-RPC 2.0 /mcp (con token Bearer opcional) para Gemini CLI y clientes MCP, más /v1/models y /v1/chat/completions compatibles con OpenAI."
        ),
        "tip": "En el Wi-Fi de tu casa abrí http://<IP_LAN>:8000 desde el celular; las IPs externas quedan bloqueadas automáticamente por lan_guard."
    },
    {
        "id": "specpulse_telemetry",
        "badge": "TELEMETRÍA",
        "title": "7. SpecPulse 2.0 :: Arquitectura SVG Viva, Diagnóstico Vulkan y Benchmark",
        "summary": "Panel vectorial interactivo con ventiladores giratorios, buses de datos animados, lectura VRAM de 64 bits y diagnóstico Vulkan/RAM en vivo.",
        "svg": "",
        "body": (
            "SpecPulse 2.0 está integrado en Fieldkit LLM y pausa la telemetría automáticamente cuando está cerrado u oculto (0% CPU en segundo plano).\n"
            "- Arquitectura SVG Viva: CPU con ventilador dinámico, placa de video dedicada con doble ventilador y barra GDDR VRAM en vivo, módulos DDR RAM, disco M.2 NVMe y buses de datos animados desde la CPU.\n"
            "- Diagnóstico Vulkan vs. RAM en Vivo: Verifica ggml-vulkan.dll, el parche AMD Shared-RAM (GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1), VRAM-First (use_mmap=False) y Warm Standby, con botón ❄️ Unload VRAM de 1 clic.\n"
            "- Lector VRAM 64-bit y Mini-Benchmark: Lee HardwareInformation.qwMemorySize del Registro de Windows y mide CPU, RAM y SSD en .temp_cache.\n"
            "- Cómo abrirlo: Tocá 📊 SpecPulse, abrí http://127.0.0.1:8000/specpulse o ejecutá /gpu y /specs en la Terminal Web."
        ),
        "tip": "Instalá los paquetes opcionales `py-cpuinfo` y `wmi` (Windows) desde el Gestor de Librerías para lectura completa de caché de CPU y módulos de RAM."
    },
    {
        "id": "console_commands",
        "badge": "CONSOLA",
        "title": "8. Comandos de Consola (Bootstrapper, Terminal Web y Telegram)",
        "summary": "Referencia rápida compartida entre manager.py, la pestaña Terminal Web y tu Bot de Telegram.",
        "svg": "",
        "body": (
            "Comandos disponibles en la barra del Bootstrapper, la pestaña 💻 Terminal o tu Bot de Telegram:\n"
            "- /help : Lista todos los comandos.\n"
            "- /status : Modelo activo, GPU/CPU, RAM, modo, nivel de confianza y URL LAN.\n"
            "- /specs : Inventario profundo SpecPulse (VRAM 64-bit, carga de CPU/GPU, RAM).\n"
            "- /stop : Detiene al instante cualquier generación activa.\n"
            "- /unload | /wake | /sleep [mins] : Libera RAM/VRAM, despierta el GGUF o ajusta el auto-reposo.\n"
            "- /inject <categoría> | <dato> : Guarda un dato directo en la Bóveda de Memoria SQLite.\n"
            "- /toggle <ajuste> <valor> : Cambia ajustes en vivo (workspace_mode, workbench_trust, brain_mode, theme_preset, etc.).\n"
            "- /py <código> | /pip <paquete> | /log [filtro] [líneas] : Subproceso Python, instalación PyPI o lectura de error_audit.log.\n"
            "- /<codename> [args] | /tool <codename|tag> [args] | Menú @ en Chat : Ejecutá cualquier script de custom_tools/ por su codename o tag (ej. /parliament <tema>, /courier status) o abrí el botón @ en el chat para ver comandos integrados y el submenú deslizable de Scripts Personalizados.\n"
            "- /gpu | /cooldown on|off | /plugins | /rack | /dlna | /webdav | /vibe : Control completo de Vulkan/VRAM, plugins FieldOS, modo servidor headless, DLNA Drop para Roku/VLC, WebDAV y módulo Vibe.\n"
            "- /telegram | /tunnel | /update | /restart : Estado de Telegram, acceso remoto, actualización OTA verificada con SHA-256 o reinicio limpio.\n"
            "ACCESO EN PC Y TELÉFONO: En esta PC hacé clic en http://127.0.0.1:8000 (visible al iniciar y en el botón 📱 LAN / PC arriba). En tu teléfono o tablet en el mismo Wi-Fi, abrí la IP http://<LAN_IP>:8000 o escaneá el código QR."
        ),
        "tip": "En manager.py podés usar las flechas Arriba/Abajo para recorrer tu historial de comandos."
    },
    {
        "id": "errors_selfheal",
        "badge": "SOLUCIONES",
        "title": "9. Diccionario de Errores (ERR-01–ERR-14), Auto-Reparación y Hardware Antiguo",
        "summary": "Recuperación automática, parches supervisados Anti-Ouroboros y afinación para laptops 2015 / iGPUs antiguas.",
        "svg": SVG_SELFHEAL,
        "body": (
            "CÓDIGOS DE DIAGNÓSTICO:\n"
            "- ERR-01 / ERR-02: Sin GGUF cargado o aún cargando -> elegí/descargá un .gguf o esperá a la barra superior.\n"
            "- ERR-03 / ERR-04: Desborde de contexto o bucle de repetición -> auto-corregido por el compactador y el Watchdog.\n"
            "- ERR-05: Detenido por el usuario -> respuesta parcial guardada.\n"
            "- ERR-06 / ERR-07 / ERR-08: Fallo en Web / Spotify / Imágenes -> respaldos automáticos multi-nivel activados.\n"
            "- ERR-09 / ERR-10: Failsafe de OSWorld o fallo de inferencia -> atrapado sin cerrar el servidor (revisá /log).\n"
            "- ERR-11 / ERR-12: Índice corrupto o PDF ilegible -> aislado automáticamente.\n"
            "- ERR-13 / ERR-14 (PCs Antiguas): Error de Vulkan en iGPU/APU o poca RAM -> cambia a Modo CPU Seguro. En manager.py elegí Opción 6 -> Safe CPU Build, usá un GGUF 1.5B–3B Q4_K_M y el gobernador 'Laptop 2015 (Fast)'.\n"
            "AUTO-REPARACIÓN ANTI-OUROBOROS: La IA jamás sobreescribe archivos críticos directo; propone parches en /self_heal_staging verificados con py_compile para tu aprobación, guardando respaldo .good en stock_vault/."
        ),
        "tip": "Si un cambio experimental falla, usá 'Restore Golden Backup' en manager.py o el botón Rollback (.good) en Diagnóstico."
    },
    {
        "id": "portable_privacy_license",
        "badge": "PORTABILIDAD Y LEGAL",
        "title": "10. Migración Portable .ZIP, Privacidad Cero-Telemetría y Licencias",
        "summary": "Llevate tu estudio completo en un solo archivo .ZIP con cero telemetría y licenciamiento transparente.",
        "svg": "",
        "body": (
            "EXPORTACIÓN E IMPORTACIÓN .ZIP:\n"
            "- Empaqueta memory_core.db, workspace_config.json, user_profile_card.json, índices de memoria, /priority_pdfs, /memory_vault, /chat_logs, /custom_assets y multimedia en un solo archivo portable.\n"
            "- Tus claves API (api_keys_vault.json) se excluyen por defecto salvo que marques la casilla para incluirlas.\n"
            "GARANTÍA DE PRIVACIDAD CERO TELEMETRÍA:\n"
            "- Sin analíticas, rastreadores ni conexiones ocultas. Activá Modo Offline para cortar el 100% del tráfico saliente.\n"
            "LICENCIAS Y ATRIBUCIÓN:\n"
            "- Código fuente: Licencia MIT.\n"
            "- Código fuente y AOCC.md (Guía de Modding Any Owl Can Code): Licencia MIT (entregado TAL CUAL / AS-IS sin garantía; el autor no se responsabiliza por mal uso, mala manipulación o mods de terceros).\n"
            "- Marca, Logo (fieldkit_logo.svg), Emblema, Temas Base y Manual PDF: CC BY 4.0 — compartí y creá Reels/videos libremente dando crédito a Enzeru (EnZeeeRu).\n"
            "- Hecho con ❤️ en Argentina por Enzeru, en colaboración con Google Gemini."
        ),
        "tip": "La Opción 5 de manager.py (Stock Offline Vault) guarda instaladores .whl, copias doradas y modelos GGUF para reconstruir tu .venv sin internet."
    },
    {
        "id": "lamppost_flagship_systems",
        "badge": "LAMPPOST v7.8–v7.15",
        "title": "11. Relevo Dual de Modelos, Control Remoto Telegram, Explorador Multimedia y Versionado",
        "summary": "Especialistas por modo, menú remoto en Telegram, reproductor multimedia modular, Context Crusher CCR y estándar MAJOR.MINOR.PATCH.",
        "svg": "",
        "body": (
            "MODELOS ESPECIALISTAS POR MODO Y RELEVO EN 0ms:\n"
            "- Fijá un GGUF para Asistente y Herramientas (por defecto: Nemotron 3.5 Bolt E4B) y otro para Roleplay y Lore (por defecto: Gemma 4 E4B) desde el panel lateral.\n"
            "- Elegí intercambio en ranura única (seguro para VRAM) o Precarga Dual en memoria para cambiar en 0ms.\n"
            "- Si estás en Roleplay y pedís herramientas, archivos o búsqueda web, AVS pasa la posta al especialista de Asistente y regresa al puesto de Roleplay al terminar.\n"
            "CONTROL REMOTO EN TELEGRAM (5 PESTAÑAS IN-PLACE):\n"
            "- Enviá /menu para abrir el panel remoto sin ensuciar el chat (Inicio, Modelos, Toggles, Acciones, Chats).\n"
            "- Comandos directos: /models, /load <nombre|#>, /mode, /toggles, /sendfile <ruta> (hasta 50 MB), /files, /getfile, /sync, /unload, /wake.\n"
            "EXPLORADOR MULTIMEDIA MODULAR Y RECORTADOR INTERACTIVO:\n"
            "- Incluye reproductor de audio acoplado con lista, Video Studio (HTTP 206, velocidad, PiP), galería Lightbox y editor seguro de texto/código.\n"
            "- Aplicar Avatar o Fondo desde Explorador, Lightbox, Chat o Búsqueda abre el recorte interactivo con arrastre, zoom y opacidad en vivo.\n"
            "CONTEXT CRUSHER CCR, GATEWAY API Y BARRAS DE RESPALDO:\n"
            "- Context Crusher comprime logs/JSON ruidosos (50–80%) guardando los originales intactos para vault.retrieve(ref_id).\n"
            "- Gateway nativo OpenAI (/v1/chat/completions) y Anthropic (/v1/messages) con respaldo NVIDIA NIM, Cerebras y SambaNova.\n"
            "- Exportar/Importar .ZIP y carpetas ahora muestra barras de progreso en vivo, conteo de archivos y tiempo transcurrido.\n"
            "ESTÁNDAR DE VERSIONADO (MAJOR.MINOR.PATCH):\n"
            "- MAJOR (con nombre clave, ej. v7 Lamppost): Grandes cambios de arquitectura.\n"
            "- MINOR (ej. v7.15): Nuevas funciones y mejoras de sistema.\n"
            "- PATCH (ej. v7.15.1): Correcciones rápidas, depuración, manual y mejoras de calidad de vida."
        ),
        "tip": "Desde Ajustes -> Guardrails podés activar o pausar Context Crusher CCR, Diseño Frontend o cambiar entre Evergreen Raw, Balanced y Full Guardrails."
    },
    {
        "id": "aries_v8_platform",
        "badge": "ARIES v8.5.6",
        "title": "12. SDK Aries, El Consejo, Modo Headless, SpecPulse 2.0 y Guardia VRAM de 3 Niveles",
        "summary": "Plugins con ventanas automáticas, servidor headless, DLNA Drop + WebDAV, SpecPulse 2.0 SVG animado, protección térmica/VRAM de 3 niveles y módulo Vibe opcional.",
        "svg": SVG_ARIES_PLATFORM,
        "body": (
            "SDK DE PLUGINS ARIES Y PESTAÑA DE PLUGINS (fieldkit/tool_sdk.py):\n"
            "- Colocá cualquier archivo .py en custom_tools/ usando @fieldkit_tool(...) y CONFIG_SCHEMA para generar su ventana de configuración automática en Ajustes -> Plugins y Herramientas.\n"
            "- Los ajustes normales se guardan en custom_tools_config.json (incluidos en copias .ZIP) y los secretos se protegen en api_keys_vault.json.\n"
            "- Soporta PLUGIN_META['tag'] y PLUGIN_META['codename'] (y @fieldkit_tool(..., tag=...)): cada script aparece en el menú @ del Chat (submenú deslizable de Scripts Personalizados) y se ejecuta directo con /<codename> o /tool <nombre> en Chat y Terminal Web (ej. council.py [@council | /parliament], ftp_drop.py [@courier | /courier], _template_tool.py [@feather | /feather]).\n- AUTO-CHEQUEO QUIRÚRGICO WINGS (/wings o 'test yourself'): Ejecuta 17 pruebas seguras (o 21 activas) cubriendo herramientas base, todos los plugins de custom_tools/, pasarela /v1, guardia VRAM Perch y tests/smoke.py.\n"
            "MOTOR DE TEMAS MODULAR Y HOOKS DE CICLO DE VIDA v1 (fieldkit/theme_kit.py, fieldkit/themes/, custom_themes/):\n"
            "- Los 12 temas base (incluyendo 90s Web Classic, 2000s Web 2.0 Portal y 2010s Flat/Holo) cargan desde fieldkit/themes/, y tus temas propios desde custom_themes/ con guardia CSS cero-telemetría, botón Exportar Tema y validador CLI (python -m fieldkit.theme_kit test).\n"
            "- Los plugins soportan HOOKS opcionales (before_prompt_build, after_model_reply, on_tool_result) para hackear y extender AVS sin tocar el núcleo.\n"
            "- FIX EXPLORER, FIELDKIT COMMAND DECK MANAGER, NAVEGADOR POR DEFECTO Y UI RESPONSIVE (v8.5.6): Corregida recursion infinita en _resolve_effective_cloud_path() que rompia miniaturas multimedia, manager.py redisenado como Fieldkit Command Deck invocable desde el pie de Studio, lanzamiento por defecto en Navegador Web, barra superior sin saltos ni toasts superpuestos, y fieldkit/webdav.py compatible con smoke.py sin venv.\n"
            "- DESCUBRIMIENTO 100% DE HERRAMIENTAS, AI_INSTRUCTIONS BAJO DEMANDA Y VISOR DE ERRORES EN VIVO (v8.5.5): Los 103 metodos vault.* estan indexados en 20 temas de vault.help() con indice de 1 linea en el prompt; los plugins Python y Poliglotas soportan ai_instructions + examples (cargados bajo demanda con vault.toolbox.schema o @tag y escaneados por Script Shield); la pestana Bugfixing suma Ver Log en Vivo y Copiar Reporte para ERR-01..ERR-22.\n"
            "- SISTEMA UNIFICADO DE ERRORES, HOOK ON_ERROR Y EXPORTACIONES ATOMICAS (v8.5.4): Fallos de chat, Tool Gauntlet (ERR-GAUNTLET), Self-Heal (ERR-VERIFY), Exportacion (ERR-EXPORT), Smoke Suite (ERR-SMOKE) y vault.report_error() reportan al mismo error_audit.log + pestana Bugfixing + hook on_error de plugins; exportaciones .zip usan staging atomico .zip.tmp y mejoras Escape/ARIA en modales.\n"
            "- ENDURECIMIENTO MODULAR Y PARIDAD WORKBENCH (v8.5.2): /workspace/import_zip exige sesion Strongbox cuando esta activado, deteccion cero-clics de custom_tools/ en cada turno, soporte poliglota (.js/.sh/.ps1) completo en Editar/Probar/Eliminar + Script Shield al guardar en Toolset Forge, paridad RPC completa en subprocesos y hook on_tool_result + temperatura de modo en continuaciones.\n"
            "- SANDBOX DE COMPORTAMIENTO, PLUGIN FORGE Y RETROCOMPATIBILIDAD (v8.5.1): Usa @coder / /forge para ejecutar Python en un sandbox aislado sin secretos (sys.addaudithook bloquea red/shell/escrituras externas), @maketool para que AVS cree y verifique nuevos plugins segun AOCC.md, y @detonate para combinar Shield Estatico + Detonacion + VirusTotal solo por hash. Las exportaciones antiguas v1-v8 .ZIP y carpetas heredadas se actualizan automaticamente.\n"
            "- STRONGBOX LOCAL CIFRADO, 2FA Y BACKUPS .AVSVAULT (v8.5.0): Cifrado opcional OWASP scrypt + AES-256-GCM (Ajustes -> Bóveda BYOK) que sella api_keys_vault.json, memory_core.db, perfil y caché de Spotify al bloquear o cerrar. Genera 8 Códigos de Recuperación offline de un solo uso (sin puertas traseras), soporta Google Authenticator / Authy / Aegis con código QR SVG 100% offline, unifica PC/LAN/Telegram (/unlock y /lock con borrado automático) y cifra tus exportaciones como .avsvault.\n"
            "- ADVERTENCIA (SESION DESBLOQUEADA Y USB): Mientras Strongbox esta desbloqueado, los archivos vivos son legibles localmente hasta bloquear o cerrar. Cortes de luz o desconectar un USB omiten el sellado automatico — toca Bloquear primero.\n"
            "- PRECAUCION (HTTP LAN Y TELEGRAM): El acceso LAN http:// es solo para redes hogarenas privadas (usa HTTPS/Tailscale en redes no confiables). /unlock por Telegram pasa por servidores de Telegram aunque se borre el mensaje — activa 2FA TOTP. Aviso previo MIT TAL CUAL: el usuario asume toda responsabilidad y cero responsabilidad del autor.\n"
            "- SCRIPT SHIELD, MINI SPECPULSE HUD, BÓVEDA BYOK UNIFICADA Y TOOLBOX POLÍGLOTA (v8.4.0): Escáner offline AST/Políglota/Temas/Modos/BiDi con cuarentena SHA-256, lista blanca criptográfica oficial contra manifest.json, consultas VirusTotal opcionales SOLO POR HASH (0 código subido) y entrega portátil a Malwarebytes Free / ClamAV. Todas tus claves viven en api_keys_vault.json local. Explorá los 5 grupos de Ajustes, la pestaña dedicada de Modelos Locales y VRAM, el Mini SpecPulse en vivo y los paquetes .avspack.zip!\n"
            "- BOOTSTRAPPER ESTILO STEAM Y DETECCIÓN AUTOMÁTICA CERO-CLICS: Launch.bat (interfaz WinForms) y Launch.sh (osascript/zenity/kdialog) instalan Python 3.11 gráficamente si falta; manager.py muestra una pantalla de progreso mientras descarga AVS desde GitHub, instala .venv y se reinicia solo al actualizarse. Cualquier archivo nuevo en custom_tools/ (probá copiar _hello_world.py), custom_themes/ o custom_modes/ se detecta al instante en el siguiente mensaje.\n"
            "- EDITORES VISUALES, MODOS PERSONALIZADOS, X-RAY Y AOCC.md (MIT): Usá Theme Studio (Ajustes -> Tema), Toolset Forge (Ajustes -> Plugins) y Mode Studio (Ajustes -> Identidad y Modos) para crear archivos reales en custom_themes/, custom_tools/ y custom_modes/ sin programar — o pegá AOCC.md (MIT) en cualquier IA. Tocá X-Ray en la barra superior para ver el prompt real, hooks ejecutados y trazas RPC en vivo.\n"
            "MODO SERVIDOR HEADLESS, DLNA DROP Y WEBDAV (fieldkit/rack_ops.py, fieldkit/webdav.py, deploy/):\n"
            "- Activá AVS_HEADLESS=1 o --headless para desactivar funciones de escritorio (tkinter, OSWorld, startfile) sin errores.\n"
            "- Soporta autenticación Bearer por archivo de clave (FIELDKIT_API_KEY_FILE), sondas /health/live y /health/ready, protección 503 de concurrencia, apagado limpio SIGTERM y plantillas deploy/ (systemd, Dockerfile, Nginx).\n"
            "- Carpeta dedicada dlna_media/ (Cast & DLNA Drop) con interruptor Solo Carpeta Drop y subtítulos .srt/.vtt (CaptionInfoEx) para Roku y VLC, más montaje opcional /webdav/ en el mismo puerto.\n"
            "MÓDULO VIBE DE ROLEPLAY OPCIONAL (fieldkit/vibe_state.py):\n"
            "- Apagado por defecto y exclusivo de modo Roleplay. Mide 4 variables acotadas (energía, calidez, curiosidad, tensión) con retorno automático al estado base y botón Reset Vibe.\n"
            "SPECPULSE 2.0, GUARDIA TÉRMICA Y PIPELINE VRAM DE 3 NIVELES (fieldkit/specpulse_ui.py, fieldkit/vram_guard.py):\n"
            "- Panel SVG animado (/specpulse) con ventiladores giratorios, buses de datos CPU->GPU/RAM/NVMe, medidor VRAM vs. RAM y diagnóstico Vulkan (/gpu).\n"
            "- Activa GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1, VRAM-First (use_mmap=False), llama.close() explícito, Cool-Down al terminar turno, descarga parcial escalonada de capas, KV-en-RAM opcional y Warm Standby SSD->RAM con tope seguro del 70%."
        ),
        "tip": "Usá /plugins, /rack, /dlna, /webdav o /vibe en la Terminal Web para administrar tu servidor Aries sin entorno gráfico."
    },
    {
        "id": "compass_v9_ecosystem",
        "badge": "COMPASS v9.1.0",
        "title": "13. v9.1.0 Compass: MCP 2026-07-28, Espacios Aislados, Pre-Flight VRAM, Ramas de Chat, Corrector y Tickets de Soporte",
        "summary": "Routers modulares y UI Cockpit, cliente MCP 2026-07-28 endurecido, RAG aislado por espacio y presets, semáforo VRAM/KV, bifurcación y comparación Split-Chat, cola de trabajos anti-cuelgues, corrector multilenguaje, idiomas drop-in y tickets FK-TKT-*.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "body": (
            "PUENTE CLIENTE MCP 2026-07-28 ENDURECIDO (Ajustes -> Integraciones -> Cliente MCP):\n"
            "- Conectá servidores MCP externos por HTTPS/loopback o stdio local encapsulado pasando por Script Shield.\n"
            "- Cada herramienta queda fijada con SHA-256 canónico (cuarentena automática ante manipulación), espacio de nombres server_id::tool, guardia SSRF, OAuth 2.1/PKCE S256 y Cero Passthrough de claves LLM.\n"
            "ESPACIOS RAG AISLADOS Y PRESETS DE MODELO (Ajustes -> Modelos):\n"
            "- Cambiá de espacio desde la barra superior; cada espacio usa su propia base SQLite WAL/FTS5 + vectores (workspaces/<id>/rag_index.db) sellada por Strongbox e incluida en backups .ZIP sin fugas entre espacios.\n"
            "- Empaquetá prompt del sistema, samplers, herramientas permitidas y espacio objetivo en archivos .avspreset.json sin secretos.\n"
            "PRE-FLIGHT VRAM + KV-CACHE Y COLA DE TRABAJOS RESILIENTE:\n"
            "- Analizador GGUF v2/v3 + semáforo Verde/Ámbar/Rojo frente a la VRAM libre real (FP16 / Q8_0 / Q4_0) con botón Aplicar Plan Seguro.\n"
            "- Cola de trabajos en SQLite con checkpoints por ítem que reanuda indexación RAG, escaneos VT y auditorías sandbox tras un cierre abrupto sin duplicados.\n"
            "ÁRBOLES DE CONVERSACIÓN, EDICIÓN EN LÍNEA Y COMPARADOR SPLIT-CHAT:\n"
            "- Bifurcá cualquier mensaje (Fork), alterná ramas (< 1/2 >), editá un turno en el lugar sin borrar los siguientes y tocá Split para comparar dos proveedores en paralelo (tok/s, TTFT, latencia y diff de herramientas).\n"
            "CORRECTOR ESTILO LANGUAGETOOL, IDIOMAS DROP-IN Y NAVEGADOR PORTÁTIL:\n"
            "- Tocá el botón Corregir en el compositor para revisar ortografía (rojo), gramática (ámbar) y estilo (azul) offline en EN/ES/PT/FR/DE respetando tu Diccionario de Lore (+ servidor LanguageTool local opcional).\n"
            "- Arrastrá traducciones JSON propias a custom_locales/ (exportá la plantilla desde Ajustes -> Integraciones).\n"
            "- Opcionalmente colocá un navegador portátil (Helium / Ungoogled Chromium / Brave) en FIELDKIT_ROOT/portable_browser/ (.exe en Windows, .app en macOS, .AppImage en Linux); AVS funciona directo en tu navegador por defecto.\n"
            "REGISTRO UNIFICADO DE ERRORES Y TICKETS DE SOPORTE (enzeeeru@proton.me):\n"
            "- Cada error genera un ID de Ticket (FK-TKT-YYYYMMDD-XXXXXX) vinculado a su correlation_id UUID.\n"
            "- En Ajustes -> Diagnóstico -> Centro de Tickets podés copiar, descargar (.txt) o enviar por correo un paquete 100% limpio de secretos a enzeeeru@proton.me (cero telemetría automática)."
        ),
        "tip": "Presioná Ctrl+Shift+L cuando Strongbox esté desbloqueado para activar el Bloqueo de Pánico instantáneo."
    },
{
        "id": "ether_v10",
        "badge": "ETHER v10.0.0",
        "title": "14. v10.0.0 Ether: Kernel FieldOS, Motor de Políticas, Explorer 2.0 Multi-Host, World Pulse OSINT y SDK WMW",
        "subtitle": "AVS (Placa Base) · FieldOS (Escenario OS) · Windshield (Frontend WMW) — diseñado para modelos locales 4B-12B y forks MIT sin fricción.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "paragraphs": [
            "FieldOS (fieldkit/kernel.py) inyecta un Dashboard compacto de ~250 tokens compatible con caché KV, 7 ramas claras (files, cloud, search, memory, manager, media, system), ayuda progresiva toolbox.help() y sugerencias quirúrgicas de autocorrección en 1 línea.",
            "fieldkit/policy.py aplica perfiles deterministas (chill, balanced, fortress, custom_experimental), lista negra de secretos, jaula de rutas, protección SSRF y bloqueo composicional S1 -> S2.",
            "Explorer 2.0 (fieldkit/file_hosts.py) integra 11 proveedores (Gofile, Litterbox, Pixeldrain, storage.to, Filebin, BuzzHeavier, Catbox, tmpfiles, 1Fichier, S3 SigV4 y WebDAV) con sellado Strongbox en stock_vault/file_hosts.db.",
            "World Pulse (fieldkit/world_feeds.py) ofrece telemetría pública OSINT con 0% CPU en reposo (USGS, CelesTrak, adsb.fi, GDELT 2.0, Open-Meteo), mapa 2D Leaflet + Globo 3D y comando /world en Telegram.",
            "Fork en 60 segundos bajo MIT: edita fieldkit/project_meta.py, crea tu propio WMW en custom_ui/<nombre>/ con fieldos_client.js o registra ramas nuevas con kernel.register_branch()."
        ],
        "bullets": [
            "Doble Modelo Local: NVIDIA Nemotron-3.5-Bolt-E4B para herramientas y scripts + Google Gemma 4 E4B para chat y roleplay.",
            "Inicio directo en tu navegador predeterminado con enlace LAN visible para tu teléfono y aislamiento estricto de sesiones de Telegram.",
            "Reportador de errores opt-in con limpieza total de secretos (FK-TKT-*), GitHub Issues prellenados y Worker de Cloudflare opcional."
        ],
    },
    {
        "id": "ether_v102",
        "badge": "ETHER v10.2.1",
        "title": "15. v10.2.1 Ether: Motor de Temas 2.0, Hugging Face Everything Box, HUD Desplazable, MYOF y Diagnóstico en 3 Capas",
        "subtitle": "AVS Runtime v10.2.1 · FieldOS v1.0.0 · Windshield v1.0.0 · SpecPulse v2.0.0 — versiones independientes por módulo, UX simplificada y forks MIT sin fricción.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "paragraphs": [
            "El Motor de Temas 2.0 (fieldkit/theme_kit.py) incorpora formas de ventana (editorial_pill, sharp_bevel, glossy_aero, flat_holo, neon_chamfer), diseño de lectura Editorial o Burbujas y un sanitizador SVG OWASP 100% stdlib para Vaporwave, Frutiger Aero y temas personalizados.",
            "Hugging Face Everything Box (fieldkit/model_gallery.py) organiza 27 LLMs en 6 ecosistemas (NVIDIA Nemotron 3.5, Google Gemma 4, Alibaba Qwen 3.5, DeepSeek, Mistral/Devstral, Meta Llama), búsqueda en vivo en HF Hub, checkpoints .safetensors + LoRAs en /models/loras/ y 7 motores de música local (ACE-Step 1.5, MusicGen, Stable Audio Open, YuE, Bark).",
            "Windshield v1.0.0 estrena una barra HUD superior desplazable sin recortes (< / > para PC y móvil), barra lateral derecha colapsable, pie simplificado de 3 botones + menú Herramientas, paleta Ctrl+K y mejoras táctiles para iOS y Android.",
            "MYOF (MYOF_MANUAL.md) documenta los 6 cables expuestos con hidratación segura de forks en manager.py y GET /api/system/layer_health para diagnosticar si un fallo está en AVS Runtime, FieldOS o Windshield."
        ],
        "bullets": [
            "Versionado Independiente: AVS Runtime v10.2.1 | FieldOS v1.0.0 | Windshield v1.0.0 (más versión dinámica de wmw.json al arrancar).",
            "Ejemplo Mínimo MYOF (10 archivos): Sirve tanto de plantilla inicial sin relleno como de herramienta canario de diagnóstico de 3 capas.",
            "Licencia Dual Clara: Código fuente bajo MIT ('AS IS', sin garantía ni responsabilidad); arte de marca y manuales bajo CC BY-NC 4.0."
        ],
    },
    {
        "id": "granite_v11",
        "badge": "GRANITE v11.2.4",
        "title": "16. v11.2.4 Granite: Workbench Políglota, Paridad Local LLM, UI SVG sin CDN, 16 Routers y MYOF v2.9.0",
        "summary": "AVS Runtime v11.2.4 (Granite) · FieldOS v1.2.0 · Windshield v1.1.0 · SpecPulse v2.0.0 · World Eye v2.0.0 · MYOF v2.9.0.",
        "svg": SVG_COMPASS_ECOSYSTEM,
        "body": (
            "Fieldkit LLM v11.2.4 Granite consolida toda la plataforma bajo el manifiesto offline-first y sin telemetría sobre una arquitectura modular sin ciclos guiada por NASA/JPL Power-of-10:\n"
            "- 16 Routers Modulares FastAPI (354 rutas bloqueadas, 84 contratos RPC, 122 herramientas integradas, 0 ciclos): 13 routers core + 3 routers modulares/cartucho (media_kiln_routes, lang_skills_routes, inference_routes).\n"
            "- FieldOS v1.2.0 — Workbench Políglota y Paridad para Modelos Pequeños (2B–9B): Correcciones en el shim vault.py (_rpc_long, web/image/music/coder, auto-print estilo REPL), ejecución políglota (Python, Node/JS/TS con puente vault.mjs, Bash, PowerShell, Ruby, PHP, Lua y Perl), puente Lazy-GBNF de 3 dialectos JSON hacia extract_inline_tool_calls() y pulidor model_polish.py seguro para código y matemática.\n"
            "- Windshield v1.1.0 — UI SVG sin CDN y Cero Telemetría: Se eliminaron cargas externas de unpkg/Google favicons (Leaflet ahora carga bajo demanda online con fallback automático al Globo 3D Vectorial offline + insignias SVG deterministas), sprite inline SVG (fieldkit/ui/icons.js) en toda la interfaz, etiquetas i18n seguras para SVG y notificaciones ancladas abajo.\n"
            "- SpecPulse v2.0.0 (PC Ward) + World Eye v2.0.0 + Fábrica MYOF v2.9.0: Protección OOM/MoE/disco, Globo 3D vectorial con terminador solar UTC, vuelos adsb.fi v3, alertas NASA EONET y kit MYOF de 47 archivos con Hello-WMW SVG, myof_wizard.py, verify_my_fork.py y pack_bootstrapper.py."
        ),
        "tip": "Hacé clic en cualquiera de las 5 capas de color en el esquema Encarta de arriba para filtrar capítulos o usá 'Copy AI Prompt' para guiar a tu modelo local paso a paso."
    },
]


ENCARTA_SIGNAL_PALETTE = {
    "violet":  {"id": "violet",  "label": "AVS Runtime & Forking",   "color": "#a78bfa", "bg": "rgba(124,58,237,0.16)", "emoji": "🟣"},
    "cyan":    {"id": "cyan",    "label": "FieldOS Kernel & Tools",    "color": "#38bdf8", "bg": "rgba(2,132,199,0.16)",  "emoji": "🔵"},
    "amber":   {"id": "amber",   "label": "Windshield & Themes",     "color": "#fbbf24", "bg": "rgba(217,119,6,0.16)",  "emoji": "🟠"},
    "emerald": {"id": "emerald", "label": "SpecPulse & World Eye",   "color": "#34d399", "bg": "rgba(16,185,129,0.16)", "emoji": "🟢"},
    "rose":    {"id": "rose",    "label": "Security & Strongbox",    "color": "#fb7185", "bg": "rgba(225,29,72,0.16)",  "emoji": "🔴"},
}

_SECTION_SIGNAL_MAP = {
    "overview": "violet",
    "brain_modes": "cyan",
    "workbench_guide": "cyan",
    "multilanguage_spellcheck": "amber",
    "memory_profile_lore": "cyan",
    "bridges_ecosystem": "emerald",
    "specpulse_telemetry": "emerald",
    "console_commands": "violet",
    "errors_selfheal": "rose",
    "portable_privacy_license": "rose",
    "lamppost_flagship_systems": "amber",
    "aries_v8_platform": "cyan",
    "compass_v9_ecosystem": "rose",
    "ether_v10": "cyan",
    "ether_v102": "amber",
    "granite_v11": "violet",
}

_SECTION_COPILOT_PROMPTS = {
    "overview": "Inspect `fieldkit/project_meta.py` and `ARCHITECTURE.md`, then walk me through how AVS Runtime, FieldOS, Windshield, SpecPulse, and World Eye connect.",
    "brain_modes": "Check my current RAM/VRAM with SpecPulse and recommend the best local GGUF + BYOK hybrid setup for my PC.",
    "workbench_guide": "Read `AOCC.md` and `custom_tools/_hello_world.py`, then build me a clean `@pomodoro` plugin inside `custom_tools/` and verify it with the sandbox test.",
    "multilanguage_spellcheck": "Help me create a drop-in translation file in `custom_locales/` and test offline proofreading on a sample paragraph.",
    "memory_profile_lore": "Inspect my workspace memories and help me organize a clean isolated workspace RAG folder for my current project.",
    "bridges_ecosystem": "Check `/api/cloud_files/audit` and explain how to mount an S3/WebDAV folder or stream local media over DLNA safely on my LAN.",
    "specpulse_telemetry": "Run a live SpecPulse hardware check (`toolbox.system.pc_info()`) and tell me how many GPU layers fit comfortably in my VRAM.",
    "console_commands": "Show me the 10 most useful Web Terminal commands (`/wings`, `/status`, `/specs`, `/unload`, `/update`) for daily local AI power use.",
    "errors_selfheal": "Run `python tests/smoke.py` and `python tests/test_backend_wiring.py` logic checks and explain how `GET /api/system/layer_health` isolates faults.",
    "portable_privacy_license": "Explain Fieldkit LLM's split license (MIT code vs. CC BY-NC 4.0 artwork/manuals) and how Strongbox AES-256-GCM protects my local databases.",
    "lamppost_flagship_systems": "Show me how to pin a custom `.safetensors` image checkpoint or LoRA in `/models/loras/` and generate a local soundtrack.",
    "aries_v8_platform": "Read `custom_tools/_template_tool.py` and build a custom `@fieldkit_tool` plugin with a `CONFIG_SCHEMA` popup.",
    "compass_v9_ecosystem": "Explain how to connect a local MCP server safely through Script Shield and run a Split-Chat A/B benchmark between two models.",
    "ether_v10": "Use World Eye (`toolbox.search.world(...)`) to brief me on live flights, earthquakes, weather, and NASA hazards near my location.",
    "ether_v102": "Read `fieldkit/theme_kit.py` and design a sleek custom theme JSON + CSS backdrop inside `custom_themes/` that uses the standard `--bg/--panel/--accent` tokens.",
    "granite_v11": "Read `MYOF_MANUAL.md` and `fieldkit/wmw_socket.py`, then walk me through running `python MYOF/scripts/myof_wizard.py`, `verify_my_fork.py`, and `pack_bootstrapper.py` to launch my own GitHub fork!",
}



MAX_CUSTOM_WIKI_FILES = 64


def _parse_wiki_markdown(raw_text: str, fallback_id: str) -> dict:
    """Parses optional YAML-like `---` frontmatter + body from a drop-in custom_wiki/*.md file."""
    txt = str(raw_text or "").replace("\r\n", "\n").strip()
    meta: dict = {}
    body = txt
    if txt.startswith("---\n"):
        end_idx = txt.find("\n---\n", 4)
        if end_idx != -1:
            hdr_block = txt[4:end_idx]
            body = txt[end_idx + 5:].strip()
            for ln in hdr_block.splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    meta[k.strip().lower()] = v.strip().strip('"').strip("'")
    title = str(meta.get("title") or fallback_id.replace("_", " ").title()).strip()
    sig = str(meta.get("signal") or "cyan").strip().lower()
    if sig not in ENCARTA_SIGNAL_PALETTE:
        sig = "cyan"
    return {
        "id": f"wiki_{fallback_id}",
        "badge": str(meta.get("badge") or "ADDON WIKI").strip()[:32],
        "title": title[:140],
        "summary": str(meta.get("summary") or "Community / Addon Encyclopedia Entry (custom_wiki/).").strip()[:240],
        "body": body[:12000],
        "tip": str(meta.get("tip") or "").strip()[:280],
        "ai_prompt": str(meta.get("ai_prompt") or f"Help me use the '{title}' addon documented in custom_wiki.").strip()[:400],
        "signal": sig,
        "is_custom_wiki": True,
        "wiki_source": f"custom_wiki/{fallback_id}.md",
    }


def _extract_plugin_wiki_entry(py_path) -> dict | None:
    """Safely AST-reads WIKI_ENTRY, TOOL_META, or @fieldkit_tool(...) decorators + docstring from custom_tools/*.py (zero execution)."""
    import ast as _ast
    try:
        src = py_path.read_text(encoding="utf-8", errors="replace")
        tree = _ast.parse(src, filename=py_path.name)
    except Exception:
        return None
    doc = (_ast.get_docstring(tree) or "").strip()
    wiki_d = None
    meta_d = None
    for node in tree.body:
        if isinstance(node, _ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, _ast.Name) and tgt.id in ("WIKI_ENTRY", "MANUAL_ENTRY", "TOOL_META"):
                    try:
                        val = _ast.literal_eval(node.value)
                        if isinstance(val, dict):
                            if tgt.id in ("WIKI_ENTRY", "MANUAL_ENTRY"):
                                wiki_d = val
                            elif tgt.id == "TOOL_META":
                                meta_d = val
                    except Exception:
                        pass
        elif isinstance(node, (_ast.FunctionDef, _ast.AsyncFunctionDef)) and not meta_d:
            for dec in node.decorator_list:
                if isinstance(dec, _ast.Call):
                    dname = dec.func.id if isinstance(dec.func, _ast.Name) else (dec.func.attr if isinstance(dec.func, _ast.Attribute) else "")
                    if dname == "fieldkit_tool":
                        kw_m: dict = {}
                        for kw in dec.keywords:
                            if kw.arg:
                                try:
                                    kw_m[kw.arg] = _ast.literal_eval(kw.value)
                                except Exception:
                                    pass
                        if kw_m:
                            meta_d = kw_m
                            if not doc:
                                doc = (_ast.get_docstring(node) or "").strip()
                            break
    if not wiki_d and not meta_d:
        return None
    stem = py_path.stem
    if wiki_d:
        sig = str(wiki_d.get("signal") or "cyan").strip().lower()
        return {
            "id": f"tool_wiki_{stem}",
            "badge": str(wiki_d.get("badge") or f"TOOL @{stem}")[:32],
            "title": str(wiki_d.get("title") or f"Addon Tool: {stem}")[:140],
            "summary": str(wiki_d.get("summary") or f"Installed plugin documentation from custom_tools/{py_path.name}.")[:240],
            "body": str(wiki_d.get("body") or doc or f"Plugin loaded from custom_tools/{py_path.name}.")[:12000],
            "tip": str(wiki_d.get("tip") or f"Manage or test this tool in Settings -> Plugins ({py_path.name}).")[:280],
            "ai_prompt": str(wiki_d.get("ai_prompt") or f"Run or test my installed @{stem} plugin.").strip()[:400],
            "signal": sig if sig in ENCARTA_SIGNAL_PALETTE else "cyan",
            "is_custom_wiki": True,
            "wiki_source": f"custom_tools/{py_path.name}",
        }
    name = str(meta_d.get("name") or stem)
    tag = str(meta_d.get("tag") or stem)
    desc = str(meta_d.get("description") or doc.splitlines()[0] if doc else f"Installed custom tool @{tag}.")
    body_lines = [
        f"Auto-indexed documentation for installed plugin `custom_tools/{py_path.name}`:",
        f"- Trigger Tag: @{tag}",
        f"- Description: {desc}",
    ]
    if doc:
        body_lines.append("")
        body_lines.append(doc[:3000])
    return {
        "id": f"tool_wiki_{stem}",
        "badge": f"PLUGIN @{tag}"[:32],
        "title": f"Plugin: {name}"[:140],
        "summary": desc[:240],
        "body": "\n".join(body_lines),
        "tip": f"Add a `WIKI_ENTRY = {{...}}` dict inside custom_tools/{py_path.name} or drop a guide in custom_wiki/ to customize this page!",
        "ai_prompt": f"Use my @{tag} plugin from custom_tools/{py_path.name} and show me an example.",
        "signal": "cyan",
        "is_custom_wiki": True,
        "wiki_source": f"custom_tools/{py_path.name}",
    }


def load_custom_wiki_entries(base_dir) -> list[dict]:
    """Loads drop-in custom_wiki/*.md|*.json guides plus auto-discovered custom_tools/*.py addon docs."""
    import json as _json
    from pathlib import Path as _Path
    root = _Path(base_dir).resolve()
    out: list[dict] = []
    seen_ids: set[str] = set()

    wdir = root / "custom_wiki"
    if wdir.is_dir():
        for fp in sorted(wdir.iterdir())[:MAX_CUSTOM_WIKI_FILES]:
            if not fp.is_file() or fp.is_symlink() or fp.name.startswith(("_", ".")) or fp.name.lower() == "readme.md":
                continue
            try:
                if fp.suffix.lower() in (".md", ".txt"):
                    ent = _parse_wiki_markdown(fp.read_text(encoding="utf-8", errors="replace"), fp.stem)
                elif fp.suffix.lower() == ".json":
                    raw = _json.loads(fp.read_text(encoding="utf-8"))
                    if not isinstance(raw, dict):
                        continue
                    ent = dict(raw)
                    ent.setdefault("id", f"wiki_{fp.stem}")
                    ent.setdefault("badge", "ADDON WIKI")
                    ent.setdefault("title", fp.stem.replace("_", " ").title())
                    ent["is_custom_wiki"] = True
                    ent["wiki_source"] = f"custom_wiki/{fp.name}"
                else:
                    continue
                if ent["id"] not in seen_ids:
                    out.append(ent)
                    seen_ids.add(ent["id"])
            except Exception:
                continue

    tdir = root / "custom_tools"
    if tdir.is_dir():
        for pf in sorted(tdir.glob("*.py"))[:MAX_CUSTOM_WIKI_FILES]:
            if pf.is_symlink() or pf.name.startswith(("_", ".")):
                continue
            ent = _extract_plugin_wiki_entry(pf)
            if ent and ent["id"] not in seen_ids:
                out.append(ent)
                seen_ids.add(ent["id"])
    return out


def save_custom_wiki_entry(base_dir, payload: dict) -> dict:
    """Saves a user/addon Wiki page cleanly into custom_wiki/<safe_id>.md (never touches core files)."""
    import re as _re
    from pathlib import Path as _Path
    p = payload or {}
    title = str(p.get("title") or "").strip()
    body = str(p.get("body") or "").strip()
    if not title or not body:
        return {"ok": False, "error": "Title and body are required to save a custom Wiki entry."}
    raw_id = str(p.get("id") or title).strip().lower()
    safe_id = _re.sub(r"[^a-z0-9_-]", "_", raw_id).strip("_-")[:48] or "addon_guide"
    if safe_id.startswith("_"):
        safe_id = "wiki_" + safe_id.lstrip("_")
    sig = str(p.get("signal") or "cyan").strip().lower()
    if sig not in ENCARTA_SIGNAL_PALETTE:
        sig = "cyan"
    badge = str(p.get("badge") or "ADDON WIKI").strip().replace("\n", " ")[:32]
    summary = str(p.get("summary") or "").strip().replace("\n", " ")[:240]
    tip = str(p.get("tip") or "").strip().replace("\n", " ")[:280]
    ai_prompt = str(p.get("ai_prompt") or "").strip().replace("\n", " ")[:400]

    wdir = (_Path(base_dir).resolve() / "custom_wiki").resolve()
    wdir.mkdir(parents=True, exist_ok=True)
    target = (wdir / f"{safe_id}.md").resolve()
    if wdir not in target.parents:
        return {"ok": False, "error": "Invalid Wiki filename."}
    md_out = (
        "---\n"
        f"title: {title}\n"
        f"badge: {badge}\n"
        f"signal: {sig}\n"
        f"summary: {summary}\n"
        f"tip: {tip}\n"
        f"ai_prompt: {ai_prompt}\n"
        "---\n"
        f"{body}\n"
    )
    target.write_text(md_out, encoding="utf-8", newline="\n")
    return {"ok": True, "id": f"wiki_{safe_id}", "file": f"custom_wiki/{safe_id}.md"}


def get_manual_sections(lang: str = "en", *, base_dir=None, include_custom_wiki: bool = False) -> list[dict]:
    code = (lang or "en").strip().lower()[:2]
    raw_list = list(MANUAL_SECTIONS_ES if code == "es" else MANUAL_SECTIONS_EN)
    if include_custom_wiki and base_dir is not None:
        raw_list.extend(load_custom_wiki_entries(base_dir))
    normalized: list[dict] = []
    for raw in raw_list:
        sec = dict(raw)
        sid = str(sec.get("id") or "")
        if not sec.get("summary") and sec.get("subtitle"):
            sec["summary"] = str(sec["subtitle"])
        if not sec.get("body"):
            parts: list[str] = []
            for p_txt in (sec.get("paragraphs") or []):
                if str(p_txt).strip():
                    parts.append(str(p_txt).strip())
            for b_txt in (sec.get("bullets") or []):
                if str(b_txt).strip():
                    parts.append("- " + str(b_txt).strip())
            sec["body"] = "\n".join(parts)
        sig_id = str(sec.get("signal") or _SECTION_SIGNAL_MAP.get(sid, "violet"))
        sig_meta = ENCARTA_SIGNAL_PALETTE.get(sig_id, ENCARTA_SIGNAL_PALETTE["violet"])
        sec["signal"] = sig_meta["id"]
        sec["signal_label"] = sig_meta["label"]
        sec["signal_color"] = sig_meta["color"]
        sec["signal_emoji"] = sig_meta["emoji"]
        if not sec.get("ai_prompt"):
            sec["ai_prompt"] = _SECTION_COPILOT_PROMPTS.get(sid, _SECTION_COPILOT_PROMPTS["overview"])
        normalized.append(sec)
    return normalized


def generate_manual_pdf(output_path, *, version: str = "12.1.0", codename: str = "Relay", lang: str = "en"):
    """
    Generates a clean, printable `Fieldkit_LLM_Manual.pdf` directly from `MANUAL_SECTIONS_*`
    using ReportLab so the downloadable PDF and in-app Visual Manual stay 100% synchronized.
    """
    from pathlib import Path as _Path
    from xml.sax.saxutils import escape as _xml_esc
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    out_p = _Path(output_path).resolve()
    out_p.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    title_st = ParagraphStyle(
        "AVSTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20,
        leading=24, textColor=colors.HexColor("#1e1b4b"), spaceAfter=6,
    )
    sub_st = ParagraphStyle(
        "AVSSub", parent=styles["Normal"], fontName="Helvetica", fontSize=10,
        leading=14, textColor=colors.HexColor("#475569"), spaceAfter=14,
    )
    h2_st = ParagraphStyle(
        "AVSH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=13,
        leading=17, textColor=colors.HexColor("#0f172a"), spaceBefore=12, spaceAfter=4,
    )
    sum_st = ParagraphStyle(
        "AVSSum", parent=styles["Italic"], fontName="Helvetica-Oblique", fontSize=9.5,
        leading=13, textColor=colors.HexColor("#334155"), spaceAfter=5,
    )
    body_st = ParagraphStyle(
        "AVSBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2,
        leading=13.2, textColor=colors.HexColor("#1e293b"), spaceAfter=3,
    )
    tip_st = ParagraphStyle(
        "AVSTip", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=8.8,
        leading=12.5, textColor=colors.HexColor("#065f46"), backColor=colors.HexColor("#ecfdf5"),
        borderPadding=5, spaceBefore=4, spaceAfter=8,
    )

    story = [
        Paragraph(_xml_esc(f"Fieldkit LLM v{version} {codename} — Official User Manual"), title_st),
        Paragraph(
            _xml_esc(
                "100% Portable, Zero-Telemetry Local AI Workstation | FieldOS v1.2.0 Polyglot Workbench & Lazy-GBNF | "
                "Windshield v1.1.0 Zero-CDN SVG UI | SpecPulse & World Eye v2.0.0 | MYOF v2.9.0 | "
                "Code: MIT | Manual & Brand Assets: CC BY-NC 4.0 | Support: enzeeeru@proton.me"
            ),
            sub_st,
        ),
    ]

    from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String

    def _pdf_3layer_diagram():
        d = Drawing(490, 128)
        d.add(Rect(0, 0, 490, 128, rx=8, ry=8, fillColor=colors.HexColor("#0f172a"), strokeColor=colors.HexColor("#334155"), strokeWidth=1))
        d.add(String(12, 113, f"FIELDKIT LLM v{version} {codename.upper()} (FieldOS v1.2.0) :: 3-FILE TO FULL STUDIO ARCHITECTURE", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.HexColor("#7dd3fc")))
        boxes = [
            (10, 14, 142, 90, "#7c3aed", "1. 3-FILE BOOTSTRAPPER", ["Launch.bat / Launch.sh", "manager.py (GUI + CLI)", "requirements.lock.txt", "Auto-hydrates via manifest"]),
            (174, 14, 152, 90, "#0284c7", "2. MODULAR RUNTIME", ["assistant_server.py", "fieldkit/routers/ (16 routers)", "fieldkit/ui/ (20 SVG JS/CSS)", "rpc_contracts (84 RPCs)"]),
            (348, 14, 132, 90, "#059669", "3. LOCAL VAULTS", ["memory_core.db (WAL)", "workspaces/*/rag.db", "presets/ & custom_*", "Strongbox v2 AES-GCM"]),
        ]
        for bx, by, bw, bh, clr, hdr, rows in boxes:
            d.add(Rect(bx, by, bw, bh, rx=5, ry=5, fillColor=colors.HexColor("#1e293b"), strokeColor=colors.HexColor(clr), strokeWidth=1.1))
            d.add(Rect(bx, by + bh - 18, bw, 18, rx=4, ry=4, fillColor=colors.HexColor(clr), strokeWidth=0))
            d.add(String(bx + bw / 2.0, by + bh - 12.5, hdr, textAnchor="middle", fontName="Helvetica-Bold", fontSize=7.4, fillColor=colors.white))
            for ri, row in enumerate(rows):
                d.add(String(bx + 7, by + bh - 31 - ri * 14, row, fontName="Helvetica", fontSize=7.2, fillColor=colors.HexColor("#e2e8f0")))
        for ax in (154, 328):
            d.add(Line(ax, 58, ax + 14, 58, strokeColor=colors.HexColor("#38bdf8"), strokeWidth=1.8))
            d.add(Polygon([ax + 14, 62, ax + 20, 58, ax + 14, 54], fillColor=colors.HexColor("#38bdf8"), strokeWidth=0))
        return d

    def _pdf_compass_diagram():
        d = Drawing(490, 132)
        d.add(Rect(0, 0, 490, 132, rx=8, ry=8, fillColor=colors.HexColor("#0b1120"), strokeColor=colors.HexColor("#475569"), strokeWidth=1))
        d.add(String(12, 117, f"v{version} {codename.upper()} :: FieldOS v1.2.0 POLYGLOT WORKBENCH, ZERO-CDN SVG UI & MYOF v2.9.0", fontName="Helvetica-Bold", fontSize=8.5, fillColor=colors.HexColor("#bae6fd")))
        cols = [
            (10, "#0891b2", "FieldOS v1.2.0", ["Polyglot Workbench", "vault.py + vault.mjs", "Lazy-GBNF 3-Dialect", "MCP 2026-07-28"]),
            (130, "#059669", "WORKSPACES", ["Isolated RAG DBs", "0 Cross-WS Leaks", "Bundled Presets", "Strongbox Sealed"]),
            (250, "#7c3aed", "VRAM & TREES", ["GGUF MoE Fit Light", "Fork & <1/2> UI", "Split-Chat A/B", "SQLite Job Queue"]),
            (370, "#d97706", "WINDSHIELD 1.1", ["Zero-CDN SVG UI", "Offline 3D Earth", "FK-TKT-* Scrub", "MYOF v2.9.0 Fork"]),
        ]
        for bx, clr, hdr, rows in cols:
            d.add(Rect(bx, 34, 110, 76, rx=5, ry=5, fillColor=colors.HexColor("#1e293b"), strokeColor=colors.HexColor(clr), strokeWidth=1.1))
            d.add(Rect(bx, 93, 110, 17, rx=4, ry=4, fillColor=colors.HexColor(clr), strokeWidth=0))
            d.add(String(bx + 55, 98.5, hdr, textAnchor="middle", fontName="Helvetica-Bold", fontSize=7.2, fillColor=colors.white))
            for ri, row in enumerate(rows):
                d.add(String(bx + 6, 80 - ri * 13.5, row, fontName="Helvetica", fontSize=7.0, fillColor=colors.HexColor("#e2e8f0")))
        d.add(Rect(10, 8, 470, 20, rx=4, ry=4, fillColor=colors.HexColor("#172554"), strokeColor=colors.HexColor("#38bdf8"), strokeWidth=0.9))
        d.add(String(245, 15, "16 Modular Routers (354 Routes)  |  84 RPC Contracts  |  122 Built-In Tools  |  Power-of-10 Gate  |  MIT / CC BY-NC 4.0", textAnchor="middle", fontName="Helvetica-Bold", fontSize=7.1, fillColor=colors.HexColor("#e0f2fe")))
        return d

    for sec in get_manual_sections(lang):
        badge = str(sec.get("badge") or "").strip()
        title = str(sec.get("title") or "").strip()
        summary = str(sec.get("summary") or "").strip()
        body = str(sec.get("body") or "").strip()
        tip = str(sec.get("tip") or "").strip()
        sec_id = str(sec.get("id") or "").strip()
        story.append(Paragraph(_xml_esc(f"[{badge}] {title}" if badge else title), h2_st))
        if summary:
            story.append(Paragraph(_xml_esc(summary), sum_st))
        if sec_id == "overview":
            story.append(_pdf_3layer_diagram())
            story.append(Spacer(1, 0.08 * inch))
        elif sec_id == "compass_v9_ecosystem":
            story.append(_pdf_compass_diagram())
            story.append(Spacer(1, 0.08 * inch))
        for raw_ln in body.splitlines():
            ln = raw_ln.strip()
            if not ln:
                continue
            story.append(Paragraph(_xml_esc(ln), body_st))
        if tip:
            story.append(Paragraph(_xml_esc(f"TIP: {tip}"), tip_st))
        story.append(Spacer(1, 0.08 * inch))

    doc = SimpleDocTemplate(
        str(out_p),
        pagesize=letter,
        leftMargin=0.7 * inch,
        rightMargin=0.7 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title=f"Fieldkit LLM v{version} {codename} Manual",
        author="Enzeru (EnZeeeRu)",
    )
    doc.build(story)
    return out_p

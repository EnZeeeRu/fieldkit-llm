"""
fieldkit/specpulse_ui.py — SpecPulse 2.0 Living SVG Hardware Telemetry & Vulkan/VRAM Diagnostic Dashboard (v8.0.0 FieldOS).
Zero external dependencies; consumes existing `/api/specpulse/*` and `/api/specpulse/gpu_diag` endpoints.
Pauses telemetry automatically when the tab/overlay is hidden (0% background CPU).
"""
from __future__ import annotations

SPECPULSE_VERSION = "2.0.0"

SPECPULSE_V2_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SpecPulse v2.0.0 :: Modular Hardware Telemetry &amp; Vulkan Diagnostics</title>
<style>
  :root {
    --bg: #050811;
    --panel: #0b1120;
    --card: #10182b;
    --border: rgba(56, 189, 248, 0.22);
    --cyan: #38bdf8;
    --violet: #a855f7;
    --green: #10b981;
    --amber: #f59e0b;
    --red: #ef4444;
    --text: #e2e8f0;
    --muted: #94a3b8;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; height: 100%; background: var(--bg); color: var(--text);
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif; overflow-x: hidden;
  }
  .sp-wrap { display: flex; flex-direction: column; min-height: 100dvh; padding: 12px 14px; gap: 10px; }
  .sp-top {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 10px;
    background: linear-gradient(135deg, rgba(16,24,43,0.96), rgba(15,23,42,0.88));
    border: 1px solid var(--border); border-radius: 12px; padding: 10px 14px;
  }
  .sp-brand { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .sp-brand h1 { margin: 0; font-size: 1rem; letter-spacing: 0.7px; color: #fff; }
  .sp-pill {
    font-size: 0.72rem; font-weight: 700; padding: 3px 9px; border-radius: 999px;
    border: 1px solid var(--border); background: rgba(15,23,42,0.8); color: var(--cyan);
  }
  .sp-pill.ok { border-color: rgba(16,185,129,0.55); color: #6ee7b7; background: rgba(16,185,129,0.12); }
  .sp-pill.warn { border-color: rgba(245,158,11,0.6); color: #fde68a; background: rgba(245,158,11,0.14); }
  .sp-pill.err { border-color: rgba(239,68,68,0.6); color: #fca5a5; background: rgba(239,68,68,0.14); }
  .sp-actions { display: flex; gap: 7px; align-items: center; flex-wrap: wrap; }
  .sp-btn {
    background: linear-gradient(135deg, #0284c7, #7c3aed); color: #fff; border: none;
    border-radius: 8px; padding: 6px 11px; font-size: 0.76rem; font-weight: 600; cursor: pointer;
  }
  .sp-btn.sec {
    background: rgba(30,41,59,0.9); border: 1px solid var(--border); color: #cbd5e1;
  }
  .sp-btn:hover { filter: brightness(1.12); }

  /* Vulkan / VRAM Diagnostic Strip */
  .vram-banner {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    background: rgba(16,24,43,0.9); border: 1px solid var(--border); border-radius: 10px;
    padding: 8px 12px; font-size: 0.76rem;
  }
  .vram-banner.ok { border-color: rgba(16,185,129,0.45); background: rgba(6,78,59,0.22); }
  .vram-banner.warn { border-color: rgba(245,158,11,0.55); background: rgba(120,53,15,0.24); }
  .vram-banner.err { border-color: rgba(239,68,68,0.55); background: rgba(127,29,29,0.25); }

  /* Main 2-column layout */
  .sp-grid { display: grid; grid-template-columns: minmax(0, 1.75fr) minmax(300px, 1fr); gap: 12px; flex: 1; }
  @media (max-width: 980px) { .sp-grid { grid-template-columns: 1fr; } }
  @media (max-width: 640px) {
    .sp-wrap { padding: 8px; gap: 8px; }
    .sp-top { padding: 8px 10px; }
    .sp-brand h1 { font-size: 0.86rem; }
    .sp-btn { min-height: 36px; padding: 6px 10px; font-size: 0.74rem; }
    .vram-banner { font-size: 0.72rem; overflow-wrap: anywhere; }
    .kv-v { overflow-wrap: anywhere; }
  }

  .sp-stage-card {
    background: radial-gradient(circle at 50% 42%, #0e1930 0%, #070c18 72%);
    border: 1px solid var(--border); border-radius: 14px; padding: 10px;
    display: flex; flex-direction: column; gap: 8px; position: relative;
  }
  .stage-header { display: flex; justify-content: space-between; align-items: center; font-size: 0.74rem; color: var(--muted); padding: 0 4px; }
  #rig-svg { width: 100%; height: auto; max-height: 540px; display: block; border-radius: 10px; }

  /* Interactive SVG Hardware Nodes */
  .hw-node { cursor: pointer; transition: filter 0.2s ease; }
  .hw-node:hover { filter: drop-shadow(0 0 10px rgba(56,189,248,0.55)); }
  .hw-node.selected .node-outline { stroke: #38bdf8 !important; stroke-width: 2.5 !important; }

  /* Spinning Fans (speeds dynamically adjusted via CSS var --fan-dur) */
  @keyframes spSpinCW { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
  @keyframes spSpinCCW { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }
  .fan-rotor-cw { transform-box: fill-box; transform-origin: center; animation: spSpinCW var(--fan-dur, 2.2s) linear infinite; }
  .fan-rotor-ccw { transform-box: fill-box; transform-origin: center; animation: spSpinCCW var(--fan-dur, 2.2s) linear infinite; }

  /* Animated Data Bus Packets (CPU -> Components) */
  @keyframes busFlowOut { from { stroke-dashoffset: 64; } to { stroke-dashoffset: 0; } }
  @keyframes busFlowBack { from { stroke-dashoffset: 0; } to { stroke-dashoffset: 64; } }
  .bus-pulse-out {
    fill: none; stroke-dasharray: 8 24; stroke-linecap: round;
    animation: busFlowOut var(--bus-dur, 1.4s) linear infinite;
  }
  .bus-pulse-back {
    fill: none; stroke-dasharray: 6 26; stroke-linecap: round;
    animation: busFlowBack var(--bus-dur, 1.8s) linear infinite;
  }

  /* Right Inspector & Telemetry Column */
  .sp-side { display: flex; flex-direction: column; gap: 10px; }
  .sp-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 11px 12px;
  }
  .sp-card h3 { margin: 0 0 8px 0; font-size: 0.82rem; color: #f8fafc; display: flex; justify-content: space-between; align-items: center; }
  .kv-row {
    display: flex; justify-content: space-between; gap: 8px; padding: 4px 0;
    border-bottom: 1px solid rgba(148,163,184,0.1); font-size: 0.74rem;
  }
  .kv-row:last-child { border-bottom: none; }
  .kv-k { color: var(--muted); }
  .kv-v { color: #f1f5f9; font-weight: 600; text-align: right; word-break: break-word; }

  .bar-track { height: 7px; background: rgba(255,255,255,0.08); border-radius: 999px; overflow: hidden; margin-top: 3px; }
  .bar-fill { height: 100%; border-radius: 999px; transition: width 0.35s ease; }

  .core-eq { display: grid; grid-template-columns: repeat(auto-fill, minmax(22px, 1fr)); gap: 4px; align-items: end; height: 58px; padding-top: 6px; }
  .core-col { display: flex; flex-direction: column; align-items: center; height: 100%; justify-content: flex-end; gap: 2px; }
  .core-bar-bg { width: 100%; flex: 1; background: rgba(255,255,255,0.06); border-radius: 4px; display: flex; align-items: flex-end; overflow: hidden; }
  .core-bar { width: 100%; background: linear-gradient(180deg, #38bdf8, #7c3aed); border-radius: 4px; transition: height 0.3s ease; }
  .core-lbl { font-size: 0.6rem; color: var(--muted); }

  /* Benchmark Reactor Box */
  #bench-box { display: none; margin-top: 8px; padding: 8px; background: rgba(2,6,23,0.75); border: 1px solid rgba(168,85,247,0.4); border-radius: 8px; font-size: 0.74rem; }
</style>
</head>
<body>
<div class="sp-wrap">
  <div class="sp-top">
    <div class="sp-brand">
      <h1>⚡ SPECPULSE 2.0 :: IRIS LIVING HARDWARE ARCHITECTURE</h1>
      <span class="sp-pill" id="sp-host-pill">Detecting host...</span>
      <span class="sp-pill" id="sp-engine-pill">Vulkan Probe...</span>
    </div>
    <div class="sp-actions">
      <button class="sp-btn sec" onclick="refreshGpuDiag()">🔍 Re-Probe Vulkan</button>
      <button class="sp-btn sec" onclick="unloadModelFromSpecPulse()" title="Explicitly call llama.close() and watch Dedicated VRAM drop live">❄️ Unload VRAM</button>
      <button class="sp-btn sec" id="sp-copy-vk-btn" style="display:none;border-color:rgba(245,158,11,0.65);color:#fde68a;" onclick="copyVulkanFixCmd()">📋 Copy Vulkan Fix</button>
      <button class="sp-btn" id="sp-bench-btn" onclick="runSpecPulseBench()">⚡ Run Benchmark</button>
    </div>
  </div>

  <div class="vram-banner" id="sp-vram-banner">
    <div id="sp-vram-banner-text">🔍 Checking whether local LLMs are loading into Dedicated GPU VRAM or spilling into System RAM...</div>
    <span class="sp-pill" id="sp-mmap-pill">VRAM-First: --</span>
  </div>

  <div class="sp-grid">
    <!-- LEFT: LIVING SVG HARDWARE SCHEMATIC -->
    <div class="sp-stage-card">
      <div class="stage-header">
        <span>🖱️ Click any component (CPU, GPU, RAM, NVMe, Motherboard, AI Engine) to inspect specs &amp; buses</span>
        <span id="sp-fps-status" style="color:#6ee7b7;">● LIVE TELEMETRY (1s)</span>
      </div>

      <svg id="rig-svg" viewBox="0 0 920 530" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Living PC Hardware Schematic">
        <defs>
          <pattern id="pcbGrid" width="24" height="24" patternUnits="userSpaceOnUse">
            <path d="M 24 0 L 0 0 0 24" fill="none" stroke="rgba(56,189,248,0.06)" stroke-width="1"/>
          </pattern>
          <linearGradient id="cpuMetal" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#334155"/><stop offset="50%" stop-color="#1e293b"/><stop offset="100%" stop-color="#0f172a"/>
          </linearGradient>
          <linearGradient id="gpuShroud" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#1e293b"/><stop offset="55%" stop-color="#111827"/><stop offset="100%" stop-color="#090d16"/>
          </linearGradient>
          <linearGradient id="ramHeatsink" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#1e293b"/><stop offset="100%" stop-color="#0f172a"/>
          </linearGradient>
          <linearGradient id="goldPin" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#fcd34d"/><stop offset="100%" stop-color="#b45309"/>
          </linearGradient>
          <linearGradient id="vramBarGrad" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#10b981"/><stop offset="65%" stop-color="#38bdf8"/><stop offset="100%" stop-color="#a855f7"/>
          </linearGradient>
          <radialGradient id="cpuGlowGrad" cx="50%" cy="50%" r="50%">
            <stop id="cpu-glow-c0" offset="0%" stop-color="#38bdf8" stop-opacity="0.55"/>
            <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
          </radialGradient>
          <!-- Reusable 9-blade Fan Rotor -->
          <g id="fan-blades">
            <circle cx="0" cy="0" r="8" fill="#1e293b" stroke="#38bdf8" stroke-width="1.4"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7" transform="rotate(45)"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7" transform="rotate(90)"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7" transform="rotate(135)"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7" transform="rotate(180)"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7" transform="rotate(225)"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7" transform="rotate(270)"/>
            <path d="M0,-6 C9,-16 14,-24 4,-31 C-2,-23 -4,-13 0,-6 Z" fill="#334155" stroke="#64748b" stroke-width="0.7" transform="rotate(315)"/>
            <circle cx="0" cy="0" r="3.5" fill="#38bdf8"/>
          </g>
        </defs>

        <!-- Motherboard PCB Backdrop -->
        <g class="hw-node" id="node-mobo" onclick="selectComponent('mobo')">
          <rect class="node-outline" x="14" y="14" width="892" height="502" rx="18" fill="#080e1c" stroke="rgba(56,189,248,0.22)" stroke-width="1.5"/>
          <rect x="16" y="16" width="888" height="498" rx="16" fill="url(#pcbGrid)"/>
          <!-- Mounting screw holes -->
          <circle cx="32" cy="32" r="5" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
          <circle cx="888" cy="32" r="5" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
          <circle cx="32" cy="498" r="5" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
          <circle cx="888" cy="498" r="5" fill="#0f172a" stroke="#475569" stroke-width="1.5"/>
          <!-- VRM Chokes above CPU -->
          <g fill="#1e293b" stroke="#475569" stroke-width="1">
            <rect x="385" y="42" width="18" height="14" rx="2"/><rect x="410" y="42" width="18" height="14" rx="2"/>
            <rect x="435" y="42" width="18" height="14" rx="2"/><rect x="460" y="42" width="18" height="14" rx="2"/>
            <rect x="485" y="42" width="18" height="14" rx="2"/><rect x="510" y="42" width="18" height="14" rx="2"/>
          </g>
          <text x="48" y="37" fill="#64748b" font-size="10.5" font-weight="700" letter-spacing="1.2">MOTHERBOARD PCB // CLICK BACKGROUND TO INSPECT BOARD &amp; BIOS</text>
          <text id="svg-mobo-lbl" x="872" y="37" text-anchor="end" fill="#94a3b8" font-size="10.5">Loading board...</text>
        </g>

        <!-- ===== ANIMATED DATA BUS TRACES (CPU -> GPU, RAM, NVME, AI ENGINE) ===== -->
        <g id="bus-layer">
          <!-- CPU -> RAM (Dual-Channel Memory Bus - Right) -->
          <path d="M 552 145 L 642 145" stroke="rgba(168,85,247,0.28)" stroke-width="5" fill="none"/>
          <path d="M 552 175 L 642 175" stroke="rgba(168,85,247,0.28)" stroke-width="5" fill="none"/>
          <path id="bus-cpu-ram-1" class="bus-pulse-out" d="M 552 145 L 642 145" stroke="#c084fc" stroke-width="3"/>
          <path id="bus-cpu-ram-2" class="bus-pulse-back" d="M 552 175 L 642 175" stroke="#a855f7" stroke-width="3"/>
          <text x="597" y="137" text-anchor="middle" fill="#c084fc" font-size="9" font-weight="700">DDR BUS</text>

          <!-- CPU -> GPU (PCIe x16 Primary Lanes - Down) -->
          <path d="M 435 256 L 435 318" stroke="rgba(56,189,248,0.32)" stroke-width="6" fill="none"/>
          <path d="M 465 256 L 465 318" stroke="rgba(16,185,129,0.28)" stroke-width="6" fill="none"/>
          <path d="M 495 256 L 495 318" stroke="rgba(56,189,248,0.32)" stroke-width="6" fill="none"/>
          <path id="bus-cpu-gpu-1" class="bus-pulse-out" d="M 435 256 L 435 318" stroke="#38bdf8" stroke-width="3.2"/>
          <path id="bus-cpu-gpu-2" class="bus-pulse-out" d="M 465 256 L 465 318" stroke="#34d399" stroke-width="3.2"/>
          <path id="bus-cpu-gpu-3" class="bus-pulse-back" d="M 495 256 L 495 318" stroke="#38bdf8" stroke-width="3.2"/>
          <text x="546" y="293" fill="#38bdf8" font-size="9.5" font-weight="700">PCIe x16 · VRAM PIPE</text>

          <!-- CPU -> AVS AI ENGINE (Left Control & Token Stream) -->
          <path d="M 368 145 L 278 145" stroke="rgba(56,189,248,0.28)" stroke-width="5" fill="none"/>
          <path d="M 368 175 L 278 175" stroke="rgba(236,72,153,0.26)" stroke-width="5" fill="none"/>
          <path id="bus-cpu-ai-1" class="bus-pulse-out" d="M 368 145 L 278 145" stroke="#38bdf8" stroke-width="3"/>
          <path id="bus-cpu-ai-2" class="bus-pulse-back" d="M 368 175 L 278 175" stroke="#f472b6" stroke-width="3"/>
          <text x="323" y="137" text-anchor="middle" fill="#f472b6" font-size="9" font-weight="700">GGUF / TOKENS</text>

          <!-- CPU -> NVMe Storage (Bottom-Left PCIe x4) -->
          <path d="M 386 256 L 386 290 L 160 290 L 160 330" stroke="rgba(245,158,11,0.26)" stroke-width="4" fill="none"/>
          <path id="bus-cpu-nvme" class="bus-pulse-out" d="M 386 256 L 386 290 L 160 290 L 160 330" stroke="#fbbf24" stroke-width="2.6"/>
          <text x="260" y="284" text-anchor="middle" fill="#fbbf24" font-size="9" font-weight="700">PCIe x4 · NVMe / GGUF LOAD</text>
        </g>

        <!-- ===== 1. CENTRAL CPU PACKAGE + SPINNING COOLER FAN ===== -->
        <g class="hw-node selected" id="node-cpu" onclick="selectComponent('cpu')">
          <!-- Socket & Gold Pin Rim -->
          <rect class="node-outline" x="368" y="68" width="184" height="188" rx="14" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
          <rect x="378" y="78" width="164" height="168" rx="10" fill="url(#cpuMetal)" stroke="#64748b" stroke-width="1.2"/>
          <!-- Gold orientation triangle -->
          <polygon points="384,238 398,238 384,224" fill="#fbbf24"/>
          <!-- Dynamic Thermal Glow behind Fan -->
          <circle cx="460" cy="154" r="56" fill="url(#cpuGlowGrad)"/>
          <!-- CPU Cooler Shroud & Spinning Fan -->
          <circle cx="460" cy="154" r="42" fill="#090f1d" stroke="#38bdf8" stroke-width="1.8"/>
          <g transform="translate(460, 154)">
            <g id="cpu-fan-rotor" class="fan-rotor-cw" style="--fan-dur: 2.0s;">
              <use href="#fan-blades"/>
            </g>
          </g>
          <text x="460" y="96" text-anchor="middle" fill="#7dd3fc" font-size="10.5" font-weight="800" letter-spacing="1">CPU PACKAGE</text>
          <text id="svg-cpu-pct" x="460" y="218" text-anchor="middle" fill="#ffffff" font-size="16" font-weight="800">--%</text>
          <text id="svg-cpu-sub" x="460" y="235" text-anchor="middle" fill="#94a3b8" font-size="9.5">Detecting cores...</text>
        </g>

        <!-- ===== 2. DEDICATED GRAPHICS CARD (DUAL SPINNING FANS + LIVE VRAM BAR) ===== -->
        <g class="hw-node" id="node-gpu" onclick="selectComponent('gpu')">
          <!-- PCIe x16 Gold Edge Connector on top -->
          <rect x="392" y="314" width="136" height="10" rx="2" fill="url(#goldPin)" stroke="#78350f" stroke-width="0.8"/>
          <!-- Rear I/O Steel Bracket -->
          <rect x="314" y="324" width="14" height="162" rx="3" fill="#475569" stroke="#94a3b8" stroke-width="1"/>
          <rect x="308" y="346" width="6" height="20" rx="1" fill="#1e293b"/>
          <rect x="308" y="376" width="6" height="20" rx="1" fill="#1e293b"/>
          <rect x="308" y="406" width="6" height="20" rx="1" fill="#1e293b"/>
          <!-- Main GPU Shroud Body -->
          <rect class="node-outline" x="328" y="324" width="540" height="158" rx="14" fill="url(#gpuShroud)" stroke="#10b981" stroke-width="2"/>
          <!-- Top RGB / Accent Light Strip -->
          <rect id="svg-gpu-strip" x="348" y="330" width="500" height="4" rx="2" fill="#10b981"/>
          <!-- Heatsink Fin Vents -->
          <g stroke="rgba(148,163,184,0.16)" stroke-width="1.2">
            <line x1="348" y1="344" x2="848" y2="344"/>
            <line x1="348" y1="472" x2="848" y2="472"/>
          </g>
          <!-- Dual Axial Spinning GPU Fans -->
          <circle cx="430" cy="404" r="44" fill="#050811" stroke="#334155" stroke-width="2.2"/>
          <circle cx="548" cy="404" r="44" fill="#050811" stroke="#334155" stroke-width="2.2"/>
          <g transform="translate(430, 404)">
            <g id="gpu-fan-1" class="fan-rotor-cw" style="--fan-dur: 3.4s;"><use href="#fan-blades"/></g>
          </g>
          <g transform="translate(548, 404)">
            <g id="gpu-fan-2" class="fan-rotor-ccw" style="--fan-dur: 3.4s;"><use href="#fan-blades"/></g>
          </g>
          <!-- GPU Info + Dedicated VRAM Gauge Window on Card Right -->
          <rect x="614" y="344" width="236" height="122" rx="10" fill="rgba(5,8,17,0.85)" stroke="rgba(56,189,248,0.28)" stroke-width="1.2"/>
          <text x="626" y="363" fill="#6ee7b7" font-size="10" font-weight="800" letter-spacing="0.8">DEDICATED GPU &amp; VRAM</text>
          <text id="svg-gpu-name" x="626" y="381" fill="#ffffff" font-size="11.5" font-weight="700">Detecting GPU...</text>
          <text id="svg-gpu-util" x="626" y="401" fill="#38bdf8" font-size="13" font-weight="800">3D/Compute: --%</text>
          <text id="svg-vram-txt" x="626" y="421" fill="#cbd5e1" font-size="10.5" font-weight="600">VRAM: -- MB / -- GB</text>
          <!-- Segmented Dedicated VRAM Bar inside GPU Card -->
          <rect x="626" y="429" width="212" height="12" rx="6" fill="rgba(255,255,255,0.08)"/>
          <rect id="svg-vram-bar" x="626" y="429" width="6" height="12" rx="6" fill="url(#vramBarGrad)"/>
          <text id="svg-gpu-offload-lbl" x="626" y="456" fill="#94a3b8" font-size="9.5" font-weight="700">Vulkan Status: Checking...</text>
        </g>

        <!-- ===== 3. DUAL-CHANNEL DDR RAM STICKS (RIGHT) ===== -->
        <g class="hw-node" id="node-ram" onclick="selectComponent('ram')">
          <rect class="node-outline" x="642" y="56" width="226" height="222" rx="14" fill="#0b1222" stroke="#a855f7" stroke-width="1.8"/>
          <text x="755" y="76" text-anchor="middle" fill="#d8b4fe" font-size="10.5" font-weight="800" letter-spacing="0.9">SYSTEM RAM DIMMS</text>
          <!-- Stick A -->
          <g transform="translate(664, 88)">
            <rect x="0" y="0" width="38" height="136" rx="5" fill="url(#ramHeatsink)" stroke="#a855f7" stroke-width="1.3"/>
            <rect x="7" y="10" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="34" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="58" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="82" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="106" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect id="svg-ram-fill-a" x="2" y="132" width="34" height="2" rx="1" fill="#c084fc" opacity="0.65"/>
            <rect x="4" y="136" width="12" height="5" fill="url(#goldPin)"/><rect x="20" y="136" width="14" height="5" fill="url(#goldPin)"/>
          </g>
          <!-- Stick B -->
          <g transform="translate(716, 88)">
            <rect x="0" y="0" width="38" height="136" rx="5" fill="url(#ramHeatsink)" stroke="#a855f7" stroke-width="1.3"/>
            <rect x="7" y="10" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="34" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="58" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="82" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect x="7" y="106" width="24" height="16" rx="2" fill="#090d16" stroke="#475569"/>
            <rect id="svg-ram-fill-b" x="2" y="132" width="34" height="2" rx="1" fill="#c084fc" opacity="0.65"/>
            <rect x="4" y="136" width="12" height="5" fill="url(#goldPin)"/><rect x="20" y="136" width="14" height="5" fill="url(#goldPin)"/>
          </g>
          <!-- Live RAM Readout on right of sticks -->
          <text id="svg-ram-pct" x="812" y="128" text-anchor="middle" fill="#ffffff" font-size="20" font-weight="800">--%</text>
          <text id="svg-ram-used" x="812" y="150" text-anchor="middle" fill="#d8b4fe" font-size="10.5" font-weight="700">-- / -- GB</text>
          <text id="svg-ram-free" x="812" y="168" text-anchor="middle" fill="#94a3b8" font-size="9.5">-- GB free</text>
          <text id="svg-ram-warn" x="755" y="264" text-anchor="middle" fill="#94a3b8" font-size="9.5" font-weight="700">RAM Pressure: Normal</text>
        </g>

        <!-- ===== 4. ARIES AI ENGINE / LLM LOADER NODE (TOP-LEFT) ===== -->
        <g class="hw-node" id="node-ai" onclick="selectComponent('ai')">
          <rect class="node-outline" x="48" y="64" width="230" height="184" rx="14" fill="#0c1224" stroke="#ec4899" stroke-width="1.8"/>
          <text x="163" y="86" text-anchor="middle" fill="#f9a8d4" font-size="10.5" font-weight="800" letter-spacing="0.9">♈ AVS ARIES AI CORE</text>
          <!-- Stylized Neural Core Glyph -->
          <circle cx="94" cy="142" r="24" fill="rgba(236,72,153,0.12)" stroke="#ec4899" stroke-width="1.5"/>
          <circle cx="94" cy="142" r="11" fill="rgba(56,189,248,0.2)" stroke="#38bdf8" stroke-width="1.4"/>
          <line x1="94" y1="118" x2="94" y2="166" stroke="#f472b6" stroke-width="1" opacity="0.6"/>
          <line x1="70" y1="142" x2="118" y2="142" stroke="#38bdf8" stroke-width="1" opacity="0.6"/>
          <text id="svg-ai-model" x="128" y="128" fill="#ffffff" font-size="10.5" font-weight="700">Standby</text>
          <text id="svg-ai-backend" x="128" y="146" fill="#6ee7b7" font-size="9.8" font-weight="700">Checking...</text>
          <text id="svg-ai-flags" x="128" y="164" fill="#94a3b8" font-size="9">no_mmap: --</text>
          <rect x="64" y="192" width="198" height="40" rx="8" fill="rgba(2,6,23,0.75)" stroke="rgba(236,72,153,0.28)"/>
          <text id="svg-ai-status1" x="74" y="210" fill="#cbd5e1" font-size="9.5">Thermal Sleep: --</text>
          <text id="svg-ai-status2" x="74" y="224" fill="#94a3b8" font-size="9">Click for Vulkan fix check</text>
        </g>

        <!-- ===== 5. M.2 NVME / SSD STORAGE STICK (BOTTOM-LEFT) ===== -->
        <g class="hw-node" id="node-disk" onclick="selectComponent('disk')">
          <rect class="node-outline" x="48" y="330" width="230" height="150" rx="14" fill="#0b1222" stroke="#f59e0b" stroke-width="1.8"/>
          <text x="163" y="350" text-anchor="middle" fill="#fde68a" font-size="10.5" font-weight="800" letter-spacing="0.9">NVMe / SSD STORAGE</text>
          <!-- Realistic M.2 Stick Silhouette -->
          <rect x="66" y="366" width="194" height="52" rx="6" fill="#111827" stroke="#f59e0b" stroke-width="1.2"/>
          <!-- Gold M-Key Edge Pins -->
          <rect x="60" y="374" width="6" height="16" fill="url(#goldPin)"/><rect x="60" y="394" width="6" height="16" fill="url(#goldPin)"/>
          <!-- Controller + NAND Flash Packages -->
          <rect x="78" y="376" width="26" height="32" rx="3" fill="#334155" stroke="#94a3b8" stroke-width="0.9"/>
          <rect x="114" y="374" width="42" height="36" rx="3" fill="#1e293b" stroke="#64748b" stroke-width="0.9"/>
          <rect x="164" y="374" width="42" height="36" rx="3" fill="#1e293b" stroke="#64748b" stroke-width="0.9"/>
          <!-- Activity LED -->
          <circle id="svg-disk-led" cx="242" cy="392" r="5" fill="#10b981"/>
          <text id="svg-disk-io" x="163" y="442" text-anchor="middle" fill="#ffffff" font-size="12" font-weight="700">R: 0.0 · W: 0.0 MB/s</text>
          <text id="svg-disk-model" x="163" y="462" text-anchor="middle" fill="#94a3b8" font-size="9.5">Scanning drives...</text>
        </g>
      </svg>
    </div>

    <!-- RIGHT: INSPECTOR, CORE EQUALIZER, VRAM vs RAM & BENCHMARK -->
    <div class="sp-side">
      <div class="sp-card">
        <h3><span id="insp-title">🔬 Component Inspector :: CPU</span><span class="sp-pill" id="insp-badge">CPU</span></h3>
        <div id="insp-body">Loading hardware specs...</div>
      </div>

      <div class="sp-card">
        <h3><span>⚖️ Dedicated VRAM vs. System RAM</span><span id="live-uptime" style="font-size:0.7rem;color:var(--muted);">--</span></h3>
        <div style="margin-bottom:8px;">
          <div style="display:flex;justify-content:space-between;font-size:0.74rem;">
            <span style="color:#6ee7b7;font-weight:700;">🎮 GPU Dedicated VRAM</span>
            <strong id="meter-vram-lbl">-- MB / -- GB</strong>
          </div>
          <div class="bar-track"><div id="meter-vram-bar" class="bar-fill" style="width:2%;background:linear-gradient(90deg,#10b981,#38bdf8);"></div></div>
        </div>
        <div>
          <div style="display:flex;justify-content:space-between;font-size:0.74rem;">
            <span style="color:#d8b4fe;font-weight:700;">⚡ Host System RAM</span>
            <strong id="meter-ram-lbl">-- / -- GB (--%)</strong>
          </div>
          <div class="bar-track"><div id="meter-ram-bar" class="bar-fill" style="width:2%;background:linear-gradient(90deg,#a855f7,#ec4899);"></div></div>
        </div>
      </div>

      <div class="sp-card">
        <h3><span>📊 Per-Core CPU Equalizer</span><span id="eq-total" style="font-size:0.74rem;color:var(--cyan);">--%</span></h3>
        <div class="core-eq" id="core-eq"></div>
        <div id="bench-box"></div>
      </div>
    </div>
  </div>
</div>

<script>
(function () {
  let _specs = {};
  let _tele = {};
  let _gpuDiag = {};
  let _selected = 'cpu';
  let _benchPoller = null;

  function _esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function _kv(k, v) {
    return '<div class="kv-row"><span class="kv-k">' + _esc(k) + '</span><span class="kv-v">' + _esc(v) + '</span></div>';
  }

  function _fmtUptime(sec) {
    const s = Math.max(0, Math.floor(Number(sec) || 0));
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
    return 'Up ' + h + 'h ' + m + 'm';
  }

  function _primaryGpu() {
    const gpus = (_specs && Array.isArray(_specs.gpus)) ? _specs.gpus : [];
    if (!gpus.length) return { name: 'Standard Display Adapter', vram_gb: 0, driver: 'N/A', resolution: 'N/A' };
    return gpus.slice().sort((a, b) => (Number(b.vram_gb) || 0) - (Number(a.vram_gb) || 0))[0];
  }

  window.selectComponent = function (kind) {
    _selected = kind || 'cpu';
    document.querySelectorAll('.hw-node').forEach(el => el.classList.remove('selected'));
    const node = document.getElementById('node-' + _selected);
    if (node) node.classList.add('selected');
    renderInspector();
  };

  function renderInspector() {
    const titleEl = document.getElementById('insp-title');
    const badgeEl = document.getElementById('insp-badge');
    const bodyEl = document.getElementById('insp-body');
    if (!bodyEl) return;
    const cpu = _specs.cpu || {};
    const mobo = _specs.motherboard || {};
    const ram = _specs.ram || {};
    const gpu = _primaryGpu();
    const disks = Array.isArray(_specs.disks) ? _specs.disks : [];

    if (_selected === 'cpu') {
      titleEl.textContent = '🔬 Component Inspector :: CPU';
      badgeEl.textContent = 'CPU';
      bodyEl.innerHTML =
        _kv('Processor', cpu.name || 'Unknown CPU') +
        _kv('Cores / Threads', (cpu.physical_cores || '?') + 'C / ' + (cpu.logical_cores || '?') + 'T') +
        _kv('Max Clock', cpu.max_mhz ? (cpu.max_mhz + ' MHz') : 'N/A') +
        _kv('Architecture', cpu.arch || 'N/A') +
        _kv('L2 / L3 Cache', (cpu.l2_cache || 'N/A') + ' / ' + (cpu.l3_cache || 'N/A')) +
        _kv('Live Load', (Number(_tele.cpu_percent) || 0).toFixed(1) + '%');
    } else if (_selected === 'gpu') {
      titleEl.textContent = '🔬 Component Inspector :: GPU & VRAM';
      badgeEl.textContent = 'GPU';
      const vramMb = Number(_tele.gpu_vram_used_mb != null ? _tele.gpu_vram_used_mb : (_tele.vram_used_mb || 0));
      bodyEl.innerHTML =
        _kv('Adapter', gpu.name || 'Unknown GPU') +
        _kv('Dedicated VRAM (64-bit)', gpu.vram_gb ? (gpu.vram_gb + ' GB') : 'Unknown') +
        _kv('Live VRAM Used', Math.round(vramMb) + ' MB') +
        _kv('3D / Compute Util', (Number(_tele.gpu_util_percent != null ? _tele.gpu_util_percent : (_tele.gpu_percent || 0))).toFixed(1) + '%') +
        _kv('Driver', gpu.driver || 'N/A') +
        _kv('Vulkan DLL Found', _gpuDiag.vulkan_dlls && _gpuDiag.vulkan_dlls.length ? _gpuDiag.vulkan_dlls.join(', ') : 'None (CPU wheel!)') +
        _kv('AMD Shared-RAM Fix', _gpuDiag.disable_host_visible_vidmem ? 'ON (GGML_VK_DISABLE_HOST_VISIBLE_VIDMEM=1)' : 'OFF');
    } else if (_selected === 'ram') {
      titleEl.textContent = '🔬 Component Inspector :: System RAM';
      badgeEl.textContent = 'RAM';
      const sticks = Array.isArray(ram.sticks) ? ram.sticks : [];
      let html =
        _kv('Total Capacity', (ram.total_gb || 0) + ' GB') +
        _kv('Live Usage', (_tele.ram_used_gb || 0) + ' GB (' + (Number(_tele.ram_percent) || 0).toFixed(1) + '%)') +
        _kv('Available Free', (_tele.ram_free_gb || 0) + ' GB') +
        _kv('VRAM-First (no_mmap)', _gpuDiag.vram_first_no_mmap ? 'ON (Zero GGUF RAM Mirror)' : 'OFF');
      sticks.slice(0, 4).forEach((st, idx) => {
        html += _kv('DIMM ' + (st.slot || ('#' + (idx + 1))), (st.capacity_gb || '?') + ' GB @ ' + (st.speed_mhz || '?') + ' MT/s (' + (st.manufacturer || 'DIMM') + ')');
      });
      bodyEl.innerHTML = html;
    } else if (_selected === 'disk') {
      titleEl.textContent = '🔬 Component Inspector :: Storage';
      badgeEl.textContent = 'DISK';
      let html =
        _kv('Live Disk Read', (Number(_tele.disk_read_mb_s) || 0).toFixed(1) + ' MB/s') +
        _kv('Live Disk Write', (Number(_tele.disk_write_mb_s) || 0).toFixed(1) + ' MB/s');
      disks.slice(0, 4).forEach((d, idx) => {
        html += _kv('Drive #' + (idx + 1), (d.model || 'Disk') + ' · ' + (d.size_gb || '?') + ' GB (' + (d.interface || '') + ')');
      });
      bodyEl.innerHTML = html;
    } else if (_selected === 'mobo') {
      titleEl.textContent = '🔬 Component Inspector :: Motherboard & OS';
      badgeEl.textContent = 'MOBO';
      const osObj = _specs.os || {};
      bodyEl.innerHTML =
        _kv('Manufacturer', mobo.manufacturer || 'Unknown') +
        _kv('Model', mobo.product || 'Unknown') +
        _kv('BIOS', (mobo.bios_version || 'Unknown') + ' (' + (mobo.bios_date || 'N/A') + ')') +
        _kv('Host', _specs.hostname || 'localhost') +
        _kv('OS', (osObj.system || '') + ' ' + (osObj.release || '') + ' (' + (osObj.arch || '') + ')');
    } else if (_selected === 'ai') {
      titleEl.textContent = '🔬 Component Inspector :: AVS FieldOS AI Core';
      badgeEl.textContent = 'ARIES';
      bodyEl.innerHTML =
        _kv('Active Model', _gpuDiag.current_model || 'None (Standby / Sleeping)') +
        _kv('Last Load Accel', _gpuDiag.last_load_accel || 'Not loaded yet') +
        _kv('Engine Flag', _gpuDiag.engine_flag || 'auto') +
        _kv('GPU Offload Probe', _gpuDiag.gpu_offload_supported ? 'True (Vulkan Ready)' : 'False (CPU Only!)') +
        _kv('Python Version', _gpuDiag.python_version || '--') +
        _kv('VRAM-First (no_mmap)', _gpuDiag.vram_first_no_mmap ? 'ON' : 'OFF') +
        _kv('Cool-Down After Turn', _gpuDiag.cool_down_after_turn ? 'ON (Instant Unload)' : 'OFF (' + (_gpuDiag.idle_unload_minutes || 10) + 'm timer)') +
        _kv('GPU Layers Mode', _gpuDiag.gpu_layers_mode || 'auto') +
        _kv('KV Cache Route', _gpuDiag.kv_cache_in_ram ? 'System RAM (offload_kqv=False)' : 'GPU VRAM (Auto)') +
        _kv('Warm Standby (SSD->RAM)', (_gpuDiag.standby_cache && _gpuDiag.standby_cache.status) || (_gpuDiag.ram_warm_standby ? 'Armed' : 'OFF')) +
        _kv('VRAM Failsafe Note', _gpuDiag.vram_plan_note || _gpuDiag.dual_guard_note || 'Armed');
    }
  }

  function updateVisuals() {
    const tCpu = (_tele.cpu && typeof _tele.cpu === 'object') ? _tele.cpu : {};
    const tRam = (_tele.ram && typeof _tele.ram === 'object') ? _tele.ram : {};
    const tGpu = (_tele.gpu && typeof _tele.gpu === 'object') ? _tele.gpu : {};
    const tDsk = (_tele.disk && typeof _tele.disk === 'object') ? _tele.disk : {};
    const cpuPct = Math.max(0, Math.min(100, Number(_tele.cpu_percent != null ? _tele.cpu_percent : (tCpu.percent || 0)) || 0));
    const gpuPct = Math.max(0, Math.min(100, Number(_tele.gpu_util_percent != null ? _tele.gpu_util_percent : (_tele.gpu_percent != null ? _tele.gpu_percent : (tGpu.util_percent || tGpu.percent || 0))) || 0));
    const ramPct = Math.max(0, Math.min(100, Number(_tele.ram_percent != null ? _tele.ram_percent : (tRam.percent || 0)) || 0));
    const vramMb = Math.max(0, Number(_tele.gpu_vram_used_mb != null ? _tele.gpu_vram_used_mb : (_tele.vram_used_mb != null ? _tele.vram_used_mb : (tGpu.vram_used_mb || 0))) || 0);
    const diskR = Math.max(0, Number(_tele.disk_read_mb_s != null ? _tele.disk_read_mb_s : (_tele.disk_read_mbs != null ? _tele.disk_read_mbs : (tDsk.read_mb_s || tDsk.read_mbs || 0))) || 0);
    const diskW = Math.max(0, Number(_tele.disk_write_mb_s != null ? _tele.disk_write_mb_s : (_tele.disk_write_mbs != null ? _tele.disk_write_mbs : (tDsk.write_mb_s || tDsk.write_mbs || 0))) || 0);
    const gpu = _primaryGpu();
    const totalVramMb = Math.max(1, (Number(gpu.vram_gb) || 0) * 1024);
    const vramPct = gpu.vram_gb ? Math.min(100, (vramMb / totalVramMb) * 100) : 0;

    // 1. CPU visual + dynamic fan speed + thermal glow color
    const cpuDur = Math.max(0.28, 2.4 - (cpuPct / 100) * 2.05).toFixed(2) + 's';
    const cpuFan = document.getElementById('cpu-fan-rotor');
    if (cpuFan) cpuFan.style.setProperty('--fan-dur', cpuDur);
    const glowStop = document.getElementById('cpu-glow-c0');
    if (glowStop) {
      glowStop.setAttribute('stop-color', cpuPct > 80 ? '#ef4444' : (cpuPct > 45 ? '#f59e0b' : '#38bdf8'));
    }
    const cpuPctEl = document.getElementById('svg-cpu-pct');
    if (cpuPctEl) cpuPctEl.textContent = cpuPct.toFixed(1) + '%';
    const cpuSubEl = document.getElementById('svg-cpu-sub');
    if (cpuSubEl && _specs.cpu) cpuSubEl.textContent = (_specs.cpu.physical_cores || '?') + 'C/' + (_specs.cpu.logical_cores || '?') + 'T · ' + String(_specs.cpu.name || '').slice(0, 22);

    // 2. GPU visual + dual counter-spinning fans + VRAM bar
    const gpuDur = Math.max(0.32, 3.6 - (gpuPct / 100) * 3.1).toFixed(2) + 's';
    const gf1 = document.getElementById('gpu-fan-1');
    const gf2 = document.getElementById('gpu-fan-2');
    if (gf1) gf1.style.setProperty('--fan-dur', gpuDur);
    if (gf2) gf2.style.setProperty('--fan-dur', gpuDur);
    const gName = document.getElementById('svg-gpu-name');
    if (gName) gName.textContent = String(gpu.name || 'GPU').slice(0, 30);
    const gUtil = document.getElementById('svg-gpu-util');
    if (gUtil) gUtil.textContent = '3D/Compute: ' + gpuPct.toFixed(1) + '%';
    const gVramTxt = document.getElementById('svg-vram-txt');
    if (gVramTxt) gVramTxt.textContent = 'VRAM: ' + Math.round(vramMb) + ' MB / ' + (gpu.vram_gb || '?') + ' GB';
    const gVramBar = document.getElementById('svg-vram-bar');
    if (gVramBar) gVramBar.setAttribute('width', String(Math.max(6, Math.round(212 * (vramPct / 100)))));

    // 3. RAM DIMMs visual + warning indicator
    const rPct = document.getElementById('svg-ram-pct');
    if (rPct) rPct.textContent = ramPct.toFixed(0) + '%';
    const rUsed = document.getElementById('svg-ram-used');
    const totRam = (_specs.ram && _specs.ram.total_gb) || '?';
    if (rUsed) rUsed.textContent = (Number(_tele.ram_used_gb) || 0).toFixed(1) + ' / ' + totRam + ' GB';
    const rFree = document.getElementById('svg-ram-free');
    const safeFreeGb = Number(_tele.ram_free_gb != null ? _tele.ram_free_gb : Math.max(0, (Number(totRam) || 0) - (Number(_tele.ram_used_gb) || 0))) || 0;
    if (rFree) rFree.textContent = safeFreeGb.toFixed(1) + ' GB free';
    const fillH = Math.max(4, Math.round(130 * (ramPct / 100)));
    ['svg-ram-fill-a', 'svg-ram-fill-b'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.setAttribute('y', String(134 - fillH));
        el.setAttribute('height', String(fillH));
        el.setAttribute('fill', ramPct > 82 ? '#ef4444' : (ramPct > 65 ? '#f59e0b' : '#c084fc'));
      }
    });
    const rWarn = document.getElementById('svg-ram-warn');
    if (rWarn) {
      rWarn.textContent = ramPct > 80 ? '⚠️ High RAM Load!' : (_gpuDiag.vram_first_no_mmap ? '🛡️ VRAM-First Guard Active' : 'RAM Pressure: Normal');
      rWarn.setAttribute('fill', ramPct > 80 ? '#fca5a5' : '#6ee7b7');
    }

    // 4. Storage NVMe visual + blink LED
    const dIo = document.getElementById('svg-disk-io');
    if (dIo) dIo.textContent = 'R: ' + diskR.toFixed(1) + ' · W: ' + diskW.toFixed(1) + ' MB/s';
    const dLed = document.getElementById('svg-disk-led');
    if (dLed) dLed.setAttribute('fill', (diskR + diskW) > 1.0 ? '#f59e0b' : '#10b981');
    const dMod = document.getElementById('svg-disk-model');
    if (dMod) {
      if (Array.isArray(_specs.disks) && _specs.disks[0]) {
        dMod.textContent = String(_specs.disks[0].model || 'SSD').slice(0, 28);
      } else if (Array.isArray(_tele.partitions) && _tele.partitions[0]) {
        dMod.textContent = String(_tele.partitions.length + ' volume(s) active').slice(0, 28);
      } else if (Object.keys(_specs).length > 0) {
        dMod.textContent = 'Disk probe unavailable';
      }
    }

    // 5. Data-Bus speeds driven by live load
    const setBus = (id, load) => {
      const el = document.getElementById(id);
      if (el) el.style.setProperty('--bus-dur', Math.max(0.35, 2.2 - (Math.min(100, load) / 100) * 1.75).toFixed(2) + 's');
    };
    setBus('bus-cpu-gpu-1', Math.max(cpuPct, gpuPct));
    setBus('bus-cpu-gpu-2', Math.max(vramPct, gpuPct));
    setBus('bus-cpu-gpu-3', gpuPct);
    setBus('bus-cpu-ram-1', ramPct);
    setBus('bus-cpu-ram-2', cpuPct);
    setBus('bus-cpu-ai-1', Math.max(cpuPct, gpuPct));
    setBus('bus-cpu-ai-2', Math.max(cpuPct, gpuPct));
    setBus('bus-cpu-nvme', Math.min(100, (diskR + diskW) * 4));

    // 6. Right-panel comparison meters & per-core CPU equalizer
    const mvLbl = document.getElementById('meter-vram-lbl');
    if (mvLbl) mvLbl.textContent = Math.round(vramMb) + ' MB / ' + (gpu.vram_gb || '?') + ' GB (' + vramPct.toFixed(0) + '%)';
    const mvBar = document.getElementById('meter-vram-bar');
    if (mvBar) mvBar.style.width = Math.max(2, vramPct).toFixed(1) + '%';

    const mrLbl = document.getElementById('meter-ram-lbl');
    if (mrLbl) mrLbl.textContent = (Number(_tele.ram_used_gb) || 0).toFixed(1) + ' / ' + totRam + ' GB (' + ramPct.toFixed(0) + '%)';
    const mrBar = document.getElementById('meter-ram-bar');
    if (mrBar) mrBar.style.width = Math.max(2, ramPct).toFixed(1) + '%';

    const upEl = document.getElementById('live-uptime');
    if (upEl) upEl.textContent = _fmtUptime(_tele.uptime_sec);

    const eqTot = document.getElementById('eq-total');
    if (eqTot) eqTot.textContent = cpuPct.toFixed(1) + '%';
    const eqBox = document.getElementById('core-eq');
    const cores = Array.isArray(_tele.per_core_cpu) ? _tele.per_core_cpu : (Array.isArray(_tele.cpu_per_core) ? _tele.cpu_per_core : (Array.isArray(tCpu.per_core) ? tCpu.per_core : []));
    if (eqBox && cores.length) {
      eqBox.innerHTML = cores.slice(0, 24).map((val, idx) => {
        const p = Math.max(4, Math.min(100, Math.round(Number(val) || 0)));
        return '<div class="core-col"><div class="core-bar-bg"><div class="core-bar" style="height:' + p + '%;"></div></div><span class="core-lbl">C' + idx + '</span></div>';
      }).join('');
    }
    renderInspector();
  }

  window.refreshGpuDiag = async function () {
    try {
      const r = await fetch('/api/specpulse/gpu_diag');
      if (!r.ok) return;
      _gpuDiag = await r.json();
      const engPill = document.getElementById('sp-engine-pill');
      const banner = document.getElementById('sp-vram-banner');
      const bTxt = document.getElementById('sp-vram-banner-text');
      const mmapPill = document.getElementById('sp-mmap-pill');
      const gpuOffLbl = document.getElementById('svg-gpu-offload-lbl');
      const gpuStrip = document.getElementById('svg-gpu-strip');

      const sev = _gpuDiag.severity || 'warn';
      if (banner) banner.className = 'vram-banner ' + sev;
      const vkFixBtn = document.getElementById('sp-copy-vk-btn');
      if (vkFixBtn) vkFixBtn.style.display = (sev === 'err') ? 'inline-block' : 'none';
      if (bTxt) bTxt.innerHTML = '<b>' + _esc(_gpuDiag.headline || 'GPU Diagnostics') + ':</b> ' + _esc(_gpuDiag.detail || '');
      if (engPill) {
        engPill.className = 'sp-pill ' + sev;
        engPill.textContent = _gpuDiag.gpu_offload_supported ? '🔥 Vulkan GPU Ready' : '⚠️ CPU-Only Wheel';
      }
      if (mmapPill) {
        mmapPill.className = 'sp-pill ' + (_gpuDiag.vram_first_no_mmap ? 'ok' : 'warn');
        mmapPill.textContent = 'VRAM-First (no_mmap): ' + (_gpuDiag.vram_first_no_mmap ? 'ON' : 'OFF');
      }
      if (gpuOffLbl) {
        gpuOffLbl.textContent = _gpuDiag.gpu_offload_supported ? '🔥 Vulkan Offload Ready (AMD Fix ON)' : '⚠️ CPU Wheel — RAM Fallback Active';
        gpuOffLbl.setAttribute('fill', _gpuDiag.gpu_offload_supported ? '#6ee7b7' : '#fca5a5');
      }
      if (gpuStrip) gpuStrip.setAttribute('fill', _gpuDiag.gpu_offload_supported ? '#10b981' : '#f59e0b');

      const aiM = document.getElementById('svg-ai-model');
      if (aiM) aiM.textContent = String(_gpuDiag.current_model || 'Idle / Unloaded').slice(0, 22);
      const aiB = document.getElementById('svg-ai-backend');
      if (aiB) {
        aiB.textContent = String(_gpuDiag.last_load_accel || (_gpuDiag.gpu_offload_supported ? 'Vulkan GPU Ready' : 'CPU Only')).slice(0, 22);
        aiB.setAttribute('fill', _gpuDiag.gpu_offload_supported ? '#6ee7b7' : '#fde68a');
      }
      const aiF = document.getElementById('svg-ai-flags');
      if (aiF) aiF.textContent = 'no_mmap:' + (_gpuDiag.vram_first_no_mmap ? 'ON' : 'OFF') + ' · AMD-Fix:' + (_gpuDiag.disable_host_visible_vidmem ? 'ON' : 'OFF');
      const aiS1 = document.getElementById('svg-ai-status1');
      if (aiS1) aiS1.textContent = _gpuDiag.cool_down_after_turn ? '❄️ Cool-Down After Turn: ON' : ('⏱️ Auto-Sleep: ' + (_gpuDiag.idle_unload_minutes || 10) + 'm');
      const aiS2 = document.getElementById('svg-ai-status2');
      if (aiS2) aiS2.textContent = _gpuDiag.vulkan_dlls && _gpuDiag.vulkan_dlls.length ? ('DLL: ' + _gpuDiag.vulkan_dlls[0]) : 'No ggml-vulkan DLL in .venv!';
      renderInspector();
    } catch (e) {}
  };

  async function _avsAuthHeaders() {
    const hdrs = {'Content-Type': 'application/json'};
    try {
      const tr = await fetch('/api/auth/token');
      if (tr.ok) {
        const td = await tr.json();
        if (td && td.token) hdrs['X-Fieldkit-Token'] = td.token;
      }
    } catch (e) {}
    return hdrs;
  }

  window.unloadModelFromSpecPulse = async function () {
    const bTxt = document.getElementById('sp-vram-banner-text');
    try {
      const hdrs = await _avsAuthHeaders();
      await fetch('/unload_model', { method: 'POST', headers: hdrs });
      if (bTxt) bTxt.innerHTML = '<b>❄️ VRAM Unload Triggered:</b> Called <code>llama.close()</code> — watching Dedicated VRAM drop...';
      setTimeout(() => { window.refreshGpuDiag(); }, 600);
    } catch (e) {}
  };

  window.copyVulkanFixCmd = async function () {
    const cmd = '.\\.venv\\Scripts\\python.exe -m pip uninstall -y llama-cpp-python && .\\.venv\\Scripts\\python.exe -m pip install llama-cpp-python --only-binary=llama-cpp-python --no-cache-dir --index-url https://abetlen.github.io/llama-cpp-python/whl/vulkan';
    try {
      await navigator.clipboard.writeText(cmd);
      const btn = document.getElementById('sp-copy-vk-btn');
      if (btn) { btn.textContent = '✅ Copied PowerShell Fix!'; setTimeout(() => { btn.textContent = '📋 Copy Vulkan Fix'; }, 2200); }
    } catch (e) {
      prompt('Copy this Vulkan reinstall command into PowerShell inside your AVS folder:', cmd);
    }
  };

  window.runSpecPulseBench = async function () {
    const box = document.getElementById('bench-box');
    const btn = document.getElementById('sp-bench-btn');
    if (box) { box.style.display = 'block'; box.innerHTML = '⚡ Starting SpecPulse Benchmark Reactor...'; }
    if (btn) btn.disabled = true;
    try {
      const hdrs = await _avsAuthHeaders();
      await fetch('/api/specpulse/benchmark/start', { method: 'POST', headers: hdrs });
      if (_benchPoller) clearInterval(_benchPoller);
      _benchPoller = setInterval(async () => {
        try {
          const r = await fetch('/api/specpulse/benchmark/status');
          const d = await r.json();
          if (box) {
            const pct = Number(d.progress || 0);
            const res = d.results || {};
            let txt = '<b>⚡ Benchmark (' + pct + '%):</b> ' + _esc(d.stage || d.status || 'Running...');
            if (d.done || d.status === 'done' || d.status === 'complete' || pct >= 100) {
              clearInterval(_benchPoller); _benchPoller = null;
              if (btn) btn.disabled = false;
              const rows = Object.keys(res).map(k => '<div><code>' + _esc(k) + '</code>: <b>' + _esc(typeof res[k] === 'object' ? JSON.stringify(res[k]) : res[k]) + '</b></div>').join('');
              txt = '<b>✅ Benchmark Complete!</b>' + (rows || '<div>Done.</div>');
            }
            box.innerHTML = txt;
          }
        } catch (e) {}
      }, 900);
    } catch (e) {
      if (btn) btn.disabled = false;
      if (box) box.textContent = 'Benchmark failed: ' + (e.message || e);
    }
  };

  async function loadSpecsOnce() {
    try {
      const r = await fetch('/api/specpulse/specs');
      if (r.ok) {
        _specs = await r.json();
        const hp = document.getElementById('sp-host-pill');
        if (hp) hp.textContent = (_specs.hostname || 'PC') + ' · ' + ((_specs.os && _specs.os.system) || '');
        const ml = document.getElementById('svg-mobo-lbl');
        if (ml && _specs.motherboard) ml.textContent = (_specs.motherboard.manufacturer || '') + ' ' + (_specs.motherboard.product || '');
      }
    } catch (e) {}
  }

  async function pollTelemetry() {
    if (document.hidden) return;
    try {
      const r = await fetch('/api/specpulse/telemetry');
      if (r.ok) {
        _tele = await r.json();
        updateVisuals();
      }
    } catch (e) {}
  }

  (async function boot() {
    await Promise.all([loadSpecsOnce(), window.refreshGpuDiag()]);
    await pollTelemetry();
    setInterval(pollTelemetry, 1000);
    setInterval(() => { if (!document.hidden) window.refreshGpuDiag(); }, 6000);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) { pollTelemetry(); window.refreshGpuDiag(); }
    });
  })();
})();
</script>
</body>
</html>
"""



def check_pc_ward(
    *,
    model_path: object = None,
    model_name: str = "",
    model_size_gb: object = None,
    n_ctx: int = 4096,
    kv_quant: str = "fp16",
    mmproj_size_gb: float = 0.0,
    disk_dir: object = None,
    download_bytes: int = 0,
    force_override: bool = False,
) -> dict:
    """
    SpecPulse 2.0 Unified PC Ward Safeguard:
    Combines live hardware telemetry (GPU VRAM, free System RAM, disk headroom) with
    `fieldkit.vram_guard` to hard-guard ANY runtime (AVS, MYOF, or third-party forks) against
    OOM freezes, split-GGUF traps, mmproj overflows, and 0-byte OS disks.
    """
    from pathlib import Path as _Path
    Path = _Path
    from fieldkit import hardware_monitor as _hw
    from fieldkit import vram_guard as _vg
    from fieldkit.hardware_monitor import normalize_telemetry_payload

    specs = _hw.get_cached_static_specs() or {}
    tele = normalize_telemetry_payload(_hw.get_live_telemetry_payload() or {})
    if float(tele.get("ram_free_gb") or 0.0) <= 0.05:
        try:
            rep_cold = _hw.get_full_hardware_report(start_poller=False) or {}
            if not specs:
                specs = rep_cold.get("specs") or {}
            tele = normalize_telemetry_payload(rep_cold.get("live") or tele)
        except Exception:
            pass
    gpus = specs.get("gpus") if isinstance(specs, dict) else []
    g0 = gpus[0] if (isinstance(gpus, list) and gpus and isinstance(gpus[0], dict)) else {}
    gpu_name = str(g0.get("name") or "")
    tot_vram = float(g0.get("vram_gb") or (float(g0.get("vram_mb") or 0.0) / 1024.0) or 0.0)
    used_vram_mb = float(tele.get("gpu_vram_used_mb") or 0.0)
    tot_ram = float((specs.get("ram") or {}).get("total_gb") or 0.0)
    free_ram = float(tele.get("ram_free_gb") or 0.0)
    if free_ram <= 0.05:
        try:
            import psutil as _ps
            vm = _ps.virtual_memory()
            free_ram = round(vm.available / (1024 ** 3), 2)
            if tot_ram <= 0.05:
                tot_ram = round(vm.total / (1024 ** 3), 2)
        except Exception:
            try:
                mi = Path("/proc/meminfo").read_text(encoding="utf-8")
                for ln in mi.splitlines():
                    if ln.startswith("MemAvailable:"):
                        free_ram = round(int(ln.split()[1]) / (1024 * 1024), 2)
                    elif ln.startswith("MemTotal:") and tot_ram <= 0.05:
                        tot_ram = round(int(ln.split()[1]) / (1024 * 1024), 2)
            except Exception:
                pass

    mp = _Path(str(model_path)) if model_path else None
    if model_size_gb is not None:
        m_gb = max(0.1, float(model_size_gb))
    elif mp is not None and mp.is_file():
        m_gb = max(0.1, _vg.get_gguf_total_size_gb(mp))
    else:
        m_gb = 4.9

    ward = _vg.check_pc_ward_safety(
        model_size_gb=m_gb,
        total_vram_gb=tot_vram,
        used_vram_mb=used_vram_mb,
        free_ram_gb=free_ram,
        n_ctx=int(n_ctx or 4096),
        kv_quant=str(kv_quant or "fp16"),
        mmproj_size_gb=float(mmproj_size_gb or 0.0),
        force_override=bool(force_override),
    )
    disk = _vg.check_disk_headroom(_Path(str(disk_dir)) if disk_dir else _Path.cwd(), int(download_bytes or 0))
    dash_line = _vg.build_host_specs_dashboard_line(
        gpu_name=gpu_name, total_vram_gb=tot_vram, total_ram_gb=tot_ram, free_ram_gb=free_ram,
    )
    return {
        "ok": True,
        "module": "SpecPulse",
        "version": SPECPULSE_VERSION,
        "model_name": str(model_name or (mp.name if mp else "Candidate GGUF")),
        "model_size_gb": round(m_gb, 2),
        "pc_ward": ward,
        "disk": disk,
        "host_specs_line": dash_line,
        "host": {
            "gpu_name": gpu_name,
            "total_vram_gb": round(tot_vram, 2),
            "used_vram_mb": round(used_vram_mb, 1),
            "total_ram_gb": round(tot_ram, 2),
            "free_ram_gb": round(free_ram, 2),
        },
    }


def run_standalone_specpulse(host: str = "127.0.0.1", port: int = 8090, open_browser: bool = False) -> None:
    """
    Runs SpecPulse 2.0 completely standalone using 100% Python Standard Library (`http.server`)!
    Zero FastAPI, Uvicorn, or LLM runtime required.
    Usage: python -m fieldkit.specpulse_ui --port 8090
    """
    import json
    import tempfile
    import webbrowser
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from pathlib import Path
    from urllib.parse import parse_qs, urlparse

    from fieldkit import hardware_monitor as _hw
    from fieldkit.hardware_monitor import default_gpu_diag, normalize_telemetry_payload

    bench_tmp = Path(tempfile.gettempdir()) / "specpulse_standalone_bench"
    bench_tmp.mkdir(parents=True, exist_ok=True)

    class _SpecPulseHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:  # noqa: A002
            return

        def _send_json(self, obj, code: int = 200) -> None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_html(self, html: str, code: int = 200) -> None:
            raw = html.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path in ("/", "/specpulse"):
                self._send_html(SPECPULSE_V2_HTML)
            elif path == "/api/specpulse/specs":
                self._send_json(_hw.get_cached_static_specs())
            elif path == "/api/specpulse/telemetry":
                self._send_json(normalize_telemetry_payload(_hw.get_live_telemetry_payload() or {}))
            elif path == "/api/specpulse/gpu_diag":
                self._send_json(default_gpu_diag())
            elif path == "/api/specpulse/benchmark/status":
                self._send_json(_hw.get_benchmark_status())
            elif path == "/api/specpulse/ward":
                qs = parse_qs(urlparse(self.path).query)
                sz_s = (qs.get("size_gb") or [""])[0]
                self._send_json(check_pc_ward(
                    model_name=(qs.get("model") or [""])[0],
                    model_size_gb=float(sz_s) if sz_s else None,
                    n_ctx=int((qs.get("n_ctx") or ["4096"])[0] or 4096),
                    kv_quant=(qs.get("kv_quant") or ["fp16"])[0],
                    mmproj_size_gb=float((qs.get("mmproj_gb") or ["0"])[0] or 0.0),
                    download_bytes=int((qs.get("download_bytes") or ["0"])[0] or 0),
                ))
            elif path == "/health":
                self._send_json({"ok": True, "module": "SpecPulse", "version": SPECPULSE_VERSION, "mode": "standalone"})
            else:
                self._send_json({"ok": False, "error": f"Unknown path: {path}"}, code=404)

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            clen = int(self.headers.get("Content-Length") or "0")
            raw_body = self.rfile.read(min(clen, 65536)) if clen > 0 else b""
            if path == "/api/specpulse/benchmark/start":
                self._send_json(_hw.start_benchmark(temp_dir=bench_tmp))
            elif path == "/api/specpulse/ward":
                p = json.loads(raw_body.decode("utf-8")) if raw_body else {}
                self._send_json(check_pc_ward(
                    model_name=str(p.get("model") or ""),
                    model_size_gb=(float(p["size_gb"]) if p.get("size_gb") is not None else None),
                    n_ctx=int(p.get("n_ctx") or 4096),
                    kv_quant=str(p.get("kv_quant") or "fp16"),
                    mmproj_size_gb=float(p.get("mmproj_gb") or 0.0),
                    download_bytes=int(p.get("download_bytes") or 0),
                    force_override=bool(p.get("force_override", False)),
                ))
            else:
                self._send_json({"ok": False, "error": f"Unknown POST path: {path}"}, code=404)

    srv = ThreadingHTTPServer((host, int(port)), _SpecPulseHandler)
    url = f"http://{host}:{srv.server_address[1]}/specpulse"
    print(f"[SPECPULSE v{SPECPULSE_VERSION}] Standalone Hardware Monitor online at {url} (Ctrl+C to stop)", flush=True)
    if open_browser:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    import argparse
    _ap = argparse.ArgumentParser(description=f"SpecPulse v{SPECPULSE_VERSION} Standalone Hardware Monitor")
    _ap.add_argument("--host", default="127.0.0.1")
    _ap.add_argument("--port", type=int, default=8090)
    _ap.add_argument("--open", action="store_true", help="Open browser automatically")
    _ap.add_argument("--self-test", action="store_true", help="Verify standalone SpecPulse module & exit")
    _ns = _ap.parse_args()
    if _ns.self_test:
        assert "<svg" in SPECPULSE_V2_HTML and SPECPULSE_VERSION == "2.0.0"
        _w = check_pc_ward(model_size_gb=4.9)
        assert _w["ok"] and "pc_ward" in _w and "disk" in _w
        print(f"SPECPULSE_STANDALONE_SELFTEST_OK (v{SPECPULSE_VERSION})")
    else:
        run_standalone_specpulse(host=_ns.host, port=_ns.port, open_browser=_ns.open)

"""
avs/model_gallery.py — AetherVault Studio v10.1.3 "Hugging Face Everything Box"
Curated multi-ecosystem LLM, Image (Diffusers + Single-File .safetensors + LoRA),
and Music/Audio catalogs + live Hugging Face Hub search & local media scanner.
100% Python Standard Library (zero mandatory third-party deps).
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 1. CURATED OPEN-SOURCE LLM ECOSYSTEMS (GGUF via llama.cpp)
# ---------------------------------------------------------------------------
CURATED_LLM_MODELS: List[Dict[str, Any]] = [
    # --- NVIDIA Nemotron Ecosystem (Tools, Agentic & Edge) ---
    {
        "ecosystem": "⚡ NVIDIA Nemotron (Tools & Agents)",
        "family": "nemotron_bolt",
        "specialty": "tools",
        "name": "⚡ NVIDIA Nemotron-3.5-Bolt-E4B (~4-6GB — Tools & ArVOS Winner)",
        "repo": "nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB",
        "file": "Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf",
        "license": "OpenMDW-1.1 / Apache-2.0 (NVIDIA Gemma-4-E4B Post-Train)",
    },
    {
        "ecosystem": "⚡ NVIDIA Nemotron (Tools & Agents)",
        "family": "nemotron_bolt",
        "specialty": "edge_tools",
        "name": "⚡ NVIDIA Nemotron-3.5-Bolt-E2B (~2GB — Ultra-Fast Edge Agent)",
        "repo": "nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-2GB",
        "file": "Nemotron-3.5-Bolt-E2B-Q4_K_M.gguf",
        "license": "OpenMDW-1.1 / Apache-2.0 (NVIDIA Gemma-4-E2B Post-Train)",
    },
    {
        "ecosystem": "⚡ NVIDIA Nemotron (Tools & Agents)",
        "family": "nemotron_reasoning",
        "specialty": "moe_agent",
        "name": "⚡ NVIDIA Nemotron-3.5-Lightning-30B-A3B MoE (~18GB — 3B Active Speedster)",
        "repo": "unsloth/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF",
        "file": "NVIDIA-Nemotron-3.5-Lightning-30B-A3B-UD-Q4_K_XL.gguf",
        "license": "OpenMDW-1.1 (NVIDIA Nemotron 3.5 MoE)",
    },
    {
        "ecosystem": "⚡ NVIDIA Nemotron (Tools & Agents)",
        "family": "nemotron_reasoning",
        "specialty": "reasoning",
        "name": "⚡ Llama-3.1-Nemotron-Nano-8B-v1 (~4.9GB — Toggleable Reasoning Agent)",
        "repo": "bartowski/nvidia_Llama-3.1-Nemotron-Nano-8B-v1-GGUF",
        "file": "nvidia_Llama-3.1-Nemotron-Nano-8B-v1-Q4_K_M.gguf",
        "license": "NVIDIA Open Model License",
    },

    # --- Google Gemma 4 Ecosystem (Multimodal, General & Uncensored RP) ---
    {
        "ecosystem": "💎 Google Gemma 4 (Chat, Vision & RP)",
        "family": "gemma4",
        "specialty": "general",
        "name": "⭐ Gemma-4-E4B-it Unsloth GGUF (~5.0GB — DEFAULT Everyday Companion)",
        "repo": "unsloth/gemma-4-E4B-it-GGUF",
        "file": "gemma-4-E4B-it-Q4_K_M.gguf",
        "license": "Apache-2.0 (Google DeepMind Gemma 4)",
    },
    {
        "ecosystem": "💎 Google Gemma 4 (Chat, Vision & RP)",
        "family": "gemma4",
        "specialty": "roleplay",
        "name": "🎭 Gemma-4-E4B Uncensored (HauhauCS Q4_K_P — Roleplay & Lore)",
        "repo": "HauhauCS/Gemma-4-E4B-Uncensored-HauhauCS-Aggressive",
        "file": "Gemma-4-E4B-Uncensored-HauhauCS-Aggressive-Q4_K_P.gguf",
        "license": "Apache-2.0 (Community Abliterated Gemma 4 E4B)",
    },
    {
        "ecosystem": "💎 Google Gemma 4 (Chat, Vision & RP)",
        "family": "gemma4",
        "specialty": "edge",
        "name": "💎 Gemma-4-E2B-it QAT Unsloth GGUF (~3.0GB — Fast Edge / Audio+Vision)",
        "repo": "unsloth/gemma-4-E2B-it-qat-GGUF",
        "file": "gemma-4-E2B-it-qat-Q4_K_M.gguf",
        "license": "Apache-2.0 (Google DeepMind Gemma 4 QAT)",
    },
    {
        "ecosystem": "💎 Google Gemma 4 (Chat, Vision & RP)",
        "family": "gemma4",
        "specialty": "general_qat",
        "name": "💎 Gemma-4-E4B-it QAT Unsloth GGUF (~5.0GB — Near-Lossless QAT)",
        "repo": "unsloth/gemma-4-E4B-it-qat-GGUF",
        "file": "gemma-4-E4B-it-qat-Q4_K_M.gguf",
        "license": "Apache-2.0 (Google DeepMind Gemma 4 QAT)",
    },
    {
        "ecosystem": "💎 Google Gemma 4 (Chat, Vision & RP)",
        "family": "gemma4",
        "specialty": "mid_rig",
        "name": "💎 Gemma-4-12B-it QAT Unsloth GGUF (~7.5GB — 12GB VRAM Powerhouse)",
        "repo": "unsloth/gemma-4-12B-it-qat-GGUF",
        "file": "gemma-4-12B-it-qat-Q4_K_M.gguf",
        "license": "Apache-2.0 (Google DeepMind Gemma 4 QAT)",
    },
    {
        "ecosystem": "💎 Google Gemma 4 (Chat, Vision & RP)",
        "family": "gemma4",
        "specialty": "moe",
        "name": "💎 Gemma-4-26B-A4B-it MoE QAT (~15.5GB — 4B Active Speed, 26B Brain)",
        "repo": "unsloth/gemma-4-26B-A4B-it-qat-GGUF",
        "file": "gemma-4-26B-A4B-it-qat-Q4_K_M.gguf",
        "license": "Apache-2.0 (Google DeepMind Gemma 4 MoE)",
    },
    {
        "ecosystem": "💎 Google Gemma 4 (Chat, Vision & RP)",
        "family": "gemma4",
        "specialty": "workstation",
        "name": "💎 Gemma-4-31B-it QAT Unsloth GGUF (~19GB — Dense Flagship 256K Ctx)",
        "repo": "unsloth/gemma-4-31B-it-qat-GGUF",
        "file": "gemma-4-31B-it-qat-Q4_K_M.gguf",
        "license": "Apache-2.0 (Google DeepMind Gemma 4)",
    },

    # --- Alibaba Qwen 3.5 / 2.5-Coder Ecosystem ---
    {
        "ecosystem": "🐉 Alibaba Qwen 3.5 & Coder",
        "family": "qwen35",
        "specialty": "multimodal",
        "name": "🐉 Qwen3.5-9B Unsloth Dynamic (~5.6GB — Unified VLM, 201 Languages)",
        "repo": "unsloth/Qwen3.5-9B-GGUF",
        "file": "Qwen3.5-9B-UD-Q4_K_XL.gguf",
        "license": "Apache-2.0 (Alibaba Qwen 3.5)",
    },
    {
        "ecosystem": "🐉 Alibaba Qwen 3.5 & Coder",
        "family": "qwen35",
        "specialty": "compact",
        "name": "🐉 Qwen3.5-4B Unsloth GGUF (~2.7GB — Fast Multilingual & Tools)",
        "repo": "unsloth/Qwen3.5-4B-GGUF",
        "file": "Qwen3.5-4B-Q4_K_M.gguf",
        "license": "Apache-2.0 (Alibaba Qwen 3.5)",
    },
    {
        "ecosystem": "🐉 Alibaba Qwen 3.5 & Coder",
        "family": "qwen35",
        "specialty": "moe",
        "name": "🐉 Qwen3.5-35B-A3B MoE (~20GB — 3B Active Workstation MoE)",
        "repo": "unsloth/Qwen3.5-35B-A3B-GGUF",
        "file": "Qwen3.5-35B-A3B-UD-Q4_K_XL.gguf",
        "license": "Apache-2.0 (Alibaba Qwen 3.5 MoE)",
    },
    {
        "ecosystem": "🐉 Alibaba Qwen 3.5 & Coder",
        "family": "code_model",
        "specialty": "coding",
        "name": "💻 Qwen2.5-Coder-7B-Instruct (~4.7GB — SOTA Local Python/JS/PS1)",
        "repo": "bartowski/Qwen2.5-Coder-7B-Instruct-GGUF",
        "file": "Qwen2.5-Coder-7B-Instruct-Q4_K_M.gguf",
        "license": "Apache-2.0 (Alibaba Qwen Coder)",
    },
    {
        "ecosystem": "🐉 Alibaba Qwen 3.5 & Coder",
        "family": "code_model",
        "specialty": "coding_light",
        "name": "💻 Qwen2.5-Coder-3B-Instruct (~2.1GB — Lightweight Scripting)",
        "repo": "bartowski/Qwen2.5-Coder-3B-Instruct-GGUF",
        "file": "Qwen2.5-Coder-3B-Instruct-Q4_K_M.gguf",
        "license": "Qwen Research (Alibaba Qwen Coder)",
    },
    {
        "ecosystem": "🐉 Alibaba Qwen 3.5 & Coder",
        "family": "compact_general",
        "specialty": "legacy_laptop",
        "name": "💻 Qwen2.5-1.5B-Instruct (~1.1GB — 2015 Laptop / CPU-Safe)",
        "repo": "bartowski/Qwen2.5-1.5B-Instruct-GGUF",
        "file": "Qwen2.5-1.5B-Instruct-Q4_K_M.gguf",
        "license": "Apache-2.0 (Alibaba Qwen)",
    },

    # --- DeepSeek Reasoning & Coding Ecosystem ---
    {
        "ecosystem": "🐋 DeepSeek (Reasoning & Coding)",
        "family": "reasoning_model",
        "specialty": "legacy_reasoning",
        "name": "🐋 DeepSeek-R1-Distill-Qwen-1.5B Uncensored (~1.1GB — Tiny Thinker)",
        "repo": "mradermacher/DeepSeek-R1-Distill-Qwen-1.5B-uncensored-GGUF",
        "file": "DeepSeek-R1-Distill-Qwen-1.5B-uncensored.Q4_K_M.gguf",
        "license": "MIT / DeepSeek-R1 Distill",
    },
    {
        "ecosystem": "🐋 DeepSeek (Reasoning & Coding)",
        "family": "reasoning_model",
        "specialty": "reasoning",
        "name": "🐋 DeepSeek-R1-Distill-Qwen-7B Uncensored (~4.7GB — Deep Reasoning)",
        "repo": "mradermacher/DeepSeek-R1-Distill-Qwen-7B-uncensored-GGUF",
        "file": "DeepSeek-R1-Distill-Qwen-7B-uncensored.Q4_K_M.gguf",
        "license": "MIT / DeepSeek-R1 Distill",
    },
    {
        "ecosystem": "🐋 DeepSeek (Reasoning & Coding)",
        "family": "reasoning_model",
        "specialty": "heavy_reasoning",
        "name": "🐋 DeepSeek-R1-Distill-Qwen-14B Abliterated v2 (~9.0GB — Heavy Thinker)",
        "repo": "QuantFactory/DeepSeek-R1-Distill-Qwen-14B-abliterated-v2-GGUF",
        "file": "DeepSeek-R1-Distill-Qwen-14B-abliterated-v2.Q4_K_M.gguf",
        "license": "MIT / DeepSeek-R1 14B Abliterated",
    },
    {
        "ecosystem": "🐋 DeepSeek (Reasoning & Coding)",
        "family": "code_model",
        "specialty": "coding_moe",
        "name": "💻 DeepSeek-Coder-V2-Lite-Instruct (~8.9GB — MoE Software Architect)",
        "repo": "bartowski/DeepSeek-Coder-V2-Lite-Instruct-GGUF",
        "file": "DeepSeek-Coder-V2-Lite-Instruct-Q4_K_M.gguf",
        "license": "MIT / DeepSeek License",
    },

    # --- Mistral AI Ecosystem (Instruct, Devstral & Hybrid MoE) ---
    {
        "ecosystem": "🌪️ Mistral AI (Instruct & Devstral)",
        "family": "expressive_chat",
        "specialty": "classic",
        "name": "🌪️ Mistral-7B-Instruct-v0.3 (~4.4GB — Classic Creative & Fast)",
        "repo": "bartowski/Mistral-7B-Instruct-v0.3-GGUF",
        "file": "Mistral-7B-Instruct-v0.3-Q4_K_M.gguf",
        "license": "Apache-2.0 (Mistral AI)",
    },
    {
        "ecosystem": "🌪️ Mistral AI (Instruct & Devstral)",
        "family": "code_model",
        "specialty": "coding_agent",
        "name": "💻 Devstral-Small-2505 (~14GB — Agentic SWE Coding Specialist)",
        "repo": "unsloth/Devstral-Small-2505-GGUF",
        "file": "Devstral-Small-2505-Q4_K_M.gguf",
        "license": "Apache-2.0 (Mistral AI Devstral)",
    },
    {
        "ecosystem": "🌪️ Mistral AI (Instruct & Devstral)",
        "family": "mistral_hybrid",
        "specialty": "workstation_moe",
        "name": "🌪️ Mistral-Small-4-119B-A6B MoE (~54GB+ — 6.5B Active High-RAM Rig)",
        "repo": "unsloth/Mistral-Small-4-119B-2603-GGUF",
        "file": "Mistral-Small-4-119B-2603-UD-Q3_K_M.gguf",
        "license": "Apache-2.0 (Mistral AI)",
    },

    # --- Meta Llama & Community RP Ecosystem ---
    {
        "ecosystem": "🦙 Meta Llama & Community RP",
        "family": "compact_general",
        "specialty": "fast_chat",
        "name": "🦙 Llama-3.2-3B-Instruct (~2.0GB — Snappy Chat & Tools)",
        "repo": "bartowski/Llama-3.2-3B-Instruct-GGUF",
        "file": "Llama-3.2-3B-Instruct-Q4_K_M.gguf",
        "license": "Llama 3.2 Community License (Meta)",
    },
    {
        "ecosystem": "🦙 Meta Llama & Community RP",
        "family": "expressive_chat",
        "specialty": "roleplay",
        "name": "🐬 Dolphin-3.0-Llama-3.1-8B Uncensored (~4.9GB — Unfiltered RP & Tools)",
        "repo": "bartowski/Dolphin3.0-Llama3.1-8B-GGUF",
        "file": "Dolphin3.0-Llama3.1-8B-Q4_K_M.gguf",
        "license": "Llama 3.1 Community / Cognitive Computations",
    },
    {
        "ecosystem": "🦙 Meta Llama & Community RP",
        "family": "expressive_chat",
        "specialty": "roleplay_agent",
        "name": "🦉 Hermes-3-Llama-3.1-8B (~4.9GB — Roleplay & Agentic Function Calling)",
        "repo": "NousResearch/Hermes-3-Llama-3.1-8B-GGUF",
        "file": "Hermes-3-Llama-3.1-8B.Q4_K_M.gguf",
        "license": "Llama 3.1 Community (Nous Research)",
    },
]

# ---------------------------------------------------------------------------
# 2. CURATED GENERIC IMAGE & MUSIC SPECIALIST LIBRARIES (NO NICHE/NSFW DEFAULTS;
#    ENGINE UNIVERSALLY SUPPORTS ANY DROP-IN SD1.5/SDXL/FLUX .SAFETENSORS + LORA!)
# ---------------------------------------------------------------------------
CURATED_SPECIALIST_MODELS: List[Dict[str, Any]] = [
    # --- Image Generation (Diffusers + Universal SDXL/Flux/SD3.5/Z-Image) ---
    {
        "type": "image",
        "ecosystem": "🎨 Image Gen — Fast / Low VRAM (4-8GB)",
        "arch": "sd15",
        "name": "🎨 Segmind Tiny-SD (~1.6GB — Ultra-Light Local Diffusers)",
        "repo": "segmind/tiny-sd",
        "license": "Apache-2.0",
    },
    {
        "type": "image",
        "ecosystem": "🎨 Image Gen — Fast / Low VRAM (4-8GB)",
        "arch": "sd15_turbo",
        "name": "🎨 StabilityAI SD-Turbo (~2.5GB — 1-Step Instant Render)",
        "repo": "stabilityai/sd-turbo",
        "license": "Stability AI Community",
    },
    {
        "type": "image",
        "ecosystem": "🎨 Image Gen — Fast / Low VRAM (4-8GB)",
        "arch": "sdxl_turbo",
        "name": "🎨 StabilityAI SDXL-Turbo (~6.5GB — 1-4 Step Sharp SDXL)",
        "repo": "stabilityai/sdxl-turbo",
        "license": "Stability AI Community",
    },
    {
        "type": "image",
        "ecosystem": "🎨 Image Gen — Modern Open-Weight (8-16GB+)",
        "arch": "sdxl",
        "name": "🎨 Stable Diffusion XL Base 1.0 (~6.9GB — Universal Checkpoint + LoRA Base)",
        "repo": "stabilityai/stable-diffusion-xl-base-1.0",
        "license": "CreativeML Open RAIL++-M",
    },
    {
        "type": "image",
        "ecosystem": "🎨 Image Gen — Modern Open-Weight (8-16GB+)",
        "arch": "sd35",
        "name": "🎨 Stable Diffusion 3.5 Medium (~8GB VRAM — All-Purpose + LoRA Ecosystem)",
        "repo": "stabilityai/stable-diffusion-3.5-medium",
        "license": "Stability AI Community",
    },
    {
        "type": "image",
        "ecosystem": "🎨 Image Gen — Modern Open-Weight (8-16GB+)",
        "arch": "z_image",
        "name": "🎨 Alibaba Z-Image Turbo (6B Apache-2.0 — 8-Step Photoreal & Text)",
        "repo": "Tongyi-MAI/Z-Image-Turbo",
        "license": "Apache-2.0 (Tongyi MAI)",
    },
    {
        "type": "image",
        "ecosystem": "🎨 Image Gen — Modern Open-Weight (8-16GB+)",
        "arch": "flux",
        "name": "🎨 Black Forest Labs FLUX.1-schnell (Apache-2.0 — 4-Step High Detail)",
        "repo": "black-forest-labs/FLUX.1-schnell",
        "license": "Apache-2.0 (Black Forest Labs)",
    },

    # --- Music & Audio Generation ("Suno at Home") ---
    {
        "type": "music",
        "ecosystem": "🎵 Music & Audio Gen (Suno-Class Open Source)",
        "arch": "ace_step",
        "name": "🎵 ACE-Step 1.5 (MIT, <4GB VRAM — Full 48kHz Songs + Lyrics in Seconds!)",
        "repo": "ACE-Music/Ace-Step1.5",
        "license": "MIT (ACE-Music — Commercial Ready)",
    },
    {
        "type": "music",
        "ecosystem": "🎵 Music & Audio Gen (Suno-Class Open Source)",
        "arch": "ace_step",
        "name": "🎵 ACE-Step v1 3.5B (Apache-2.0, ~8GB VRAM — Diffusion Full Tracks)",
        "repo": "ACE-Step/ACE-Step-v1-3.5B",
        "license": "Apache-2.0 (ACE-Step)",
    },
    {
        "type": "music",
        "ecosystem": "🎵 Music & Audio Gen (Suno-Class Open Source)",
        "arch": "musicgen",
        "name": "🎵 Meta MusicGen-Small (~1.2GB — Fast Local Instrumental Loops)",
        "repo": "facebook/musicgen-small",
        "license": "CC-BY-NC-4.0 (Meta AudioCraft)",
    },
    {
        "type": "music",
        "ecosystem": "🎵 Music & Audio Gen (Suno-Class Open Source)",
        "arch": "musicgen",
        "name": "🎵 Meta MusicGen-Stereo-Large (~3.3GB — High-Fidelity Stereo Backing)",
        "repo": "facebook/musicgen-stereo-large",
        "license": "CC-BY-NC-4.0 (Meta AudioCraft)",
    },
    {
        "type": "music",
        "ecosystem": "🎵 Music & Audio Gen (Suno-Class Open Source)",
        "arch": "stable_audio",
        "name": "🎵 Stable Audio Open 1.0 (~4.8GB — 47s SFX, Stems & Soundscapes)",
        "repo": "stabilityai/stable-audio-open-1.0",
        "license": "Stability AI Community",
    },
    {
        "type": "music",
        "ecosystem": "🎵 Music & Audio Gen (Suno-Class Open Source)",
        "arch": "yue",
        "name": "🎵 YuE-s1-7B Vocal Songwriter (Apache-2.0, 16GB VRAM — 3-4 Min Songs)",
        "repo": "m-a-p/YuE-s1-7B-anneal-en-cot",
        "license": "Apache-2.0 (Multimodal Art Projection)",
    },
    {
        "type": "music",
        "ecosystem": "🎵 Music & Audio Gen (Suno-Class Open Source)",
        "arch": "bark",
        "name": "🎵 Suno Bark-Small (~1.5GB — Expressive Audio, Speech & SFX)",
        "repo": "suno/bark-small",
        "license": "MIT (Suno AI)",
    },
]


def scan_installed_media_models(base_dir: Path) -> Dict[str, Any]:
    """
    Scans local model folders for:
      - models/image/: BOTH Diffusers repo directories (model_index.json) AND
        single-file checkpoints (*.safetensors, *.ckpt — SD1.5, SDXL, Pony, Illustrious, Flux, etc.)
      - models/loras/: ANY drop-in *.safetensors / *.pt LoRA adapters
      - models/music/: Installed HF Music/Audio model folders (config.json or model_index.json)
    """
    base = Path(base_dir)
    img_dir = base / "models" / "image"
    lora_dir = base / "models" / "loras"
    mus_dir = base / "models" / "music"

    image_models: List[Dict[str, Any]] = []
    if img_dir.exists():
        for p in sorted(img_dir.iterdir()):
            if p.is_dir() and ((p / "model_index.json").exists() or (p / "config.json").exists()):
                image_models.append({
                    "id": p.name,
                    "name": p.name,
                    "format": "diffusers_dir",
                    "path": str(p),
                    "size_mb": 0.0,
                })
            elif p.is_file() and p.suffix.lower() in (".safetensors", ".ckpt", ".gguf"):
                sz_mb = round(p.stat().st_size / (1024 * 1024), 1)
                arch_guess = "sdxl" if sz_mb >= 4200 else "sd15"
                image_models.append({
                    "id": p.name,
                    "name": p.name,
                    "format": "single_file",
                    "arch_guess": arch_guess,
                    "path": str(p),
                    "size_mb": sz_mb,
                })

    loras: List[Dict[str, Any]] = []
    if lora_dir.exists():
        for p in sorted(lora_dir.rglob("*")):
            if p.is_file() and p.suffix.lower() in (".safetensors", ".pt", ".bin"):
                loras.append({
                    "id": p.relative_to(lora_dir).as_posix(),
                    "name": p.stem,
                    "path": str(p),
                    "size_mb": round(p.stat().st_size / (1024 * 1024), 1),
                })

    music_models: List[Dict[str, Any]] = []
    if mus_dir.exists():
        for p in sorted(mus_dir.iterdir()):
            if p.is_dir() and ((p / "config.json").exists() or (p / "model_index.json").exists() or any(p.glob("*.safetensors"))):
                low = p.name.lower()
                arch = (
                    "ace_step" if "ace" in low
                    else ("stable_audio" if "stable-audio" in low or "stable_audio" in low
                          else ("yue" if "yue" in low
                                else ("bark" if "bark" in low else "musicgen")))
                )
                music_models.append({
                    "id": p.name,
                    "name": p.name,
                    "arch": arch,
                    "path": str(p),
                })

    catalog_items: List[Dict[str, Any]] = []
    cat_p = base / "models" / "catalog.json"
    if cat_p.is_file():
        try:
            raw_cat = json.loads(cat_p.read_text(encoding="utf-8"))
            cval = raw_cat.get("catalog") if isinstance(raw_cat, dict) else {}
            if isinstance(cval, dict):
                catalog_items = [dict(v) for v in cval.values() if isinstance(v, dict)]
            elif isinstance(cval, list):
                catalog_items = [dict(v) for v in cval if isinstance(v, dict)]
        except Exception:
            catalog_items = []
    return {
        "image_models": image_models,
        "loras": loras,
        "music_models": music_models,
        "catalog": catalog_items,
        "counts": {
            "image": len(image_models),
            "loras": len(loras),
            "music": len(music_models),
            "catalog": len(catalog_items),
        },
    }


def search_huggingface_hub(
    query: str = "",
    category: str = "all",
    limit: int = 20,
    offline_mode: bool = False,
    user_agent: str = "AetherVaultStudio/10.1.3",
) -> Dict[str, Any]:
    """Live Hugging Face Hub Gallery search across GGUF LLMs, Text-to-Image, LoRAs, and Music/Audio."""
    if offline_mode:
        return {"ok": False, "error": "Offline Mode is ON — disable Offline Mode to browse Hugging Face Hub.", "models": []}

    cat = str(category or "all").strip().lower()
    lim = max(1, min(40, int(limit or 20)))
    params: Dict[str, str] = {
        "sort": "downloads",
        "direction": "-1",
        "limit": str(lim),
    }
    q_clean = str(query or "").strip()
    if q_clean:
        params["search"] = q_clean
    if cat in ("llm", "gguf"):
        params["filter"] = "gguf"
    elif cat == "image":
        params["pipeline_tag"] = "text-to-image"
    elif cat == "lora":
        params["filter"] = "lora"
        if not q_clean:
            params["search"] = "sdxl lora"
    elif cat in ("music", "audio"):
        params["pipeline_tag"] = "text-to-audio"
    elif cat == "voice":
        params["pipeline_tag"] = "text-to-speech"

    url = "https://huggingface.co/api/models?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": user_agent, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = json.loads(resp.read().decode("utf-8", errors="replace"))
        models: List[Dict[str, Any]] = []
        for item in (raw if isinstance(raw, list) else []):
            rid = str(item.get("id") or item.get("modelId") or "").strip()
            if not rid:
                continue
            tags = [str(t) for t in (item.get("tags") or [])[:12]]
            ptag = str(item.get("pipeline_tag") or "")
            lic = ""
            for t in tags:
                if t.startswith("license:"):
                    lic = t.split(":", 1)[1]
                    break
            inferred_type = (
                "lora" if ("lora" in tags or cat == "lora")
                else ("image" if (ptag == "text-to-image" or "diffusers" in tags)
                      else ("music" if ptag == "text-to-audio"
                            else ("voice" if ptag == "text-to-speech" else "llm")))
            )
            models.append({
                "repo": rid,
                "pipeline_tag": ptag,
                "type": inferred_type,
                "downloads": int(item.get("downloads") or 0),
                "likes": int(item.get("likes") or 0),
                "license": lic or "check model card",
                "tags": tags[:6],
            })
        return {"ok": True, "category": cat, "query": q_clean, "models": models}
    except Exception as exc:
        return {"ok": False, "error": str(exc), "models": []}


def run_self_test() -> str:
    ecos = {m["ecosystem"] for m in CURATED_LLM_MODELS}
    assert len(CURATED_LLM_MODELS) >= 24 and len(ecos) >= 5, f"Expected >=24 LLMs across >=5 ecosystems, got {len(CURATED_LLM_MODELS)}/{len(ecos)}"
    img_cnt = sum(1 for m in CURATED_SPECIALIST_MODELS if m["type"] == "image")
    mus_cnt = sum(1 for m in CURATED_SPECIALIST_MODELS if m["type"] == "music")
    assert img_cnt >= 6 and mus_cnt >= 6, (img_cnt, mus_cnt)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        b = Path(td)
        (b / "models" / "image").mkdir(parents=True)
        (b / "models" / "loras").mkdir(parents=True)
        (b / "models" / "music" / "Ace-Step1.5").mkdir(parents=True)
        (b / "models" / "image" / "custom_checkpoint.safetensors").write_bytes(b"0" * 1024)
        (b / "models" / "loras" / "painterly_v1.safetensors").write_bytes(b"0" * 512)
        (b / "models" / "music" / "Ace-Step1.5" / "config.json").write_text("{}", encoding="utf-8")
        inv = scan_installed_media_models(b)
        assert inv["counts"]["image"] == 1 and inv["counts"]["loras"] == 1 and inv["counts"]["music"] == 1
    assert search_huggingface_hub("gemma", "llm", offline_mode=True)["ok"] is False
    return "MODEL_GALLERY_SELFTEST_OK"

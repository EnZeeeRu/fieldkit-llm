"""Model-agnostic behavioral polisher & universal multi-ecosystem ArVOS adapter (v10.1.3 Ether)."""
import re


def normalize_model_output(
    text: str,
    ai_name: str = "Aether",
    user_name: str = "Creator",
    is_assistant_mode: bool = True,
) -> str:
    """
    Cleans output from ANY local GGUF or cloud model (Gemma 4, Nemotron 3.5, Qwen 3/3.5,
    Llama 3/4, Mistral/Devstral, DeepSeek R1, Hermes, Dolphin, Gemini, Groq, OpenRouter, etc.)
    without stripping roleplay/creative voice in roleplay mode, while keeping assistant/tool mode crisp.
    """
    s = (text or "").strip()
    if not s:
        return ""

    # Strip internal reasoning tags across ALL modern ecosystems (Gemma 4 channel thoughts, Qwen3/DeepSeek <think>, Nemotron)
    s = re.sub(r"<\|channel>thought[\s\S]*?<channel\|>", "", s, flags=re.IGNORECASE)
    s = re.sub(r"<\|think\|>[\s\S]*?<\|/think\|>", "", s, flags=re.IGNORECASE)
    s = re.sub(r"<\|thought\|>[\s\S]*?<\|/thought\|>", "", s, flags=re.IGNORECASE)
    s = re.sub(r"<think>[\s\S]*?</think>", "", s, flags=re.IGNORECASE)
    if "<think>" in s and "</think>" not in s:
        s = s.split("<think>", 1)[0]
    s = re.sub(r"<end_of_turn>|<start_of_turn>.*|<\|im_end\|>|<\|im_start\|>.*|<\|eot_id\|>|<\|end\|>", "", s, flags=re.IGNORECASE | re.DOTALL)
    s = re.sub(rf"(?im)^\s*(?:{re.escape(ai_name)}|assistant|model)\s*:\s*", "", s)
    s = re.sub(rf"(?im)\n+(?:{re.escape(user_name)}|user|human|model|assistant)\s*:\s*$", "", s)

    # Protect fenced code blocks so prose normalization never mangles code or math inside ```...```
    code_blocks = []
    def _stash_code(m):
        idx = len(code_blocks)
        code_blocks.append(m.group(0))
        return f"\x00AVS_CODE_BLK_{idx}\x00"

    s = re.sub(r"```[\s\S]*?```", _stash_code, s)

    filler_patterns = [
        r"(?im)^(?:certainly!?|sure thing!?|of course!?|here is what i found:?)\s*",
        r"(?im)\b(?:let me know if you need anything else|how can i assist you today|as an ai(?: language model)?)[.!?]*\b",
    ]
    for fp in filler_patterns:
        s = re.sub(fp, "", s)

    if is_assistant_mode:
        # Strip roleplay emotes like *waves* or *smiles warmly* without harming **bold** or math (a * b * c)
        s = re.sub(r"(?<![A-Za-z0-9_*])\*(?!\*|\s)[^*\n]{1,80}(?<!\s)\*(?![A-Za-z0-9_*])", "", s)

    for idx, blk in enumerate(code_blocks):
        s = s.replace(f"\x00AVS_CODE_BLK_{idx}\x00", blk)

    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    if len(s) >= 2 and s.startswith("\"") and s.endswith("\"") and s.count("\"") == 2:
        s = s[1:-1].strip()
    return s


def classify_model_family(model_or_provider: str) -> str:
    """Identifies the model/provider ecosystem for universal ArVOS tuning across any open-source model."""
    low = (model_or_provider or "").lower()
    if any(k in low for k in ("bolt-e4b", "bolt-e2b", "nemotron-3.5-bolt", "nemotron_3.5_bolt", "nemotron-bolt")):
        return "nemotron_bolt"
    if "nemotron" in low:
        return "nemotron_reasoning"
    if "gemma-4" in low or "gemma4" in low or "gemma_4" in low:
        return "gemma4"
    if any(k in low for k in ("qwen3.5", "qwen-3.5", "qwen3-", "qwen-3-")):
        return "qwen35"
    if any(k in low for k in ("deepseek", "qwq", "r1-distill", "-r1-")):
        return "reasoning_model"
    if any(k in low for k in ("coder", "codestral", "devstral", "starcoder")):
        return "code_model"
    if any(k in low for k in ("mistral-small-4", "magistral", "mistral-small-3")):
        return "mistral_hybrid"
    if any(k in low for k in ("dolphin", "hermes", "mistral", "rp", "roleplay", "cydonia", "lumimaid", "wayfarer")):
        return "expressive_chat"
    if any(k in low for k in ("gemma", "qwen", "llama", "phi-", "smollm")):
        return "compact_general"
    if any(k in low for k in ("gemini", "groq", "openrouter", "openai", "claude", "anthropic")):
        return "cloud_endpoint"
    return "general"


def provider_profile_hints(model_or_provider: str, workspace_mode: str = "assistant") -> dict:
    """Returns adaptive sampling, template & ArVOS style hints across ANY model ecosystem and mode."""
    family = classify_model_family(model_or_provider)
    is_rp = (workspace_mode or "").strip().lower() in ("roleplay", "rp", "worldbuilder")
    if family == "nemotron_bolt":
        return {"temperature": 1.0, "top_p": 0.95, "top_k": 64, "family": family, "style": "nemotron_bolt_agent", "arvos_hint": "Emit concise ```workbench calls against toolbox.* directly."}
    if family == "gemma4":
        return {"temperature": 1.0, "top_p": 0.95, "top_k": 64, "family": family, "style": "gemma4_multimodal", "arvos_hint": "Keep turns clean; strip prior thoughts."}
    if family == "nemotron_reasoning":
        return {"temperature": 0.65, "top_p": 0.95, "top_k": 40, "family": family, "style": "nemotron_reasoning", "arvos_hint": "Reason concisely before calling toolbox.*."}
    if family == "qwen35":
        return {"temperature": 0.70 if not is_rp else 0.85, "top_p": 0.92, "top_k": 40, "family": family, "style": "qwen35_unified", "arvos_hint": "Use native Qwen tool/workbench blocks cleanly."}
    if family == "reasoning_model":
        return {"temperature": 0.60, "top_p": 0.92, "top_k": 40, "family": family, "style": "careful_reasoning", "arvos_hint": "Keep <think> brief and emit direct final output."}
    if family == "code_model":
        return {"temperature": 0.38, "top_p": 0.90, "top_k": 40, "family": family, "style": "precise_technical", "arvos_hint": "Prefer exact Python ```workbench scripts."}
    if family == "mistral_hybrid":
        return {"temperature": 0.55 if not is_rp else 0.82, "top_p": 0.95, "top_k": 50, "family": family, "style": "mistral_hybrid", "arvos_hint": "Direct structured tool execution."}
    if is_rp or family == "expressive_chat":
        return {"temperature": 0.85, "top_p": 0.95, "top_k": 64, "family": family, "style": "expressive_narrative", "arvos_hint": "Preserve rich narrative voice; invoke toolbox.media.* if asked for art or music."}
    if family == "cloud_endpoint":
        return {"temperature": 0.68, "top_p": 0.93, "top_k": 64, "family": family, "style": "fast_grounded", "arvos_hint": "Direct concise answers and tool orchestration."}
    return {"temperature": 0.72, "top_p": 0.94, "top_k": 50, "family": family, "style": "balanced_general", "arvos_hint": "Call toolbox.help('<branch>') if unsure of args."}

// AUTO-GENERATED from fieldkit/schemas/rpc_contracts.json — DO NOT EDIT MANUALLY.
// Regenerate via: python -m fieldkit.rpc_contracts generate
(function () {
  'use strict';
  const CONTRACTS = {
  "schema_version": "1.0.0",
  "rpc_endpoint": "/workbench/rpc",
  "errors": {
    "ERR_MODEL_NOT_LOADED": {
      "code": "ERR-01",
      "title": "No Local GGUF Brain Loaded",
      "message": "Hold up—my local GGUF model isn't loaded into memory yet.",
      "fix": "Pick a downloaded .gguf model from the 'Local GGUF Model' dropdown on the right sidebar (or download one from the preset bag)."
    },
    "ERR_MODEL_LOADING": {
      "code": "ERR-02",
      "title": "Model Currently Loading Into RAM/VRAM",
      "message": "Easy there! I'm still pumping the GGUF weights into memory.",
      "fix": "Wait a few seconds for the top status bar to show the model name, then hit Send again."
    },
    "ERR_CONTEXT_OVERFLOW": {
      "code": "ERR-03",
      "title": "Context Window Overflow (Auto-Healed)",
      "message": "The conversation + lore context got too fat for the active context window, so I automatically trimmed the oldest turns and compacted the prompt.",
      "fix": "Auto-healed on the fly. If replies slow down, click '+ New' to start a fresh chat tab."
    },
    "ERR_DELIRIUM_LOOP": {
      "code": "ERR-04",
      "title": "Delirium / Repetition Loop Guard Triggered",
      "message": "Whoa—my local weights started looping on the same phrase, so the Delirium Watchdog stepped in and cut the loop clean.",
      "fix": "Auto-stopped repetition loop. Try rephrasing or switching to Balanced/Reflex mode if the model feels feverish."
    },
    "ERR_USER_STOPPED": {
      "code": "ERR-05",
      "title": "Generation Stopped by User",
      "message": "Brakes slammed! Generation halted right where you hit the Stop button.",
      "fix": "Partial response saved cleanly to chat history."
    },
    "ERR_API_WEB_SEARCH": {
      "code": "ERR-06",
      "title": "Web Search API Hiccup (Fallback Engaged)",
      "message": "DuckDuckGo's primary API threw a rate-limit or network error, so I switched to the HTML scraper fallback.",
      "fix": "Check your internet connection or make sure 'Offline Mode' is unchecked in the right sidebar."
    },
    "ERR_API_SPOTIFY": {
      "code": "ERR-07",
      "title": "Spotify Controller Issue",
      "message": "Spotify Web API couldn't find an active playback device, so I routed the command directly to your Windows Spotify desktop app.",
      "fix": "Make sure the Spotify app is open on your PC (or add your Client ID/Secret in Studio Settings for background control)."
    },
    "ERR_API_IMAGE_GEN": {
      "code": "ERR-08",
      "title": "Image Generator Unreachable",
      "message": "Neither local Stable Diffusion (port 7860) nor the cloud diffusion bridge returned a valid image.",
      "fix": "Start Stable Diffusion WebUI with '--api' for offline rendering, or disable Offline Mode to use the cloud bridge."
    },
    "ERR_OSWORLD_FAILSAFE": {
      "code": "ERR-09",
      "title": "OSWorld Desktop Action Aborted",
      "message": "Desktop automation hit the corner failsafe or couldn't locate the target coordinates/application.",
      "fix": "Keep your mouse away from the top-left screen corner while OSWorld is clicking, and verify 'pyautogui' is installed."
    },
    "ERR_ENGINE_CRASH": {
      "code": "ERR-10",
      "title": "Local Inference Engine Hiccup",
      "message": "The local GGUF engine tripped over a tensor/template error during generation.",
      "fix": "The server caught the crash safely without dying. Inspect the Debug panel on the right sidebar for the exact line."
    },
    "ERR_INDEX_SYNC": {
      "code": "ERR-11",
      "title": "Pseudo-Memory & Boot Index Auto-Healed",
      "message": "A file or chat log had malformed characters during boot indexing, so I skipped the bad block and rebuilt pseudo_memory_index.json cleanly.",
      "fix": "Handled automatically. Check error_audit.log if a specific file needs attention."
    },
    "ERR_FILE_PARSE": {
      "code": "ERR-12",
      "title": "Corrupted PDF / Knowledge File Skipped",
      "message": "One file in /priority_pdfs could not be parsed and was quarantined so the rest of your Knowledge Tree stays online.",
      "fix": "Verify that the PDF/text file is not password-protected or 0 bytes."
    },
    "ERR_VULKAN_LEGACY_APU": {
      "code": "ERR-13",
      "title": "Vulkan GPU Driver Incompatible (Auto-Switched to Safe CPU Mode)",
      "message": "Your GPU/APU driver (e.g. legacy AMD Radeon R5/R7 or older integrated graphics) rejected Vulkan offload, so AetherVault automatically switched to Safe CPU Mode.",
      "fix": "In the Bootstrapper (manager.py), click 'Switch Engine (Vulkan GPU vs Safe CPU)' -> Safe CPU Build, set Governor to 'Laptop 2015 (Fast)', and refer to Section 4 of the Built-In Manual."
    },
    "ERR_HARDWARE_BELOW_SPEC": {
      "code": "ERR-14",
      "title": "Model Too Heavy for Current CPU / RAM Tier",
      "message": "The selected GGUF model is too large for this machine's CPU core count or available RAM, causing slow generation or a load abort.",
      "fix": "Switch to a 1.5B Q4_K_M model (DeepSeek-R1-1.5B or Qwen2.5-1.5B), set Governor to 'Laptop 2015 (Fast)', and open Manual -> Section 6 (Minimum Hardware Specs)."
    },
    "ERR_GAUNTLET_FAIL": {
      "code": "ERR-15",
      "title": "Tool Gauntlet Step Failed",
      "message": "One or more diagnostic checks in the Tool Gauntlet failed.",
      "fix": "Inspect the failed step detail in error_audit.log or the Bugfixing tab."
    },
    "ERR_VERIFY_FAIL": {
      "code": "ERR-16",
      "title": "Core File Integrity Verification Failed",
      "message": "Self-Heal core file verification detected a syntax or schema issue.",
      "fix": "Review the failing file in the Bugfixing tab or restore a Golden Backup."
    },
    "ERR_EXPORT_FAIL": {
      "code": "ERR-17",
      "title": "Workspace Export / Import Failed",
      "message": "Packing or restoring a workspace backup archive encountered an error.",
      "fix": "Check free disk space, file permissions, and verify the archive is not corrupted."
    },
    "ERR_SMOKE_FAIL": {
      "code": "ERR-18",
      "title": "CLI Smoke Suite Failed",
      "message": "tests/smoke.py reported an integrity or checksum failure.",
      "fix": "Run `python tests/smoke.py` in a terminal to see the failing assertion."
    },
    "ERR_WORKBENCH_ERROR": {
      "code": "ERR-19",
      "title": "Python Workbench Execution Error",
      "message": "A Python Workbench snippet or RPC action raised an error or timed out.",
      "fix": "Inspect error_audit.log or `_last_error` in the Workbench namespace."
    },
    "ERR_PLUGIN_ERROR": {
      "code": "ERR-20",
      "title": "Custom Plugin Execution Error",
      "message": "A custom tool or plugin lifecycle hook raised an error.",
      "fix": "Open Toolset Forge to test or inspect the plugin in custom_tools/."
    },
    "ERR_SHIELD_BLOCK": {
      "code": "ERR-21",
      "title": "Script Shield Blocked Risky Script",
      "message": "Script Shield detected CRITICAL-risk patterns and blocked or quarantined the script.",
      "fix": "Review the Script Shield findings before trusting or saving the script."
    },
    "ERR_STRONGBOX_ERROR": {
      "code": "ERR-22",
      "title": "Strongbox Authentication / Vault Error",
      "message": "Strongbox rejected an unlock, recovery, or vault operation.",
      "fix": "Verify your username, password, 2FA TOTP code, or offline recovery code."
    }
  },
  "rpc_methods": {
    "aocc": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "section": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "brain_is_parallel_safe": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "boolean"
    },
    "browser": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "browser": {
          "type": "string",
          "nullable": false
        },
        "private": {
          "type": "boolean",
          "nullable": false
        },
        "search": {
          "type": "string",
          "nullable": false
        },
        "url": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "call_tool": {
      "trust_tier": "safe_auto",
      "timeout_sec": 240,
      "required": [],
      "properties": {
        "args": {
          "type": "object",
          "nullable": true
        },
        "name": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "chat_tree": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "session_id": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "cloud_browse": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [
        "host"
      ],
      "properties": {
        "folder_id": {
          "type": "string",
          "nullable": false
        },
        "host": {
          "type": "string",
          "nullable": false
        },
        "query": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "cloud_delete_drop": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [
        "drop_id"
      ],
      "properties": {
        "drop_id": {
          "type": "string",
          "nullable": false
        },
        "remote": {
          "type": "boolean",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "cloud_drops": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "status": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "array"
    },
    "cloud_hosts": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "array"
    },
    "cloud_pull": {
      "trust_tier": "safe_auto",
      "timeout_sec": 180,
      "required": [],
      "properties": {
        "dest_root": {
          "type": "string",
          "nullable": false
        },
        "host": {
          "type": "string",
          "nullable": false
        },
        "item_id": {
          "type": "string",
          "nullable": false
        },
        "url": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "cloud_roots": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "cloud_share": {
      "trust_tier": "safe_auto",
      "timeout_sec": 180,
      "required": [
        "path"
      ],
      "properties": {
        "expire": {
          "type": "string",
          "nullable": false
        },
        "guest": {
          "type": "boolean",
          "nullable": false
        },
        "host": {
          "type": "string",
          "nullable": false
        },
        "password": {
          "type": "string",
          "nullable": false
        },
        "path": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "coder": {
      "trust_tier": "safe_auto",
      "timeout_sec": 60,
      "required": [],
      "properties": {
        "action": {
          "type": "string",
          "nullable": false
        },
        "content": {
          "type": "string",
          "nullable": false
        },
        "entry": {
          "type": "string",
          "nullable": false
        },
        "files": {
          "type": "object",
          "nullable": true
        },
        "project": {
          "type": "string",
          "nullable": false
        },
        "rel_path": {
          "type": "string",
          "nullable": false
        },
        "test_code": {
          "type": "string",
          "nullable": false
        },
        "timeout": {
          "type": "number",
          "nullable": false
        },
        "zip_name": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "create_mode": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "base_engine": {
          "type": "string",
          "nullable": false
        },
        "enable_lore": {
          "type": "boolean",
          "nullable": false
        },
        "enable_vibe": {
          "type": "boolean",
          "nullable": false
        },
        "enable_workbench": {
          "type": "boolean",
          "nullable": false
        },
        "icon": {
          "type": "string",
          "nullable": false
        },
        "name": {
          "type": "string",
          "nullable": false
        },
        "system_prompt": {
          "type": "string",
          "nullable": false
        },
        "temperature": {
          "type": "number",
          "nullable": false
        },
        "theme_override": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "create_theme": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "colors": {
          "type": "object",
          "nullable": true
        },
        "custom_css": {
          "type": "string",
          "nullable": false
        },
        "icon": {
          "type": "string",
          "nullable": false
        },
        "name": {
          "type": "string",
          "nullable": false
        },
        "tagline": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "create_tool": {
      "trust_tier": "safe_auto",
      "timeout_sec": 60,
      "required": [],
      "properties": {
        "code": {
          "type": "string",
          "nullable": false
        },
        "name": {
          "type": "string",
          "nullable": false
        },
        "test_code": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "crusher_stats": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "docs": {
      "trust_tier": "safe_auto",
      "timeout_sec": 20,
      "required": [
        "topic"
      ],
      "properties": {
        "topic": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "emit_step": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "text": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "boolean"
    },
    "fetch_url": {
      "trust_tier": "safe_auto",
      "timeout_sec": 20,
      "required": [
        "url"
      ],
      "properties": {
        "max_chars": {
          "type": "integer",
          "nullable": false
        },
        "url": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "files": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "query": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "fs_op": {
      "trust_tier": "full_pc",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "action": {
          "type": "string",
          "nullable": false
        },
        "dest": {
          "type": "string",
          "nullable": false
        },
        "path": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "fs_tree": {
      "trust_tier": "safe_auto",
      "timeout_sec": 15,
      "required": [],
      "properties": {
        "depth": {
          "type": "integer",
          "nullable": false
        },
        "path": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "generate_image": {
      "trust_tier": "safe_auto",
      "timeout_sec": 180,
      "required": [],
      "properties": {
        "height": {
          "type": "integer",
          "nullable": false
        },
        "lora": {
          "type": "string",
          "nullable": false
        },
        "model": {
          "type": "string",
          "nullable": false
        },
        "negative_prompt": {
          "type": "string",
          "nullable": false
        },
        "prompt": {
          "type": "string",
          "nullable": false
        },
        "steps": {
          "type": "integer",
          "nullable": false
        },
        "width": {
          "type": "integer",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "generate_music": {
      "trust_tier": "safe_auto",
      "timeout_sec": 180,
      "required": [],
      "properties": {
        "duration": {
          "type": "number",
          "nullable": false
        },
        "lyrics": {
          "type": "string",
          "nullable": false
        },
        "model": {
          "type": "string",
          "nullable": false
        },
        "prompt": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "handoff": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "reason": {
          "type": "string",
          "nullable": false
        },
        "target_mode": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "install_app": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [
        "package"
      ],
      "properties": {
        "dry_run": {
          "type": "boolean",
          "nullable": false
        },
        "elevate": {
          "type": "boolean",
          "nullable": false
        },
        "manager": {
          "type": "string",
          "nullable": false
        },
        "package": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "job_queue_status": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "job_id": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "knowledge": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "action": {
          "type": "string",
          "nullable": false
        },
        "append": {
          "type": "boolean",
          "nullable": false
        },
        "content": {
          "type": "string",
          "nullable": false
        },
        "filename": {
          "type": "string",
          "nullable": false
        },
        "mode": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "llm_complete": {
      "trust_tier": "safe_auto",
      "timeout_sec": 180,
      "required": [],
      "properties": {
        "max_tokens": {
          "type": "integer",
          "nullable": false
        },
        "model_hint": {
          "type": "string",
          "nullable": false
        },
        "prompt": {
          "type": "string",
          "nullable": false
        },
        "role": {
          "type": "string",
          "nullable": false
        },
        "system": {
          "type": "string",
          "nullable": false
        },
        "temperature": {
          "type": "number",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "load_model": {
      "trust_tier": "safe_auto",
      "timeout_sec": 120,
      "required": [],
      "properties": {
        "name": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "lore": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "keywords": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "mcp_call": {
      "trust_tier": "safe_auto",
      "timeout_sec": 60,
      "required": [],
      "properties": {
        "arguments": {
          "type": "object",
          "nullable": true
        },
        "namespaced_tool": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "mcp_status": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "media_models": {
      "trust_tier": "safe_auto",
      "timeout_sec": 10,
      "required": [],
      "properties": {},
      "result_type": "any"
    },
    "memory_delete": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "target": {
          "type": "any",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "memory_edit": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "mem_id": {
          "type": "integer",
          "nullable": false
        },
        "new_category": {
          "type": "string",
          "nullable": true
        },
        "new_fact": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "memory_list": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "array"
    },
    "memory_save": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "category": {
          "type": "string",
          "nullable": false
        },
        "fact": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "models": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "modes": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "any"
    },
    "modpack_export": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "modes": {
          "type": "array",
          "nullable": true
        },
        "name": {
          "type": "string",
          "nullable": false
        },
        "themes": {
          "type": "array",
          "nullable": true
        },
        "tools": {
          "type": "array",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "open_app": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "app": {
          "type": "string",
          "nullable": false
        },
        "arg": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "osworld": {
      "trust_tier": "full_pc",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "action": {
          "type": "string",
          "nullable": false
        },
        "arg": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "pc_info": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "any"
    },
    "pip_install": {
      "trust_tier": "full_pc",
      "timeout_sec": 180,
      "required": [],
      "properties": {
        "pkg": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "pip_list": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "array"
    },
    "plugin_config": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "name": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "profile": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "propose_core_fix": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "find_snippet": {
          "type": "string",
          "nullable": false
        },
        "reason": {
          "type": "string",
          "nullable": false
        },
        "replace_snippet": {
          "type": "string",
          "nullable": false
        },
        "target_file": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "string"
    },
    "read_file": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "path": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "reload_tools": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "any"
    },
    "report_error": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "code": {
          "type": "string",
          "nullable": false
        },
        "detail": {
          "type": "string",
          "nullable": false
        },
        "message": {
          "type": "string",
          "nullable": false
        },
        "source": {
          "type": "string",
          "nullable": false
        },
        "title": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "retrieve_ccr": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "limit": {
          "type": "integer",
          "nullable": false
        },
        "offset": {
          "type": "integer",
          "nullable": false
        },
        "query": {
          "type": "string",
          "nullable": false
        },
        "ref_id": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "run_cmd": {
      "trust_tier": "full_pc",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "command": {
          "type": "string",
          "nullable": false
        },
        "cwd": {
          "type": "string",
          "nullable": false
        },
        "elevate": {
          "type": "boolean",
          "nullable": false
        },
        "shell": {
          "type": "string",
          "nullable": false
        },
        "timeout": {
          "type": "number",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "sandbox_analyze": {
      "trust_tier": "safe_auto",
      "timeout_sec": 60,
      "required": [],
      "properties": {
        "target_or_code": {
          "type": "string",
          "nullable": false
        },
        "timeout": {
          "type": "number",
          "nullable": false
        },
        "virustotal": {
          "type": "boolean",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "sandbox_run": {
      "trust_tier": "safe_auto",
      "timeout_sec": 60,
      "required": [],
      "properties": {
        "code": {
          "type": "string",
          "nullable": false
        },
        "timeout": {
          "type": "number",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "search_app": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [
        "query"
      ],
      "properties": {
        "manager": {
          "type": "string",
          "nullable": false
        },
        "query": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "sessions": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "action": {
          "type": "string",
          "nullable": false
        },
        "query": {
          "type": "string",
          "nullable": false
        },
        "session_id": {
          "type": "string",
          "nullable": false
        },
        "title": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "set_theme": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "colors": {
          "type": "object",
          "nullable": true
        },
        "preset": {
          "type": "string",
          "nullable": true
        },
        "wallpaper_opacity": {
          "type": "number",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "settings": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "shield_scan": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "target_path": {
          "type": "string",
          "nullable": false
        },
        "virustotal": {
          "type": "boolean",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "spotify": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "action": {
          "type": "string",
          "nullable": false
        },
        "query": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "stop_requested": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "boolean"
    },
    "strongbox_lock": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "strongbox_status": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "test_all": {
      "trust_tier": "safe_auto",
      "timeout_sec": 120,
      "required": [],
      "properties": {
        "include_active": {
          "type": "boolean",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "test_step": {
      "trust_tier": "safe_auto",
      "timeout_sec": 60,
      "required": [],
      "properties": {
        "tool_name": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "themes": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "any"
    },
    "toggle": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "setting": {
          "type": "string",
          "nullable": false
        },
        "value": {
          "type": "any",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "toolbox_schema": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "name": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "toolbox_search": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "limit": {
          "type": "integer",
          "nullable": false
        },
        "query": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "transparency": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    },
    "update_identity": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "ai_name": {
          "type": "string",
          "nullable": true
        },
        "append_persona": {
          "type": "string",
          "nullable": true
        },
        "greeting_message": {
          "type": "string",
          "nullable": true
        },
        "persona_prompt": {
          "type": "string",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "update_partner": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "add_milestone": {
          "type": "string",
          "nullable": true
        },
        "add_project": {
          "type": "string",
          "nullable": true
        },
        "add_topic": {
          "type": "string",
          "nullable": true
        },
        "preferred_vibe": {
          "type": "string",
          "nullable": true
        },
        "relationship_stage": {
          "type": "string",
          "nullable": true
        },
        "remove_project": {
          "type": "string",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "update_profile": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "add_fact": {
          "type": "string",
          "nullable": true
        },
        "clear_fields": {
          "type": "array",
          "nullable": true
        },
        "custom_fields": {
          "type": "object",
          "nullable": true
        },
        "latitude": {
          "type": "number",
          "nullable": true
        },
        "location": {
          "type": "string",
          "nullable": true
        },
        "longitude": {
          "type": "number",
          "nullable": true
        },
        "remove_fact": {
          "type": "string",
          "nullable": true
        },
        "user_name": {
          "type": "string",
          "nullable": true
        },
        "zip_code": {
          "type": "string",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "vram_preflight": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "kv_quant": {
          "type": "string",
          "nullable": false
        },
        "model_name": {
          "type": "string",
          "nullable": false
        },
        "n_ctx": {
          "type": "integer",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "weather": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "latitude": {
          "type": "number",
          "nullable": true
        },
        "location": {
          "type": "string",
          "nullable": false
        },
        "longitude": {
          "type": "number",
          "nullable": true
        }
      },
      "result_type": "any"
    },
    "web": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "engine": {
          "type": "string",
          "nullable": false
        },
        "max_results": {
          "type": "integer",
          "nullable": false
        },
        "query": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "workspace_ingest": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "content": {
          "type": "string",
          "nullable": false
        },
        "doc_name": {
          "type": "string",
          "nullable": false
        },
        "workspace_id": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "workspace_query": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "query": {
          "type": "string",
          "nullable": false
        },
        "top_k": {
          "type": "integer",
          "nullable": false
        },
        "workspace_id": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "world_briefing": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "lat": {
          "type": "number",
          "nullable": true
        },
        "layers": {
          "type": "array",
          "nullable": true
        },
        "lon": {
          "type": "number",
          "nullable": true
        },
        "query": {
          "type": "string",
          "nullable": false
        },
        "radius_km": {
          "type": "number",
          "nullable": false
        }
      },
      "result_type": "object"
    },
    "write_file": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {
        "append": {
          "type": "boolean",
          "nullable": false
        },
        "content": {
          "type": "string",
          "nullable": false
        },
        "path": {
          "type": "string",
          "nullable": false
        }
      },
      "result_type": "any"
    },
    "xray": {
      "trust_tier": "safe_auto",
      "timeout_sec": 30,
      "required": [],
      "properties": {},
      "result_type": "object"
    }
  }
};

  function _matchesType(val, expectedType, nullable) {
    if (val === null || val === undefined) return Boolean(nullable || expectedType === 'any' || expectedType === 'null');
    const et = String(expectedType || 'any').toLowerCase();
    if (et === 'any') return true;
    if (et === 'string') return typeof val === 'string';
    if (et === 'boolean') return typeof val === 'boolean';
    if (et === 'integer') return typeof val === 'number' && Number.isInteger(val);
    if (et === 'number') return typeof val === 'number' && !Number.isNaN(val);
    if (et === 'array') return Array.isArray(val);
    if (et === 'object') return typeof val === 'object' && !Array.isArray(val);
    return true;
  }

  function validateAvsRpcRequest(action, args) {
    const act = String(action || '').trim().toLowerCase();
    const spec = CONTRACTS.rpc_methods[act];
    const errs = [];
    if (!spec) return { ok: false, errors: ['Unknown RPC action: ' + act] };
    const obj = (args === null || args === undefined) ? {} : args;
    if (typeof obj !== 'object' || Array.isArray(obj)) {
      return { ok: false, errors: ['RPC args must be a plain object'] };
    }
    const props = spec.properties || {};
    const req = spec.required || [];
    for (let i = 0; i < req.length; i += 1) {
      const rk = req[i];
      if (!(rk in obj) || obj[rk] === null || obj[rk] === undefined) {
        errs.push('Missing required parameter: ' + rk);
      }
    }
    const keys = Object.keys(obj);
    for (let i = 0; i < keys.length; i += 1) {
      const k = keys[i];
      if (!(k in props)) {
        errs.push('Undocumented parameter: ' + k);
        continue;
      }
      const pdef = props[k];
      if (obj[k] !== null && obj[k] !== undefined && !_matchesType(obj[k], pdef.type, pdef.nullable)) {
        errs.push('Parameter ' + k + ' expected ' + pdef.type);
      }
    }
    return { ok: errs.length === 0, errors: errs };
  }

  function validateAvsRpcResponse(action, resp) {
    const act = String(action || '').trim().toLowerCase();
    const spec = CONTRACTS.rpc_methods[act];
    const errs = [];
    if (!resp || typeof resp !== 'object' || Array.isArray(resp)) {
      return { ok: false, errors: ['RPC response must be an object'] };
    }
    if (typeof resp.ok !== 'boolean') errs.push('Response missing boolean ok field');
    if (resp.ok === true && spec) {
      if (!('result' in resp)) errs.push('Response missing result field');
      else if (!_matchesType(resp.result, spec.result_type, true)) {
        errs.push('Response result expected ' + spec.result_type);
      }
    }
    return { ok: errs.length === 0, errors: errs };
  }

  function getAvsErrorMeta(codeOrKey) {
    const q = String(codeOrKey || '').trim();
    if (!q) return null;
    if (CONTRACTS.errors[q]) return CONTRACTS.errors[q];
    const vals = Object.values(CONTRACTS.errors);
    for (let i = 0; i < vals.length; i += 1) {
      if (vals[i] && vals[i].code === q) return vals[i];
    }
    return null;
  }

  window.AVS_RPC_CONTRACTS = Object.freeze(CONTRACTS);
  window.AVS_ERROR_CODES = Object.freeze(CONTRACTS.errors);
  window.validateAvsRpcRequest = validateAvsRpcRequest;
  window.validateAvsRpcResponse = validateAvsRpcResponse;
  window.getAvsErrorMeta = getAvsErrorMeta;
})();

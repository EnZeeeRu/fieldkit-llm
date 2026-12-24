# The Fieldkit LLM Manifesto

**Fieldkit LLM** is an open-source, offline-first local AI workbench built for the open-source community. Its mission is simple: bring capable, competitive local LLM workflows to everyday users without cloud lock-in, corporate surveillance, or enterprise-grade hardware requirements.

This document serves as the permanent set of directives for maintaining, extending, and contributing to the repository. Whether you are the original creator or a future contributor joining the project, these rules are non-negotiable.

---

## Core Directives

### 1. Offline-First, Always
Fieldkit LLM must function completely without an internet connection.
* No mandatory logins, accounts, license checks, or cloud dependencies.
* Every core feature—model execution, interface rendering, local tooling, and configuration—must work in an air-gapped environment.
* Network features (such as optional model downloads or external bridges) must always be strictly opt-in and never required to boot or use the application.

### 2. Zero Data Gathering & Zero Telemetry
We do not collect user data. Period.
* No analytics, no crash-report phone-homes, no usage metrics, and no hidden tracking pixels or third-party scripts.
* Prompts, conversations, local files, and hardware stats stay on the user's machine.
* If a user wants to share a bug report or log, they do it manually and intentionally.

### 3. Self-Contained & Portable
Fieldkit LLM is designed to move with you.
* The application should run cleanly from a single directory or portable drive without scattering hidden files across the host operating system or polluting system registries.
* Configuration, local databases, and user presets should remain easy to back up, copy, or migrate by simply moving a folder.

### 4. Built for Real-World Hardware (Mid-Tier & Mid-Low PCs)
Local AI shouldn't be gated behind $3,000 flagship GPUs.
* Fieldkit LLM is engineered to feel fast, responsive, and competitive on **mid-tier and mid-low-tier PCs**—machines with modest VRAM, aging CPUs, and everyday RAM limits.
* Keep the application footprint lean. Avoid bloated frameworks, unnecessary background processes, or heavy UI animations that steal memory and compute away from the actual LLM.
* **Be honest about limits:** We optimize aggressively for mid-tier and mid-low hardware, but we do not make false promises about running modern LLMs on ultra-low-tier or obsolete hardware. Performance transparency matters more than hype.

### 5. Hackable & Moddable by Design
Users own their tools.
* Keep configuration files human-readable (JSON, YAML, TOML, or plain text) rather than locked behind opaque binary formats.
* Design features to be modular—whether through clean plugin hooks, MCP bridges, or swappable backends—so power users can extend, theme, or rewire the workbench to fit their own workflow.
* Never obfuscate code or intentionally make customization difficult.

### 6. Open Source for the Community
Fieldkit LLM is built in the open, for the open-source community.
* No bait-and-switch paywalls, no "open-core" traps that lock basic functionality behind a subscription.
* Documentation should be clear, honest, and welcoming to both seasoned developers and self-taught tinkerers.

### 7. Strict Retrocompatibility Across Builds
Upgrades must never orphan older user workspaces, archives, or workflows.
* **Preserve legacy data & paths:** Older Fieldkit LLM and AetherVault Studio folders, SQLite schemas, `memory_vault/` backups, PersonaCore files, custom assets, and exported bundles must import and boot cleanly with automatic path/schema migration.
* **Never silently drop working features:** Before removing or refactoring any route, UI panel, model list, or helper, verify cross-module callers and provide a compatibility alias or migration path.
* **Wire as one system, not islands:** Every module, router, and UI view must route through shared contracts and live status hooks—never ship isolated duplicate implementations that drift out of sync.

---

## Engineering & Contributor Rules

If you are writing code, submitting pull requests, or joining the project as a maintainer, follow these ground rules:

1. **Respect Working Internals:** Do not rename legacy internal files, modules, or stable variable names purely for cosmetic consistency if it risks breaking imports or existing workflows. Keep branding at the surface layer; refactor internals only when there is a clear technical payoff.
2. **Own the Code You Ship:** Using AI assistants to speed up development is fine, but blind copy-pasting is not. Every contributor is responsible for understanding, testing, and debugging the code they commit.
3. **Keep Dependencies Lean:** Before adding a new library or package, ask if it is genuinely necessary. Every external dependency adds bloat, maintenance risk, and potential breakage for offline/portable builds.
4. **Function Over Flash:** The UI should be clean, high-contrast, and utilitarian. Prioritize readability, clear hardware telemetry, and responsive layouts over decorative gimmicks.
5. **Test on Constrained Setups:** Do not assume every user has unlimited RAM, a fast internet connection, or a fresh OS install. Test changes offline and keep resource usage in check.
6. **Verify Cross-Module Wiring & Migrations:** Whenever touching a route, DB table, JS helper, or asset path, test both fresh boots and upgrades from older builds so no caller silently breaks into an island.

---

*Fieldkit LLM — Pack it, boot it, own it.*


---

## v12.0.0 — Relay Clean Break Record

In **Fieldkit LLM v12.0.0 — Relay**, internal packages (`avs/` -> `fieldkit/`, `MYOF/avs/` -> `MYOF/fieldkit/`), headers (`X-Fieldkit-Token`), env vars (`FIELDKIT_*`), static UI mounts (`/fk_ui/`), tickets (`FK-TKT-*`), assets (`fieldkit_logo.svg`, `Fieldkit_LLM_Manual.pdf`, `deploy/fieldkit.service`), and native encrypted backups (`.fkvault`) completed the clean transition out of legacy AetherVault/AVS internals (`avs/legacy_compat.py` retired). 100% backward-compatible import support for legacy `.avsvault`, `.avspack.zip`, `strongbox.avs`, and `aether_violet` -> `obsidian_violet` configs remains permanently preserved inside the Importer & Theme Loader.

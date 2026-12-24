// AUTO-GENERATED from fieldkit/schemas/rpc_contracts.json — DO NOT EDIT MANUALLY.
// Regenerate via: python -m fieldkit.rpc_contracts generate

export const AVS_RPC_SCHEMA_VERSION = "1.0.0" as const;

export type AvsErrorCode = "ERR-01" | "ERR-02" | "ERR-03" | "ERR-04" | "ERR-05" | "ERR-06" | "ERR-07" | "ERR-08" | "ERR-09" | "ERR-10" | "ERR-11" | "ERR-12" | "ERR-13" | "ERR-14" | "ERR-15" | "ERR-16" | "ERR-17" | "ERR-18" | "ERR-19" | "ERR-20" | "ERR-21" | "ERR-22";
export type AvsErrorKey = "ERR_MODEL_NOT_LOADED" | "ERR_MODEL_LOADING" | "ERR_CONTEXT_OVERFLOW" | "ERR_DELIRIUM_LOOP" | "ERR_USER_STOPPED" | "ERR_API_WEB_SEARCH" | "ERR_API_SPOTIFY" | "ERR_API_IMAGE_GEN" | "ERR_OSWORLD_FAILSAFE" | "ERR_ENGINE_CRASH" | "ERR_INDEX_SYNC" | "ERR_FILE_PARSE" | "ERR_VULKAN_LEGACY_APU" | "ERR_HARDWARE_BELOW_SPEC" | "ERR_GAUNTLET_FAIL" | "ERR_VERIFY_FAIL" | "ERR_EXPORT_FAIL" | "ERR_SMOKE_FAIL" | "ERR_WORKBENCH_ERROR" | "ERR_PLUGIN_ERROR" | "ERR_SHIELD_BLOCK" | "ERR_STRONGBOX_ERROR";

export interface AvsErrorCard {
  code: AvsErrorCode | string;
  title: string;
  source: string;
  message: string;
  fix: string;
  detail: string;
  correlation_id: string;
  timestamp: string;
  ts: string;
}

export type AvsRpcAction = "aocc" | "brain_is_parallel_safe" | "browser" | "call_tool" | "chat_tree" | "cloud_browse" | "cloud_delete_drop" | "cloud_drops" | "cloud_hosts" | "cloud_pull" | "cloud_roots" | "cloud_share" | "coder" | "create_mode" | "create_theme" | "create_tool" | "crusher_stats" | "docs" | "emit_step" | "fetch_url" | "files" | "fs_op" | "fs_tree" | "generate_image" | "generate_music" | "handoff" | "install_app" | "job_queue_status" | "knowledge" | "llm_complete" | "load_model" | "lore" | "mcp_call" | "mcp_status" | "media_models" | "memory_delete" | "memory_edit" | "memory_list" | "memory_save" | "models" | "modes" | "modpack_export" | "open_app" | "osworld" | "pc_info" | "pip_install" | "pip_list" | "plugin_config" | "profile" | "propose_core_fix" | "read_file" | "reload_tools" | "report_error" | "retrieve_ccr" | "run_cmd" | "sandbox_analyze" | "sandbox_run" | "search_app" | "sessions" | "set_theme" | "settings" | "shield_scan" | "spotify" | "stop_requested" | "strongbox_lock" | "strongbox_status" | "test_all" | "test_step" | "themes" | "toggle" | "toolbox_schema" | "toolbox_search" | "transparency" | "update_identity" | "update_partner" | "update_profile" | "vram_preflight" | "weather" | "web" | "workspace_ingest" | "workspace_query" | "world_briefing" | "write_file" | "xray";

export interface RpcAoccArgs {
  section?: string;
}
export interface RpcAoccResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcBrainIsParallelSafeArgs {
}
export interface RpcBrainIsParallelSafeResponse {
  ok: boolean;
  result?: boolean;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcBrowserArgs {
  browser?: string;
  private?: boolean;
  search?: string;
  url?: string;
}
export interface RpcBrowserResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCallToolArgs {
  args?: Record<string, unknown> | null;
  name?: string;
}
export interface RpcCallToolResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcChatTreeArgs {
  session_id?: string;
}
export interface RpcChatTreeResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCloudBrowseArgs {
  folder_id?: string;
  host: string;
  query?: string;
}
export interface RpcCloudBrowseResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCloudDeleteDropArgs {
  drop_id: string;
  remote?: boolean;
}
export interface RpcCloudDeleteDropResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCloudDropsArgs {
  status?: string;
}
export interface RpcCloudDropsResponse {
  ok: boolean;
  result?: unknown[];
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCloudHostsArgs {
}
export interface RpcCloudHostsResponse {
  ok: boolean;
  result?: unknown[];
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCloudPullArgs {
  dest_root?: string;
  host?: string;
  item_id?: string;
  url?: string;
}
export interface RpcCloudPullResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCloudRootsArgs {
}
export interface RpcCloudRootsResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCloudShareArgs {
  expire?: string;
  guest?: boolean;
  host?: string;
  password?: string;
  path: string;
}
export interface RpcCloudShareResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCoderArgs {
  action?: string;
  content?: string;
  entry?: string;
  files?: Record<string, unknown> | null;
  project?: string;
  rel_path?: string;
  test_code?: string;
  timeout?: number;
  zip_name?: string;
}
export interface RpcCoderResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCreateModeArgs {
  base_engine?: string;
  enable_lore?: boolean;
  enable_vibe?: boolean;
  enable_workbench?: boolean;
  icon?: string;
  name?: string;
  system_prompt?: string;
  temperature?: number;
  theme_override?: string;
}
export interface RpcCreateModeResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCreateThemeArgs {
  colors?: Record<string, unknown> | null;
  custom_css?: string;
  icon?: string;
  name?: string;
  tagline?: string;
}
export interface RpcCreateThemeResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCreateToolArgs {
  code?: string;
  name?: string;
  test_code?: string;
}
export interface RpcCreateToolResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcCrusherStatsArgs {
}
export interface RpcCrusherStatsResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcDocsArgs {
  topic: string;
}
export interface RpcDocsResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcEmitStepArgs {
  text?: string;
}
export interface RpcEmitStepResponse {
  ok: boolean;
  result?: boolean;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcFetchUrlArgs {
  max_chars?: number;
  url: string;
}
export interface RpcFetchUrlResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcFilesArgs {
  query?: string;
}
export interface RpcFilesResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcFsOpArgs {
  action?: string;
  dest?: string;
  path?: string;
}
export interface RpcFsOpResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcFsTreeArgs {
  depth?: number;
  path?: string;
}
export interface RpcFsTreeResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcGenerateImageArgs {
  height?: number;
  lora?: string;
  model?: string;
  negative_prompt?: string;
  prompt?: string;
  steps?: number;
  width?: number;
}
export interface RpcGenerateImageResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcGenerateMusicArgs {
  duration?: number;
  lyrics?: string;
  model?: string;
  prompt?: string;
}
export interface RpcGenerateMusicResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcHandoffArgs {
  reason?: string;
  target_mode?: string;
}
export interface RpcHandoffResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcInstallAppArgs {
  dry_run?: boolean;
  elevate?: boolean;
  manager?: string;
  package: string;
}
export interface RpcInstallAppResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcJobQueueStatusArgs {
  job_id?: string;
}
export interface RpcJobQueueStatusResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcKnowledgeArgs {
  action?: string;
  append?: boolean;
  content?: string;
  filename?: string;
  mode?: string;
}
export interface RpcKnowledgeResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcLlmCompleteArgs {
  max_tokens?: number;
  model_hint?: string;
  prompt?: string;
  role?: string;
  system?: string;
  temperature?: number;
}
export interface RpcLlmCompleteResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcLoadModelArgs {
  name?: string;
}
export interface RpcLoadModelResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcLoreArgs {
  keywords?: string;
}
export interface RpcLoreResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcMcpCallArgs {
  arguments?: Record<string, unknown> | null;
  namespaced_tool?: string;
}
export interface RpcMcpCallResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcMcpStatusArgs {
}
export interface RpcMcpStatusResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcMediaModelsArgs {
}
export interface RpcMediaModelsResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcMemoryDeleteArgs {
  target?: unknown;
}
export interface RpcMemoryDeleteResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcMemoryEditArgs {
  mem_id?: number;
  new_category?: string | null;
  new_fact?: string;
}
export interface RpcMemoryEditResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcMemoryListArgs {
}
export interface RpcMemoryListResponse {
  ok: boolean;
  result?: unknown[];
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcMemorySaveArgs {
  category?: string;
  fact?: string;
}
export interface RpcMemorySaveResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcModelsArgs {
}
export interface RpcModelsResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcModesArgs {
}
export interface RpcModesResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcModpackExportArgs {
  modes?: unknown[] | null;
  name?: string;
  themes?: unknown[] | null;
  tools?: unknown[] | null;
}
export interface RpcModpackExportResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcOpenAppArgs {
  app?: string;
  arg?: string;
}
export interface RpcOpenAppResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcOsworldArgs {
  action?: string;
  arg?: string;
}
export interface RpcOsworldResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcPcInfoArgs {
}
export interface RpcPcInfoResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcPipInstallArgs {
  pkg?: string;
}
export interface RpcPipInstallResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcPipListArgs {
}
export interface RpcPipListResponse {
  ok: boolean;
  result?: unknown[];
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcPluginConfigArgs {
  name?: string;
}
export interface RpcPluginConfigResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcProfileArgs {
}
export interface RpcProfileResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcProposeCoreFixArgs {
  find_snippet?: string;
  reason?: string;
  replace_snippet?: string;
  target_file?: string;
}
export interface RpcProposeCoreFixResponse {
  ok: boolean;
  result?: string;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcReadFileArgs {
  path?: string;
}
export interface RpcReadFileResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcReloadToolsArgs {
}
export interface RpcReloadToolsResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcReportErrorArgs {
  code?: string;
  detail?: string;
  message?: string;
  source?: string;
  title?: string;
}
export interface RpcReportErrorResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcRetrieveCcrArgs {
  limit?: number;
  offset?: number;
  query?: string;
  ref_id?: string;
}
export interface RpcRetrieveCcrResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcRunCmdArgs {
  command?: string;
  cwd?: string;
  elevate?: boolean;
  shell?: string;
  timeout?: number;
}
export interface RpcRunCmdResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcSandboxAnalyzeArgs {
  target_or_code?: string;
  timeout?: number;
  virustotal?: boolean;
}
export interface RpcSandboxAnalyzeResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcSandboxRunArgs {
  code?: string;
  timeout?: number;
}
export interface RpcSandboxRunResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcSearchAppArgs {
  manager?: string;
  query: string;
}
export interface RpcSearchAppResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcSessionsArgs {
  action?: string;
  query?: string;
  session_id?: string;
  title?: string;
}
export interface RpcSessionsResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcSetThemeArgs {
  colors?: Record<string, unknown> | null;
  preset?: string | null;
  wallpaper_opacity?: number | null;
}
export interface RpcSetThemeResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcSettingsArgs {
}
export interface RpcSettingsResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcShieldScanArgs {
  target_path?: string;
  virustotal?: boolean;
}
export interface RpcShieldScanResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcSpotifyArgs {
  action?: string;
  query?: string;
}
export interface RpcSpotifyResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcStopRequestedArgs {
}
export interface RpcStopRequestedResponse {
  ok: boolean;
  result?: boolean;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcStrongboxLockArgs {
}
export interface RpcStrongboxLockResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcStrongboxStatusArgs {
}
export interface RpcStrongboxStatusResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcTestAllArgs {
  include_active?: boolean;
}
export interface RpcTestAllResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcTestStepArgs {
  tool_name?: string;
}
export interface RpcTestStepResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcThemesArgs {
}
export interface RpcThemesResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcToggleArgs {
  setting?: string;
  value?: unknown;
}
export interface RpcToggleResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcToolboxSchemaArgs {
  name?: string;
}
export interface RpcToolboxSchemaResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcToolboxSearchArgs {
  limit?: number;
  query?: string;
}
export interface RpcToolboxSearchResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcTransparencyArgs {
}
export interface RpcTransparencyResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcUpdateIdentityArgs {
  ai_name?: string | null;
  append_persona?: string | null;
  greeting_message?: string | null;
  persona_prompt?: string | null;
}
export interface RpcUpdateIdentityResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcUpdatePartnerArgs {
  add_milestone?: string | null;
  add_project?: string | null;
  add_topic?: string | null;
  preferred_vibe?: string | null;
  relationship_stage?: string | null;
  remove_project?: string | null;
}
export interface RpcUpdatePartnerResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcUpdateProfileArgs {
  add_fact?: string | null;
  clear_fields?: unknown[] | null;
  custom_fields?: Record<string, unknown> | null;
  latitude?: number | null;
  location?: string | null;
  longitude?: number | null;
  remove_fact?: string | null;
  user_name?: string | null;
  zip_code?: string | null;
}
export interface RpcUpdateProfileResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcVramPreflightArgs {
  kv_quant?: string;
  model_name?: string;
  n_ctx?: number;
}
export interface RpcVramPreflightResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcWeatherArgs {
  latitude?: number | null;
  location?: string;
  longitude?: number | null;
}
export interface RpcWeatherResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcWebArgs {
  engine?: string;
  max_results?: number;
  query?: string;
}
export interface RpcWebResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcWorkspaceIngestArgs {
  content?: string;
  doc_name?: string;
  workspace_id?: string;
}
export interface RpcWorkspaceIngestResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcWorkspaceQueryArgs {
  query?: string;
  top_k?: number;
  workspace_id?: string;
}
export interface RpcWorkspaceQueryResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcWorldBriefingArgs {
  lat?: number | null;
  layers?: unknown[] | null;
  lon?: number | null;
  query?: string;
  radius_km?: number;
}
export interface RpcWorldBriefingResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcWriteFileArgs {
  append?: boolean;
  content?: string;
  path?: string;
}
export interface RpcWriteFileResponse {
  ok: boolean;
  result?: unknown;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface RpcXrayArgs {
}
export interface RpcXrayResponse {
  ok: boolean;
  result?: Record<string, unknown>;
  error?: string | null;
  data?: unknown;
  contract_errors?: string[];
}

export interface AvsRpcMethodMap {
  "aocc": { args: RpcAoccArgs; response: RpcAoccResponse };
  "brain_is_parallel_safe": { args: RpcBrainIsParallelSafeArgs; response: RpcBrainIsParallelSafeResponse };
  "browser": { args: RpcBrowserArgs; response: RpcBrowserResponse };
  "call_tool": { args: RpcCallToolArgs; response: RpcCallToolResponse };
  "chat_tree": { args: RpcChatTreeArgs; response: RpcChatTreeResponse };
  "cloud_browse": { args: RpcCloudBrowseArgs; response: RpcCloudBrowseResponse };
  "cloud_delete_drop": { args: RpcCloudDeleteDropArgs; response: RpcCloudDeleteDropResponse };
  "cloud_drops": { args: RpcCloudDropsArgs; response: RpcCloudDropsResponse };
  "cloud_hosts": { args: RpcCloudHostsArgs; response: RpcCloudHostsResponse };
  "cloud_pull": { args: RpcCloudPullArgs; response: RpcCloudPullResponse };
  "cloud_roots": { args: RpcCloudRootsArgs; response: RpcCloudRootsResponse };
  "cloud_share": { args: RpcCloudShareArgs; response: RpcCloudShareResponse };
  "coder": { args: RpcCoderArgs; response: RpcCoderResponse };
  "create_mode": { args: RpcCreateModeArgs; response: RpcCreateModeResponse };
  "create_theme": { args: RpcCreateThemeArgs; response: RpcCreateThemeResponse };
  "create_tool": { args: RpcCreateToolArgs; response: RpcCreateToolResponse };
  "crusher_stats": { args: RpcCrusherStatsArgs; response: RpcCrusherStatsResponse };
  "docs": { args: RpcDocsArgs; response: RpcDocsResponse };
  "emit_step": { args: RpcEmitStepArgs; response: RpcEmitStepResponse };
  "fetch_url": { args: RpcFetchUrlArgs; response: RpcFetchUrlResponse };
  "files": { args: RpcFilesArgs; response: RpcFilesResponse };
  "fs_op": { args: RpcFsOpArgs; response: RpcFsOpResponse };
  "fs_tree": { args: RpcFsTreeArgs; response: RpcFsTreeResponse };
  "generate_image": { args: RpcGenerateImageArgs; response: RpcGenerateImageResponse };
  "generate_music": { args: RpcGenerateMusicArgs; response: RpcGenerateMusicResponse };
  "handoff": { args: RpcHandoffArgs; response: RpcHandoffResponse };
  "install_app": { args: RpcInstallAppArgs; response: RpcInstallAppResponse };
  "job_queue_status": { args: RpcJobQueueStatusArgs; response: RpcJobQueueStatusResponse };
  "knowledge": { args: RpcKnowledgeArgs; response: RpcKnowledgeResponse };
  "llm_complete": { args: RpcLlmCompleteArgs; response: RpcLlmCompleteResponse };
  "load_model": { args: RpcLoadModelArgs; response: RpcLoadModelResponse };
  "lore": { args: RpcLoreArgs; response: RpcLoreResponse };
  "mcp_call": { args: RpcMcpCallArgs; response: RpcMcpCallResponse };
  "mcp_status": { args: RpcMcpStatusArgs; response: RpcMcpStatusResponse };
  "media_models": { args: RpcMediaModelsArgs; response: RpcMediaModelsResponse };
  "memory_delete": { args: RpcMemoryDeleteArgs; response: RpcMemoryDeleteResponse };
  "memory_edit": { args: RpcMemoryEditArgs; response: RpcMemoryEditResponse };
  "memory_list": { args: RpcMemoryListArgs; response: RpcMemoryListResponse };
  "memory_save": { args: RpcMemorySaveArgs; response: RpcMemorySaveResponse };
  "models": { args: RpcModelsArgs; response: RpcModelsResponse };
  "modes": { args: RpcModesArgs; response: RpcModesResponse };
  "modpack_export": { args: RpcModpackExportArgs; response: RpcModpackExportResponse };
  "open_app": { args: RpcOpenAppArgs; response: RpcOpenAppResponse };
  "osworld": { args: RpcOsworldArgs; response: RpcOsworldResponse };
  "pc_info": { args: RpcPcInfoArgs; response: RpcPcInfoResponse };
  "pip_install": { args: RpcPipInstallArgs; response: RpcPipInstallResponse };
  "pip_list": { args: RpcPipListArgs; response: RpcPipListResponse };
  "plugin_config": { args: RpcPluginConfigArgs; response: RpcPluginConfigResponse };
  "profile": { args: RpcProfileArgs; response: RpcProfileResponse };
  "propose_core_fix": { args: RpcProposeCoreFixArgs; response: RpcProposeCoreFixResponse };
  "read_file": { args: RpcReadFileArgs; response: RpcReadFileResponse };
  "reload_tools": { args: RpcReloadToolsArgs; response: RpcReloadToolsResponse };
  "report_error": { args: RpcReportErrorArgs; response: RpcReportErrorResponse };
  "retrieve_ccr": { args: RpcRetrieveCcrArgs; response: RpcRetrieveCcrResponse };
  "run_cmd": { args: RpcRunCmdArgs; response: RpcRunCmdResponse };
  "sandbox_analyze": { args: RpcSandboxAnalyzeArgs; response: RpcSandboxAnalyzeResponse };
  "sandbox_run": { args: RpcSandboxRunArgs; response: RpcSandboxRunResponse };
  "search_app": { args: RpcSearchAppArgs; response: RpcSearchAppResponse };
  "sessions": { args: RpcSessionsArgs; response: RpcSessionsResponse };
  "set_theme": { args: RpcSetThemeArgs; response: RpcSetThemeResponse };
  "settings": { args: RpcSettingsArgs; response: RpcSettingsResponse };
  "shield_scan": { args: RpcShieldScanArgs; response: RpcShieldScanResponse };
  "spotify": { args: RpcSpotifyArgs; response: RpcSpotifyResponse };
  "stop_requested": { args: RpcStopRequestedArgs; response: RpcStopRequestedResponse };
  "strongbox_lock": { args: RpcStrongboxLockArgs; response: RpcStrongboxLockResponse };
  "strongbox_status": { args: RpcStrongboxStatusArgs; response: RpcStrongboxStatusResponse };
  "test_all": { args: RpcTestAllArgs; response: RpcTestAllResponse };
  "test_step": { args: RpcTestStepArgs; response: RpcTestStepResponse };
  "themes": { args: RpcThemesArgs; response: RpcThemesResponse };
  "toggle": { args: RpcToggleArgs; response: RpcToggleResponse };
  "toolbox_schema": { args: RpcToolboxSchemaArgs; response: RpcToolboxSchemaResponse };
  "toolbox_search": { args: RpcToolboxSearchArgs; response: RpcToolboxSearchResponse };
  "transparency": { args: RpcTransparencyArgs; response: RpcTransparencyResponse };
  "update_identity": { args: RpcUpdateIdentityArgs; response: RpcUpdateIdentityResponse };
  "update_partner": { args: RpcUpdatePartnerArgs; response: RpcUpdatePartnerResponse };
  "update_profile": { args: RpcUpdateProfileArgs; response: RpcUpdateProfileResponse };
  "vram_preflight": { args: RpcVramPreflightArgs; response: RpcVramPreflightResponse };
  "weather": { args: RpcWeatherArgs; response: RpcWeatherResponse };
  "web": { args: RpcWebArgs; response: RpcWebResponse };
  "workspace_ingest": { args: RpcWorkspaceIngestArgs; response: RpcWorkspaceIngestResponse };
  "workspace_query": { args: RpcWorkspaceQueryArgs; response: RpcWorkspaceQueryResponse };
  "world_briefing": { args: RpcWorldBriefingArgs; response: RpcWorldBriefingResponse };
  "write_file": { args: RpcWriteFileArgs; response: RpcWriteFileResponse };
  "xray": { args: RpcXrayArgs; response: RpcXrayResponse };
}

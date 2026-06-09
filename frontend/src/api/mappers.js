/** Map FastAPI snake_case rows to UI camelCase shapes. */

export function mapWorkspace(row) {
  return {
    id: row.id,
    name: row.name || '',
    mode: row.mode || 'Building',
    folder: row.folder_path || '',
    description: row.description || '',
    priority: row.current_priority || '',
    isActive: Boolean(row.is_active),
  };
}

export function mapApproval(row) {
  const payload = row.exact_payload || {};
  const exec = row.execution_summary || payload.execution_summary || payload.execution_result;
  return {
    id: row.id,
    title: row.title || '',
    actionType: row.action_type || '',
    risk: row.risk_level || 'Medium',
    status: row.status || 'pending',
    reason: row.reason || '',
    target: row.target || '',
    repoPath: payload.repo_path || payload.folder_path || row.target || '',
    launchCommand: payload.launch_command || '',
    cdCommand: payload.cd_command || '',
    prompt: payload.prompt || payload.generated_prompt || '',
    userRequest: payload.user_request || '',
    targetFile: payload.target_file || row.target || '',
    diffPreview: payload.diff_preview || payload.diff_text || '',
    codingTaskId: payload.coding_task_id ?? null,
    patchPlanId: payload.patch_plan_id ?? null,
    executionSummary: typeof exec === 'string' ? exec : exec?.message || '',
    stdout: payload.stdout || payload.terminal_stdout || '',
    stderr: payload.stderr || payload.terminal_stderr || '',
  };
}

export function mapCodingTask(row) {
  const summary = row.result_summary || {};
  return {
    id: row.id,
    title: row.title || '',
    userRequest: row.user_request || '',
    selectedTool: row.selected_tool || '',
    taskType: row.task_type || '',
    status: row.status || 'draft',
    generatedPrompt: row.generated_prompt || '',
    launchCommand: row.launch_command || '',
    routeReason: summary.reason || summary.message || '',
    createdAt: row.created_at,
  };
}

export function mapDraft(row) {
  return {
    id: row.id,
    type: row.draft_type || '',
    platform: row.platform || '',
    title: row.title || '',
    content: row.content || '',
    createdAt: row.created_at,
  };
}

export function mapAuditLog(row) {
  const ok = row.success !== false && row.success !== 0;
  return {
    id: row.id,
    icon: ok ? '✓' : '⚠',
    title: row.action_type || 'Action',
    detail: row.message || '',
    time: row.created_at || '',
    accent: row.approval_id != null,
  };
}

export function mapPatchDraft(row) {
  const stats = row.diff_stats || {};
  return {
    id: row.id,
    targetFile: row.target_file || '',
    reason: row.reason || '',
    risk: row.risk_level || 'Medium',
    status: row.status || 'draft',
    diffText: row.diff_text || '',
    oldPreview: row.old_content_preview || '',
    newPreview: row.new_content_preview || '',
    stats: {
      additions: stats.additions ?? 0,
      deletions: stats.deletions ?? 0,
    },
    approvalId: row.approval_id,
    patchHistoryId: row.patch_history_id,
    workspaceId: row.workspace_id,
  };
}

export function mapTerminalCommand(row) {
  return {
    id: row.id,
    command: row.command || '',
    workingDirectory: row.working_directory || '',
    status: row.status || 'queued',
    output: row.output || '',
    approvalId: row.approval_id,
    workspaceId: row.workspace_id,
    createdAt: row.created_at,
  };
}

export function mapRollbackSnapshot(row) {
  return {
    id: row.id,
    filePath: row.file_path || '',
    fileName: row.file_name || row.file_path?.split('/').pop() || '',
    label: row.label || 'snapshot',
    createdAt: row.created_at,
    patchHistoryId: row.patch_history_id,
    patchDraftId: row.patch_draft_id,
    preview: row.preview || '',
    workspaceId: row.workspace_id,
  };
}

export function mapFileEntry(row) {
  return {
    path: row.path,
    name: row.name,
    type: row.type,
    size: row.size,
    selectable: row.selectable !== false,
  };
}

export function mapPatchPlan(row) {
  return {
    id: row.id,
    title: row.title || '',
    summary: row.summary || '',
    status: row.status || 'draft',
    workspaceId: row.workspace_id,
  };
}

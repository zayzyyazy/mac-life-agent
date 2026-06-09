/**
 * Typed API helpers for patch / terminal / files / rollback workflows.
 */
import { apiDelete, apiGet, apiPost } from './client';

export async function listPatchDrafts(params = {}) {
  const q = new URLSearchParams();
  if (params.workspaceId != null) q.set('workspace_id', params.workspaceId);
  if (params.status) q.set('status', params.status);
  const suffix = q.toString() ? `?${q}` : '';
  return apiGet(`/patch-drafts${suffix}`);
}

export function getPatchDraft(id) {
  return apiGet(`/patch-drafts/${id}`);
}

export function createPatchDraft(payload) {
  return apiPost('/patch-drafts', payload);
}

export function submitPatchDraft(id) {
  return apiPost(`/patch-drafts/${id}/submit`, {});
}

export function deletePatchDraft(id) {
  return apiDelete(`/patch-drafts/${id}`);
}

export function splitPatchPlan(planId) {
  return apiPost(`/patch-plans/${planId}/split`, {});
}

export async function listRollbackSnapshots(workspaceId, limit = 50) {
  const q = new URLSearchParams({ limit: String(limit) });
  if (workspaceId != null) q.set('workspace_id', workspaceId);
  return apiGet(`/rollback/snapshots?${q}`);
}

export function getRollbackSnapshot(id, previewChars = 8000) {
  return apiGet(`/rollback/snapshots/${id}?preview_chars=${previewChars}`);
}

export function requestRollback(snapshotId, workspaceId) {
  const q = workspaceId != null ? `?workspace_id=${workspaceId}` : '';
  return apiPost(`/rollback/snapshots/${snapshotId}/request${q}`, {});
}

export async function listTerminalQueue(params = {}) {
  const q = new URLSearchParams();
  if (params.workspaceId != null) q.set('workspace_id', params.workspaceId);
  if (params.status) q.set('status', params.status);
  const suffix = q.toString() ? `?${q}` : '';
  return apiGet(`/terminal/queue${suffix}`);
}

export function queueTerminalCommand(payload) {
  return apiPost('/terminal/queue', payload);
}

export function requestTerminalApproval(commandId) {
  return apiPost(`/terminal/queue/${commandId}/request-approval`, {});
}

export async function listWorkspaceFiles(workspaceId) {
  return apiGet(`/files?workspace_id=${workspaceId}`);
}

export async function readWorkspaceFile(workspaceId, path) {
  const q = new URLSearchParams({ workspace_id: workspaceId, path });
  return apiGet(`/files/read?${q}`);
}

export function createFileApproval(payload) {
  return apiPost('/files/create-approval', payload);
}

export function editFileApproval(payload) {
  return apiPost('/files/edit-approval', payload);
}

import { MODE_CONFIG } from './modeConfig';

export const WORKSPACE_MODES = [
  'Building',
  'Uni',
  'Work',
  'Research',
  'Social',
  'Communications',
  'Personal',
];

export const MODE_THEMES = Object.fromEntries(
  Object.entries(MODE_CONFIG).map(([k, v]) => [
    k,
    { gradient: v.gradient, glow: v.glow, accent: v.accent },
  ])
);

export const NAV_SECTIONS = [
  { label: 'Mission', pages: ['Dashboard', 'Agent Chat', 'Coding Mission Control'] },
  { label: 'Patches', pages: ['Patch Review', 'Patch Plans', 'Rollback'] },
  { label: 'Control', pages: ['Approval Center', 'Terminal', 'Files'] },
  { label: 'Workspace', pages: ['Workspaces', 'Settings'] },
];

export const workspaces = [
  {
    id: 1,
    name: 'Mac Life Agent',
    mode: 'Building',
    folder: '~/Projects/MacAgent/mac-life-agent',
    description: 'Local-first AI command center with approval-gated automation.',
    priority: 'Ship React frontend + API bridge',
    isActive: true,
  },
  {
    id: 2,
    name: 'Uni — Thesis',
    mode: 'Uni',
    folder: '~/Documents/thesis',
    description: 'Research writing and literature notes.',
    priority: 'Draft chapter 3',
    isActive: false,
  },
  {
    id: 3,
    name: 'Social Lab',
    mode: 'Social',
    folder: '~/Projects/social-lab',
    description: 'Content drafts and scheduling.',
    priority: 'LinkedIn post series',
    isActive: false,
  },
];

export const codingTools = [
  { id: 'cursor', name: 'Cursor', type: 'cursor', status: 'installed', notes: 'UI / refactor workflows' },
  { id: 'claude', name: 'Claude Code', type: 'claude_code', status: 'installed', notes: 'Terminal / debug' },
  { id: 'openai', name: 'OpenAI / Codex', type: 'openai_codex', status: 'configured', notes: 'Planning & review' },
  { id: 'terminal', name: 'Terminal', type: 'terminal', status: 'available', notes: 'Approval-gated shell' },
  { id: 'patch', name: 'Patch Engine', type: 'patch_engine', status: 'available', notes: 'Dry-run diffs' },
];

export const timelineEvents = [
  { id: 1, icon: '🔍', title: 'Repo analyzed', detail: 'Streamlit + Python stack detected', time: '2m ago', accent: false },
  { id: 2, icon: '🧠', title: 'Coding task routed', detail: 'Recommended Cursor for UI work', time: '5m ago', accent: true },
  { id: 3, icon: '📋', title: 'Patch plan created', detail: 'Plan #3 — 2 files', time: '12m ago', accent: true },
  { id: 4, icon: '⏳', title: 'Waiting for approval', detail: 'Open Cursor in repo', time: '15m ago', accent: true },
  { id: 5, icon: '↩', title: 'Rollback snapshot saved', detail: 'hello.py before patch', time: '1h ago', accent: false },
  { id: 6, icon: '💬', title: 'Agent responded', detail: 'Suggested multi-file plan', time: '1h ago', accent: false },
];

export const initialApprovals = [
  {
    id: 101,
    title: 'Open Cursor: Mac Life Agent',
    actionType: 'open_folder_in_cursor',
    risk: 'Medium',
    status: 'pending',
    reason: 'Opens workspace repo in Cursor after you approve.',
    repoPath: '~/Projects/MacAgent/mac-life-agent',
    launchCommand: 'open -a "Cursor" "~/Projects/MacAgent/mac-life-agent"',
    cdCommand: 'cd "~/Projects/MacAgent/mac-life-agent"',
    prompt: 'Improve dashboard layout and wire API bridge…',
    codingTaskId: 1,
    patchPlanId: null,
  },
  {
    id: 102,
    title: 'Create patch plan from coding task',
    actionType: 'create_patch_plan',
    risk: 'Medium',
    status: 'pending',
    reason: 'Generates multi-file plan — no writes until split.',
    userRequest: 'Update app.py shell and add frontend folder',
    codingTaskId: 1,
    patchPlanId: null,
  },
  {
    id: 103,
    title: 'Apply patch: app.py',
    actionType: 'apply_patch',
    risk: 'High',
    status: 'pending',
    reason: 'Single-file apply with snapshot + rollback.',
    targetFile: 'app.py',
    diffPreview: '- st.header("Dashboard")\n+ // React shell routes here',
    codingTaskId: null,
    patchPlanId: null,
  },
];

export const chatMessages = [
  {
    id: 1,
    role: 'user',
    content: 'What should we build next for Mac Life Agent?',
    time: '10:02',
  },
  {
    id: 2,
    role: 'assistant',
    content:
      'I recommend a React frontend that mirrors your approval-safe backend. We can keep Streamlit as reference, add a FastAPI bridge later, and ship a command-center layout with Agent Chat as the hub.',
    time: '10:02',
    model: 'gpt-4o-mini',
    actions: [
      { id: 'a1', title: 'Route coding task', type: 'create_coding_task', risk: 'Low' },
      { id: 'a2', title: 'Create multi-file patch plan', type: 'create_patch_plan', risk: 'Medium' },
    ],
  },
];

export const codingTasks = [
  {
    id: 1,
    title: 'React frontend pivot',
    userRequest: 'Build premium AI OS UI in Vite + React, mock data first',
    selectedTool: 'cursor',
    taskType: 'Feature',
    status: 'awaiting_approval',
    routeReason: 'UI/component work → Cursor',
    generatedPrompt: '# Cursor task\n\n## Repo\n`mac-life-agent/frontend`\n\n## Task\nCreate React + Vite shell…',
    launchCommand: 'open -a "Cursor" "~/Projects/MacAgent/mac-life-agent/frontend"',
    patchPlanId: 3,
    patchPlanStats: { status: 'draft', itemsCount: 2, draftsCount: 0, appliedCount: 0 },
  },
];

export const repoProfile = {
  repoPath: '~/Projects/MacAgent/mac-life-agent',
  stack: 'Python, Streamlit, SQLite',
  packageManager: 'pip',
  runCommand: 'streamlit run app.py',
  testCommand: 'python scripts/verify_patch_engine.py',
  mainFiles: ['app.py', 'db.py', 'frontend/src/App.jsx', 'README.md'],
};

export const patchDrafts = [
  {
    id: 1,
    targetFile: 'app.py',
    status: 'draft',
    reason: 'Comment legacy UI pivot',
    risk: 'Low',
    stats: { additions: 12, deletions: 4 },
    oldPreview: 'def main():\n    sidebar()',
    newPreview: 'def main():\n    render_app_shell()',
  },
  {
    id: 2,
    targetFile: 'frontend/src/App.jsx',
    status: 'submitted',
    reason: 'Initial shell',
    risk: 'Medium',
    stats: { additions: 240, deletions: 0 },
    oldPreview: '',
    newPreview: 'export default function App() {',
  },
];

export const patchPlan = {
  id: 3,
  title: 'Frontend + API bridge prep',
  status: 'draft',
  summary: 'Add frontend folder; document API next steps.',
  items: [
    { targetFile: 'frontend/package.json', risk: 'Low', reason: 'Scaffold Vite app' },
    { targetFile: 'README.md', risk: 'Low', reason: 'Document run commands' },
  ],
  linkedTaskId: 1,
};

export const suggestedPrompts = [
  'What are we building today?',
  'Review my repo and suggest next steps',
  'Plan a multi-file patch',
  'Route a bug fix through Claude Code',
];

export const currentMission =
  'Pivot to React frontend — premium AI OS feel, mock data, preserve Python backend.';

export const terminalQueue = [
  { id: 1, command: 'claude -p "Review frontend/src/App.jsx for API wiring"', status: 'pending' },
  { id: 2, command: 'cd mac-life-agent && python scripts/verify_patch_engine.py', status: 'approved' },
];

export const demoFiles = [
  { path: 'app.py', type: 'file', size: '42 KB' },
  { path: 'db.py', type: 'file', size: '58 KB' },
  { path: 'frontend/src/App.jsx', type: 'file', size: '8 KB' },
  { path: 'api/main.py', type: 'file', size: '3 KB' },
  { path: 'README.md', type: 'file', size: '4 KB' },
  { path: 'data/', type: 'dir', size: '—' },
];

export const rollbackSnapshots = [
  { id: 1, file: 'app.py', reason: 'Before shell pivot patch', createdAt: '1h ago', status: 'available' },
  { id: 2, file: 'frontend/src/App.jsx', reason: 'Before onboarding wiring', createdAt: '2h ago', status: 'available' },
];

export const patchPlansList = [
  {
    id: 3,
    title: 'Frontend + API bridge prep',
    summary: 'Add frontend folder; document API next steps.',
    status: 'draft',
    itemsCount: 2,
    items: [
      { targetFile: 'frontend/package.json', risk: 'Low' },
      { targetFile: 'README.md', risk: 'Low' },
    ],
  },
  {
    id: 4,
    title: 'Uni study plan export',
    summary: 'Outline + flashcard markdown files.',
    status: 'draft',
    itemsCount: 3,
    items: [{ targetFile: 'notes/week3.md', risk: 'Low' }],
  },
];

import {
  Hammer,
  GraduationCap,
  Briefcase,
  Microscope,
  Share2,
  Code2,
  Terminal,
  GitBranch,
  FileText,
  Mail,
  Calendar,
  BookOpen,
  Twitter,
  Linkedin,
} from 'lucide-react';

export const BACKEND_START_COMMAND = `cd mac-life-agent
source .venv/bin/activate
uvicorn api_server:app --host 127.0.0.1 --port 8787 --reload`;

export const PRIMARY_USE_OPTIONS = [
  { id: 'build', label: 'Build apps', mode: 'Building', icon: Hammer },
  { id: 'uni', label: 'University / study', mode: 'Uni', icon: GraduationCap },
  { id: 'work', label: 'Work', mode: 'Work', icon: Briefcase },
  { id: 'research', label: 'Research', mode: 'Research', icon: Microscope },
  { id: 'social', label: 'Social content', mode: 'Social', icon: Share2 },
  { id: 'all', label: 'All-in-one', mode: 'Building', icon: Code2 },
];

export const MODE_CONFIG = {
  Building: {
    icon: Hammer,
    gradient: 'from-violet-500 via-indigo-500 to-cyan-400',
    glow: 'shadow-glow',
    accent: 'violet',
    heroPlaceholder: 'What are we building, shipping, or fixing today?',
    defaultMission: 'Ship my first agent-powered project',
    recommendedNext: 'Route your next coding task through Claude Code or Cursor.',
    dockCapabilities: [
      'Route coding missions to Cursor, Claude Code, or Codex',
      'Create multi-file patch plans with approval gates',
      'Dry-run diffs before any file write',
    ],
    starterPrompts: [
      'Build an MVP from this idea…',
      'Inspect this repo and suggest next steps',
      'Generate a Claude Code prompt for this bug',
      'Create a patch plan for these files',
    ],
    quickActions: [
      { label: 'Route coding task', page: 'Coding Mission Control', icon: Code2 },
      { label: 'Agent Chat mission', page: 'Agent Chat', icon: Hammer },
      { label: 'Create patch plan', page: 'Patch Plans', icon: GitBranch },
      { label: 'Review patches', page: 'Patch Review', icon: FileText },
    ],
    dashboardCards: [
      { title: 'Repo profile', detail: 'Stack, run commands, main files', action: 'Coding Mission Control' },
      { title: 'Active tools', detail: 'Cursor, Claude Code, Patch Engine', action: 'Coding Mission Control' },
      { title: 'Pending patches', detail: 'Drafts awaiting review', action: 'Patch Review' },
      { title: 'Next coding task', detail: 'Route a mission in one click', action: 'Coding Mission Control' },
    ],
    integrations: [
      { id: 'cursor', name: 'Cursor', status: 'connected', capability: 'Open repo via approval', button: 'Open via approval', honesty: 'Approval required' },
      { id: 'claude', name: 'Claude Code', status: 'connected', capability: 'Queue terminal prompts', button: 'Queue prompt', honesty: 'Approval required' },
      { id: 'openai', name: 'OpenAI / Codex', status: 'needs_setup', capability: 'Planning & code review', button: 'Configure in Settings', honesty: 'Setup needed' },
      { id: 'git', name: 'Git', status: 'available', capability: 'Status & diff context', button: 'View in Files', honesty: 'Read-only until wired' },
      { id: 'terminal', name: 'Terminal', status: 'available', capability: 'Approved command queue', button: 'Open Terminal page', honesty: 'Approval required' },
      { id: 'patch', name: 'Patch Engine', status: 'connected', capability: 'Dry-run single-file patches', button: 'Patch Review', honesty: 'Approval required' },
    ],
    demoChatReply: (msg) =>
      `For Building mode: I'll break "${msg.slice(0, 60)}${msg.length > 60 ? '…' : ''}" into a coding task, suggest Cursor or Claude Code, and prepare approval-gated patches. Connect the Python backend for real routing.`,
    suggestedActions: [
      { id: 'ct', title: 'Create coding task', type: 'create_coding_task', risk: 'Low' },
      { id: 'pp', title: 'Create patch plan', type: 'create_patch_plan', risk: 'Medium' },
      { id: 'cur', title: 'Open Cursor (approval)', type: 'open_cursor', risk: 'Medium' },
    ],
  },
  Uni: {
    icon: GraduationCap,
    gradient: 'from-amber-500 via-orange-400 to-yellow-300',
    glow: 'shadow-glow-sm',
    accent: 'amber',
    heroPlaceholder: 'What are we studying, outlining, or revising today?',
    defaultMission: 'Stay on top of coursework and exam prep',
    recommendedNext: 'Add notes, then generate a study plan or flashcards.',
    dockCapabilities: [
      'Summarize lecture notes into study plans',
      'Generate flashcards and essay outlines',
      'Extract deadlines (manual for now)',
    ],
    starterPrompts: [
      'Turn these notes into a study plan',
      'Create flashcards from this topic',
      'Help me outline my essay',
      'Summarize this chapter in 5 bullets',
    ],
    quickActions: [
      { label: 'Summarize notes', page: 'Agent Chat', icon: BookOpen },
      { label: 'Study plan', page: 'Agent Chat', icon: GraduationCap },
      { label: 'Browse files', page: 'Files', icon: FileText },
      { label: 'Flashcards (draft)', page: 'Agent Chat', icon: FileText },
    ],
    dashboardCards: [
      { title: 'Study plan', detail: 'Weekly goals & topics', action: 'Agent Chat' },
      { title: 'Notes inbox', detail: 'Files to summarize', action: 'Files' },
      { title: 'Upcoming deadlines', detail: 'Calendar placeholder', action: 'Agent Chat' },
      { title: 'Flashcards', detail: 'Draft decks from notes', action: 'Agent Chat' },
    ],
    integrations: [
      { id: 'files', name: 'Files', status: 'available', capability: 'Summarize & propose edits', button: 'Open Files', honesty: 'Draft-only' },
      { id: 'notes', name: 'Notes', status: 'connected', capability: 'Study plans & outlines', button: 'Agent Chat', honesty: 'Draft-only' },
      { id: 'calendar', name: 'Calendar', status: 'planned', capability: 'Deadline extraction', button: 'Configure later', honesty: 'Planned' },
      { id: 'pdf', name: 'PDF / Docs', status: 'planned', capability: 'Import readings', button: 'Configure later', honesty: 'Planned' },
    ],
    demoChatReply: (msg) =>
      `Uni mode: I can turn "${msg.slice(0, 50)}…" into a study plan, flashcard set, or essay outline. Everything stays draft-only until you approve. Backend offline — showing demo guidance.`,
    suggestedActions: [
      { id: 'sp', title: 'Generate study plan', type: 'study_plan', risk: 'Low' },
      { id: 'fc', title: 'Create flashcards', type: 'flashcards', risk: 'Low' },
      { id: 'eo', title: 'Draft essay outline', type: 'essay_outline', risk: 'Low' },
    ],
  },
  Work: {
    icon: Briefcase,
    gradient: 'from-emerald-500 via-teal-400 to-cyan-400',
    glow: 'shadow-glow-sm',
    accent: 'emerald',
    heroPlaceholder: 'What meeting, email, or doc needs attention today?',
    defaultMission: 'Stay ahead of meetings and follow-ups',
    recommendedNext: 'Draft a status update or meeting brief from your notes.',
    starterPrompts: [
      'Draft a professional email',
      'Prepare a meeting brief',
      'Summarize this document',
      'Create a task list from these notes',
    ],
    quickActions: [
      { label: 'Draft email', page: 'Agent Chat', icon: Mail },
      { label: 'Meeting prep', page: 'Agent Chat', icon: Calendar },
      { label: 'Summarize doc', page: 'Files', icon: FileText },
      { label: 'Open approvals', page: 'Approval Center', icon: Briefcase },
    ],
    dashboardCards: [
      { title: 'Meeting prep', detail: 'Agenda & talking points', action: 'Agent Chat' },
      { title: 'Email drafts', detail: 'Approval-gated sends', action: 'Agent Chat' },
      { title: 'Open tasks', detail: 'From your workspace goal', action: 'Dashboard' },
      { title: 'Follow-ups', detail: 'Queued reminders (demo)', action: 'Agent Chat' },
    ],
    integrations: [
      { id: 'email', name: 'Email', status: 'available', capability: 'Draft-only emails', button: 'Draft email', honesty: 'Draft-only' },
      { id: 'calendar', name: 'Calendar', status: 'planned', capability: 'Meeting context', button: 'Configure later', honesty: 'Planned' },
      { id: 'docs', name: 'Docs', status: 'available', capability: 'Summarize documents', button: 'Files', honesty: 'Draft-only' },
      { id: 'telegram', name: 'Telegram', status: 'planned', capability: 'Draft messages', button: 'Draft message', honesty: 'Planned' },
    ],
    demoChatReply: (msg) =>
      `Work mode: I'll draft emails and meeting notes around "${msg.slice(0, 50)}…" — nothing sends without approval.`,
    suggestedActions: [
      { id: 'em', title: 'Draft email', type: 'draft_email', risk: 'Low' },
      { id: 'mb', title: 'Meeting brief', type: 'meeting_brief', risk: 'Low' },
      { id: 'sum', title: 'Summarize document', type: 'summarize', risk: 'Low' },
    ],
  },
  Research: {
    icon: Microscope,
    gradient: 'from-teal-500 via-cyan-400 to-emerald-300',
    glow: 'shadow-glow-sm',
    accent: 'teal',
    heroPlaceholder: 'What sources, claims, or questions are we exploring?',
    defaultMission: 'Map sources and open research questions',
    recommendedNext: 'Summarize a source, then build a research map.',
    starterPrompts: [
      'Summarize this source',
      'Build a research map',
      'Extract claims and open questions',
      'Compare two arguments',
    ],
    quickActions: [
      { label: 'Summarize source', page: 'Agent Chat', icon: BookOpen },
      { label: 'Research map', page: 'Agent Chat', icon: Microscope },
      { label: 'Source library', page: 'Files', icon: FileText },
      { label: 'Citations (draft)', page: 'Agent Chat', icon: FileText },
    ],
    dashboardCards: [
      { title: 'Source library', detail: 'PDFs & notes in workspace', action: 'Files' },
      { title: 'Claims', detail: 'Extracted statements', action: 'Agent Chat' },
      { title: 'Open questions', detail: 'Gaps to investigate', action: 'Agent Chat' },
      { title: 'Research map', detail: 'Visual outline (demo)', action: 'Agent Chat' },
    ],
    integrations: [
      { id: 'search', name: 'Browser / search', status: 'planned', capability: 'Gather sources', button: 'Configure later', honesty: 'Planned' },
      { id: 'pdf', name: 'PDFs', status: 'available', capability: 'Summarize readings', button: 'Files', honesty: 'Draft-only' },
      { id: 'notes', name: 'Notes', status: 'connected', capability: 'Literature notes', button: 'Agent Chat', honesty: 'Draft-only' },
      { id: 'zotero', name: 'Zotero', status: 'planned', capability: 'Citations', button: 'Configure later', honesty: 'Planned' },
    ],
    demoChatReply: (msg) =>
      `Research mode: I'll help map sources and claims for "${msg.slice(0, 50)}…". Citations stay draft until backend tools are wired.`,
    suggestedActions: [
      { id: 'sum', title: 'Summarize source', type: 'summarize_source', risk: 'Low' },
      { id: 'map', title: 'Build research map', type: 'research_map', risk: 'Low' },
      { id: 'cl', title: 'Extract claims', type: 'extract_claims', risk: 'Low' },
    ],
  },
  Social: {
    icon: Share2,
    gradient: 'from-pink-500 via-rose-400 to-orange-400',
    glow: 'shadow-glow-sm',
    accent: 'pink',
    heroPlaceholder: 'What are we posting, repurposing, or scheduling today?',
    defaultMission: 'Turn project progress into consistent content',
    recommendedNext: 'Draft 3 posts from your current project progress.',
    starterPrompts: [
      'Turn today\'s progress into posts',
      'Create a 7-day content calendar',
      'Write a launch thread',
      'Draft a LinkedIn post from this update',
    ],
    quickActions: [
      { label: 'Draft LinkedIn', page: 'Agent Chat', icon: Linkedin },
      { label: 'Draft X post', page: 'Agent Chat', icon: Twitter },
      { label: 'Content calendar', page: 'Agent Chat', icon: Calendar },
      { label: 'Content ideas', page: 'Dashboard', icon: Share2 },
    ],
    dashboardCards: [
      { title: 'Content ideas', detail: 'Repurpose project updates', action: 'Agent Chat' },
      { title: 'Drafts', detail: 'Posts awaiting approval', action: 'Approval Center' },
      { title: 'Posting calendar', detail: '7-day plan (demo)', action: 'Agent Chat' },
      { title: 'Brand voice', detail: 'Tone notes in workspace', action: 'Workspaces' },
    ],
    integrations: [
      { id: 'linkedin', name: 'LinkedIn', status: 'available', capability: 'Draft posts', button: 'Create draft', honesty: 'Draft-only' },
      { id: 'x', name: 'X / Twitter', status: 'available', capability: 'Draft posts & threads', button: 'Create draft', honesty: 'Draft-only' },
      { id: 'tiktok', name: 'TikTok / Reels', status: 'planned', capability: 'Script drafts', button: 'Configure later', honesty: 'Planned' },
      { id: 'notes', name: 'Notes', status: 'connected', capability: 'Repurpose ideas', button: 'Agent Chat', honesty: 'Draft-only' },
    ],
    demoChatReply: (msg) =>
      `Social mode: I'll draft posts and calendars from "${msg.slice(0, 50)}…". Nothing publishes automatically — approval required.`,
    suggestedActions: [
      { id: 'li', title: 'Draft LinkedIn post', type: 'social_linkedin', risk: 'Low' },
      { id: 'x', title: 'Draft X post', type: 'social_x', risk: 'Low' },
      { id: 'cal', title: 'Content calendar', type: 'content_calendar', risk: 'Low' },
    ],
  },
  Communications: {
    icon: Mail,
    gradient: 'from-indigo-500 via-violet-400 to-purple-300',
    glow: 'shadow-glow-sm',
    accent: 'indigo',
    heroPlaceholder: 'What message or update should we draft?',
    defaultMission: 'Clear, professional communications',
    recommendedNext: 'Draft messages — sends require approval.',
    starterPrompts: ['Draft an update email', 'Summarize thread', 'Prepare announcement'],
    quickActions: [
      { label: 'Draft message', page: 'Agent Chat', icon: Mail },
      { label: 'Approvals', page: 'Approval Center', icon: Briefcase },
    ],
    dashboardCards: [
      { title: 'Drafts', detail: 'Messages in queue', action: 'Approval Center' },
      { title: 'Templates', detail: 'Reusable tones', action: 'Agent Chat' },
    ],
    integrations: [
      { id: 'email', name: 'Email', status: 'available', capability: 'Draft-only', button: 'Draft email', honesty: 'Draft-only' },
      { id: 'telegram', name: 'Telegram', status: 'planned', capability: 'Draft messages', button: 'Configure later', honesty: 'Planned' },
    ],
    demoChatReply: (msg) => `Communications: drafting around "${msg.slice(0, 40)}…" (demo).`,
    suggestedActions: [{ id: 'd', title: 'Draft message', type: 'draft_message', risk: 'Low' }],
  },
  Personal: {
    icon: BookOpen,
    gradient: 'from-slate-500 via-slate-400 to-slate-300',
    glow: '',
    accent: 'slate',
    heroPlaceholder: 'What personal project or habit are we working on?',
    defaultMission: 'Organize life projects with agent help',
    recommendedNext: 'Start in Agent Chat with a clear goal.',
    starterPrompts: ['Plan my week', 'Break down a personal project', 'Summarize my notes'],
    quickActions: [{ label: 'Agent Chat', page: 'Agent Chat', icon: BookOpen }],
    dashboardCards: [{ title: 'Goals', detail: 'Workspace priority', action: 'Workspaces' }],
    integrations: [{ id: 'notes', name: 'Notes', status: 'available', capability: 'Draft plans', button: 'Agent Chat', honesty: 'Draft-only' }],
    demoChatReply: (msg) => `Personal mode (demo): "${msg.slice(0, 40)}…"`,
    suggestedActions: [{ id: 'p', title: 'Create plan', type: 'plan', risk: 'Low' }],
  },
};

export function getModeConfig(mode) {
  return MODE_CONFIG[mode] || MODE_CONFIG.Building;
}

export const INTEGRATION_ICONS = {
  cursor: Code2,
  claude: Terminal,
  openai: Code2,
  terminal: Terminal,
  patch: GitBranch,
  git: GitBranch,
  files: FileText,
  notes: FileText,
  email: Mail,
  calendar: Calendar,
  linkedin: Linkedin,
  x: Twitter,
  telegram: Mail,
};

import { useState } from 'react';
import { motion } from 'framer-motion';
import { Send, Sparkles, Loader2 } from 'lucide-react';
import GlassCard from '../components/GlassCard';
import ApprovalCard from '../components/ApprovalCard';
import { getModeConfig } from '../data/modeConfig';
import { apiPost } from '../api/client';
import DemoDataBanner from '../components/DemoDataBanner';

function MessageBubble({ msg, themeGradient }) {
  if (msg.role === 'user') {
    return (
      <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} className="flex justify-end">
        <div className={`max-w-[85%] rounded-2xl rounded-br-md bg-gradient-to-br ${themeGradient} border border-white/10 px-4 py-3 text-sm text-slate-100`}>
          {msg.content}
          <p className="mt-1 text-[10px] text-muted text-right">{msg.time}</p>
        </div>
      </motion.div>
    );
  }
  return (
    <motion.div initial={{ opacity: 0, x: -20 }} animate={{ opacity: 1, x: 0 }} className="flex gap-3">
      <div className={`h-9 w-9 shrink-0 rounded-xl bg-gradient-to-br ${themeGradient} shadow-glow-sm`} />
      <div className="min-w-0 flex-1 rounded-2xl rounded-tl-md border border-edge bg-surface px-4 py-3">
        <p className="text-sm leading-relaxed text-slate-200">{msg.content}</p>
        <p className="mt-2 text-[10px] text-muted">
          {msg.model || 'agent'} · {msg.time}
          {msg.demo && ' · demo'}
        </p>
        {msg.actions?.length > 0 && (
          <div className="mt-4 space-y-2">
            <p className="text-[10px] uppercase tracking-wider text-violet-300">Suggested actions</p>
            {msg.actions.map((a) => (
              <button key={a.id} type="button" className="glass-sm w-full p-3 text-left text-sm hover:border-violet-500/40">
                <span className="font-medium text-slate-100">{a.title}</span>
                <span className="ml-2 text-xs text-muted">{a.type}</span>
                <span className={`ml-2 text-xs risk-${a.risk?.toLowerCase()}`}>{a.risk}</span>
              </button>
            ))}
          </div>
        )}
      </div>
    </motion.div>
  );
}

export default function AgentChat({
  approvals,
  onApprove,
  onReject,
  workspace,
  apiOnline,
  isDemoMode,
  defaultMission,
  onNavigate,
  onThinking,
}) {
  const mode = workspace?.mode || 'Building';
  const config = getModeConfig(mode);
  const [input, setInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [sending, setSending] = useState(false);

  const inlineApproval = approvals.find((a) => a.status === 'pending' && a.codingTaskId);

  const send = async () => {
    if (!input.trim() || sending) return;
    const text = input.trim();
    setInput('');
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    setMessages((m) => [...m, { id: Date.now(), role: 'user', content: text, time: now }]);
    setSending(true);
    onThinking?.(true);

    if (apiOnline && workspace?.id) {
      const res = await apiPost(
        '/agent-chat',
        { workspace_id: workspace.id, message: text, chat_history: [] },
        { timeoutMs: 60000 }
      );
      const result = res.ok ? res.data : null;
      if (result?.reply) {
        setMessages((m) => [
          ...m,
          {
            id: Date.now() + 1,
            role: 'assistant',
            content: result.reply,
            time: now,
            model: result.model,
            actions: (result.suggested_actions || []).map((a, i) => ({
              id: `api-${i}`,
              title: a.title || a.type || 'Suggested action',
              type: a.type || 'action',
              risk: a.risk || 'Low',
            })),
          },
        ]);
      } else {
        appendDemoReply(text, now);
      }
    } else {
      appendDemoReply(text, now);
    }

    setSending(false);
    onThinking?.(false);
  };

  const appendDemoReply = (text, now) => {
    setMessages((m) => [
      ...m,
      {
        id: Date.now() + 1,
        role: 'assistant',
        content: config.demoChatReply(text),
        time: now,
        model: `${mode} · demo`,
        demo: true,
        actions: config.suggestedActions,
      },
    ]);
  };

  return (
    <div className="flex min-h-[min(640px,70vh)] flex-col gap-4">
      {isDemoMode && <DemoDataBanner />}
      <GlassCard title="Agent Chat" glow>
        <p className={`text-lg font-medium bg-gradient-to-r ${config.gradient} bg-clip-text text-transparent`}>
          {config.heroPlaceholder}
        </p>
        {defaultMission && (
          <p className="mt-2 text-xs text-muted">Mission: {defaultMission}</p>
        )}
        <div className="mt-3 flex flex-wrap gap-2">
          {config.starterPrompts.map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setInput(p)}
              className="rounded-full border border-edge bg-white/5 px-3 py-1.5 text-xs text-slate-300 transition hover:border-violet-500/40 hover:bg-violet-500/10"
            >
              {p}
            </button>
          ))}
        </div>
      </GlassCard>

      <div className="min-h-[200px] flex-1 space-y-4 overflow-y-auto rounded-2xl border border-edge bg-black/20 p-4">
        {messages.length === 0 && (
          <p className="text-center text-sm text-muted py-8">
            Start here — your agent proposes actions; you approve before anything runs.
          </p>
        )}
        {messages.map((msg) => (
          <MessageBubble key={msg.id} msg={msg} themeGradient={config.gradient} />
        ))}

        {inlineApproval && (
          <div className="mt-4">
            <p className="mb-2 text-xs font-semibold text-violet-300">Inline approval</p>
            <ApprovalCard approval={inlineApproval} onApprove={onApprove} onReject={onReject} compact />
          </div>
        )}
      </div>

      <div className="glass flex items-end gap-2 p-2">
        <Sparkles className="mb-3 ml-1 h-5 w-5 shrink-0 text-violet-400" />
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && send()}
          placeholder={config.heroPlaceholder}
          className="input-field flex-1 border-0 bg-transparent"
        />
        <button type="button" className="btn-primary mb-0.5 flex items-center gap-2" onClick={send} disabled={sending}>
          {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
        </button>
      </div>
      <p className="text-center text-[10px] text-muted">
        Tip: open{' '}
        <button type="button" className="text-violet-400 hover:underline" onClick={() => onNavigate('Coding Mission Control')}>
          Coding Mission Control
        </button>{' '}
        to route dev tasks ·{' '}
        <button type="button" className="text-violet-400 hover:underline" onClick={() => onNavigate('Approval Center')}>
          Approvals
        </button>{' '}
        for execution
      </p>
    </div>
  );
}

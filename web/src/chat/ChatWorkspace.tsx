import { useEffect, useState } from "react";
import { MessageSquarePlus, Send, Sparkles, Trash2 } from "lucide-react";
import { A2UIRenderer } from "../a2ui/A2UIRenderer";
import type { SnapshotDraft } from "../a2ui/types";
import { MarkdownText } from "../components/MarkdownText";
import { SnapshotModal } from "./SnapshotModal";
import { useAguiStream } from "./useAguiStream";

interface Props {
  year: number;
  onChangeYear: (year: number) => void;
  initialPrompt?: string | null;
  onClearInitialPrompt?: () => void;
  onSnapshotPublished: () => void;
}

export function ChatWorkspace({
  year,
  onChangeYear,
  initialPrompt,
  onClearInitialPrompt,
  onSnapshotPublished,
}: Props) {
  const [input, setInput] = useState("");
  const [draft, setDraft] = useState<SnapshotDraft | null>(null);
  const {
    sessionId,
    sessions,
    messages,
    isStreaming,
    agentMode,
    sendMessage,
    startNewSession,
    loadSession,
    deleteSession,
  } = useAguiStream(year);

  const starterPrompts = [
    `What was my ${year} volatility, Sharpe ratio, and max drawdown?`,
    `Plot my FY${year} month-by-month PnL breakdown`,
    `Plot a heatmap of monthly returns by asset class and show correlations`,
  ];

  useEffect(() => {
    if (initialPrompt) {
      sendMessage(initialPrompt);
      onClearInitialPrompt?.();
    }
  }, [initialPrompt, onClearInitialPrompt, sendMessage]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;
    sendMessage(input);
    setInput("");
  };

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-[260px_1fr]">
      <aside className="flex flex-col rounded-xl border border-slate-200 bg-white p-3 shadow-sm lg:max-h-[760px]">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            Chat History
          </h3>
          <button
            type="button"
            disabled={isStreaming}
            onClick={startNewSession}
            className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-2.5 py-1 text-xs font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
          >
            <MessageSquarePlus className="h-3.5 w-3.5" />
            New
          </button>
        </div>

        <div className="flex-1 space-y-1.5 overflow-y-auto">
          {sessions.length === 0 ? (
            <p className="py-6 text-center text-xs text-slate-400">
              No saved sessions yet. Ask a question to start one.
            </p>
          ) : (
            sessions.map((s) => {
              const active = s.session_id === sessionId;
              return (
                <div
                  key={s.session_id}
                  className={`group flex items-start justify-between gap-1.5 rounded-lg border px-2.5 py-2 text-xs transition ${
                    active
                      ? "border-indigo-300 bg-indigo-50 text-indigo-900"
                      : "border-slate-100 bg-slate-50/70 text-slate-700 hover:border-slate-200 hover:bg-slate-100"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => {
                      onChangeYear(s.portfolio_year);
                      loadSession(s.session_id);
                    }}
                    className="flex-1 text-left"
                  >
                    <div className="line-clamp-2 font-medium">{s.title}</div>
                    <div className="mt-0.5 text-[10px] text-slate-400">
                      FY{s.portfolio_year} • {s.message_count} msgs
                    </div>
                  </button>
                  <button
                    type="button"
                    title="Delete session"
                    onClick={() => deleteSession(s.session_id)}
                    className="rounded p-1 text-slate-400 opacity-0 transition hover:bg-rose-50 hover:text-rose-600 group-hover:opacity-100"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              );
            })
          )}
        </div>
      </aside>

      <div className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Portfolio Analyst Chat (Google ADK + AG-UI + A2UI)
            </h2>
            <div className="mt-1 flex items-center gap-2 text-xs text-slate-500">
              <span>Year:</span>
              {[2025, 2026].map((y) => (
                <button
                  key={y}
                  type="button"
                  onClick={() => onChangeYear(y)}
                  className={`rounded px-2 py-0.5 font-medium transition ${
                    year === y
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-100 text-slate-600 hover:text-slate-900"
                  }`}
                >
                  FY{y}
                </button>
              ))}
              <span>
                • Mode: <span className="font-mono text-indigo-600">{agentMode}</span>
              </span>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {starterPrompts.map((q) => (
              <button
                key={q}
                type="button"
                disabled={isStreaming}
                onClick={() => sendMessage(q)}
                className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[11px] text-slate-700 transition hover:border-indigo-400 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50"
              >
                <Sparkles className="h-3 w-3 text-indigo-600" />
                {q}
              </button>
            ))}
          </div>
        </div>

        <div className="min-h-[440px] space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          {messages.length === 0 && (
            <div className="py-16 text-center text-sm text-slate-400">
              Ask a question about your {year} portfolio performance, volatility, monthly P&L, or asset-class correlations—or select a past session on the left.
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}>
              <div
                className={`max-w-3xl rounded-xl px-4 py-2.5 text-sm ${
                  m.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "border border-slate-200 bg-slate-50 text-slate-800"
                }`}
              >
                {m.toolCalls && m.toolCalls.length > 0 && (
                  <div className="mb-1.5 flex flex-wrap gap-1">
                    {m.toolCalls.map((tc, i) => (
                      <span
                        key={`${tc}-${i}`}
                        className="rounded border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-mono text-[10px] text-emerald-700"
                      >
                        tool:{tc}
                      </span>
                    ))}
                  </div>
                )}
                {m.role === "user" ? (
                  <div className="whitespace-pre-wrap">{m.text}</div>
                ) : m.text ? (
                  <MarkdownText content={m.text} />
                ) : (
                  <span className="text-slate-400">{isStreaming ? "Analyzing..." : ""}</span>
                )}
              </div>
              {m.surface && (
                <div className="mt-3 w-full">
                  <A2UIRenderer surface={m.surface} onRequestSnapshot={(d) => setDraft(d)} />
                </div>
              )}
            </div>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={`Ask about FY${year} volatility, monthly P&L, or asset-class correlations...`}
            className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm text-slate-900 placeholder-slate-400 shadow-xs focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={isStreaming}
            className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Send
          </button>
        </form>
      </div>

      <SnapshotModal
        key={draft?.surface.surfaceId ?? "closed"}
        draft={draft}
        onClose={() => setDraft(null)}
        onPublished={onSnapshotPublished}
      />
    </div>
  );
}

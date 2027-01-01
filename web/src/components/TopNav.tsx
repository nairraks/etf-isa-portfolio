import { BookOpen, ExternalLink, LineChart, MessageSquare, Newspaper } from "lucide-react";

export type ActiveTab = "2025" | "2026" | "chat" | "feed";

interface Props {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
}

export function TopNav({ activeTab, onSelectTab }: Props) {
  const tabs: { id: ActiveTab; label: string; icon: React.ReactNode }[] = [
    { id: "2025", label: "2025 Analysis", icon: <LineChart className="h-4 w-4" /> },
    { id: "2026", label: "2026 Analysis", icon: <LineChart className="h-4 w-4" /> },
    { id: "chat", label: "Analyst Chat (ADK + A2UI)", icon: <MessageSquare className="h-4 w-4" /> },
    { id: "feed", label: "Dashboard Feed", icon: <Newspaper className="h-4 w-4" /> },
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-600 font-bold text-white">
            ISA
          </div>
          <div>
            <h1 className="text-sm font-semibold text-slate-900">ETF ISA Portfolio</h1>
            <p className="text-[11px] text-slate-500">Iteration 1B • 2025 & 2026 Analysis, ADK/AG-UI & Feed</p>
          </div>
        </div>

        <nav className="flex flex-wrap items-center gap-1.5">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => onSelectTab(t.id)}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                activeTab === t.id
                  ? "bg-indigo-600 text-white shadow-sm"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              }`}
            >
              {t.icon}
              {t.label}
            </button>
          ))}
        </nav>

        <a
          href="https://nairraks.github.io/etf-isa-portfolio"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-indigo-400 hover:text-indigo-700"
        >
          <BookOpen className="h-3.5 w-3.5 text-indigo-600" />
          Jupyter Book
          <ExternalLink className="h-3 w-3 text-slate-400" />
        </a>
      </div>
    </header>
  );
}

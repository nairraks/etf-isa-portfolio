import { useState } from "react";
import { YearAnalysisTab } from "./analysis/YearAnalysisTab";
import { ChatWorkspace } from "./chat/ChatWorkspace";
import { TopNav, type ActiveTab } from "./components/TopNav";
import { DashboardFeed } from "./feed/DashboardFeed";

export function App() {
  const [activeTab, setActiveTab] = useState<ActiveTab>("2026");
  const [chatYear, setChatYear] = useState<number>(2026);
  const [pendingPrompt, setPendingPrompt] = useState<string | null>(null);

  const handleAskAnalyst = (prompt: string, year?: number) => {
    if (year) setChatYear(year);
    setPendingPrompt(prompt);
    setActiveTab("chat");
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <TopNav activeTab={activeTab} onSelectTab={setActiveTab} />
      <main className="mx-auto max-w-7xl px-4 py-6">
        {activeTab === "2025" && (
          <YearAnalysisTab year={2025} onAskAnalyst={(p) => handleAskAnalyst(p, 2025)} />
        )}
        {activeTab === "2026" && (
          <YearAnalysisTab year={2026} onAskAnalyst={(p) => handleAskAnalyst(p, 2026)} />
        )}
        {activeTab === "chat" && (
          <ChatWorkspace
            year={chatYear}
            onChangeYear={setChatYear}
            initialPrompt={pendingPrompt}
            onClearInitialPrompt={() => setPendingPrompt(null)}
            onSnapshotPublished={() => setActiveTab("feed")}
          />
        )}
        {activeTab === "feed" && <DashboardFeed />}
      </main>
    </div>
  );
}
export default App;

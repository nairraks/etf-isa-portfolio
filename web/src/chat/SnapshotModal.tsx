import { useState } from "react";
import { X } from "lucide-react";
import type { SnapshotDraft } from "../a2ui/types";

interface Props {
  draft: SnapshotDraft | null;
  onClose: () => void;
  onPublished: () => void;
}

export function SnapshotModal({ draft, onClose, onPublished }: Props) {
  const [title, setTitle] = useState(draft?.suggestedTitle ?? "");
  const [thesis, setThesis] = useState("");
  const [tagsText, setTagsText] = useState((draft?.suggestedTags ?? []).join(", "));
  const [saving, setSaving] = useState(false);

  if (!draft) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const tags = tagsText
        .split(",")
        .map((t) => t.trim())
        .filter(Boolean);
      const res = await fetch("/api/snapshots", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          portfolio_year: draft.portfolioYear,
          analysis_type: draft.analysisType,
          question_prompt: draft.questionPrompt,
          a2ui_surface: draft.surface,
          metrics_summary: draft.metricsSummary,
          publish_to_feed: true,
          title: title || draft.suggestedTitle,
          thesis_markdown: thesis,
          tags,
        }),
      });
      if (!res.ok) throw new Error("Failed to publish snapshot");
      onPublished();
      onClose();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs">
      <div className="w-full max-w-lg rounded-xl border border-slate-200 bg-white p-5 shadow-xl">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="text-base font-semibold text-slate-900">Publish Snapshot to Dashboard Feed</h3>
          <button type="button" onClick={onClose} className="text-slate-400 hover:text-slate-700">
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3 text-xs">
          <div>
            <label className="mb-1 block font-medium text-slate-700">Headline</label>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium text-slate-700">Investment Thesis / Notes</label>
            <textarea
              value={thesis}
              onChange={(e) => setThesis(e.target.value)}
              rows={4}
              placeholder="Capture your takeaway, risk observation, or idea..."
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block font-medium text-slate-700">Tags (comma-separated)</label>
            <input
              value={tagsText}
              onChange={(e) => setTagsText(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-indigo-600 px-4 py-1.5 font-medium text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              {saving ? "Publishing..." : "Publish Snapshot"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

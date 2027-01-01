import { Camera } from "lucide-react";

interface Props {
  suggestedTitle: string;
  suggestedTags: string[];
  onCapture?: () => void;
  readOnly?: boolean;
}

export function SnapshotActionFooter({ suggestedTitle, suggestedTags, onCapture, readOnly }: Props) {
  if (readOnly || !onCapture) return null;

  return (
    <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
      <div className="flex flex-wrap items-center gap-1.5 text-slate-600">
        <span>Snapshot:</span>
        <span className="font-medium text-slate-900">{suggestedTitle}</span>
        {suggestedTags.map((t) => (
          <span key={t} className="rounded bg-indigo-50 px-1.5 py-0.5 text-[11px] text-indigo-700">
            #{t}
          </span>
        ))}
      </div>
      <button
        type="button"
        onClick={onCapture}
        className="inline-flex items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 font-medium text-white transition hover:bg-indigo-500"
      >
        <Camera className="h-3.5 w-3.5" />
        Publish Snapshot to Feed
      </button>
    </div>
  );
}

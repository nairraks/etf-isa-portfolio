import { Archive, Pin } from "lucide-react";
import { A2UIRenderer } from "../a2ui/A2UIRenderer";
import type { A2UISurface } from "../a2ui/types";
import { MarkdownText } from "../components/MarkdownText";

export interface FeedPost {
  post_id: string;
  snapshot_id: string;
  title: string;
  thesis_markdown: string;
  tags: string[];
  is_pinned: boolean;
  is_archived: boolean;
  published_at: string;
  portfolio_year: number;
  question_prompt: string;
  analysis_type: string;
  a2ui_surface: A2UISurface;
  metrics_summary: Record<string, unknown>;
}

interface Props {
  post: FeedPost;
  onTogglePin: (post: FeedPost) => void;
  onArchive: (post: FeedPost) => void;
}

export function FeedCard({ post, onTogglePin, onArchive }: Props) {
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            {post.is_pinned && (
              <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-800">
                PINNED
              </span>
            )}
            <span className="rounded bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-700">
              FY{post.portfolio_year}
            </span>
            <span className="text-[11px] text-slate-500">
              {new Date(post.published_at).toLocaleString()}
            </span>
          </div>
          <h3 className="mt-1 text-base font-semibold text-slate-900">{post.title}</h3>
          {post.question_prompt && (
            <p className="text-xs italic text-slate-500">Prompt: “{post.question_prompt}”</p>
          )}
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onTogglePin(post)}
            title={post.is_pinned ? "Unpin" : "Pin"}
            className={`rounded-lg border px-2 py-1 text-xs transition ${
              post.is_pinned
                ? "border-amber-300 bg-amber-50 text-amber-700"
                : "border-slate-200 text-slate-500 hover:text-slate-900"
            }`}
          >
            <Pin className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => onArchive(post)}
            title="Archive"
            className="rounded-lg border border-slate-200 px-2 py-1 text-xs text-slate-500 transition hover:border-rose-300 hover:text-rose-600"
          >
            <Archive className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {post.thesis_markdown && (
        <div className="mb-3 rounded-lg border border-slate-200 bg-slate-50 p-3">
          <MarkdownText content={post.thesis_markdown} />
        </div>
      )}

      {post.tags.length > 0 && (
        <div className="mb-3 flex flex-wrap gap-1.5">
          {post.tags.map((t) => (
            <span key={t} className="rounded bg-indigo-50 px-2 py-0.5 text-[11px] text-indigo-700">
              #{t}
            </span>
          ))}
        </div>
      )}

      <A2UIRenderer surface={post.a2ui_surface} readOnly />
    </article>
  );
}

import { useCallback, useEffect, useState } from "react";
import { FeedCard, type FeedPost } from "./FeedCard";

export function DashboardFeed() {
  const [posts, setPosts] = useState<FeedPost[]>([]);
  const [tagFilter, setTagFilter] = useState("");
  const [loading, setLoading] = useState(true);

  const loadFeed = useCallback(async () => {
    setLoading(true);
    try {
      const qs = tagFilter ? `?tag=${encodeURIComponent(tagFilter)}` : "";
      const res = await fetch(`/api/feed${qs}`);
      const data = await res.json();
      setPosts(data.posts ?? []);
    } finally {
      setLoading(false);
    }
  }, [tagFilter]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed]);

  const handleTogglePin = async (post: FeedPost) => {
    await fetch(`/api/feed/${post.post_id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_pinned: !post.is_pinned }),
    });
    loadFeed();
  };

  const handleArchive = async (post: FeedPost) => {
    await fetch(`/api/feed/${post.post_id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_archived: true }),
    });
    loadFeed();
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Investment Ideas & Analysis Feed</h2>
          <p className="text-xs text-slate-500">
            Published A2UI snapshots from your Analyst Chat sessions
          </p>
        </div>
        <input
          value={tagFilter}
          onChange={(e) => setTagFilter(e.target.value)}
          placeholder="Filter by tag (e.g. volatility)..."
          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none"
        />
      </div>

      {loading ? (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 shadow-sm">
          Loading feed...
        </div>
      ) : posts.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500 shadow-sm">
          No snapshots published yet. Ask a question in <strong>Analyst Chat</strong> and click{" "}
          <strong>Publish Snapshot to Feed</strong>!
        </div>
      ) : (
        <div className="space-y-4">
          {posts.map((p) => (
            <FeedCard key={p.post_id} post={p} onTogglePin={handleTogglePin} onArchive={handleArchive} />
          ))}
        </div>
      )}
    </div>
  );
}

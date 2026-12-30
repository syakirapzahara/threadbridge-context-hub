import { useState } from "react";
import { FolderGit2, Layers, Plus, Trash2 } from "lucide-react";
import type { Workspace } from "../../shared/types/api";

interface WorkspaceSidebarProps {
  workspaces: Workspace[];
  activeWorkspaceId: number | null;
  onSelect: (id: number) => void;
  onCreate: (name: string, description: string) => Promise<void>;
  onDelete: (id: number) => Promise<void>;
}

export function WorkspaceSidebar({
  workspaces,
  activeWorkspaceId,
  onSelect,
  onCreate,
  onDelete,
}: WorkspaceSidebarProps) {
  const [isCreating, setIsCreating] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      await onCreate(name.trim(), description.trim());
      setName("");
      setDescription("");
      setIsCreating(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create workspace");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <aside className="flex h-screen w-60 shrink-0 flex-col border-r border-zinc-200 bg-white">
      {/* Brand header */}
      <div className="flex h-12 items-center gap-2 border-b border-zinc-200 px-3.5">
        <div className="flex h-6 w-6 items-center justify-center rounded bg-zinc-900 text-white">
          <Layers className="h-3.5 w-3.5" />
        </div>
        <div className="flex flex-col leading-none">
          <span className="text-[13px] font-semibold tracking-tight text-zinc-900">
            ThreadBridge
          </span>
          <span className="text-[10px] text-zinc-500">Shared Context Hub</span>
        </div>
      </div>

      {/* Section header */}
      <div className="flex items-center justify-between px-3.5 pb-1.5 pt-3">
        <span className="text-[11px] font-medium uppercase tracking-wider text-zinc-400">
          Workspaces
        </span>
        <button
          type="button"
          onClick={() => setIsCreating((prev) => !prev)}
          className="inline-flex h-5 w-5 items-center justify-center rounded text-zinc-500 hover:bg-zinc-100 hover:text-zinc-900"
          title="New workspace"
        >
          <Plus className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Inline create form */}
      {isCreating && (
        <form
          onSubmit={handleSubmit}
          className="mx-2.5 mb-2 rounded-md border border-zinc-200 bg-zinc-50 p-2.5"
        >
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Workspace name"
            className="w-full rounded border border-zinc-200 bg-white px-2 py-1 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none"
            autoFocus
            required
          />
          <textarea
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Short project scope (optional)"
            rows={2}
            className="mt-1.5 w-full resize-none rounded border border-zinc-200 bg-white px-2 py-1 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none"
          />
          {error && <p className="mt-1 text-[11px] text-red-600">{error}</p>}
          <div className="mt-2 flex items-center justify-end gap-1.5">
            <button
              type="button"
              onClick={() => setIsCreating(false)}
              className="rounded px-2 py-1 text-[11px] font-medium text-zinc-600 hover:bg-zinc-200/70"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded bg-zinc-900 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
            >
              {submitting ? "Saving..." : "Create"}
            </button>
          </div>
        </form>
      )}

      {/* Workspace list */}
      <nav className="flex-1 space-y-0.5 overflow-y-auto px-2 pb-3">
        {workspaces.length === 0 ? (
          <div className="px-2 py-4 text-xs text-zinc-400">
            No workspaces yet. Click + to create one.
          </div>
        ) : (
          workspaces.map((ws) => {
            const active = ws.id === activeWorkspaceId;
            return (
              <div
                key={ws.id}
                className={`group flex items-center justify-between rounded-md px-2 py-1.5 text-[12.5px] transition-colors ${
                  active
                    ? "bg-zinc-100 font-medium text-zinc-900"
                    : "text-zinc-600 hover:bg-zinc-50 hover:text-zinc-900"
                }`}
              >
                <button
                  type="button"
                  onClick={() => onSelect(ws.id)}
                  className="flex min-w-0 flex-1 items-center gap-2 text-left"
                >
                  <FolderGit2
                    className={`h-3.5 w-3.5 shrink-0 ${
                      active ? "text-zinc-900" : "text-zinc-400"
                    }`}
                  />
                  <span className="truncate">{ws.name}</span>
                </button>
                <button
                  type="button"
                  onClick={() => onDelete(ws.id)}
                  className="ml-1 hidden rounded p-0.5 text-zinc-400 hover:bg-zinc-200 hover:text-red-600 group-hover:inline-flex"
                  title="Delete workspace"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            );
          })
        )}
      </nav>

      {/* Footer metadata */}
      <div className="border-t border-zinc-200 px-3.5 py-2.5 text-[11px] text-zinc-400">
        <div className="flex items-center justify-between">
          <span>Engine</span>
          <span className="font-mono text-zinc-600">TF-IDF · Local</span>
        </div>
      </div>
    </aside>
  );
}

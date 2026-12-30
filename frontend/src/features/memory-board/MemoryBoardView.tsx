import { useMemo, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Pencil,
  Pin,
  Plus,
  RotateCcw,
  Search,
  Trash2,
} from "lucide-react";
import { CategoryBadge, StatusBadge } from "../../shared/components/Badges";
import type {
  MemoryCategory,
  MemoryItem,
  MemoryStatus,
} from "../../shared/types/api";

interface MemoryBoardViewProps {
  memories: MemoryItem[];
  onCreateMemory: (payload: {
    category: MemoryCategory;
    title: string;
    content: string;
    tags: string[];
    is_pinned: boolean;
  }) => Promise<void>;
  onUpdateMemory: (
    id: number,
    payload: Partial<{
      category: MemoryCategory;
      title: string;
      content: string;
      tags: string[];
      status: MemoryStatus;
      is_pinned: boolean;
    }>
  ) => Promise<void>;
  onTogglePin: (item: MemoryItem) => Promise<void>;
  onDeleteMemory: (id: number) => Promise<void>;
  onRestoreConflict: (id: number) => Promise<void>;
}

const CATEGORIES: Array<{ value: MemoryCategory | "all"; label: string }> = [
  { value: "all", label: "All" },
  { value: "decision", label: "Decisions" },
  { value: "preference", label: "Preferences" },
  { value: "fact", label: "Facts" },
  { value: "open_task", label: "Open Tasks" },
];

const STATUSES: Array<{ value: MemoryStatus | "all"; label: string }> = [
  { value: "all", label: "All Status" },
  { value: "active", label: "Active" },
  { value: "superseded", label: "Superseded" },
  { value: "resolved", label: "Resolved" },
];

export function MemoryBoardView({
  memories,
  onCreateMemory,
  onUpdateMemory,
  onTogglePin,
  onDeleteMemory,
  onRestoreConflict,
}: MemoryBoardViewProps) {
  const [categoryFilter, setCategoryFilter] = useState<MemoryCategory | "all">("all");
  const [statusFilter, setStatusFilter] = useState<MemoryStatus | "all">("all");
  const [search, setSearch] = useState("");
  const [showAddForm, setShowAddForm] = useState(false);

  // Manual creation form state
  const [category, setCategory] = useState<MemoryCategory>("decision");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [tagsRaw, setTagsRaw] = useState("");
  const [isPinned, setIsPinned] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Inline edit state
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editCategory, setEditCategory] = useState<MemoryCategory>("decision");
  const [editTitle, setEditTitle] = useState("");
  const [editContent, setEditContent] = useState("");
  const [editTagsRaw, setEditTagsRaw] = useState("");
  const [savingEdit, setSavingEdit] = useState(false);

  const categoryCounts = useMemo(() => {
    return {
      all: memories.length,
      decision: memories.filter((m) => m.category === "decision").length,
      preference: memories.filter((m) => m.category === "preference").length,
      fact: memories.filter((m) => m.category === "fact").length,
      open_task: memories.filter((m) => m.category === "open_task").length,
    };
  }, [memories]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return memories.filter((item) => {
      if (categoryFilter !== "all" && item.category !== categoryFilter) return false;
      if (statusFilter !== "all" && item.status !== statusFilter) return false;
      if (q) {
        const hay = `${item.title} ${item.content} ${item.tags.join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [memories, categoryFilter, statusFilter, search]);

  const activeCount = memories.filter((m) => m.status === "active").length;
  const supersededCount = memories.filter((m) => m.status === "superseded").length;

  function startEdit(item: MemoryItem) {
    setEditingId(item.id);
    setEditCategory(item.category);
    setEditTitle(item.title);
    setEditContent(item.content);
    setEditTagsRaw(item.tags.join(", "));
  }

  async function saveEdit(id: number) {
    if (!editTitle.trim() || !editContent.trim()) return;
    setSavingEdit(true);
    try {
      const tags = editTagsRaw
        .split(",")
        .map((t) => t.trim().toLowerCase())
        .filter(Boolean);
      await onUpdateMemory(id, {
        category: editCategory,
        title: editTitle.trim(),
        content: editContent.trim(),
        tags,
      });
      setEditingId(null);
    } finally {
      setSavingEdit(false);
    }
  }

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim() || !content.trim()) return;
    setSubmitting(true);
    try {
      const tags = tagsRaw
        .split(",")
        .map((t) => t.trim().toLowerCase())
        .filter(Boolean);
      await onCreateMemory({
        category,
        title: title.trim(),
        content: content.trim(),
        tags,
        is_pinned: isPinned,
      });
      setTitle("");
      setContent("");
      setTagsRaw("");
      setIsPinned(false);
      setShowAddForm(false);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-3">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-zinc-200 bg-white px-3 py-2">
        <div className="flex flex-wrap items-center gap-1">
          {CATEGORIES.map((cat) => (
            <button
              key={cat.value}
              type="button"
              onClick={() => setCategoryFilter(cat.value)}
              className={`inline-flex items-center gap-1.5 rounded px-2 py-1 text-xs font-medium transition-colors ${
                categoryFilter === cat.value
                  ? "bg-zinc-900 text-white"
                  : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900"
              }`}
            >
              <span>{cat.label}</span>
              <span
                className={`font-mono text-[10.5px] ${
                  categoryFilter === cat.value ? "text-zinc-300" : "text-zinc-400"
                }`}
              >
                {categoryCounts[cat.value]}
              </span>
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter memories..."
              className="w-44 rounded border border-zinc-200 bg-zinc-50 py-1 pl-7 pr-2 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:bg-white focus:outline-none"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as MemoryStatus | "all")}
            className="rounded border border-zinc-200 bg-white px-2 py-1 text-xs text-zinc-700 focus:border-zinc-400 focus:outline-none"
          >
            {STATUSES.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => setShowAddForm((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded bg-zinc-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-zinc-800"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Memory
          </button>
        </div>
      </div>

      {/* Compact stats bar */}
      <div className="flex items-center gap-4 px-0.5 text-[11.5px] text-zinc-500">
        <span>
          Showing: <strong className="font-mono text-zinc-800">{filtered.length}</strong> /{" "}
          {memories.length}
        </span>
        <span>
          Active: <strong className="font-mono text-emerald-700">{activeCount}</strong>
        </span>
        <span>
          Superseded:{" "}
          <strong className="font-mono text-orange-700">{supersededCount}</strong>
        </span>
      </div>

      {/* Manual add memory form */}
      {showAddForm && (
        <form
          onSubmit={handleAdd}
          className="rounded-md border border-zinc-200 bg-white p-3 shadow-sm"
        >
          <div className="mb-2 flex items-center justify-between">
            <span className="text-xs font-semibold text-zinc-900">
              New Memory Card
            </span>
            <label className="flex items-center gap-1.5 text-xs text-zinc-600">
              <input
                type="checkbox"
                checked={isPinned}
                onChange={(e) => setIsPinned(e.target.checked)}
                className="rounded border-zinc-300"
              />
              Pin to top of Handoff
            </label>
          </div>
          <div className="grid grid-cols-1 gap-2 md:grid-cols-3">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as MemoryCategory)}
              className="rounded border border-zinc-200 bg-white px-2.5 py-1.5 text-xs text-zinc-900 focus:border-zinc-400 focus:outline-none"
            >
              <option value="decision">Decision</option>
              <option value="preference">Preference</option>
              <option value="fact">Fact / Context</option>
              <option value="open_task">Open Task</option>
            </select>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Concise title"
              required
              className="rounded border border-zinc-200 px-2.5 py-1.5 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none md:col-span-2"
            />
          </div>
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Describe the decision, preference, fact, or open task..."
            rows={2}
            required
            className="mt-2 w-full rounded border border-zinc-200 px-2.5 py-1.5 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none"
          />
          <div className="mt-2 flex items-center justify-between gap-2">
            <input
              type="text"
              value={tagsRaw}
              onChange={(e) => setTagsRaw(e.target.value)}
              placeholder="Tags (comma-separated, e.g. fastapi, sql-server)"
              className="w-72 rounded border border-zinc-200 px-2.5 py-1 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none"
            />
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setShowAddForm(false)}
                className="rounded px-2.5 py-1 text-xs font-medium text-zinc-600 hover:bg-zinc-100"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={submitting}
                className="rounded bg-zinc-900 px-3 py-1 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
              >
                {submitting ? "Saving..." : "Save Card"}
              </button>
            </div>
          </div>
        </form>
      )}

      {/* Memory grid */}
      {filtered.length === 0 ? (
        <div className="rounded-md border border-dashed border-zinc-300 bg-white px-6 py-10 text-center">
          <p className="text-xs font-medium text-zinc-700">
            No memory cards match the current filter.
          </p>
          <p className="mt-1 text-xs text-zinc-400">
            Import a chat log from ChatGPT, Claude, or Gemini in the Ingest tab, or add a card manually.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-2.5 lg:grid-cols-2">
          {filtered.map((item) => {
            const isSuperseded = item.status === "superseded";
            const isEditing = editingId === item.id;
            return (
              <article
                key={item.id}
                className={`flex flex-col justify-between rounded-md border bg-white p-3 transition-colors ${
                  isSuperseded
                    ? "border-orange-200/80 bg-orange-50/20"
                    : "border-zinc-200 hover:border-zinc-300"
                }`}
              >
                {isEditing ? (
                  <div className="space-y-2">
                    <div className="grid grid-cols-3 gap-2">
                      <select
                        value={editCategory}
                        onChange={(e) =>
                          setEditCategory(e.target.value as MemoryCategory)
                        }
                        className="rounded border border-zinc-200 px-2 py-1 text-xs"
                      >
                        <option value="decision">Decision</option>
                        <option value="preference">Preference</option>
                        <option value="fact">Fact</option>
                        <option value="open_task">Open Task</option>
                      </select>
                      <input
                        type="text"
                        value={editTitle}
                        onChange={(e) => setEditTitle(e.target.value)}
                        className="col-span-2 rounded border border-zinc-200 px-2 py-1 text-xs"
                      />
                    </div>
                    <textarea
                      value={editContent}
                      onChange={(e) => setEditContent(e.target.value)}
                      rows={3}
                      className="w-full rounded border border-zinc-200 px-2 py-1 text-xs"
                    />
                    <div className="flex items-center justify-between gap-2">
                      <input
                        type="text"
                        value={editTagsRaw}
                        onChange={(e) => setEditTagsRaw(e.target.value)}
                        placeholder="comma-separated tags"
                        className="flex-1 rounded border border-zinc-200 px-2 py-1 font-mono text-[11px]"
                      />
                      <button
                        type="button"
                        onClick={() => setEditingId(null)}
                        className="rounded px-2 py-1 text-xs text-zinc-600 hover:bg-zinc-100"
                      >
                        Cancel
                      </button>
                      <button
                        type="button"
                        disabled={savingEdit}
                        onClick={() => void saveEdit(item.id)}
                        className="rounded bg-zinc-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
                      >
                        {savingEdit ? "Saving..." : "Save"}
                      </button>
                    </div>
                  </div>
                ) : (
                  <>
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span className="font-mono text-[11px] text-zinc-400">
                            #{item.id}
                          </span>
                          <CategoryBadge category={item.category} />
                          <StatusBadge status={item.status} />
                        </div>

                        <div className="flex items-center gap-1">
                          {item.category === "open_task" &&
                            item.status === "active" && (
                              <button
                                type="button"
                                onClick={() =>
                                  void onUpdateMemory(item.id, {
                                    status: "resolved",
                                  })
                                }
                                className="rounded p-1 text-zinc-400 hover:bg-emerald-50 hover:text-emerald-700"
                                title="Mark task resolved"
                              >
                                <CheckCircle2 className="h-3 w-3" />
                              </button>
                            )}
                          <button
                            type="button"
                            onClick={() => startEdit(item)}
                            className="rounded p-1 text-zinc-400 hover:bg-zinc-100 hover:text-zinc-800"
                            title="Edit memory"
                          >
                            <Pencil className="h-3 w-3" />
                          </button>
                          <button
                            type="button"
                            onClick={() => onTogglePin(item)}
                            className={`rounded p-1 transition-colors ${
                              item.is_pinned
                                ? "bg-zinc-900 text-white"
                                : "text-zinc-400 hover:bg-zinc-100 hover:text-zinc-800"
                            }`}
                            title={item.is_pinned ? "Unpin memory" : "Pin memory"}
                          >
                            <Pin className="h-3 w-3" />
                          </button>
                          <button
                            type="button"
                            onClick={() => onDeleteMemory(item.id)}
                            className="rounded p-1 text-zinc-400 hover:bg-zinc-100 hover:text-red-600"
                            title="Delete memory"
                          >
                            <Trash2 className="h-3 w-3" />
                          </button>
                        </div>
                      </div>

                      <h3
                        className={`mt-2 text-[13px] font-medium leading-snug ${
                          isSuperseded || item.status === "resolved"
                            ? "text-zinc-500 line-through"
                            : "text-zinc-900"
                        }`}
                      >
                        {item.title}
                      </h3>
                      <p className="mt-1 text-xs leading-relaxed text-zinc-600">
                        {item.content}
                      </p>

                      {isSuperseded && (
                        <div className="mt-2 flex items-center justify-between gap-2 rounded border border-orange-200 bg-orange-50 px-2.5 py-1.5 text-[11px] text-orange-800">
                          <div className="flex items-center gap-1.5">
                            <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                            <span>
                              Superseded by{" "}
                              <strong className="font-mono">
                                #{item.superseded_by_id}
                              </strong>
                              {item.supersede_reason
                                ? ` — ${item.supersede_reason}`
                                : ""}
                            </span>
                          </div>
                          <button
                            type="button"
                            onClick={() => onRestoreConflict(item.id)}
                            className="inline-flex shrink-0 items-center gap-1 rounded border border-orange-300 bg-white px-2 py-0.5 text-[11px] font-medium text-orange-800 hover:bg-orange-100"
                          >
                            <RotateCcw className="h-3 w-3" />
                            Restore
                          </button>
                        </div>
                      )}
                    </div>

                    <div className="mt-2.5 flex items-center justify-between border-t border-zinc-100 pt-2">
                      <div className="flex flex-wrap gap-1">
                        {item.tags.map((tag) => (
                          <span
                            key={tag}
                            className="rounded bg-zinc-100 px-1.5 py-0.5 font-mono text-[10.5px] text-zinc-600"
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                      <span className="font-mono text-[10.5px] text-zinc-400">
                        {item.token_count} tok
                      </span>
                    </div>
                  </>
                )}
              </article>
            );
          })}
        </div>
      )}
    </div>
  );
}

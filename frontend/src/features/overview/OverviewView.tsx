import { useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Copy,
  FileInput,
  Kanban,
  Pin,
  SendToBack,
  Sparkles,
} from "lucide-react";
import { CategoryBadge } from "../../shared/components/Badges";
import type {
  Contribution,
  HandoffPack,
  MemoryItem,
  Workspace,
} from "../../shared/types/api";

interface OverviewViewProps {
  workspace: Workspace;
  memories: MemoryItem[];
  contributions: Contribution[];
  handoffs: HandoffPack[];
  onNavigate: (tab: "overview" | "memory" | "ingest" | "handoff" | "chat") => void;
  onQuickHandoff: (query: string) => Promise<HandoffPack>;
  onMarkTaskResolved: (item: MemoryItem) => Promise<void>;
}

export function OverviewView({
  workspace,
  memories,
  contributions,
  handoffs,
  onNavigate,
  onQuickHandoff,
  onMarkTaskResolved,
}: OverviewViewProps) {
  const [quickQuery, setQuickQuery] = useState("");
  const [generating, setGenerating] = useState(false);
  const [quickPack, setQuickPack] = useState<HandoffPack | null>(handoffs[0] ?? null);
  const [copied, setCopied] = useState(false);

  const activeMemories = memories.filter((m) => m.status === "active");
  const supersededMemories = memories.filter((m) => m.status === "superseded");
  const activeDecisions = activeMemories.filter((m) => m.category === "decision");
  const openTasks = activeMemories.filter((m) => m.category === "open_task");
  const pinnedMemories = activeMemories.filter((m) => m.is_pinned);
  const totalRawTokens = contributions.reduce((sum, c) => sum + c.raw_token_count, 0);
  const latestSavings = (quickPack ?? handoffs[0])?.saved_percentage ?? 0;

  async function handleQuickHandoff(e: React.FormEvent) {
    e.preventDefault();
    if (!quickQuery.trim()) return;
    setGenerating(true);
    try {
      const pack = await onQuickHandoff(quickQuery.trim());
      setQuickPack(pack);
    } finally {
      setGenerating(false);
    }
  }

  async function handleCopyQuickPack() {
    if (!quickPack) return;
    await navigator.clipboard.writeText(quickPack.generated_prompt);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  return (
    <div className="space-y-4">
      {/* KPI summary row */}
      <div className="grid grid-cols-2 gap-2.5 lg:grid-cols-4">
        <div className="rounded-md border border-zinc-200 bg-white p-3">
          <div className="text-[11px] font-medium text-zinc-500">Active Memories</div>
          <div className="mt-1 flex items-baseline justify-between">
            <span className="font-mono text-xl font-semibold text-zinc-900">
              {activeMemories.length}
            </span>
            <span className="text-[11px] text-zinc-400">
              {activeDecisions.length} decisions · {openTasks.length} tasks
            </span>
          </div>
        </div>

        <div className="rounded-md border border-zinc-200 bg-white p-3">
          <div className="text-[11px] font-medium text-zinc-500">
            Conflicts Superseded
          </div>
          <div className="mt-1 flex items-baseline justify-between">
            <span className="font-mono text-xl font-semibold text-orange-700">
              {supersededMemories.length}
            </span>
            <span className="text-[11px] text-zinc-400">outdated blocked</span>
          </div>
        </div>

        <div className="rounded-md border border-zinc-200 bg-white p-3">
          <div className="text-[11px] font-medium text-zinc-500">
            Ingested Chat Logs
          </div>
          <div className="mt-1 flex items-baseline justify-between">
            <span className="font-mono text-xl font-semibold text-zinc-900">
              {contributions.length}
            </span>
            <span className="font-mono text-[11px] text-zinc-400">
              {totalRawTokens.toLocaleString()} raw tok
            </span>
          </div>
        </div>

        <div className="rounded-md border border-zinc-200 bg-white p-3">
          <div className="text-[11px] font-medium text-zinc-500">
            Latest Token Savings
          </div>
          <div className="mt-1 flex items-baseline justify-between">
            <span className="font-mono text-xl font-semibold text-emerald-700">
              {latestSavings > 0 ? `${latestSavings}%` : "—"}
            </span>
            <span className="text-[11px] text-zinc-400">
              {handoffs.length} handoff{handoffs.length === 1 ? "" : "s"} built
            </span>
          </div>
        </div>
      </div>

      {/* Interactive 3-step workflow strip */}
      <div className="rounded-md border border-zinc-200 bg-white p-3.5">
        <div className="mb-2.5 flex items-center justify-between">
          <h2 className="text-xs font-semibold text-zinc-900">
            How {workspace.name} Works — 3-Step Context Pipeline
          </h2>
          <span className="text-[11px] text-zinc-400">
            Click any step to jump directly
          </span>
        </div>

        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-3">
          <button
            type="button"
            onClick={() => onNavigate("ingest")}
            className="group flex flex-col justify-between rounded-md border border-zinc-200 bg-zinc-50/70 p-3 text-left transition-colors hover:border-zinc-400 hover:bg-white"
          >
            <div>
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium text-zinc-500">
                  <FileInput className="h-3.5 w-3.5 text-zinc-800" />
                  STEP 1 · INGEST
                </span>
                <ArrowRight className="h-3.5 w-3.5 text-zinc-400 transition-transform group-hover:translate-x-0.5 group-hover:text-zinc-900" />
              </div>
              <p className="mt-1.5 text-xs font-semibold text-zinc-900">
                Import Chat from Any AI
              </p>
              <p className="mt-0.5 text-[11.5px] leading-relaxed text-zinc-500">
                Paste or upload logs from ChatGPT, Claude, or Gemini. Python extracts structured cards automatically.
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => onNavigate("memory")}
            className="group flex flex-col justify-between rounded-md border border-zinc-200 bg-zinc-50/70 p-3 text-left transition-colors hover:border-zinc-400 hover:bg-white"
          >
            <div>
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium text-zinc-500">
                  <Kanban className="h-3.5 w-3.5 text-zinc-800" />
                  STEP 2 · CURATE
                </span>
                <ArrowRight className="h-3.5 w-3.5 text-zinc-400 transition-transform group-hover:translate-x-0.5 group-hover:text-zinc-900" />
              </div>
              <p className="mt-1.5 text-xs font-semibold text-zinc-900">
                Verify Decisions & Conflicts
              </p>
              <p className="mt-0.5 text-[11.5px] leading-relaxed text-zinc-500">
                Outdated decisions are flagged as Superseded so new AI chats never repeat old mistakes.
              </p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => onNavigate("handoff")}
            className="group flex flex-col justify-between rounded-md border border-zinc-200 bg-zinc-50/70 p-3 text-left transition-colors hover:border-zinc-400 hover:bg-white"
          >
            <div>
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-medium text-zinc-500">
                  <SendToBack className="h-3.5 w-3.5 text-zinc-800" />
                  STEP 3 · HANDOFF
                </span>
                <ArrowRight className="h-3.5 w-3.5 text-zinc-400 transition-transform group-hover:translate-x-0.5 group-hover:text-zinc-900" />
              </div>
              <p className="mt-1.5 text-xs font-semibold text-zinc-900">
                Copy 1-Click Handoff Prompt
              </p>
              <p className="mt-0.5 text-[11.5px] leading-relaxed text-zinc-500">
                TF-IDF selects only relevant active context and builds a compact prompt ready for any AI model.
              </p>
            </div>
          </button>
        </div>
      </div>

      {/* Main two-column operational snapshot */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        {/* Left column: Active Decisions, Pinned Rules, Superseded Audit */}
        <div className="space-y-3 lg:col-span-3">
          {/* Active Decisions */}
          <section className="rounded-md border border-zinc-200 bg-white p-3.5">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-xs font-semibold text-zinc-900">
                Active Technical Decisions ({activeDecisions.length})
              </h3>
              <button
                type="button"
                onClick={() => onNavigate("memory")}
                className="text-[11px] font-medium text-zinc-500 hover:text-zinc-900"
              >
                View all →
              </button>
            </div>
            {activeDecisions.length === 0 ? (
              <p className="text-xs text-zinc-400">
                No active decisions yet. Ingest a chat log or add one manually.
              </p>
            ) : (
              <ul className="divide-y divide-zinc-100">
                {activeDecisions.slice(0, 5).map((item) => (
                  <li key={item.id} className="py-2">
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-[10.5px] text-zinc-400">
                        #{item.id}
                      </span>
                      <span className="text-xs font-medium text-zinc-900">
                        {item.title}
                      </span>
                      {item.is_pinned && (
                        <Pin className="h-3 w-3 text-zinc-700" />
                      )}
                    </div>
                    <p className="mt-0.5 text-[11.5px] text-zinc-600">
                      {item.content}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* Superseded Audit Trail */}
          {supersededMemories.length > 0 && (
            <section className="rounded-md border border-orange-200 bg-orange-50/40 p-3.5">
              <div className="mb-2 flex items-center justify-between">
                <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-orange-900">
                  <AlertTriangle className="h-3.5 w-3.5 text-orange-600" />
                  Superseded Decisions Audit ({supersededMemories.length})
                </span>
                <button
                  type="button"
                  onClick={() => onNavigate("memory")}
                  className="text-[11px] font-medium text-orange-800 hover:underline"
                >
                  Manage conflicts →
                </button>
              </div>
              <ul className="space-y-2">
                {supersededMemories.slice(0, 3).map((item) => (
                  <li
                    key={item.id}
                    className="rounded border border-orange-200/80 bg-white px-2.5 py-2 text-xs"
                  >
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-[10.5px] text-zinc-400">
                        #{item.id}
                      </span>
                      <span className="text-zinc-500 line-through">
                        {item.title}
                      </span>
                      <span className="font-mono text-[10.5px] font-medium text-orange-700">
                        → replaced by #{item.superseded_by_id}
                      </span>
                    </div>
                    {item.supersede_reason && (
                      <p className="mt-0.5 text-[11px] text-orange-800">
                        {item.supersede_reason}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {/* Pinned rules */}
          {pinnedMemories.length > 0 && (
            <section className="rounded-md border border-zinc-200 bg-white p-3.5">
              <h3 className="mb-2 text-xs font-semibold text-zinc-900">
                Pinned Ground Truth ({pinnedMemories.length})
              </h3>
              <div className="space-y-1.5">
                {pinnedMemories.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-start gap-2 rounded border border-zinc-100 bg-zinc-50 px-2.5 py-1.5 text-xs"
                  >
                    <CategoryBadge category={item.category} />
                    <span className="text-zinc-700">{item.content}</span>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>

        {/* Right column: Quick Handoff + Open Tasks checklist */}
        <div className="space-y-3 lg:col-span-2">
          {/* Quick Handoff widget */}
          <section className="rounded-md border border-zinc-200 bg-white p-3.5">
            <h3 className="text-xs font-semibold text-zinc-900">
              Quick Handoff Builder
            </h3>
            <p className="mt-0.5 text-[11.5px] text-zinc-500">
              Type your next task to compile a ready-to-paste prompt for ChatGPT, Claude, or Gemini.
            </p>
            <form onSubmit={handleQuickHandoff} className="mt-2.5 flex gap-1.5">
              <input
                type="text"
                value={quickQuery}
                onChange={(e) => setQuickQuery(e.target.value)}
                placeholder="e.g. Continue SQL Server API..."
                className="min-w-0 flex-1 rounded border border-zinc-200 bg-zinc-50 px-2.5 py-1.5 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:bg-white focus:outline-none"
              />
              <button
                type="submit"
                disabled={generating}
                className="inline-flex shrink-0 items-center gap-1 rounded bg-zinc-900 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
              >
                <Sparkles className="h-3.5 w-3.5" />
                {generating ? "..." : "Build"}
              </button>
            </form>

            {quickPack && (
              <div className="mt-2.5 rounded border border-zinc-200 bg-zinc-50 p-2.5">
                <div className="mb-1.5 flex items-center justify-between gap-2">
                  <span className="font-mono text-[10.5px] font-medium text-emerald-700">
                    {quickPack.handoff_tokens} tok · Saved {quickPack.saved_percentage}%
                  </span>
                  <button
                    type="button"
                    onClick={handleCopyQuickPack}
                    className="inline-flex items-center gap-1 rounded bg-zinc-900 px-2 py-0.5 text-[11px] font-medium text-white hover:bg-zinc-800"
                  >
                    {copied ? (
                      <>
                        <Check className="h-3 w-3" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3 w-3" />
                        Copy
                      </>
                    )}
                  </button>
                </div>
                <pre className="max-h-36 overflow-auto whitespace-pre-wrap font-mono text-[10.5px] leading-relaxed text-zinc-700">
                  {quickPack.generated_prompt}
                </pre>
              </div>
            )}
          </section>

          {/* Open Tasks interactive checklist */}
          <section className="rounded-md border border-zinc-200 bg-white p-3.5">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-xs font-semibold text-zinc-900">
                Open Tasks ({openTasks.length})
              </h3>
              <button
                type="button"
                onClick={() => onNavigate("memory")}
                className="text-[11px] font-medium text-zinc-500 hover:text-zinc-900"
              >
                All tasks →
              </button>
            </div>
            {openTasks.length === 0 ? (
              <p className="text-xs text-zinc-400">
                No open tasks remaining in this workspace.
              </p>
            ) : (
              <ul className="space-y-1.5">
                {openTasks.map((task) => (
                  <li
                    key={task.id}
                    className="flex items-start justify-between gap-2 rounded border border-zinc-100 bg-zinc-50 px-2.5 py-2 text-xs"
                  >
                    <span className="text-zinc-700">{task.content}</span>
                    <button
                      type="button"
                      onClick={() => onMarkTaskResolved(task)}
                      className="inline-flex shrink-0 items-center gap-1 rounded border border-zinc-200 bg-white px-1.5 py-0.5 text-[10.5px] font-medium text-zinc-600 hover:border-emerald-300 hover:bg-emerald-50 hover:text-emerald-700"
                      title="Mark task as resolved"
                    >
                      <CheckCircle2 className="h-3 w-3" />
                      Done
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}

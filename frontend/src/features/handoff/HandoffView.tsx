import { useState } from "react";
import { Check, Copy, Download, Pin, Sparkles } from "lucide-react";
import { api } from "../../shared/api/client";
import { CategoryBadge } from "../../shared/components/Badges";
import type { HandoffPack } from "../../shared/types/api";

interface HandoffViewProps {
  workspaceId: number;
  history: HandoffPack[];
  onGenerate: (query: string, topK: number) => Promise<HandoffPack>;
}

const QUICK_GOALS = [
  "Continue backend database migration & API endpoints",
  "Review UI constraints and pending frontend tasks",
  "Summarize active technical decisions for a new AI session",
];

export function HandoffView({
  workspaceId,
  history,
  onGenerate,
}: HandoffViewProps) {
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState(8);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activePack, setActivePack] = useState<HandoffPack | null>(
    history[0] ?? null
  );
  const [copied, setCopied] = useState(false);

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const pack = await onGenerate(query.trim(), topK);
      setActivePack(pack);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate handoff");
    } finally {
      setLoading(false);
    }
  }

  async function handleCopy() {
    if (!activePack) return;
    await navigator.clipboard.writeText(activePack.generated_prompt);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  }

  const compressionRatio =
    activePack && activePack.raw_context_tokens > 0
      ? Math.min(
          100,
          Math.max(
            6,
            Math.round(
              (activePack.handoff_tokens /
                Math.max(activePack.raw_context_tokens, activePack.handoff_tokens)) *
                100
            )
          )
        )
      : 100;

  return (
    <div className="space-y-3">
      {/* Query bar */}
      <form
        onSubmit={handleGenerate}
        className="rounded-md border border-zinc-200 bg-white p-3.5"
      >
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-[13px] font-semibold text-zinc-900">
              Generate 1-Click Handoff Context Pack
            </h2>
            <p className="text-[11.5px] text-zinc-500">
              TF-IDF retrieves only the most relevant active memories (excluding superseded ones) and compiles a compact prompt.
            </p>
          </div>
          <div className="flex items-center gap-1.5">
            {(["md", "json", "xlsx"] as const).map((fmt) => (
              <a
                key={fmt}
                href={api.getExportUrl(workspaceId, fmt)}
                className="inline-flex items-center gap-1 rounded border border-zinc-200 bg-zinc-50 px-2 py-1 font-mono text-[11px] font-medium uppercase text-zinc-700 hover:bg-zinc-100"
              >
                <Download className="h-3 w-3" />
                {fmt}
              </a>
            ))}
          </div>
        </div>

        <div className="flex flex-col gap-2 sm:flex-row">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="What are you about to ask the next AI? (e.g. Implement SQL Server migration & Swagger docs)"
            required
            className="flex-1 rounded border border-zinc-200 bg-zinc-50/60 px-3 py-1.5 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:bg-white focus:outline-none"
          />
          <select
            value={topK}
            onChange={(e) => setTopK(Number(e.target.value))}
            className="rounded border border-zinc-200 bg-white px-2.5 py-1.5 text-xs text-zinc-700 focus:border-zinc-400 focus:outline-none"
          >
            <option value={5}>Top 5 cards</option>
            <option value={8}>Top 8 cards</option>
            <option value={12}>Top 12 cards</option>
          </select>
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center gap-1.5 rounded bg-zinc-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
          >
            <Sparkles className="h-3.5 w-3.5" />
            {loading ? "Retrieving..." : "Build Handoff"}
          </button>
        </div>

        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] text-zinc-400">Try:</span>
          {QUICK_GOALS.map((goal) => (
            <button
              key={goal}
              type="button"
              onClick={() => setQuery(goal)}
              className="rounded border border-zinc-200 bg-zinc-50 px-2 py-0.5 text-[11px] text-zinc-600 hover:border-zinc-400 hover:bg-white hover:text-zinc-900"
            >
              {goal}
            </button>
          ))}
        </div>

        {error && <p className="mt-2 text-xs text-red-600">{error}</p>}
      </form>

      {/* Active Handoff Output */}
      {activePack ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
          {/* Prompt output */}
          <div className="rounded-md border border-zinc-200 bg-white p-3.5 lg:col-span-3">
            {/* Visual Token Compression Bar */}
            <div className="mb-3 rounded border border-zinc-200 bg-zinc-50/70 p-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <span className="font-medium text-zinc-700">
                  Context Compression (Raw Chat Logs vs Handoff Pack)
                </span>
                <span className="font-mono font-semibold text-emerald-700">
                  Saved {activePack.saved_percentage}% ({activePack.tokens_saved} tok)
                </span>
              </div>
              <div className="mt-2 space-y-1.5 font-mono text-[10.5px]">
                <div>
                  <div className="mb-0.5 flex justify-between text-zinc-500">
                    <span>Raw Context</span>
                    <span>{activePack.raw_context_tokens} tok</span>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-zinc-300" />
                </div>
                <div>
                  <div className="mb-0.5 flex justify-between text-zinc-900">
                    <span>Compressed Handoff Pack</span>
                    <span>{activePack.handoff_tokens} tok</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-zinc-200">
                    <div
                      className="h-full rounded-full bg-emerald-600 transition-all"
                      style={{ width: `${compressionRatio}%` }}
                    />
                  </div>
                </div>
              </div>
            </div>

            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-zinc-900">
                Ready-to-Paste Prompt (ChatGPT / Claude / Gemini)
              </span>
              <button
                type="button"
                onClick={handleCopy}
                className="inline-flex items-center gap-1.5 rounded bg-zinc-900 px-2.5 py-1 text-xs font-medium text-white hover:bg-zinc-800"
              >
                {copied ? (
                  <>
                    <Check className="h-3.5 w-3.5" />
                    Copied
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" />
                    Copy 1-Click Prompt
                  </>
                )}
              </button>
            </div>

            <pre className="max-h-[400px] overflow-auto whitespace-pre-wrap rounded border border-zinc-200 bg-zinc-50 p-3 font-mono text-[11.5px] leading-relaxed text-zinc-800">
              {activePack.generated_prompt}
            </pre>
          </div>

          {/* Selected memories + history */}
          <div className="space-y-3 lg:col-span-2">
            <div className="rounded-md border border-zinc-200 bg-white p-3">
              <h3 className="text-xs font-semibold text-zinc-900">
                Why These Cards Were Selected (
                {activePack.selected_memories.length ||
                  activePack.selected_memory_ids.length}
                )
              </h3>
              {activePack.selected_memories.length === 0 ? (
                <p className="mt-2 text-xs text-zinc-400">
                  Selected IDs:{" "}
                  {activePack.selected_memory_ids
                    .map((id) => `#${id}`)
                    .join(", ") || "None"}
                </p>
              ) : (
                <div className="mt-2 space-y-2">
                  {activePack.selected_memories.map((item) => (
                    <div
                      key={item.memory.id}
                      className="rounded border border-zinc-100 bg-zinc-50 p-2"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5">
                          <CategoryBadge category={item.memory.category} />
                          {item.memory.is_pinned && (
                            <Pin className="h-3 w-3 text-zinc-700" />
                          )}
                        </div>
                        <span className="font-mono text-[10.5px] text-zinc-500">
                          TF-IDF {item.relevance_score.toFixed(2)}
                        </span>
                      </div>
                      <p className="mt-1 text-xs font-medium text-zinc-800">
                        {item.memory.title}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {history.length > 0 && (
              <div className="rounded-md border border-zinc-200 bg-white p-3">
                <h3 className="text-xs font-semibold text-zinc-900">
                  Recent Handoffs ({history.length})
                </h3>
                <ul className="mt-2 divide-y divide-zinc-100">
                  {history.slice(0, 6).map((pack) => (
                    <li key={pack.id} className="py-1.5">
                      <button
                        type="button"
                        onClick={() => setActivePack(pack)}
                        className="flex w-full items-center justify-between gap-2 text-left text-xs hover:text-zinc-900"
                      >
                        <span className="truncate text-zinc-700">
                          {pack.query}
                        </span>
                        <span className="shrink-0 font-mono text-[10.5px] text-emerald-700">
                          -{pack.saved_percentage}%
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="rounded-md border border-dashed border-zinc-300 bg-white px-6 py-10 text-center">
          <p className="text-xs font-medium text-zinc-700">
            Enter your next goal above to compile a compressed Handoff Pack.
          </p>
          <p className="mt-1 text-xs text-zinc-400">
            Superseded decisions are automatically excluded so your next AI session stays accurate.
          </p>
        </div>
      )}
    </div>
  );
}

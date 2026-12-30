import { useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileUp,
  Sparkles,
} from "lucide-react";
import { CategoryBadge } from "../../shared/components/Badges";
import type {
  Contribution,
  IngestResult,
  SourcePlatform,
} from "../../shared/types/api";

interface IngestViewProps {
  contributions: Contribution[];
  onIngestText: (payload: {
    source_platform: SourcePlatform;
    title: string;
    raw_content: string;
  }) => Promise<IngestResult>;
  onUploadFile: (
    file: File,
    sourcePlatform: SourcePlatform,
    title?: string
  ) => Promise<IngestResult>;
  onOpenMemoryBoard: () => void;
}

const PLATFORMS: Array<{ value: SourcePlatform; label: string }> = [
  { value: "chatgpt", label: "ChatGPT" },
  { value: "claude", label: "Claude" },
  { value: "gemini", label: "Gemini" },
  { value: "manual", label: "Manual Notes" },
];

const SAMPLE_PRESETS: Array<{
  label: string;
  platform: SourcePlatform;
  title: string;
  content: string;
}> = [
  {
    label: "1. ChatGPT: Initial Architecture",
    platform: "chatgpt",
    title: "Backend stack & auth discussion",
    content:
      "User: Kita diputuskan menggunakan FastAPI dan database PostgreSQL untuk API utama.\n" +
      "Assistant: Pilihan bagus. SQLAlchemy 2.0 sangat cocok untuk struktur Repository-Service.\n" +
      "User: Pastikan selalu gunakan validasi Pydantic v2 untuk semua request payload.\n" +
      "User: TODO: buat endpoint refresh token dan rate limiter untuk login.",
  },
  {
    label: "2. Claude: Switch DB (Triggers Conflict)",
    platform: "claude",
    title: "Switch database to SQLite for local portability",
    content:
      "User: Supaya gampang dijalankan lokal tanpa install server tambahan, kita pindah dari PostgreSQL ke SQLite.\n" +
      "Assistant: Siap, pastikan PRAGMA foreign_keys=ON diaktifkan pada koneksi SQLite.\n" +
      "User: TODO: tambahkan unit test pytest dengan SQLite in-memory.",
  },
  {
    label: "3. Gemini: UI Preferences & Tasks",
    platform: "gemini",
    title: "Frontend design & export checklist",
    content:
      "User: Hindari gradien neon dan emoji berlebihan di antarmuka pengguna.\n" +
      "User: Kita gunakan React dengan TypeScript dan Tailwind CSS untuk frontend.\n" +
      "User: TODO: tambahkan tombol ekspor laporan dalam format Markdown, JSON, dan Excel.",
  },
];

export function IngestView({
  contributions,
  onIngestText,
  onUploadFile,
  onOpenMemoryBoard,
}: IngestViewProps) {
  const [platform, setPlatform] = useState<SourcePlatform>("chatgpt");
  const [title, setTitle] = useState("");
  const [rawContent, setRawContent] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<IngestResult | null>(null);

  function applyPreset(preset: (typeof SAMPLE_PRESETS)[number]) {
    setPlatform(preset.platform);
    setTitle(preset.title);
    setRawContent(preset.content);
    setError(null);
  }

  async function handleSubmitText(e: React.FormEvent) {
    e.preventDefault();
    if (!title.trim() || !rawContent.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const result = await onIngestText({
        source_platform: platform,
        title: title.trim(),
        raw_content: rawContent.trim(),
      });
      setLastResult(result);
      setTitle("");
      setRawContent("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to ingest chat log");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setSubmitting(true);
    setError(null);
    try {
      const result = await onUploadFile(file, platform, title.trim() || undefined);
      setLastResult(result);
      setTitle("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to upload file");
    } finally {
      setSubmitting(false);
      e.target.value = "";
    }
  }

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
      {/* Left: Ingest composer */}
      <div className="space-y-3 lg:col-span-3">
        <form
          onSubmit={handleSubmitText}
          className="rounded-md border border-zinc-200 bg-white p-3.5"
        >
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-[13px] font-semibold text-zinc-900">
                Ingest Cross-AI Chat Log
              </h2>
              <p className="text-[11.5px] text-zinc-500">
                Paste a conversation or upload .txt, .md, .json, or .pdf to extract structured memory cards.
              </p>
            </div>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-xs font-medium text-zinc-700 hover:bg-zinc-100">
              <FileUp className="h-3.5 w-3.5" />
              Upload File
              <input
                type="file"
                accept=".txt,.md,.json,.pdf"
                onChange={handleFileChange}
                className="hidden"
              />
            </label>
          </div>

          {/* One-click realistic presets */}
          <div className="mb-3 rounded border border-zinc-200/80 bg-zinc-50 p-2">
            <div className="mb-1.5 text-[11px] font-medium text-zinc-500">
              Quick-fill a realistic cross-AI conversation:
            </div>
            <div className="flex flex-wrap gap-1.5">
              {SAMPLE_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  onClick={() => applyPreset(preset)}
                  className="rounded border border-zinc-200 bg-white px-2 py-1 text-[11px] font-medium text-zinc-700 hover:border-zinc-400 hover:text-zinc-900"
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
            <select
              value={platform}
              onChange={(e) => setPlatform(e.target.value as SourcePlatform)}
              className="rounded border border-zinc-200 bg-white px-2.5 py-1.5 text-xs text-zinc-900 focus:border-zinc-400 focus:outline-none"
            >
              {PLATFORMS.map((p) => (
                <option key={p.value} value={p.value}>
                  Source: {p.label}
                </option>
              ))}
            </select>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Session title (e.g. Database schema discussion)"
              required
              className="rounded border border-zinc-200 px-2.5 py-1.5 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none sm:col-span-2"
            />
          </div>

          <textarea
            value={rawContent}
            onChange={(e) => setRawContent(e.target.value)}
            placeholder={
              "User: Kita diputuskan pindah dari MySQL ke SQL Server.\nAssistant: Baik, SQLAlchemy mendukung SQL Server.\nUser: Hindari warna gradien neon di UI.\nUser: TODO: tambahkan endpoint export Excel."
            }
            rows={9}
            required
            className="mt-2.5 w-full rounded border border-zinc-200 bg-zinc-50/50 p-2.5 font-mono text-xs leading-relaxed text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:bg-white focus:outline-none"
          />

          {error && <p className="mt-2 text-xs text-red-600">{error}</p>}

          <div className="mt-3 flex items-center justify-between">
            <span className="text-[11px] text-zinc-400">
              Deterministic extractor · Automatic conflict detection
            </span>
            <button
              type="submit"
              disabled={submitting}
              className="inline-flex items-center gap-1.5 rounded bg-zinc-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
            >
              <Sparkles className="h-3.5 w-3.5" />
              {submitting ? "Extracting..." : "Extract & Merge Memory"}
            </button>
          </div>
        </form>
      </div>

      {/* Right: Extraction preview + Contribution history */}
      <div className="space-y-3 lg:col-span-2">
        {lastResult && (
          <div className="rounded-md border border-zinc-200 bg-white p-3">
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
                <CheckCircle2 className="h-3.5 w-3.5" />
                Extracted {lastResult.extracted_memories.length} memory cards
              </span>
              <span className="font-mono text-[11px] text-zinc-400">
                {lastResult.contribution.raw_token_count} raw tok
              </span>
            </div>

            {lastResult.superseded_conflicts.length > 0 && (
              <div className="mt-2 space-y-1.5 rounded border border-orange-200 bg-orange-50 p-2 text-[11.5px] text-orange-800">
                <div className="flex items-center gap-1 font-medium">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  {lastResult.superseded_conflicts.length} conflict(s) superseded
                </div>
                {lastResult.superseded_conflicts.map((c) => (
                  <p key={`${c.superseded_memory_id}-${c.superseded_by_id}`}>
                    Card <span className="font-mono">#{c.superseded_memory_id}</span>{" "}
                    → replaced by{" "}
                    <span className="font-mono">#{c.superseded_by_id}</span>:{" "}
                    {c.reason}
                  </p>
                ))}
              </div>
            )}

            <div className="mt-2.5 space-y-1.5">
              {lastResult.extracted_memories.map((m) => (
                <div
                  key={m.id}
                  className="rounded border border-zinc-100 bg-zinc-50 px-2.5 py-1.5"
                >
                  <div className="flex items-center gap-1.5">
                    <CategoryBadge category={m.category} />
                    <span className="truncate text-xs font-medium text-zinc-800">
                      {m.title}
                    </span>
                  </div>
                </div>
              ))}
            </div>

            <button
              type="button"
              onClick={onOpenMemoryBoard}
              className="mt-2.5 inline-flex w-full items-center justify-center gap-1 rounded border border-zinc-200 bg-zinc-50 py-1.5 text-xs font-medium text-zinc-800 hover:bg-zinc-100"
            >
              Inspect in Memory Board
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <div className="rounded-md border border-zinc-200 bg-white p-3">
          <h3 className="text-xs font-semibold text-zinc-900">
            Contribution History ({contributions.length})
          </h3>
          {contributions.length === 0 ? (
            <p className="mt-2 text-xs text-zinc-400">
              No chat logs ingested into this workspace yet.
            </p>
          ) : (
            <ul className="mt-2 divide-y divide-zinc-100">
              {contributions.map((c) => (
                <li
                  key={c.id}
                  className="flex items-center justify-between py-2 text-xs"
                >
                  <div className="min-w-0 pr-2">
                    <p className="truncate font-medium text-zinc-800">{c.title}</p>
                    <p className="text-[11px] text-zinc-400">
                      {c.source_platform} · {c.detected_format}
                    </p>
                  </div>
                  <span className="shrink-0 font-mono text-[11px] text-zinc-500">
                    {c.raw_token_count} tok
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}

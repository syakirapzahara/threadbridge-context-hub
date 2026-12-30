import type { MemoryCategory, MemoryStatus } from "../types/api";

const CATEGORY_META: Record<
  MemoryCategory,
  { label: string; className: string }
> = {
  decision: {
    label: "Decision",
    className: "bg-sky-50 text-sky-700 border-sky-200",
  },
  preference: {
    label: "Preference",
    className: "bg-zinc-100 text-zinc-700 border-zinc-200",
  },
  fact: {
    label: "Fact",
    className: "bg-slate-50 text-slate-700 border-slate-200",
  },
  open_task: {
    label: "Open Task",
    className: "bg-amber-50 text-amber-800 border-amber-200",
  },
};

const STATUS_META: Record<MemoryStatus, { label: string; className: string }> = {
  active: {
    label: "Active",
    className: "bg-emerald-50 text-emerald-700 border-emerald-200",
  },
  superseded: {
    label: "Superseded",
    className: "bg-orange-50 text-orange-700 border-orange-200",
  },
  resolved: {
    label: "Resolved",
    className: "bg-zinc-100 text-zinc-600 border-zinc-200",
  },
  archived: {
    label: "Archived",
    className: "bg-zinc-100 text-zinc-500 border-zinc-200",
  },
};

export function CategoryBadge({ category }: { category: MemoryCategory }) {
  const meta = CATEGORY_META[category];
  return (
    <span
      className={`inline-flex items-center rounded border px-1.5 py-0.5 text-[11px] font-medium leading-none ${meta.className}`}
    >
      {meta.label}
    </span>
  );
}

export function StatusBadge({ status }: { status: MemoryStatus }) {
  const meta = STATUS_META[status];
  return (
    <span
      className={`inline-flex items-center rounded border px-1.5 py-0.5 text-[11px] font-medium leading-none ${meta.className}`}
    >
      {meta.label}
    </span>
  );
}

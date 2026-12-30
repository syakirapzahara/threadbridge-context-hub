import type {
  ChatMessage,
  ChatProvider,
  ChatTurnResponse,
  Contribution,
  HandoffPack,
  IngestResult,
  MemoryCategory,
  MemoryItem,
  MemoryStatus,
  SourcePlatform,
  Workspace,
} from "../types/api";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData
        ? {}
        : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      if (typeof data?.detail === "string") {
        message = data.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  // Workspaces
  listWorkspaces: () => request<Workspace[]>("/workspaces"),
  createWorkspace: (payload: { name: string; description: string }) =>
    request<Workspace>("/workspaces", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateWorkspace: (
    workspaceId: number,
    payload: { name?: string; description?: string }
  ) =>
    request<Workspace>(`/workspaces/${workspaceId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteWorkspace: (workspaceId: number) =>
    request<void>(`/workspaces/${workspaceId}`, { method: "DELETE" }),

  // Ingestion
  listContributions: (workspaceId: number) =>
    request<Contribution[]>(`/workspaces/${workspaceId}/contributions`),
  ingestText: (
    workspaceId: number,
    payload: {
      source_platform: SourcePlatform;
      title: string;
      raw_content: string;
    }
  ) =>
    request<IngestResult>(`/workspaces/${workspaceId}/contributions/ingest`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  uploadFile: (
    workspaceId: number,
    file: File,
    sourcePlatform: SourcePlatform,
    title?: string
  ) => {
    const form = new FormData();
    form.append("file", file);
    form.append("source_platform", sourcePlatform);
    if (title?.trim()) form.append("title", title.trim());
    return request<IngestResult>(
      `/workspaces/${workspaceId}/contributions/upload`,
      { method: "POST", body: form }
    );
  },

  // Memories
  listMemories: (
    workspaceId: number,
    filters?: { category?: string; status?: string; q?: string }
  ) => {
    const params = new URLSearchParams();
    if (filters?.category) params.set("category", filters.category);
    if (filters?.status) params.set("status", filters.status);
    if (filters?.q) params.set("q", filters.q);
    const qs = params.toString();
    return request<MemoryItem[]>(
      `/workspaces/${workspaceId}/memories${qs ? `?${qs}` : ""}`
    );
  },
  createMemory: (
    workspaceId: number,
    payload: {
      category: MemoryCategory;
      title: string;
      content: string;
      tags: string[];
      is_pinned?: boolean;
    }
  ) =>
    request<MemoryItem>(`/workspaces/${workspaceId}/memories`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateMemory: (
    memoryId: number,
    payload: Partial<{
      category: MemoryCategory;
      title: string;
      content: string;
      tags: string[];
      status: MemoryStatus;
      is_pinned: boolean;
    }>
  ) =>
    request<MemoryItem>(`/memories/${memoryId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  deleteMemory: (memoryId: number) =>
    request<void>(`/memories/${memoryId}`, { method: "DELETE" }),
  resolveConflict: (
    memoryId: number,
    action: "restore_active" | "confirm_superseded"
  ) =>
    request<MemoryItem>(`/memories/${memoryId}/resolve-conflict`, {
      method: "POST",
      body: JSON.stringify({ action }),
    }),

  // Handoff & Export
  generateHandoff: (
    workspaceId: number,
    payload: { query: string; top_k?: number; max_tokens?: number }
  ) =>
    request<HandoffPack>(`/workspaces/${workspaceId}/handoff`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listHandoffs: (workspaceId: number) =>
    request<HandoffPack[]>(`/workspaces/${workspaceId}/handoffs`),
  getExportUrl: (workspaceId: number, format: "md" | "json" | "xlsx") =>
    `${API_BASE}/workspaces/${workspaceId}/export?format=${format}`,

  // Chat
  listChatMessages: (workspaceId: number) =>
    request<ChatMessage[]>(`/workspaces/${workspaceId}/chat`),
  sendChatMessage: (
    workspaceId: number,
    payload: {
      message: string;
      provider: ChatProvider;
      api_key?: string;
      model?: string;
      save_as_contribution?: boolean;
    }
  ) =>
    request<ChatTurnResponse>(`/workspaces/${workspaceId}/chat`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};

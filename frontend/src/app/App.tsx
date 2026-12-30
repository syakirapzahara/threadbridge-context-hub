import { useCallback, useEffect, useState } from "react";
import {
  FileInput,
  Kanban,
  MessageSquare,
  SendToBack,
} from "lucide-react";
import { api } from "../shared/api/client";
import type {
  ChatMessage,
  ChatProvider,
  Contribution,
  HandoffPack,
  MemoryCategory,
  MemoryItem,
  SourcePlatform,
  Workspace,
} from "../shared/types/api";
import { WorkspaceSidebar } from "../features/workspaces/WorkspaceSidebar";
import { MemoryBoardView } from "../features/memory-board/MemoryBoardView";
import { IngestView } from "../features/ingestion/IngestView";
import { HandoffView } from "../features/handoff/HandoffView";
import { ChatView } from "../features/chat/ChatView";

type TabKey = "memory" | "ingest" | "handoff" | "chat";

const TABS: Array<{ key: TabKey; label: string; icon: typeof Kanban }> = [
  { key: "memory", label: "Memory Board", icon: Kanban },
  { key: "ingest", label: "Ingest Chat", icon: FileInput },
  { key: "handoff", label: "Handoff Pack", icon: SendToBack },
  { key: "chat", label: "Workspace Chat", icon: MessageSquare },
];

export default function App() {
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [activeWorkspaceId, setActiveWorkspaceId] = useState<number | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("memory");

  const [memories, setMemories] = useState<MemoryItem[]>([]);
  const [contributions, setContributions] = useState<Contribution[]>([]);
  const [handoffs, setHandoffs] = useState<HandoffPack[]>([]);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadWorkspaces = useCallback(async () => {
    try {
      const list = await api.listWorkspaces();
      setWorkspaces(list);
      setActiveWorkspaceId((prev) => {
        if (prev && list.some((w) => w.id === prev)) return prev;
        return list[0]?.id ?? null;
      });
      setError(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Cannot reach backend API. Ensure FastAPI is running on port 8000."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  const loadWorkspaceData = useCallback(async (workspaceId: number) => {
    try {
      const [mems, contribs, packs, chats] = await Promise.all([
        api.listMemories(workspaceId),
        api.listContributions(workspaceId),
        api.listHandoffs(workspaceId),
        api.listChatMessages(workspaceId),
      ]);
      setMemories(mems);
      setContributions(contribs);
      setHandoffs(packs);
      setChatMessages(chats);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load workspace data");
    }
  }, []);

  useEffect(() => {
    void loadWorkspaces();
  }, [loadWorkspaces]);

  useEffect(() => {
    if (activeWorkspaceId !== null) {
      void loadWorkspaceData(activeWorkspaceId);
    } else {
      setMemories([]);
      setContributions([]);
      setHandoffs([]);
      setChatMessages([]);
    }
  }, [activeWorkspaceId, loadWorkspaceData]);

  const activeWorkspace =
    workspaces.find((w) => w.id === activeWorkspaceId) ?? null;

  async function handleCreateWorkspace(name: string, description: string) {
    const created = await api.createWorkspace({ name, description });
    await loadWorkspaces();
    setActiveWorkspaceId(created.id);
  }

  async function handleDeleteWorkspace(id: number) {
    await api.deleteWorkspace(id);
    await loadWorkspaces();
  }

  async function handleCreateMemory(payload: {
    category: MemoryCategory;
    title: string;
    content: string;
    tags: string[];
    is_pinned: boolean;
  }) {
    if (activeWorkspaceId === null) return;
    await api.createMemory(activeWorkspaceId, payload);
    await loadWorkspaceData(activeWorkspaceId);
  }

  async function handleTogglePin(item: MemoryItem) {
    if (activeWorkspaceId === null) return;
    await api.updateMemory(item.id, { is_pinned: !item.is_pinned });
    await loadWorkspaceData(activeWorkspaceId);
  }

  async function handleDeleteMemory(id: number) {
    if (activeWorkspaceId === null) return;
    await api.deleteMemory(id);
    await loadWorkspaceData(activeWorkspaceId);
  }

  async function handleRestoreConflict(id: number) {
    if (activeWorkspaceId === null) return;
    await api.resolveConflict(id, "restore_active");
    await loadWorkspaceData(activeWorkspaceId);
  }

  async function handleIngestText(payload: {
    source_platform: SourcePlatform;
    title: string;
    raw_content: string;
  }) {
    if (activeWorkspaceId === null) {
      throw new Error("Select or create a workspace first.");
    }
    const result = await api.ingestText(activeWorkspaceId, payload);
    await loadWorkspaceData(activeWorkspaceId);
    return result;
  }

  async function handleUploadFile(
    file: File,
    sourcePlatform: SourcePlatform,
    title?: string
  ) {
    if (activeWorkspaceId === null) {
      throw new Error("Select or create a workspace first.");
    }
    const result = await api.uploadFile(
      activeWorkspaceId,
      file,
      sourcePlatform,
      title
    );
    await loadWorkspaceData(activeWorkspaceId);
    return result;
  }

  async function handleGenerateHandoff(query: string, topK: number) {
    if (activeWorkspaceId === null) {
      throw new Error("Select or create a workspace first.");
    }
    const pack = await api.generateHandoff(activeWorkspaceId, {
      query,
      top_k: topK,
    });
    await loadWorkspaceData(activeWorkspaceId);
    return pack;
  }

  async function handleSendChat(payload: {
    message: string;
    provider: ChatProvider;
    api_key?: string;
    model?: string;
    save_as_contribution: boolean;
  }) {
    if (activeWorkspaceId === null) {
      throw new Error("Select or create a workspace first.");
    }
    const result = await api.sendChatMessage(activeWorkspaceId, payload);
    await loadWorkspaceData(activeWorkspaceId);
    return result;
  }

  return (
    <div className="flex h-screen overflow-hidden bg-[#F7F8F9] text-zinc-900">
      <WorkspaceSidebar
        workspaces={workspaces}
        activeWorkspaceId={activeWorkspaceId}
        onSelect={setActiveWorkspaceId}
        onCreate={handleCreateWorkspace}
        onDelete={handleDeleteWorkspace}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top bar */}
        <header className="flex h-12 shrink-0 items-center justify-between border-b border-zinc-200 bg-white px-5">
          <div className="min-w-0">
            <h1 className="truncate text-[13.5px] font-semibold text-zinc-900">
              {activeWorkspace ? activeWorkspace.name : "ThreadBridge"}
            </h1>
            {activeWorkspace?.description && (
              <p className="truncate text-[11px] text-zinc-500">
                {activeWorkspace.description}
              </p>
            )}
          </div>

          {activeWorkspace && (
            <nav className="flex items-center gap-1">
              {TABS.map((tab) => {
                const Icon = tab.icon;
                const isActive = activeTab === tab.key;
                return (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setActiveTab(tab.key)}
                    className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition-colors ${
                      isActive
                        ? "bg-zinc-900 text-white"
                        : "text-zinc-600 hover:bg-zinc-100 hover:text-zinc-900"
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    {tab.label}
                  </button>
                );
              })}
            </nav>
          )}
        </header>

        {/* Main workspace canvas */}
        <main className="flex-1 overflow-y-auto p-5">
          {error && (
            <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-700">
              {error}
            </div>
          )}

          {loading ? (
            <div className="py-16 text-center text-xs text-zinc-400">
              Loading workspaces...
            </div>
          ) : !activeWorkspace ? (
            <div className="mx-auto mt-16 max-w-md rounded-md border border-zinc-200 bg-white p-6 text-center">
              <h2 className="text-sm font-semibold text-zinc-900">
                Create your first project workspace
              </h2>
              <p className="mt-1.5 text-xs leading-relaxed text-zinc-500">
                Organize decisions, preferences, facts, and open tasks across ChatGPT, Claude, and Gemini in one structured context hub.
              </p>
            </div>
          ) : (
            <div className="mx-auto max-w-6xl">
              {activeTab === "memory" && (
                <MemoryBoardView
                  memories={memories}
                  onCreateMemory={handleCreateMemory}
                  onTogglePin={handleTogglePin}
                  onDeleteMemory={handleDeleteMemory}
                  onRestoreConflict={handleRestoreConflict}
                />
              )}
              {activeTab === "ingest" && (
                <IngestView
                  contributions={contributions}
                  onIngestText={handleIngestText}
                  onUploadFile={handleUploadFile}
                />
              )}
              {activeTab === "handoff" && (
                <HandoffView
                  workspaceId={activeWorkspace.id}
                  history={handoffs}
                  onGenerate={handleGenerateHandoff}
                />
              )}
              {activeTab === "chat" && (
                <ChatView messages={chatMessages} onSend={handleSendChat} />
              )}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

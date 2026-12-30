export type MemoryCategory = "fact" | "decision" | "preference" | "open_task";
export type MemoryStatus = "active" | "superseded" | "resolved" | "archived";
export type SourcePlatform = "chatgpt" | "claude" | "gemini" | "manual" | "internal_chat";
export type ChatProvider = "local" | "gemini" | "openrouter";

export interface Workspace {
  id: number;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
}

export interface MemoryItem {
  id: number;
  workspace_id: number;
  contribution_id: number | null;
  category: MemoryCategory;
  title: string;
  content: string;
  tags: string[];
  status: MemoryStatus;
  superseded_by_id: number | null;
  supersede_reason: string | null;
  confidence_score: number;
  is_pinned: boolean;
  token_count: number;
  created_at: string;
  updated_at: string;
}

export interface Contribution {
  id: number;
  workspace_id: number;
  source_platform: string;
  title: string;
  raw_token_count: number;
  detected_format: string;
  created_at: string;
}

export interface SupersededNotice {
  superseded_memory_id: number;
  superseded_by_id: number;
  reason: string;
  similarity_score: number;
}

export interface IngestResult {
  contribution: Contribution;
  extracted_memories: MemoryItem[];
  superseded_conflicts: SupersededNotice[];
}

export interface RetrievedMemory {
  memory: MemoryItem;
  relevance_score: number;
}

export interface HandoffPack {
  id: number;
  workspace_id: number;
  query: string;
  selected_memories: RetrievedMemory[];
  selected_memory_ids: number[];
  generated_prompt: string;
  raw_context_tokens: number;
  handoff_tokens: number;
  tokens_saved: number;
  saved_percentage: number;
  created_at: string;
}

export interface ChatMessage {
  id: number;
  workspace_id: number;
  role: "user" | "assistant";
  provider: string;
  content: string;
  used_memory_ids: number[];
  created_at: string;
}

export interface ChatTurnResponse {
  user_message: ChatMessage;
  assistant_message: ChatMessage;
  fallback_used: boolean;
  fallback_reason: string | null;
}

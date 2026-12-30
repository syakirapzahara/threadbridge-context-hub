import { useState } from "react";
import { AlertCircle, KeyRound, Send } from "lucide-react";
import type {
  ChatMessage,
  ChatProvider,
  ChatTurnResponse,
} from "../../shared/types/api";

interface ChatViewProps {
  messages: ChatMessage[];
  onSend: (payload: {
    message: string;
    provider: ChatProvider;
    api_key?: string;
    model?: string;
    save_as_contribution: boolean;
  }) => Promise<ChatTurnResponse>;
}

export function ChatView({ messages, onSend }: ChatViewProps) {
  const [provider, setProvider] = useState<ChatProvider>("local");
  const [apiKey, setApiKey] = useState("");
  const [model, setModel] = useState("");
  const [saveAsContribution, setSaveAsContribution] = useState(false);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    setSending(true);
    setNotice(null);
    try {
      const res = await onSend({
        message: input.trim(),
        provider,
        api_key: provider === "local" ? undefined : apiKey.trim() || undefined,
        model: provider === "local" ? undefined : model.trim() || undefined,
        save_as_contribution: saveAsContribution,
      });
      setInput("");
      if (res.fallback_used && res.fallback_reason) {
        setNotice(res.fallback_reason);
      }
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="flex h-[calc(100vh-8.5rem)] flex-col rounded-md border border-zinc-200 bg-white">
      {/* Provider settings bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-200 bg-zinc-50/70 px-3.5 py-2">
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={provider}
            onChange={(e) => setProvider(e.target.value as ChatProvider)}
            className="rounded border border-zinc-200 bg-white px-2 py-1 text-xs font-medium text-zinc-800 focus:border-zinc-400 focus:outline-none"
          >
            <option value="local">Local Deterministic (Free · No API Key)</option>
            <option value="gemini">Google Gemini (BYOK)</option>
            <option value="openrouter">OpenRouter (BYOK)</option>
          </select>

          {provider !== "local" && (
            <>
              <div className="relative">
                <KeyRound className="pointer-events-none absolute left-2 top-1/2 h-3 w-3 -translate-y-1/2 text-zinc-400" />
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder="API Key (kept in memory only)"
                  className="w-52 rounded border border-zinc-200 bg-white py-1 pl-6 pr-2 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none"
                />
              </div>
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                placeholder={
                  provider === "gemini" ? "gemini-2.0-flash" : "openai/gpt-4o-mini"
                }
                className="w-40 rounded border border-zinc-200 bg-white px-2 py-1 font-mono text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none"
              />
            </>
          )}
        </div>

        <label className="flex items-center gap-1.5 text-[11.5px] text-zinc-600">
          <input
            type="checkbox"
            checked={saveAsContribution}
            onChange={(e) => setSaveAsContribution(e.target.checked)}
            className="rounded border-zinc-300"
          />
          Extract my message into workspace memory
        </label>
      </div>

      {notice && (
        <div className="flex items-center gap-1.5 border-b border-amber-200 bg-amber-50 px-3.5 py-1.5 text-[11.5px] text-amber-800">
          <AlertCircle className="h-3.5 w-3.5 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Message stream */}
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <div className="py-12 text-center">
            <p className="text-xs font-medium text-zinc-700">
              Ask a question grounded in this workspace&apos;s active memory.
            </p>
            <p className="mt-1 text-xs text-zinc-400">
              Local mode synthesizes relevant decisions, preferences, facts, and open tasks with zero API cost.
            </p>
          </div>
        ) : (
          messages.map((msg) => {
            const isUser = msg.role === "user";
            return (
              <div
                key={msg.id}
                className={`flex flex-col ${isUser ? "items-end" : "items-start"}`}
              >
                <div
                  className={`max-w-2xl rounded-md border px-3 py-2 text-xs leading-relaxed ${
                    isUser
                      ? "border-zinc-900 bg-zinc-900 text-white"
                      : "border-zinc-200 bg-zinc-50 text-zinc-800"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{msg.content}</div>
                </div>
                <div className="mt-1 flex items-center gap-2 font-mono text-[10px] text-zinc-400">
                  <span>{isUser ? "you" : msg.provider}</span>
                  {!isUser && msg.used_memory_ids.length > 0 && (
                    <span>
                      grounded by {msg.used_memory_ids.map((id) => `#${id}`).join(", ")}
                    </span>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Composer */}
      <form
        onSubmit={handleSubmit}
        className="flex items-center gap-2 border-t border-zinc-200 p-2.5"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about active decisions, architecture, or next tasks..."
          className="flex-1 rounded border border-zinc-200 bg-zinc-50 px-3 py-1.5 text-xs text-zinc-900 placeholder:text-zinc-400 focus:border-zinc-400 focus:bg-white focus:outline-none"
        />
        <button
          type="submit"
          disabled={sending}
          className="inline-flex items-center gap-1.5 rounded bg-zinc-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-zinc-800 disabled:opacity-50"
        >
          <Send className="h-3.5 w-3.5" />
          {sending ? "Sending..." : "Send"}
        </button>
      </form>
    </div>
  );
}

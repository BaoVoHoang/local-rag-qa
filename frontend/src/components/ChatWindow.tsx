import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { streamChat } from "../api";
import { ChatMessage, Citation } from "../types";
import MessageBubble from "./MessageBubble";

function uid(): string {
  return Math.random().toString(36).slice(2);
}

export default function ChatWindow({ hasDocuments }: { hasDocuments: boolean }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function send() {
    const question = input.trim();
    if (!question || busy) return;
    setInput("");

    const userMsg: ChatMessage = { id: uid(), role: "user", content: question };
    const assistantId = uid();
    setMessages((m) => [
      ...m,
      userMsg,
      { id: assistantId, role: "assistant", content: "", streaming: true, citations: [] },
    ]);
    setBusy(true);

    const update = (fn: (msg: ChatMessage) => ChatMessage) =>
      setMessages((m) => m.map((msg) => (msg.id === assistantId ? fn(msg) : msg)));

    await streamChat(question, {
      onCitations: (c: Citation[]) => update((msg) => ({ ...msg, citations: c })),
      onToken: (t) => update((msg) => ({ ...msg, content: msg.content + t })),
      onError: (m) =>
        update((msg) => ({ ...msg, content: msg.content || m, error: true })),
      onDone: () => {
        update((msg) => ({ ...msg, streaming: false }));
        setBusy(false);
      },
    });
  }

  function onKeyDown(e: KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  }

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 space-y-4 overflow-y-auto p-6">
        {messages.length === 0 && (
          <div className="mx-auto mt-20 max-w-md text-center text-slate-400">
            <p className="text-lg font-medium text-slate-500">
              Ask a question about your documents
            </p>
            <p className="mt-2 text-sm">
              {hasDocuments
                ? "Type a question below to get a cited answer."
                : "Upload a document to get started."}
            </p>
          </div>
        )}
        {messages.map((m) => (
          <MessageBubble key={m.id} message={m} />
        ))}
        <div ref={bottomRef} />
      </div>
      <div className="border-t border-slate-200 bg-white p-4">
        <div className="flex items-end gap-2">
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            rows={1}
            placeholder="Ask about your documents…"
            className="flex-1 resize-none rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-400 focus:outline-none focus:ring-1 focus:ring-indigo-400"
          />
          <button
            onClick={send}
            disabled={busy || !input.trim()}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {busy ? "…" : "Send"}
          </button>
        </div>
        <p className="mt-1 text-xs text-slate-400">
          Enter to send · Shift+Enter for newline
        </p>
      </div>
    </div>
  );
}

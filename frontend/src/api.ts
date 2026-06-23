import { Citation, DocumentInfo, HealthInfo, UploadResponse } from "./types";

// In dev, BASE is "" and relative URLs are proxied to the backend by Vite
// (see vite.config.ts). In a hosted build (e.g. Vercel) there is no same-origin
// backend, so set VITE_API_BASE to the backend's public URL at build time.
const BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\/$/, "");

export async function getHealth(): Promise<HealthInfo> {
  const r = await fetch(`${BASE}/health`);
  if (!r.ok) throw new Error(`health ${r.status}`);
  return r.json();
}

export async function listDocuments(): Promise<DocumentInfo[]> {
  const r = await fetch(`${BASE}/api/documents`);
  if (!r.ok) throw new Error(`documents ${r.status}`);
  return r.json();
}

export async function deleteDocument(docId: string): Promise<void> {
  const r = await fetch(`${BASE}/api/documents/${docId}`, { method: "DELETE" });
  if (!r.ok) throw new Error(`delete ${r.status}`);
}

export function uploadFile(
  file: File,
  onProgress?: (pct: number) => void
): Promise<UploadResponse> {
  // XHR (not fetch) so we get real upload progress events.
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append("file", file);
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${BASE}/api/upload`);
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable && onProgress) {
        onProgress(Math.round((e.loaded / e.total) * 100));
      }
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        let msg = `Upload failed (${xhr.status})`;
        try {
          msg = JSON.parse(xhr.responseText).detail || msg;
        } catch {
          /* keep default */
        }
        reject(new Error(msg));
      }
    };
    xhr.onerror = () => reject(new Error("Network error during upload"));
    xhr.send(form);
  });
}

export interface StreamHandlers {
  onCitations?: (citations: Citation[]) => void;
  onToken?: (text: string) => void;
  onError?: (message: string) => void;
  onDone?: () => void;
}

export async function streamChat(
  question: string,
  handlers: StreamHandlers,
  topK?: number
): Promise<void> {
  try {
    const res = await fetch(`${BASE}/api/chat/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, top_k: topK ?? null }),
    });
    if (!res.ok || !res.body) {
      let msg = `Request failed (${res.status})`;
      try {
        const j = await res.json();
        msg = j.detail || msg;
      } catch {
        /* keep default */
      }
      handlers.onError?.(msg);
      return;
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let idx: number;
      // SSE events are separated by a blank line.
      while ((idx = buffer.indexOf("\n\n")) !== -1) {
        const raw = buffer.slice(0, idx);
        buffer = buffer.slice(idx + 2);
        parseEvent(raw, handlers);
      }
    }
  } catch (e) {
    handlers.onError?.(e instanceof Error ? e.message : "Network error");
  } finally {
    handlers.onDone?.();
  }
}

function parseEvent(raw: string, handlers: StreamHandlers): void {
  let event = "message";
  let data = "";
  for (const line of raw.split("\n")) {
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) data += line.slice(5).trim();
  }
  if (!data) return;
  let payload: { citations?: Citation[]; text?: string; message?: string };
  try {
    payload = JSON.parse(data);
  } catch {
    return;
  }
  if (event === "citations" && payload.citations) handlers.onCitations?.(payload.citations);
  else if (event === "token" && payload.text) handlers.onToken?.(payload.text);
  else if (event === "error" && payload.message) handlers.onError?.(payload.message);
  // The "done" event is handled by the stream ending (finally block).
}

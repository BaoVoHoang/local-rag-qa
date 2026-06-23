import { useState } from "react";
import { deleteDocument } from "../api";
import { DocumentInfo } from "../types";

export default function DocumentList({
  documents,
  onChanged,
}: {
  documents: DocumentInfo[];
  onChanged: () => void;
}) {
  const [busy, setBusy] = useState<string | null>(null);

  async function remove(docId: string) {
    setBusy(docId);
    try {
      await deleteDocument(docId);
      onChanged();
    } finally {
      setBusy(null);
    }
  }

  return (
    <div>
      <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
        Indexed documents ({documents.length})
      </h2>
      {documents.length === 0 && (
        <p className="text-sm text-slate-400">No documents yet.</p>
      )}
      <ul className="space-y-2">
        {documents.map((d) => (
          <li
            key={d.doc_id}
            className="flex items-center justify-between rounded-md border border-slate-200 px-3 py-2"
          >
            <div className="min-w-0">
              <p className="truncate text-sm font-medium">{d.source ?? d.doc_id}</p>
              <p className="text-xs text-slate-400">{d.chunks} chunks</p>
            </div>
            <button
              onClick={() => remove(d.doc_id)}
              disabled={busy === d.doc_id}
              className="ml-2 shrink-0 text-xs text-rose-500 hover:text-rose-700 disabled:opacity-50"
            >
              {busy === d.doc_id ? "…" : "Delete"}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

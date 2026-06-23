import { useState } from "react";
import { Citation } from "../types";

export default function Citations({ citations }: { citations: Citation[] }) {
  const [open, setOpen] = useState(false);
  if (!citations || citations.length === 0) return null;

  return (
    <div className="mt-3 border-t border-slate-200 pt-2">
      <button
        onClick={() => setOpen(!open)}
        className="text-xs font-medium text-indigo-600 hover:text-indigo-800"
      >
        {open ? "Hide" : "Show"} {citations.length} source
        {citations.length > 1 ? "s" : ""}
      </button>
      {open && (
        <ul className="mt-2 space-y-2">
          {citations.map((c) => (
            <li key={c.index} className="rounded-md bg-slate-50 p-2 text-xs">
              <div className="mb-1 flex items-center justify-between text-slate-500">
                <span className="font-semibold text-slate-700">
                  [{c.index}] {c.source ?? "unknown"}
                </span>
                <span>
                  {c.rerank_score != null
                    ? `rerank ${c.rerank_score.toFixed(2)}`
                    : `score ${c.score.toFixed(3)}`}
                </span>
              </div>
              <p className="text-slate-600">{c.text}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

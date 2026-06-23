import { useCallback, useEffect, useState } from "react";
import { getHealth, listDocuments } from "./api";
import { DocumentInfo, HealthInfo } from "./types";
import FileUpload from "./components/FileUpload";
import DocumentList from "./components/DocumentList";
import ChatWindow from "./components/ChatWindow";

export default function App() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [health, setHealth] = useState<HealthInfo | null>(null);

  const refreshDocuments = useCallback(async () => {
    try {
      setDocuments(await listDocuments());
    } catch {
      /* backend likely down; HealthBadge will show it */
    }
  }, []);

  const refreshHealth = useCallback(async () => {
    try {
      setHealth(await getHealth());
    } catch {
      setHealth(null);
    }
  }, []);

  useEffect(() => {
    refreshDocuments();
    refreshHealth();
    const t = setInterval(refreshHealth, 10000);
    return () => clearInterval(t);
  }, [refreshDocuments, refreshHealth]);

  const onChanged = () => {
    refreshDocuments();
    refreshHealth();
  };

  return (
    <div className="flex h-screen bg-slate-100 text-slate-800">
      <aside className="flex w-80 shrink-0 flex-col border-r border-slate-200 bg-white">
        <div className="border-b border-slate-200 p-4">
          <h1 className="text-lg font-semibold">Local RAG</h1>
          <p className="text-xs text-slate-500">Document Q&amp;A · LM Studio</p>
          <HealthBadge health={health} />
        </div>
        <div className="border-b border-slate-200 p-4">
          <FileUpload onUploaded={onChanged} />
        </div>
        <div className="flex-1 overflow-y-auto p-4">
          <DocumentList documents={documents} onChanged={onChanged} />
        </div>
      </aside>
      <main className="min-w-0 flex-1">
        <ChatWindow hasDocuments={documents.length > 0} />
      </main>
    </div>
  );
}

function HealthBadge({ health }: { health: HealthInfo | null }) {
  if (!health) return <Badge color="rose" text="Backend offline" />;
  if (health.lmstudio_reachable) {
    return <Badge color="emerald" text={`LM Studio · ${health.chat_model}`} />;
  }
  return <Badge color="amber" text="LM Studio not reachable" />;
}

function Badge({
  color,
  text,
}: {
  color: "emerald" | "amber" | "rose";
  text: string;
}) {
  const map = {
    emerald: "bg-emerald-100 text-emerald-700",
    amber: "bg-amber-100 text-amber-700",
    rose: "bg-rose-100 text-rose-700",
  } as const;
  return (
    <span
      className={`mt-2 inline-block rounded-full px-2 py-0.5 text-xs font-medium ${map[color]}`}
    >
      {text}
    </span>
  );
}

import { useRef, useState } from "react";
import { uploadFile } from "../api";

export default function FileUpload({ onUploaded }: { onUploaded: () => void }) {
  const [dragging, setDragging] = useState(false);
  const [progress, setProgress] = useState<number | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setError(null);
    for (const file of Array.from(files)) {
      setStatus(`Uploading ${file.name}…`);
      setProgress(0);
      try {
        const res = await uploadFile(file, setProgress);
        setStatus(`Indexed ${res.source} (${res.chunks} chunks)`);
        onUploaded();
      } catch (e) {
        setError(e instanceof Error ? e.message : "Upload failed");
        setStatus(null);
      } finally {
        setProgress(null);
      }
    }
  }

  return (
    <div>
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        onClick={() => inputRef.current?.click()}
        className={`cursor-pointer rounded-lg border-2 border-dashed p-4 text-center text-sm transition ${
          dragging
            ? "border-indigo-400 bg-indigo-50"
            : "border-slate-300 hover:border-slate-400"
        }`}
      >
        <p className="font-medium text-slate-600">Drop files or click to upload</p>
        <p className="mt-1 text-xs text-slate-400">PDF · DOCX · MD · TXT</p>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.md,.txt"
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
      </div>
      {progress !== null && (
        <div className="mt-2 h-1.5 w-full overflow-hidden rounded bg-slate-200">
          <div
            className="h-full bg-indigo-500 transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
      {status && <p className="mt-2 text-xs text-emerald-600">{status}</p>}
      {error && <p className="mt-2 text-xs text-rose-600">{error}</p>}
    </div>
  );
}

export interface Citation {
  index: number;
  source: string | null;
  chunk_index: number | null;
  score: number;
  rerank_score?: number | null;
  text: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  streaming?: boolean;
  error?: boolean;
}

export interface DocumentInfo {
  doc_id: string;
  source: string | null;
  chunks: number;
}

export interface UploadResponse {
  doc_id: string;
  source: string;
  chunks: number;
}

export interface HealthInfo {
  status: string;
  lmstudio_reachable: boolean;
  lmstudio_detail: unknown;
  indexed_chunks: number;
  chat_model: string;
  embed_model: string;
}

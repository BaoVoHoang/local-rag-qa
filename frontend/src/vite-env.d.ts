/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Public base URL of the backend API. Empty in dev (Vite proxies /api). */
  readonly VITE_API_BASE?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}

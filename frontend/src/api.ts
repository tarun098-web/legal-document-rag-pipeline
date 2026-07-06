const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export type DocumentRecord = {
  id: string;
  filename: string;
  content_type: string;
  status: string;
  chunk_count: number;
  created_at: string;
};

export type SourceCitation = {
  chunk_id: string;
  document_id: string;
  document: string;
  page: number | null;
  score: number;
  snippet: string;
};

export type QueryResponse = {
  trace_id: string;
  answer: string;
  status: string;
  sources: SourceCitation[];
  retrieved_context: SourceCitation[];
};

export type QueryTrace = {
  id: string;
  question: string;
  answer: string;
  status: string;
  top_k: number;
  model: string;
  created_at: string;
};

async function parseResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed with ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function getHealth() {
  return parseResponse<Record<string, string>>(await fetch(`${API_BASE_URL}/api/health`));
}

export async function listDocuments() {
  return parseResponse<DocumentRecord[]>(await fetch(`${API_BASE_URL}/api/documents`));
}

export async function uploadDocument(file: File) {
  const form = new FormData();
  form.append("file", file);
  return parseResponse<{ document: DocumentRecord; message: string }>(
    await fetch(`${API_BASE_URL}/api/documents/ingest`, {
      method: "POST",
      body: form
    })
  );
}

export async function askQuestion(question: string, topK: number) {
  return parseResponse<QueryResponse>(
    await fetch(`${API_BASE_URL}/api/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, top_k: topK })
    })
  );
}

export async function listQueryTraces() {
  return parseResponse<QueryTrace[]>(await fetch(`${API_BASE_URL}/api/audit/queries`));
}

export async function runEvaluation(question: string) {
  return parseResponse<{ run_id: string; name: string; metrics: Record<string, number | string>; note: string }>(
    await fetch(`${API_BASE_URL}/api/evaluate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: "frontend-check", cases: question ? [{ question }] : [] })
    })
  );
}

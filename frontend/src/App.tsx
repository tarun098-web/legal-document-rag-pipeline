import {
  Activity,
  Bot,
  Database,
  FileText,
  Gauge,
  History,
  Scale,
  Search,
  UploadCloud
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  askQuestion,
  DocumentRecord,
  getHealth,
  listDocuments,
  listQueryTraces,
  QueryResponse,
  QueryTrace,
  runEvaluation,
  uploadDocument
} from "./api";

type Tab = "query" | "upload" | "documents" | "audit" | "evaluation";

const tabs: Array<{ id: Tab; label: string; icon: typeof Search }> = [
  { id: "query", label: "Ask", icon: Search },
  { id: "upload", label: "Upload", icon: UploadCloud },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "audit", label: "Audit", icon: History },
  { id: "evaluation", label: "Evaluate", icon: Gauge }
];

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>("query");
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [traces, setTraces] = useState<QueryTrace[]>([]);
  const [health, setHealth] = useState<Record<string, string> | null>(null);
  const [question, setQuestion] = useState("When can either party terminate the agreement?");
  const [topK, setTopK] = useState(5);
  const [answer, setAnswer] = useState<QueryResponse | null>(null);
  const [evaluationQuestion, setEvaluationQuestion] = useState("What is the limitation of liability?");
  const [evaluationResult, setEvaluationResult] = useState<Record<string, unknown> | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  const stats = useMemo(
    () => ({
      documents: documents.length,
      chunks: documents.reduce((total, item) => total + item.chunk_count, 0),
      traces: traces.length
    }),
    [documents, traces]
  );

  async function refresh() {
    const [healthData, docsData, tracesData] = await Promise.all([getHealth(), listDocuments(), listQueryTraces()]);
    setHealth(healthData);
    setDocuments(docsData);
    setTraces(tracesData);
  }

  useEffect(() => {
    refresh().catch((error) => setMessage(error.message));
  }, []);

  async function handleAsk(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const result = await askQuestion(question, topK);
      setAnswer(result);
      await refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Query failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleUpload(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setMessage("");
    try {
      const result = await uploadDocument(file);
      setMessage(result.message);
      await refresh();
      setActiveTab("documents");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleEvaluation(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      setEvaluationResult(await runEvaluation(evaluationQuestion));
      await refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Evaluation failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <Scale size={24} />
          </div>
          <div>
            <strong>Legal RAG</strong>
            <span>Grounded document AI</span>
          </div>
        </div>

        <nav>
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                className={activeTab === tab.id ? "nav-item active" : "nav-item"}
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                type="button"
              >
                <Icon size={18} />
                {tab.label}
              </button>
            );
          })}
        </nav>

        <div className="runtime">
          <span className="status-dot" />
          {health ? `${health.llm_model}` : "Backend offline"}
        </div>
      </aside>

      <main>
        <header className="topbar">
          <div>
            <p className="eyebrow">Agentic retrieval system</p>
            <h1>Legal Document RAG Pipeline</h1>
          </div>
          <div className="stat-row">
            <Metric icon={FileText} label="Documents" value={stats.documents.toString()} />
            <Metric icon={Database} label="Chunks" value={stats.chunks.toString()} />
            <Metric icon={Activity} label="Traces" value={stats.traces.toString()} />
          </div>
        </header>

        {message && <div className="notice">{message}</div>}

        {activeTab === "query" && (
          <section className="workspace query-grid">
            <form className="panel question-panel" onSubmit={handleAsk}>
              <div className="panel-heading">
                <Bot size={20} />
                <h2>Ask a grounded legal question</h2>
              </div>
              <textarea value={question} onChange={(event) => setQuestion(event.target.value)} />
              <div className="control-row">
                <label>
                  Top K
                  <input
                    max={12}
                    min={1}
                    onChange={(event) => setTopK(Number(event.target.value))}
                    type="number"
                    value={topK}
                  />
                </label>
                <button className="primary-button" disabled={busy} type="submit">
                  <Search size={18} />
                  {busy ? "Searching" : "Ask"}
                </button>
              </div>
            </form>

            <section className="panel answer-panel">
              <div className="panel-heading">
                <FileText size={20} />
                <h2>Answer</h2>
              </div>
              {answer ? (
                <>
                  <p className="answer-text">{answer.answer}</p>
                  <div className={`status-pill ${answer.status}`}>{answer.status.replace("_", " ")}</div>
                  <h3>Sources</h3>
                  <div className="source-list">
                    {answer.retrieved_context.map((source) => (
                      <article className="source-card" key={source.chunk_id}>
                        <div>
                          <strong>{source.document}</strong>
                          <span>Page {source.page ?? "N/A"} - Score {source.score}</span>
                        </div>
                        <p>{source.snippet}</p>
                      </article>
                    ))}
                  </div>
                </>
              ) : (
                <div className="empty-state">Upload a legal document, then ask a question to see cited answers.</div>
              )}
            </section>
          </section>
        )}

        {activeTab === "upload" && (
          <section className="workspace">
            <div className="upload-zone">
              <UploadCloud size={34} />
              <h2>Upload legal documents</h2>
              <p>PDF, DOCX, TXT, and Markdown files are extracted, chunked, embedded, and logged.</p>
              <input
                accept=".pdf,.docx,.txt,.md,.markdown"
                disabled={busy}
                onChange={(event) => handleUpload(event.target.files?.[0])}
                type="file"
              />
            </div>
          </section>
        )}

        {activeTab === "documents" && (
          <section className="workspace table-panel">
            <h2>Indexed documents</h2>
            <DataTable
              columns={["Filename", "Chunks", "Status", "Created"]}
              rows={documents.map((doc) => [
                doc.filename,
                doc.chunk_count.toString(),
                doc.status,
                new Date(doc.created_at).toLocaleString()
              ])}
            />
          </section>
        )}

        {activeTab === "audit" && (
          <section className="workspace table-panel">
            <h2>Recent query traces</h2>
            <DataTable
              columns={["Question", "Status", "Model", "Created"]}
              rows={traces.map((trace) => [
                trace.question,
                trace.status,
                trace.model,
                new Date(trace.created_at).toLocaleString()
              ])}
            />
          </section>
        )}

        {activeTab === "evaluation" && (
          <section className="workspace query-grid">
            <form className="panel" onSubmit={handleEvaluation}>
              <div className="panel-heading">
                <Gauge size={20} />
                <h2>Run evaluation case</h2>
              </div>
              <textarea value={evaluationQuestion} onChange={(event) => setEvaluationQuestion(event.target.value)} />
              <button className="primary-button" disabled={busy} type="submit">
                <Gauge size={18} />
                Run
              </button>
            </form>
            <section className="panel">
              <h2>Evaluation result</h2>
              {evaluationResult ? <pre>{JSON.stringify(evaluationResult, null, 2)}</pre> : <div className="empty-state">No run yet.</div>}
            </section>
          </section>
        )}
      </main>
    </div>
  );
}

function Metric({ icon: Icon, label, value }: { icon: typeof Activity; label: string; value: string }) {
  return (
    <div className="metric">
      <Icon size={18} />
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function DataTable({ columns, rows }: { columns: string[]; rows: string[][] }) {
  if (rows.length === 0) return <div className="empty-state">No records yet.</div>;
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column}>{column}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              {row.map((cell, cellIndex) => (
                <td key={cellIndex}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

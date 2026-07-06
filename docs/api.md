# API Reference

## `GET /api/health`

Returns service readiness and configured model names.

## `POST /api/documents/ingest`

Multipart form upload.

Field:

- `file`: PDF, DOCX, TXT, or Markdown document.

## `GET /api/documents`

Lists indexed documents with chunk counts.

## `POST /api/query`

Request:

```json
{
  "question": "When can either party terminate the agreement?",
  "top_k": 5
}
```

## `GET /api/audit/queries`

Returns recent query traces.

## `POST /api/evaluate`

Runs evaluation cases and returns metrics.

# P2 implementation plan

Scope: text utilities, /health, /extract, /lostfound/match, /doubts/similar,
optional Groq client and tests. No P3 model, metrics or endpoints.

Decisions: exact unsmoothed TF-IDF tf*log(N/df), including zero vectors when
every document contains the same terms; cosine then returns zero. Jaccard of
two empty sets returns zero for matching. English stopwords from scikit-learn.
Candidates with explicit other subjects are excluded; omitted candidate subject
means the backend already filtered it, preserving the original request schema.
Lost/found uses normalized description and keyword tokens, opposite type only.
Candidate IDs must be unique; deterministic ties use input order.

Thresholds and limits are read from config/platform.json. .env supplies only
Groq credentials/model names. No environment threshold overrides are introduced.
P2 DOC extraction returns 422 with conversion advice; PDF/DOCX/TXT/MD/PY work.
Use loopback binding and no CORS middleware. P4 enforces per-user rate limits.

- [ ] Write tests first for exact algorithms, real file formats, malformed input,
  subject/type boundaries, threshold filtering, mocked Groq/cache/retry/fallback.
- [ ] Implement importable package/config/schemas and shared text processing.
- [ ] Implement extraction with file size, ZIP expansion and page/text limits.
- [ ] Implement a single schema-validated Groq client with 15-second timeout,
  two retries, bounded backoff/429 handling and bounded prompt-hash LRU cache.
  All LLM data is truncated and wrapped in unique untrusted-data delimiters.
- [ ] Wire matching and FastAPI lifespan, safe JSON errors with source, health
  reporting no trained models, and no browser CORS.
- [ ] Run root import, full pytest, offline P1 checks, and live HTTP smoke check.
  Record actual results, update docs, package deliverable and stop before P3.

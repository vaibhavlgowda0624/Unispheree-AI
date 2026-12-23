# P2 AI service

Run from the monorepo root. Editable installation requires the repository's
config/platform.json; distributing a wheel alone is not supported.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts\requirements.txt
.\.venv\Scripts\python.exe -m pip install -e './ai_service[test]'
.\.venv\Scripts\python.exe -c "import ai_service.main"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn ai_service.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs. Firebase, trained models and a Groq key are not
needed. Bind to loopback; no CORS middleware is enabled. The backend will enforce
authentication and per-user rate limits in P4. This is an internal service.

| Route | Behavior |
|---|---|
| GET /health | status, models_loaded (empty in P2), groq_available, source |
| POST /extract | multipart file; text, pages, chars, source |
| POST /lostfound/match | item + others + optional threshold; ranked matches with id/score/source |
| POST /doubts/similar | question + subject + candidates + optional top_n; id/cosine/LLM judgment/source |

All business responses and application errors include source=local or groq.
OpenAPI/Swagger are framework metadata. groq_available means a key is configured,
not proof of connectivity. No models are trained or loaded in P2.
Errors use `{error:{code,message,details?},source:"local"}`; details omit raw input.
Validation/unsupported/unreadable/empty files return 422, size violations 413,
unknown/P3 routes 404. No submitted files are saved to application storage.

## Algorithms and defaults

All thresholds and resource limits come from config/platform.json. P2 does not
read threshold environment variables; restart after configuration changes.
P1's backend YAML remains a later-phase contract; P4 must adapt it to the same
canonical defaults before integration.

Text uses Unicode normalization, lowercase words and sklearn English stopwords.
Sentence splitting is deterministic punctuation/newline splitting; five-word
shingles retain stopwords. TF-IDF is exactly raw tf * log(N/df), without smoothing
or additive IDF. Sparse matrices avoid dense vocabulary allocation. Zero-vector
cosine and empty-set Jaccard are zero. Identical texts alone can have zero cosine
because all terms occur in every document: this follows the specified formula.

Doubts fit against query plus same-subject candidates. Candidate subject is
optional for compatibility with `{id,question}`; omitted subject means the backend
already filtered it. Explicit other subjects are excluded. At most the configured
five candidates above llm_candidate_min are judged. Include cosine >= t_dup OR
Groq duplicate confidence >= llm_duplicate_min. Negative Groq judgments do not
veto local matches. Results remain cosine-ranked, stable on ties, capped by top_n.

Lost/found compares opposite types using the union of normalized description and
keyword tokens. Return Jaccard >= threshold (default t_match), best first. Empty
descriptions and duplicate IDs are rejected. P4 persists matches; AI never writes
to Firestore. TF-IDF is lexical and cannot catch all paraphrases.

## Extraction

Supports text-based PDF (pypdf), DOCX paragraphs/tables (python-docx), and UTF-8,
UTF-8 BOM or BOM-marked UTF-16 TXT/MD/PY. Python text is never executed. File
extensions plus PDF signature/DOCX structure/text decoding are checked; MIME
headers are not trusted. Temporary multipart spools close after each request.

Legacy DOC returns a clear 422 advising conversion to DOCX or text-based PDF.
Scanned/image-only PDFs require OCR; encrypted files are rejected. DOCX pages is
null because rendered pagination is unavailable; PDFs use actual pages, text 1.
DOCX headers, footers, nested tables and embedded objects are not extracted.
Input bytes, text characters, PDF pages, ZIP entries and expanded DOCX bytes are
bounded. Parsers run in worker threads; there is no OS-level hostile-file sandbox.

## Optional Groq

Environment or root .env supplies only the Groq key/model settings; unrelated
Firebase credentials are not loaded into process state. Missing key means no
HTTP call. The client uses JSON object mode and Pydantic validation, configured
15-second HTTP timeout, two retries for transport/429/5xx failures, exponential
backoff and bounded Retry-After handling. Authentication/malformed-response errors
fall back without retry. Tests use httpx.MockTransport, never a real key.

All external text is JSON inside unique UNTRUSTED_DATA delimiters with explicit
instructions to treat it as data. Per-field truncation preserves valid JSON,
candidate IDs, subject and a bounded part of each text field. Cache identity hashes
the full original request, model, task and schema. LRU cache has bounded entries
and TTL and clears at shutdown. No prompts, keys or raw upstream failures are logged.
These measures reduce injection impact; LLM judgments remain advisory.

Enabling Groq sends query/shortlisted candidate text to Groq. Leave the key blank
for local-only processing. Missing key, failure, invalid schema or mismatched IDs
returns local results tagged local. Successful judging tags the envelope groq and
judged rows groq; untouched rows may remain local. There is no embeddings call.
Reference: [Groq JSON mode](https://console.groq.com/docs/structured-outputs).

P3 adds the corpus, fake generators, three trained models, measured metrics,
/integrity/scan, /subject/predict, /summarize, /flashcards, /planner/build and
/doubts/help. No model-quality or latency-target claims are made in P2. Actual
verification is recorded in docs/P2_VERIFICATION.md.

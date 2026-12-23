"""Run from the repository root with the AI service dependencies installed."""
from fastapi.testclient import TestClient
from ai_service.main import app

TEXT = (
    "Database normalization organizes tables by functional dependencies. "
    "A primary key uniquely identifies each row. First normal form requires atomic values. "
    "Second normal form removes partial dependencies on a composite key. "
    "Third normal form removes transitive dependencies. These steps reduce update anomalies. "
    "Indexes speed up lookup but add write cost. A B-tree index helps range queries. "
    "Database transactions group related operations. Atomicity means all operations commit together. "
) * 2

CASES = [
    ("summary", "/summarize", {"text": TEXT, "mode": "abstractive", "k": 3}),
    ("flashcards", "/flashcards", {"text": TEXT, "mode": "all", "max_cards": 3}),
    ("doubt_help", "/doubts/help", {
        "question": "How does database normalization reduce update anomalies?",
        "subject": "DBMS",
        "accepted_answers": [{
            "doubtId": "d1",
            "question": "How does normalization prevent update anomalies?",
            "answer": "Each fact is stored in one relation, so one update avoids conflicting copies.",
        }],
    }),
]

with TestClient(app) as client:
    failed = False
    for name, path, payload in CASES:
        response = client.post(path, json=payload)
        result = response.json()
        source = result.get("source")
        print(f"{name}: HTTP {response.status_code}, source={source}")
        failed |= response.status_code != 200 or source != "groq"
    if failed:
        raise SystemExit("At least one request used the local fallback or failed.")

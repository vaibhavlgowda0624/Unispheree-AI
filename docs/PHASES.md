# Delivery status (MVP)

| Phase | Verified state |
|---|---|
| P1 | Repository, Firebase emulator setup, rules/indexes, seed and launcher. |
| P2 | FastAPI extraction, matching and optional Groq client. |
| P3 | Three trained artifacts and AI endpoints; 69 Python tests passed. Model card documents synthetic corpus and weak summarizer evaluation. |
| P4 | Spring auth, roles, CRUD, upload gate, notifications and storage; Maven tests and selected emulator E2E passed. Actual FCM push unverified. |
| P5/P6 | Flutter web and Android demo build; analyzer clean and 14 Flutter tests passed. Standalone role workflows and optional device-stored Groq key are implemented. Physical review and real notification delivery remain open. |
| P7 | Selected acceptance checks passed in a disposable emulator stack. Full TC01-TC18 coverage, device FCM and production latency unverified. |

The delivery target is a demoable MVP. Later AI tests passed 62 cases and the
separate service returned Groq-sourced summary, flashcards, and doubt help in
live checks. The training results are synthetic measurements, not evidence of
reliable real academic classification. See MODEL_CARD.md and docs/MVP_DEMO.md.

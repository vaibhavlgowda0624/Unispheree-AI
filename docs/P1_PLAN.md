# UniSphere AI P1 implementation plan

Goal: deliver the Windows monorepo foundation, reproducible Firebase demo data,
Firestore access policy, configuration, documentation, and a fail-fast launcher.

Architecture: Flutter calls the backend; the backend owns authorization, Firestore
writes, local uploads and AI requests. The AI service never accesses Firestore.
P1 establishes these boundaries; it does not implement P2-P7 endpoints or screens.

Decisions: Riverpod; emulator-first development; project ID demo-unisphere-ai;
Firestore emulator port 8085 avoids Spring port 8080; all direct client writes
denied. Role-scoped direct reads are defense in depth, not used by the app.
Admin SDK bypasses rules: backend role checks are mandatory in P4.
Six tagger classes exclude Mathematics, which remains in the integrity corpus.
Legacy DOC needs a real converter in P2/P4; do not treat it as DOCX.
Authentication requests will be proxied by the backend to Firebase Auth REST;
FCM delivery/token acquisition requires the platform messaging SDK.

Constraints: Java 17 / Spring Boot 3.5.x; Dart ^3.6.2; free Windows tools;
50 MB uploads; all requested thresholds preserved; no secrets committed.
User has explicitly requested independent decisions and P1 only.

## Tasks

- [x] 1. Write tests for seed idempotence, cloud guardrails, configuration, and
  launcher preflight. Observe failures before implementing scripts.
- [x] 2. Create all configuration and documentation. Preserve report Table 6.5
  fields and document extensions, indexes and backend invariants.
- [x] 3. Implement seed.py with stable IDs, create-only writes, emulator default,
  explicit cloud opt-in, safe dry-run, no password logging and no role overwrite.
- [x] 4. Implement the launcher with .env loading, deterministic working paths,
  port/entry-point/tool preflight, hidden child processes, logs, readiness checks,
  process cleanup and a side-effect-free --check mode.
- [x] 5. Run unit/config checks, emulator security tests, and seed integration
  twice; record exact outcomes and environment limitations. Stop after P1.

Review focus: accidental cloud seeding; existing users/roles overwritten; private
documents exposed; command injection through paths or .env; partial-stack startup.

Verification: python scripts/verify_p1.py; npm run test:emulator;
START_ALL.bat --check (expected nonzero until later phases exist).

## Execution record, 2026-12-08

- Initial tests: failed because scripts/config were not yet implemented.
- Offline verification: all manifests parsed; thresholds and collection rules
  consistent; nine tests passed.
- Live integration: eleven tests passed against local Auth and Firestore emulators,
  including four password logins and create-only seeding across repeat runs.
- Review: replaced a tautological seed-count assertion with exact creation counts
  and real authentication checks. No other important review findings.
- Launcher preflight: correctly refused missing later-phase entry points; no
  child programs started. Maven/Flutter are absent from host PATH; 8080 is in use.
- Environment: Python 3.12, Node 24.18.0, Java 17.0.19. Node 22 is recommended
  because a Firebase CLI dev dependency declares support through Node 22 only;
  the actual emulator suite passed on this host's Node 24.
- Ruling: isolated new deliverable directory rather than a git worktree; no
  existing application checkout was supplied. No cloud account was changed.
- Remaining: P2 next; P3-P7 untouched. Full-stack startup cannot yet be tested.

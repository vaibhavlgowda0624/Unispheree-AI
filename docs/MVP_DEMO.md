# Local MVP demo

## Fastest frontend demo (no Firebase or Spring required)

From a fresh clone, build Flutter web first. The source repository does not
include generated web output:

```powershell
cd app
flutter pub get
flutter build web --release --no-wasm-dry-run --dart-define=DEMO_MODE=true
cd ..
python -m http.server 3000 --bind 127.0.0.1 --directory app/build/web
```

Open `http://localhost:3000` in Chrome or Edge. Select a student, faculty or
admin demo card.
Events, clubs, doubts, notes, Lost & Found, planner and study tools use seeded
interactive demo data. No backend is required. Summary, flashcards, and doubt
help can use Groq after a reviewer saves a key in Profile; otherwise the app
shows labeled `source: demo` results. Do not put a shared key in a public
client build. This mode does not persist records after restart.

## Connected emulator demo

Use Firebase project ID `demo-unisphere-ai` with the local Auth/Firestore
emulators. Backend port 8080 may be occupied; use 18080 as in the verified
integration harness. Run commands from the repository root in separate
PowerShell terminals. Prerequisites are listed in README.md.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts\requirements.txt
.\.venv\Scripts\python.exe -m pip install -e './ai_service[test]'
npm.cmd ci
Copy-Item .env.example .env
```

Edit `.env`: set `SEED_DEMO_PASSWORD` to a unique 12+ character value, keep
`FIREBASE_PROJECT_ID=demo-unisphere-ai` and both emulator hosts. Set
`GROQ_API_KEY` for optional live Groq; the AI service works locally without it.

```powershell
npm.cmd run emulators
```

In a second terminal:

```powershell
.\.venv\Scripts\python.exe scripts\seed.py
.\.venv\Scripts\python.exe -m uvicorn ai_service.main:app --host 127.0.0.1 --port 8000
```

Start Spring in a third terminal with the emulator environment set. The backend
needs the Firebase web API key only for cloud Auth; emulator login works with
the demo project key. Use the same project ID as the seed:

```powershell
$env:FIREBASE_PROJECT_ID='demo-unisphere-ai'
$env:FIREBASE_AUTH_EMULATOR_HOST='127.0.0.1:9099'
$env:FIRESTORE_EMULATOR_HOST='127.0.0.1:8085'
$env:FIREBASE_WEB_API_KEY='demo-key'
$env:AI_SERVICE_URL='http://127.0.0.1:8000'
$env:FCM_ENABLED='false'
mvn -f backend/pom.xml spring-boot:run -Dspring-boot.run.arguments=--server.port=18080
```

Then start Flutter web:

```powershell
cd app
flutter pub get
flutter run -d chrome --web-port=3000 --dart-define=API_BASE_URL=http://127.0.0.1:18080
```

Sign in as `faculty@unisphere.example`, `student@unisphere.example` or
`admin@unisphere.example` with the seeded password. Demonstrate faculty genuine
PDF upload and fake upload block, student doubt/similarity/help, lost/found
matching, planner event clash, summary/flashcards, and admin event creation.

## Verification commands

```powershell
python -c "import ai_service.main"
python -m pytest -q
mvn -f backend/pom.xml verify
cd app
flutter analyze
flutter test
flutter build web --release --no-wasm-dry-run
```

For selected connected acceptance checks, start the emulators, seed accounts,
launch AI and Spring, then run `scripts/e2e.py`. These checks exercise selected
cases; small per-route latency samples do not establish production p95.

Earlier local checks included Python, Maven, Flutter and selected emulator E2E
tests. Later Android demo checks passed 14 Flutter tests, 62 AI tests and APK
signature verification. The separate AI service returned Groq-sourced summary,
flashcards and doubt help in live checks. Physical Android interaction and real
FCM delivery remain unverified. See MODEL_CARD.md for model limits.

# UniSphere AI

UniSphere AI is an academic and campus collaboration project with a Flutter client, Spring Boot API, FastAPI AI service, and Firebase Auth/Firestore integration. It also has a standalone demo with sample campus data. The Android demo can use Groq for summaries, flashcards, and doubt help after a reviewer saves a key on the device.

**Status:** demoable MVP. The standalone demo uses in-memory sample data. The connected stack has automated tests, but production deployment, real push delivery, and a complete physical-device review remain outstanding. The model evaluation in [MODEL_CARD.md](MODEL_CARD.md) uses synthetic data; it does not establish real-world academic accuracy.

## Contents

- [Run modes](#run-modes)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Standalone Flutter demo](#standalone-flutter-demo)
- [Groq setup](#groq-setup)
- [Connected stack](#connected-stack)
- [AI service](#ai-service)
- [Android APK](#android-apk)
- [Verification](#verification)
- [Configuration and security](#configuration-and-security)
- [Known limits](#known-limits)
- [Troubleshooting](#troubleshooting)

## Run modes

| Mode | Components | Use |
| --- | --- | --- |
| Standalone demo | Flutter app with seeded in-memory records | UI review on Android or web; no backend required |
| Connected local stack | Flutter, Spring, FastAPI, Firebase emulators | Auth, persistence, uploads, role rules, and integration development |
| AI service only | FastAPI and trained local artifacts | AI endpoint development and Groq checks |

The standalone app labels illustrative results `source: demo`. With a saved Groq key and network access, summaries, flashcards, and doubt help can return `source: groq`. The connected AI service labels results `source: local` or `source: groq`.

## Project structure

| Path | Purpose |
| --- | --- |
| `app/` | Flutter screens, local demo data, Android/web projects, Groq demo client, widget tests |
| `backend/` | Spring Boot REST API, Firebase token and role checks, files, notifications, Java tests |
| `ai_service/` | FastAPI extraction, integrity, matching, planning, study tools, Groq client, Python tests |
| `ai_service/models/nlp/` | Local model artifacts and measurements; interpret with the model card |
| `config/platform.json` | Canonical AI thresholds, limits, subjects, and Groq defaults |
| `scripts/` | Launch, seed, verification, and end-to-end helpers |
| `tests/` | Foundation and Firebase emulator tests |
| `docs/` | Firebase setup, API, data model, phase history, demo instructions |
| `firestore.rules`, `firestore.indexes.json` | Firestore authorization rules and indexes |

## Requirements

The examples below use Windows PowerShell. The full stack needs Python 3.12, Flutter with Dart 3.6.2 or later, Java 17, Maven 3.9.x, and Node.js 22. Android builds need the Android SDK and accepted licenses. Chrome or Edge is useful for web review. The AI service can run with Python alone, and the standalone Flutter demo can run with Flutter alone.

```powershell
python --version
flutter doctor -v
java -version
mvn -version
node --version
```

Dependencies are recorded in `package-lock.json`, `backend/pom.xml`, `app/pubspec.lock`, and `ai_service/pyproject.toml`. Run commands from the repository root unless a step enters `app/`.

## Standalone Flutter demo

For Chrome:

```powershell
cd app
flutter pub get
flutter run -d chrome --web-port=3000 --dart-define=DEMO_MODE=true
```

For Android, connect a device with USB debugging enabled or start an emulator:

```powershell
flutter devices
flutter run -d <device-id> --dart-define=DEMO_MODE=true
```

Choose **Explore as student**, **Explore as faculty**, or **Explore as admin**. The sample accounts are `student@demo.local`, `faculty@demo.local`, and `admin@demo.local`, all with password `demo1234`. They are demo identities only. Sign out to change roles.

The demo covers events, clubs, notes, assignments, doubts, lost and found, notices, notifications, planner, integrity preview, summary, flashcards, and role-sensitive actions. Edits are kept in memory and reset when the app process restarts. It does not require Firebase, Spring, or FastAPI.

To serve a web release build:

```powershell
cd app
flutter pub get
flutter build web --release --no-wasm-dry-run --dart-define=DEMO_MODE=true
cd ..
python -m http.server 3000 --bind 127.0.0.1 --directory app/build/web
```

Open `http://localhost:3000`. `START_DEMO.bat` is an additional Windows launcher that expects this prebuilt web output and Python AI dependencies; it also starts the local AI service. The Flutter demo itself does not need that service.

## Groq setup

The Android demo has direct Groq chat completion calls for summaries, flashcards, and doubt help. Open **Profile → Groq AI**, enter a key, tap **Save key**, then **Test connection**. Flutter secure storage saves the key on that device. Successful calls show `source: groq`; a missing key, network failure, or invalid result falls back to `source: demo`. Pasted text is wrapped in unique delimiters and explicitly treated as untrusted data in every prompt.

No Groq key is committed or compiled into the APK. Do not publish a reusable shared key to clients. A public release should use a managed server-side proxy or a scoped, revocable client credential. The separate FastAPI service reads `GROQ_API_KEY` from the root `.env` or process environment and keeps it on the service side.

## Connected stack

This mode is for local integration development. Firebase emulators use project ID `demo-unisphere-ai`. The seed script creates example users and documents.

1. Install dependencies from the repository root:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r scripts\requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e './ai_service[test]'
   npm.cmd ci
   Copy-Item .env.example .env
   ```

2. Edit `.env`: set a unique `SEED_DEMO_PASSWORD` of at least 12 characters, keep both emulator hosts for local mode, and optionally set `GROQ_API_KEY`. The file is Git-ignored.
3. Start emulators in one terminal:

   ```powershell
   npm.cmd run emulators
   ```

4. In another terminal, seed and start the application:

   ```powershell
   .\.venv\Scripts\python.exe scripts\seed.py
   .\START_ALL.bat --check
   .\START_ALL.bat
   ```

The launcher starts FastAPI at `127.0.0.1:8000`, Spring at `localhost:8080`, and Flutter web at `localhost:3000`. Logs are in `logs/`; Ctrl+C stops the child processes. The Firebase Emulator UI is at `http://127.0.0.1:4000`. Use the seeded `@unisphere.example` accounts described in [the MVP demo guide](docs/MVP_DEMO.md) and the password you chose. The backend checks Firebase ID tokens and reads roles from Firestore; it does not trust client-supplied roles. See [Firebase setup](docs/FIREBASE_SETUP.md) and [backend API](docs/BACKEND_API.md) for details.

## AI service

To run it independently:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e './ai_service[test]'
.\.venv\Scripts\python.exe -c "import ai_service.main"
.\.venv\Scripts\python.exe -m uvicorn ai_service.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the live OpenAPI schema. Routes include `/health`, `/extract`, `/integrity/scan`, `/subject/predict`, `/lostfound/match`, `/doubts/similar`, `/doubts/help`, `/summarize`, `/flashcards`, and `/planner/build`. AI responses identify `source: local` or `source: groq`. A configured key alone does not prove Groq answered; inspect the response source. Groq errors fall back to local behavior.

## Android APK

```powershell
cd app
flutter pub get
flutter build apk --release --dart-define=DEMO_MODE=true
```

The build writes `app/build/app/outputs/flutter-apk/app-release.apk`. From the repository root, install it with:

```powershell
adb devices
adb install -r app/build/app/outputs/flutter-apk/app-release.apk
```

Or open the APK on the phone with Files and allow installation from that source when Android prompts. The current release configuration uses Android debug signing for review. Replace it with an organization-owned release key, increment the app version, and perform device acceptance testing before production distribution. The Android project includes a local Maven copy of the public desugaring library for builds in restricted environments. See the [client installation and review checklist](docs/CLIENT_INSTALL_AND_REVIEW.md).

## Verification

Run the applicable checks from the repository root:

```powershell
.\.venv\Scripts\python.exe -c "import ai_service.main"
.\.venv\Scripts\python.exe -m pytest -q ai_service/tests
.\.venv\Scripts\python.exe scripts\verify_groq.py
mvn -f backend/pom.xml verify
npm.cmd run test:emulator
cd app
flutter analyze
flutter test
flutter build web --release --no-wasm-dry-run --dart-define=DEMO_MODE=true
flutter build apk --release --dart-define=DEMO_MODE=true
```

`verify_groq.py` requires a configured key and network. It makes three real requests and prints each response source; it exits with an error if one falls back. Python unit tests mock Groq HTTP. Flutter tests mock the Android demo's Groq request and fallback. Emulator tests need Firebase CLI and Java.

The local build previously passed Flutter analysis, **14 Flutter tests**, **62 AI tests**, and APK signature verification. The separate AI service returned `source=groq` for summary, flashcards, and doubt help. Physical Android flows and live Groq from inside the APK still need device review. These are snapshots; rerun the commands for current results. Model methods and limits are in [MODEL_CARD.md](MODEL_CARD.md).

## Configuration and security

- `config/platform.json` is the single source for AI thresholds and limits. The AI service does not override them with threshold environment variables.
- `.env.example` is a template. `.env`, service accounts, keystores, uploads, logs, build outputs, and dependency directories are Git-ignored.
- Uploaded text is untrusted input in LLM prompts. Groq output is validated and advisory; it is not an authorization decision or final integrity verdict.
- Connected mode needs Firebase configuration. Demo mode has sample records in memory and no real multi-user synchronization.
- This repository is public. Never commit a Groq key, Firebase service account, or real student records.

## Known limits

- Demo edits reset when its process restarts; demo integrity scores are illustrative.
- Real FCM push delivery, production hosting, release signing, physical-device acceptance, and production latency targets have not been verified.
- Trained model measurements use synthetic examples. Read the model card before interpreting them as quality claims.
- Direct Groq in the Android demo requires a key entered on the device. A public client release should route cloud AI through a managed service.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| `flutter` not found | Add Flutter `bin` to PATH; run `flutter doctor -v`. |
| Android SDK or license error | Install Android SDK, run `flutter doctor --android-licenses`, then `flutter doctor -v`. |
| APK incompatible | Minimum Android version is API 24 (Android 7.0). |
| Signature mismatch on update | Uninstall the older APK, then install the demo build; local app data is cleared. |
| Groq connection fails | Check network, saved key in Profile, and model access. The app uses labeled demo results until a call succeeds. |
| `source: demo` appears | The standalone app used sample behavior; use Profile's connection test if cloud AI was expected. |
| `START_ALL.bat --check` fails | Read its preflight output for missing tools, emulators, or occupied ports. |
| AI import fails | Install `./ai_service[test]` in the Python environment used by the command. |

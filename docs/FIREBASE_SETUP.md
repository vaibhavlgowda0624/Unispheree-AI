# Firebase setup on Windows 11

## Local, free, no cloud account required

Install Python 3.12, Node.js 22 (recommended), and JDK 17. This repository pins Firebase
CLI 13.35.1 for its Java-17-compatible emulator. It is development tooling only.
Newer CLI/emulator versions may require JDK 21; do not upgrade the lockfile
without rerunning rules tests. The backend stays Java 17 independently.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts\requirements.txt
npm.cmd ci
Copy-Item .env.example .env
# Edit .env and set SEED_DEMO_PASSWORD to a unique 12+ character value.
npm.cmd run emulators
```

Keep that terminal running. In another terminal at the same root:

```powershell
.\.venv\Scripts\python.exe scripts\seed.py --dry-run
.\.venv\Scripts\python.exe scripts\seed.py
```

The seed loads .env but preserves explicit environment variables. Use
http://127.0.0.1:4000 to inspect users/documents. Emulator project ID must be
demo-unisphere-ai everywhere. Auth uses 9099; Firestore uses 8085 to leave Spring
port 8080 free. Emulators bind loopback only. Demo accounts:

| Email | UID | Role |
|---|---|---|
| student@unisphere.example | demo-student | student |
| faculty@unisphere.example | demo-faculty | faculty |
| admin@unisphere.example | demo-admin | admin |
| superadmin@unisphere.example | demo-superadmin | superadmin |

All four use the password you chose; it is never printed or stored in Firestore.
Repeat runs preserve existing passwords and profiles. For persistence, append
`--export-on-exit=emulator-data` to the emulator command; on later runs also append
`--import=emulator-data`. The first import needs an existing export directory.
Integration tests clear the demo database: run them in a disposable emulator,
never against a development dataset you need to keep.

## Cloud project (optional; manual account setup)

1. In [Firebase Console](https://console.firebase.google.com/), create a project
   with display name **Unisphere AI**. Choose a unique project ID (display names
   are not IDs). Use the free Spark plan; Analytics is optional.
2. Build > Authentication > Get started > Sign-in method: enable Email/Password.
   Add the web development host localhost under authorized domains if necessary.
3. Build > Firestore Database: create a database in production mode, choose a
   suitable permanent region, then deploy this repository's rules and indexes.
4. Project settings > General: register Android **com.unisphere.app** and a web
   app. Download Android google-services.json for app/android/app/ during P5.
   This client configuration is not an Admin credential. It must match the app
   package. Web messaging configuration/service worker is implemented in P6.
5. Project settings > Service accounts: generate a key for local development.
   Keep the JSON outside the repository; give the account only the permissions
   required for Auth administration, Firestore and messaging. Never send this
   key to Flutter or the AI service. Do not commit it.
6. Copy .env.example to .env if absent. Set FIREBASE_PROJECT_ID, the web API key
   from project settings, and GOOGLE_APPLICATION_CREDENTIALS to that external
   absolute JSON path. Remove both emulator variables from .env AND the shell.
   Set FCM_ENABLED=true only for real device delivery testing in P4/P7.
7. Deploy explicitly to your project (replace the argument with your actual ID):

```powershell
npx.cmd firebase login
npx.cmd firebase deploy --only firestore:rules,firestore:indexes --project YOUR_PROJECT_ID
```

No deployment is performed by the seed or launcher. .firebaserc remains on the
safe demo project so an omitted --project cannot silently target production.

8. To seed an intentionally selected development cloud project:

```powershell
Remove-Item Env:FIRESTORE_EMULATOR_HOST -ErrorAction SilentlyContinue
Remove-Item Env:FIREBASE_AUTH_EMULATOR_HOST -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe scripts\seed.py --cloud --project YOUR_PROJECT_ID --confirm-project YOUR_PROJECT_ID
```

The credentials project must match. Configure a unique SEED_DEMO_PASSWORD before
running. Do not seed demo privileged accounts into an institution's production
project. The script performs create-only writes and refuses UID/email collisions;
it does not reset existing data or passwords.

## Authentication, rules and messaging boundaries

The backend in P4 proxies email/password login, registration, refresh and password
reset through Firebase Auth REST, then verifies Firebase ID tokens for application
requests. Users cannot pick their role during signup. P1 is not a login server.
Flutter does not call Firestore or the AI service. Firebase Messaging's transport
SDK is necessary to obtain/receive push tokens; app data still goes through Spring.

FCM has no local emulator. Emulator in-app notifications can be tested in P4;
actual pushes require a real project, enabled Cloud Messaging API, permission from
the device/browser user, an Android device with Play services or a supported web
browser, and web VAPID credentials. P1 does not send notifications. No paid
Cloud Functions, Firebase Storage or hosted server is required for this design.

Cloud free quotas still apply. Files are stored on the laptop; a laptop-only
backend is not publicly reachable unless the operator deliberately deploys it.

Official references: [emulator configuration](https://firebase.google.com/docs/emulator-suite/install_and_configure),
[Firestore emulator connection](https://firebase.google.com/docs/emulator-suite/connect_firestore),
[rule conditions and Admin SDK bypass](https://firebase.google.com/docs/firestore/security/rules-conditions).

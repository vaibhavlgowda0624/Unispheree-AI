# UniSphere AI demo APK: installation and client review

## What this build is

`unisphere-ai-demo.apk` is an Android demo (package `com.unisphere.app`, version `0.1.0`, minimum Android API 24 / Android 7.0). It contains sample campus records and runs the demo flows locally. It does not need a backend, campus account, or network connection for those flows. Study previews are labeled `source: demo`; they are not measured model results. Changes to demo records are kept in memory and reset when the app process restarts.

The APK has direct Groq integration for summaries, flashcards, and doubt help. A reviewer can enter a Groq key in **Profile & settings → Groq AI**, save it to Android's secure storage, and tap **Test connection**. When online calls succeed, these results show `source: groq`; when the key is absent or the call fails, they show `source: demo`. The APK does **not** contain the shared Groq API key. The APK is signed with a debug key for review, not a production distribution key.

## Install on an Android phone

1. Build the APK from this repository using the command in the root README, or receive the demo APK from the project maintainer. Copy it onto the phone.
2. Open the downloaded APK from **Files** or the browser's **Downloads** list.
3. If Android blocks the install, open the shown **Settings** link and allow **Install unknown apps** for the app you used to open the APK. Return and tap **Install**. The wording varies by Android version.
4. Tap **Open**, or find **UniSphere AI** in the app drawer.
5. On the sign-in screen, tap **Explore as student**, **Explore as faculty**, or **Explore as admin**. The equivalent sample email addresses are `student@demo.local`, `faculty@demo.local`, and `admin@demo.local`, with password `demo1234`.
6. To switch roles, use the sign-out icon in the top bar, then choose another demo role.
7. For live Groq review, open **Profile** → **Groq AI**, enter a Groq API key, tap **Save key**, then **Test connection**. A successful check says **Groq connection verified**. The key stays on that device until **Remove key** or app data is cleared. Do not distribute a shared key to clients; use a managed proxy for a public release.

If an older APK with the same package was installed under a different signature, uninstall that older copy before installing this one. Uninstalling clears that copy's app data.

### Optional install with Android Debug Bridge

Enable USB debugging on the device, connect it to the computer, accept the device prompt, then run:

```powershell
adb devices
adb install -r app/build/app/outputs/flutter-apk/app-release.apk
```

## Client review checklist

Record **Pass / Fail / Not tested**, the phone model and Android version, and a screenshot or short note for any failure. Restart the app between roles if a screen appears stale.

| Area | Steps | Expected for this demo | Result |
| --- | --- | --- | --- |
| Install and launch | Install APK and open UniSphere AI | Sign-in screen opens without a crash | ☐ Pass ☐ Fail ☐ Not tested |
| Student entry | Tap Explore as student | Student dashboard and navigation appear | ☐ Pass ☐ Fail ☐ Not tested |
| Navigation | Open Home, Events, Clubs, More, Profile; use Android Back | Each screen opens and Back returns sensibly | ☐ Pass ☐ Fail ☐ Not tested |
| Events | Open an event and use Join / request membership where shown | Action completes and the screen remains usable | ☐ Pass ☐ Fail ☐ Not tested |
| Clubs | Open a club and use membership action | Request feedback appears | ☐ Pass ☐ Fail ☐ Not tested |
| Notes | Open the sample note and preview | Note details and preview render | ☐ Pass ☐ Fail ☐ Not tested |
| Assignments | Open the sample assignment | Title, subject, and due date render | ☐ Pass ☐ Fail ☐ Not tested |
| Doubts | Open a doubt; try Get AI help | A labeled demo suggestion appears; it is marked as separate from a faculty answer | ☐ Pass ☐ Fail ☐ Not tested |
| Lost & Found | Open an item; inspect matches and submit a claim if offered | Sample matches and claim feedback appear | ☐ Pass ☐ Fail ☐ Not tested |
| Study summary | Without a Groq key, open Summary & Flashcards; paste at least 60 words and tap Summarize | Summary appears with `source: demo` | ☐ Pass ☐ Fail ☐ Not tested |
| Groq connection | In Profile, save a test Groq key and tap Test connection while online | `Groq connection verified.` appears | ☐ Pass ☐ Fail ☐ Not tested |
| Live summary | With the key configured, summarize at least 60 words in abstractive mode | Result shows `source: groq` | ☐ Pass ☐ Fail ☐ Not tested |
| Live flashcards | With the key configured, generate cards from study text | Cards appear and result shows `source: groq` | ☐ Pass ☐ Fail ☐ Not tested |
| Groq fallback | Turn on airplane mode, repeat a study request | Result still appears and shows `source: demo` | ☐ Pass ☐ Fail ☐ Not tested |
| Flashcards | Use Generate flashcards; tap a card to reveal its answer | Cards are generated from pasted text and can be flipped | ☐ Pass ☐ Fail ☐ Not tested |
| Integrity | Open Integrity Sentinel; scan pasted text and a document | Verdict and evidence fields render, labeled as demo | ☐ Pass ☐ Fail ☐ Not tested |
| Planner | Open Study planner; add tasks and build a plan | Dated slots and guidance appear | ☐ Pass ☐ Fail ☐ Not tested |
| Faculty role | Sign out, Explore as faculty; inspect Notes, Assignments, Doubts | Faculty-only actions are visible; student-only actions are restricted | ☐ Pass ☐ Fail ☐ Not tested |
| Admin role | Sign out, Explore as admin; inspect Manage users and Flagged reports | Admin sections open | ☐ Pass ☐ Fail ☐ Not tested |
| Profile | Edit a field and save; inspect notification controls | Save feedback appears; no crash | ☐ Pass ☐ Fail ☐ Not tested |
| Offline | Turn on airplane mode and repeat summary, flashcards, and navigation | Demo flows still open and return labeled local/demo results | ☐ Pass ☐ Fail ☐ Not tested |
| Small screen | Repeat Home, More, one form, and a result on a compact phone | Controls remain reachable; text is readable without clipping | ☐ Pass ☐ Fail ☐ Not tested |
| Restart | Force close and reopen the app | App launches again; note that in-memory demo edits may reset | ☐ Pass ☐ Fail ☐ Not tested |

## Developer verification and running from source

From the repository root `outputs/unisphere-ai`, with Flutter and the project Python dependencies installed:

```powershell
cd app
flutter analyze --no-pub
flutter test --no-pub
flutter build apk --release --no-pub --dart-define=DEMO_MODE=true
```

The APK is written to `app/build/app/outputs/flutter-apk/app-release.apk`. This project currently uses debug signing for its release build; replace that before production distribution.

To verify the separate Groq-backed AI service, configure `GROQ_API_KEY` in a local `.env` at the repository root, install the AI service dependencies, then run from that root:

```powershell
python -m pytest -q ai_service/tests
python scripts/verify_groq.py
```

The Groq check prints HTTP status and `source` for summary, flashcards, and doubt help. `source=groq` confirms that request used the cloud model; `source=local` means the service fell back. Never send the `.env` file or key to the client.

## Review boundaries

- This demo is for interface and workflow review. It does not provide persistent multi-user campus data or production authentication.
- The separate AI service was verified with real Groq responses. The APK's Groq request handling and fallback passed mocked HTTP tests, but the direct call inside a physical Android installation still needs the phone review above. A production mobile client needs a managed server-side proxy or a scoped, revocable client credential for cloud AI.
- Automated Flutter and Python tests passed on the development computer. Physical installation, device permissions, responsive layout, and all taps still require the phone review above.

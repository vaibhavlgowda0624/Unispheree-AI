# Flutter client

The Flutter app supports two modes:

- **Standalone demo:** `--dart-define=DEMO_MODE=true` uses sample records in memory, demo role cards, and labeled study previews. In Profile, a reviewer can save a Groq key on the device for live summaries, flashcards, and doubt help. A failed cloud request falls back to `source: demo`.
- **Connected:** omit `DEMO_MODE` and set `API_BASE_URL` to the Spring Boot API. Authentication and data then use the backend and Firebase; Android emulators commonly reach a host API at `http://10.0.2.2:8080`.

Run from `app/`:

```powershell
flutter pub get
flutter analyze
flutter test
flutter run -d chrome --web-port=3000 --dart-define=DEMO_MODE=true
flutter build apk --release --dart-define=DEMO_MODE=true
```

The Android package is `com.unisphere.app`. The APK is at `build/app/outputs/flutter-apk/app-release.apk`. The current Gradle release variant uses debug signing for demo review; production distribution needs a release key. See the root [README](../README.md) and [client checklist](../docs/CLIENT_INSTALL_AND_REVIEW.md).

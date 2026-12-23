# Spring Boot boundary

P1 supplies Maven and application configuration. P4 implements the executable
com.unisphere.UniSphereApplication and packages config, security, controller,
service, model/dto, repository, client and storage. Java 17; Spring Boot 3.5.8.

All authenticated endpoints verify Firebase ID tokens, then load users/{uid}.role
from Firestore for each request. Never trust a client-supplied role. Admin SDK
bypasses Firestore rules; method authorization and validation are mandatory.
Public endpoints are limited to health and backend-proxied auth operations, with
rate limiting. Registration always assigns student; superadmin alone may grant
or revoke admin/superadmin roles. Admin may manage student/faculty roles.
Only faculty answer doubts, including when an admin has other elevated powers.

The launcher uses the repo root as cwd, so ./uploads means repo-root uploads.
Secrets and emulator hosts come from process environment. Spring does not load
.env by itself; scripts/start_all.py loads it without overriding environment.
Bind AI requests to localhost, set timeouts, and preserve structured error codes.
FCM stays disabled in emulator mode; real delivery is verified in P4/P7 with
cloud credentials and a real browser/Android token.

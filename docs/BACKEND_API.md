# Backend contract

Port 8080. All routes except auth login/register/refresh/reset/forgot-password and
/actuator/health require Authorization: Bearer Firebase-ID-token. Errors use
`{error:{code,message}}`. Lists return arrays; creates return the stored object
including id. ISO event dates are accepted as strings. Firestore timestamps are
currently serialized by Jackson as timestamp objects.

- POST /api/auth/login {email,password} -> Firebase tokens plus user profile
- POST /api/auth/register {name,email,password} -> same; role always student
- POST /api/auth/forgot-password {email}; POST /api/auth/refresh {refreshToken}
- GET/PATCH /api/auth/profile; PATCH accepts name,phone,branch,year,fcmToken,notificationSettings
- GET/POST /api/events, /clubs, /notices, /assignments
- GET/PATCH/DELETE /api/{resource}/{id}; POST /events/{id}/join, /clubs/{id}/join
- GET /clubs/{id}/memberships; POST /clubs/{id}/memberships/{membershipId}/approve
- GET/POST /clubs/{id}/gallery, /clubs/{id}/posts
- GET /api/users; PATCH /api/users/{id}/role {role}
- GET /api/notes?search=&subject=; POST multipart file,title,subject,visibility,tags(comma-separated),confirmWarning
- GET /api/notes/{id}/preview and /download
- GET/POST multipart /api/assignments/{assignmentId}/submissions
- GET /api/doubts?subject=&unresolved=true; POST {question,subject,tags}
- POST /api/doubts/similar {question,subject}; GET /api/doubts/{id}
- POST /api/doubts/{id}/answers {text}; POST /answers/{answerId}/like or /accept
- POST /api/doubts/{id}/help
- GET /api/lostfound?type=lost|found; POST {type,description,keywords,location,imageUrl}
- GET /api/lostfound/{type}/{id}/matches
- POST /api/lostfound/{type}/{id}/claims {message}; GET /api/lostfound/claims
- POST /api/lostfound/claims/{id}/approve
- POST /api/integrity/scan JSON {text} or multipart file
- POST /api/summarize, /flashcards, /subject/predict; AI JSON request schemas
- POST /api/planner/build; GET/POST /api/planner; GET /api/flashcards; POST /api/flashcards/save
- GET /api/notifications; PATCH /api/notifications/{id} marks read
- GET/POST /api/reports; POST /api/reports/{id}/review
- GET /api/dashboard/overview

Direct client Firestore writes remain forbidden. Server-side scan occurs before
notes are saved. Unknown integrity verdicts fail closed. FCM is controlled by
FCM_ENABLED and user notification settings; failures retain an in-app record.

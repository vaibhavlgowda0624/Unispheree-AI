# Firestore schema and ownership

Source: supplied report section 6.4, Table 6.5, extended by the explicit
implementation request. The request overrides
report inconsistencies, including admin uploads and superadmin support.

IDs are strings. Cross-document IDs are references by convention, not Firestore
foreign keys. The backend validates all references and owns timestamps in UTC.
Date-only planner values use ISO YYYY-MM-DD in Asia/Kolkata; timestamps use native
Firestore Timestamp, not string dates. Seed dry-run uses ISO for readability and
converts date/At fields before writing.

| Collection | Fields (report fields retained, extensions included) |
|---|---|
| users/{authUid} | name, email, role, phone, branch, year, fcmToken, subjects[], notificationSettings{events,reminders,doubts,reports}, createdAt, updatedAt |
| events | title, description, venue, date, clubId?, joined[uid], ownerId, bannerUrl?, createdAt |
| clubs | name, description, category, adminUid, memberCount, logoUrl?, createdAt |
| memberships | clubId, userId, role, status(PENDING/APPROVED/REJECTED), joinedAt |
| notes | title, titleLower, subject, ownerId, filePath, visibility(campus/private), tags[], verdict, pScore, score, reviewWarning, createdAt |
| assignments | title, description, subject, dueDate, ownerId, filePath?, createdAt |
| submissions | assignmentId, studentId, filePath, submittedAt, status |
| lost_items / found_items | type(lost/found), description, keywords[], location, ownerId, imageUrl?, status(open/claimed/closed), createdAt |
| matches | lostItemId, foundItemId, score, status(suggested/dismissed/claimed), createdAt |
| claims | itemId, itemType, itemOwnerId, claimantId, message, status(PENDING/APPROVED/REJECTED), createdAt |
| doubts | question, subject, tags[], askedBy, status(OPEN/ANSWERED/ESCALATED), resolved, similarDoubtIds[], answerCount, acceptedAnswerId?, createdAt, updatedAt, escalatedAt? |
| doubts/{doubtId}/answers | text, authorId, authorRole, votes[uid], accepted, createdAt |
| similarityReports | ownerId, documentId?, verdict, pReal, score, subScores{}, flags[], overlaps[], paraphrase?, createdAt |
| reports | noteId, userId, reason, details, status(OPEN/REVIEWED/DISMISSED), reviewedBy?, reviewedAt?, createdAt |
| notifications | userId, title, body, type, read, createdAt, scheduledAt?, deliveryStatus(PENDING/SENT/FAILED/SKIPPED), deliveryKey?, attempts, lastAttemptAt? |
| studyPlans | ownerId, tasks[], hoursPerDay, today, slots[], warnings[], perSubjectHours{}, explanation?, createdAt, updatedAt |
| flashcards | ownerId, noteId?, title, mode, cards[], source, createdAt |
| club_gallery | clubId, type, url, thumbnailUrl?, uploaderId, createdAt |
| club_posts | clubId, authorId, content, images[], createdAt |
| notices | title, body, ownerId, createdAt, expiresAt? |

Firestore creates collections when the first document is written. P1 declares all
collections in config/rules/schema; it seeds only real demo records. Empty
collections do not need dummy documents. No note/file/ML result is seeded before
the real publish gate and models exist.

## Invariants to enforce in P4

- Registration is student-only. Admin manages student/faculty; superadmin manages
  privileged roles. No self-promotion or demotion of the last superadmin.
- Only faculty answer; OPEN -> ANSWERED or OPEN -> ESCALATED -> ANSWERED.
  resolved means accepted answer, not merely answered. Answer count and escalation
  transitions require transactions; repeated scheduler runs cannot duplicate alerts.
- Notes require a successful server scan: FAKE cannot be saved; SUSPICIOUS needs
  explicit confirmation and reviewWarning. pScore is probability in [0,1]; score
  is [0,100]. Paths are server-created UUID paths, not user-provided filenames.
- Membership ID is clubId_userId. Matches use deterministic lostId_foundId IDs.
  Member counts, joined arrays, votes and accept operations are transactional.
- Notifications honor user settings. Stable deliveryKey prevents duplicate
  dispatch; FCM failure does not remove the in-app notification.
- Planner task records add subject (default General) to support per-subject totals;
  events are fetched from registered events on the backend, not trusted client data.
- Keep text excerpts/PII private. Personal plans/cards/notifications are owner-only,
  including against admin direct reads. Reviewers can read reports.

## Rules and indexes

Every client write is denied, including admin writes: writes must go through the
backend. Direct reads are role/ownership scoped as a second layer. The app does
not use direct reads. The Admin SDK bypasses rules, so backend tests remain essential.
Rules are not query filters; any direct test query must constrain owner/visibility.

firestore.indexes.json covers role/name, campus and club events, membership
approval, note subject/tag/title prefix browsing, submission ownership, lost/found
status, match score ordering, claims, escalation, reports, reminders, and owner
timelines. Firestore does not provide arbitrary full-text search: P4 must implement
bounded backend search or title-prefix querying; do not promise substring indexes.
Emulators do not enforce composite index availability; deploy indexes and verify
actual P4 query shapes against the cloud before claiming production query coverage.

The seed creates 4 users, 2 events, 1 club, 1 membership, 2 doubts, 1 accepted
faculty answer and 1 notice. Existing records are preserved without resetting
passwords, roles, content or event dates. For a fresh relative-date demo use a fresh
emulator dataset. Seeding is retry-safe, not atomic across Auth and Firestore.

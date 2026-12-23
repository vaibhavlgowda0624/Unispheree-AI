"""Create demo data without replacing existing accounts or documents."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]


def validate_target(project, cloud, confirmation, env):
    if not re.fullmatch(r'[a-z][a-z0-9-]{4,28}[a-z0-9]', project):
        raise ValueError('Invalid Firebase project ID.')
    if cloud:
        if project.startswith('demo-') or confirmation != project:
            raise ValueError('Cloud seeding requires --confirm-project matching a non-demo project.')
        if any(env.get(k) for k in ('FIRESTORE_EMULATOR_HOST', 'FIREBASE_AUTH_EMULATOR_HOST')):
            raise ValueError('Remove both emulator variables before cloud seeding.')
        path = env.get('GOOGLE_APPLICATION_CREDENTIALS', '')
        if not path or not Path(path).is_file():
            raise ValueError('Cloud seeding requires an existing service-account credentials file.')
        credentials = json.loads(Path(path).read_text(encoding='utf-8'))
        if credentials.get('project_id') != project:
            raise ValueError('Credentials project_id must match --project.')
    else:
        if not project.startswith('demo-'):
            raise ValueError('Local mode only accepts demo-* projects; cloud requires explicit opt-in.')
        for key, default in [('FIRESTORE_EMULATOR_HOST', '127.0.0.1:8085'),
                             ('FIREBASE_AUTH_EMULATOR_HOST', '127.0.0.1:9099')]:
            value = env.get(key) or default
            if not re.fullmatch(r'(127\.0\.0\.1|localhost):[0-9]{1,5}', value):
                raise ValueError('Emulators must use a loopback host:port without a URL scheme.')
            if not 1 <= int(value.rsplit(':', 1)[1]) <= 65535:
                raise ValueError('Invalid emulator port.')
            env[key] = value


def build_seed(now=None):
    now = now or datetime.now(timezone.utc).isoformat()
    instant = datetime.fromisoformat(now)
    users = []
    documents = []
    for role in ('student', 'faculty', 'admin', 'superadmin'):
        uid = 'demo-' + role
        user = {'uid': uid, 'email': role + '@unisphere.example',
                'name': 'Demo ' + role.title(), 'role': role}
        users.append(user)
        profile = {k: v for k, v in user.items() if k != 'uid'}
        profile.update(phone='', branch='Computer Applications', year=1,
                       fcmToken=None, subjects=['DBMS'] if role == 'faculty' else [],
                       notificationSettings={'events': True, 'reminders': True,
                                             'doubts': True, 'reports': True},
                       createdAt=now, updatedAt=now)
        documents.append({'path': 'users/' + uid, 'data': profile})
    data = {
        'clubs/demo-computing': {'name': 'Computing Society', 'description': 'Peer learning and campus projects.',
            'category': 'Technical', 'adminUid': 'demo-admin', 'memberCount': 1, 'logoUrl': None, 'createdAt': now},
        'memberships/demo-computing_demo-student': {'clubId': 'demo-computing', 'userId': 'demo-student',
            'role': 'member', 'status': 'APPROVED', 'joinedAt': now},
        'events/demo-dbms-workshop': {'title': 'DBMS normalization workshop',
            'description': 'Practice functional dependencies and normal forms.', 'venue': 'Lab 1',
            'date': (instant + timedelta(days=3)).isoformat(), 'clubId': 'demo-computing',
            'joined': ['demo-student'], 'ownerId': 'demo-admin', 'bannerUrl': None, 'createdAt': now},
        'events/demo-campus-meet': {'title': 'Campus project meetup', 'description': 'Share project ideas.',
            'venue': 'Seminar Hall', 'date': (instant + timedelta(days=7)).isoformat(), 'clubId': None,
            'joined': [], 'ownerId': 'demo-admin', 'bannerUrl': None, 'createdAt': now},
        'doubts/demo-normalization': {'question': 'Why does normalization reduce update anomalies?',
            'subject': 'DBMS', 'tags': ['normalization'], 'askedBy': 'demo-student', 'status': 'ANSWERED',
            'resolved': True, 'similarDoubtIds': [], 'answerCount': 1,
            'acceptedAnswerId': 'demo-answer', 'createdAt': now, 'updatedAt': now},
        'doubts/demo-normalization/answers/demo-answer': {'text': 'Normalization separates facts by their dependencies. '
            'Storing a department name once in a department relation avoids inconsistent updates across student rows.',
            'authorId': 'demo-faculty', 'authorRole': 'faculty', 'votes': [], 'accepted': True, 'createdAt': now},
        'doubts/demo-indexes': {'question': 'How does a B-tree index speed up range queries?', 'subject': 'DBMS',
            'tags': ['indexes'], 'askedBy': 'demo-student', 'status': 'OPEN', 'resolved': False,
            'similarDoubtIds': [], 'answerCount': 0, 'acceptedAnswerId': None, 'createdAt': now, 'updatedAt': now},
        'notices/demo-welcome': {'title': 'Welcome to UniSphere AI', 'body': 'Join the computing workshop.',
            'ownerId': 'demo-admin', 'createdAt': now, 'expiresAt': (instant + timedelta(days=30)).isoformat()}
    }
    documents.extend({'path': path, 'data': fields} for path, fields in data.items())
    return {'users': users, 'documents': documents}


def create_document(reference, data, already_exists):
    try:
        reference.create(data)
        return True
    except already_exists:
        return False


def timestamps(value, key=''):
    if isinstance(value, dict):
        return {k: timestamps(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [timestamps(v) for v in value]
    if isinstance(value, str) and (key.endswith('At') or key == 'date'):
        return datetime.fromisoformat(value)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', help='Defaults to FIREBASE_PROJECT_ID or demo-unisphere-ai')
    parser.add_argument('--dry-run', action='store_true', help='Print data only; no SDK, credentials or network needed')
    parser.add_argument('--cloud', action='store_true')
    parser.add_argument('--confirm-project')
    args = parser.parse_args()
    payload = build_seed()
    if args.dry_run:
        print(json.dumps(payload, indent=2))
        return 0
    try:
        from dotenv import load_dotenv
        load_dotenv(ROOT / '.env', override=False)
        project = args.project or os.environ.get('FIREBASE_PROJECT_ID', 'demo-unisphere-ai')
        validate_target(project, args.cloud, args.confirm_project, os.environ)
        password = os.environ.get('SEED_DEMO_PASSWORD', '')
        if len(password) < 12:
            raise ValueError('Set SEED_DEMO_PASSWORD to a unique value of at least 12 characters.')
        import firebase_admin
        from firebase_admin import auth, credentials, firestore
        from google.api_core.exceptions import AlreadyExists
        from google.auth.credentials import AnonymousCredentials
        if args.cloud:
            cred = credentials.Certificate(os.environ['GOOGLE_APPLICATION_CREDENTIALS'])
        else:
            class EmulatorCredential(credentials.Base):
                def get_credential(self):
                    return AnonymousCredentials()
            cred = EmulatorCredential()
        app = firebase_admin.initialize_app(cred, {'projectId': project})
        try:
            db = firestore.client(app)
            # Check every account before mutating anything, so collisions do not
            # silently attach privileged profiles to unrelated existing users.
            existing = set()
            for user in payload['users']:
                try:
                    record = auth.get_user(user['uid'], app=app)
                    if record.email != user['email']:
                        raise ValueError('A reserved seed UID belongs to a different email; seed aborted.')
                    existing.add(user['uid'])
                except auth.UserNotFoundError:
                    try:
                        auth.get_user_by_email(user['email'], app=app)
                    except auth.UserNotFoundError:
                        continue
                    raise ValueError('A demo email already belongs to a different UID; seed aborted.')
            created_users = 0
            for user in payload['users']:
                if user['uid'] not in existing:
                    auth.create_user(uid=user['uid'], email=user['email'], password=password,
                                     display_name=user['name'], email_verified=True, app=app)
                    created_users += 1
            created_docs = sum(create_document(db.document(d['path']), timestamps(d['data']), AlreadyExists)
                               for d in payload['documents'])
            print(json.dumps({'project': project, 'mode': 'cloud' if args.cloud else 'emulator',
                              'created_users': created_users, 'created_documents': created_docs,
                              'existing_documents_preserved': len(payload['documents']) - created_docs}))
        finally:
            firebase_admin.delete_app(app)
        return 0
    except (ValueError, ImportError) as exc:
        print('Seed refused: ' + str(exc), file=sys.stderr)
        return 2
    except Exception as exc:
        # SDK exception messages can contain account identifiers: log type only.
        print('Seed failed (' + type(exc).__name__ + '). Check emulator connectivity or cloud credentials. '
              'Existing records were not replaced; rerunning safely completes missing records.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())

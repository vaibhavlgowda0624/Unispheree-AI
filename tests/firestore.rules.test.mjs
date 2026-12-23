import {readFile} from 'node:fs/promises';
import {after, before, test} from 'node:test';
import {initializeTestEnvironment, assertFails, assertSucceeds} from '@firebase/rules-unit-testing';
import {doc, getDoc, setDoc, updateDoc, deleteDoc} from 'firebase/firestore';

let env;
before(async () => {
  if (!process.env.FIRESTORE_EMULATOR_HOST) throw new Error('Run npm run test:emulator; no cloud tests allowed.');
  const [host, port] = process.env.FIRESTORE_EMULATOR_HOST.split(':');
  env = await initializeTestEnvironment({projectId: 'demo-unisphere-ai',
    firestore: {host, port: Number(port), rules: await readFile('firestore.rules', 'utf8')}});
  await env.clearFirestore();
  await env.withSecurityRulesDisabled(async context => {
    const db = context.firestore();
    for (const role of ['student', 'faculty', 'admin', 'superadmin']) {
      await setDoc(doc(db, 'users', role), {role, email: `${role}@unisphere.example`});
    }
    await setDoc(doc(db, 'users/other'), {role: 'student'});
    const data = {
      'events/one': {title: 'Workshop'},
      'notes/private': {ownerId: 'faculty', visibility: 'private', verdict: 'REAL', reviewWarning: false},
      'notes/campus': {ownerId: 'faculty', visibility: 'campus', verdict: 'REAL', reviewWarning: false},
      'notes/fake': {ownerId: 'faculty', visibility: 'campus', verdict: 'FAKE', reviewWarning: false},
      'notifications/private': {userId: 'student'}, 'studyPlans/private': {ownerId: 'student'},
      'flashcards/private': {ownerId: 'student'}, 'reports/private': {userId: 'student'},
      'similarityReports/private': {ownerId: 'student'},
      'clubs/one': {adminUid: 'admin'},
      'memberships/one': {userId: 'student', clubId: 'one'},
      'assignments/one': {ownerId: 'faculty'},
      'submissions/one': {studentId: 'student', assignmentId: 'one'},
      'lost_items/one': {ownerId: 'student'}, 'found_items/one': {ownerId: 'other'},
      'matches/one': {lostItemId: 'one', foundItemId: 'one'},
      'claims/one': {claimantId: 'student', itemOwnerId: 'other'},
      'doubts/one/answers/one': {authorId: 'faculty'}
    };
    for (const [path, fields] of Object.entries(data)) await setDoc(doc(db, path), fields);
  });
});
after(async () => { if (env) await env.cleanup(); });
const db = uid => env.authenticatedContext(uid).firestore();

test('anonymous and unprovisioned identities cannot read campus data', async () => {
  await assertFails(getDoc(doc(env.unauthenticatedContext().firestore(), 'events/one')));
  await assertFails(getDoc(doc(db('unknown'), 'events/one')));
});
test('all provisioned roles can read events and campus notes', async () => {
  for (const role of ['student', 'faculty', 'admin', 'superadmin']) {
    await assertSucceeds(getDoc(doc(db(role), 'events/one')));
    await assertSucceeds(getDoc(doc(db(role), 'notes/campus')));
  }
});
test('student cannot read private or fake notes; owner can read private', async () => {
  await assertFails(getDoc(doc(db('student'), 'notes/private')));
  await assertFails(getDoc(doc(db('student'), 'notes/fake')));
  await assertSucceeds(getDoc(doc(db('faculty'), 'notes/private')));
});
test('profiles are limited to self and administrative roles', async () => {
  await assertSucceeds(getDoc(doc(db('student'), 'users/student')));
  await assertFails(getDoc(doc(db('student'), 'users/other')));
  await assertFails(getDoc(doc(db('faculty'), 'users/student')));
  await assertSucceeds(getDoc(doc(db('admin'), 'users/student')));
  await assertSucceeds(getDoc(doc(db('superadmin'), 'users/student')));
});
test('even administrators cannot read another user personal planner, cards or notifications', async () => {
  for (const collection of ['notifications', 'studyPlans', 'flashcards']) {
    await assertSucceeds(getDoc(doc(db('student'), collection, 'private')));
    await assertFails(getDoc(doc(db('other'), collection, 'private')));
    await assertFails(getDoc(doc(db('admin'), collection, 'private')));
  }
});
test('reports are visible to their author and reviewers only', async () => {
  for (const collection of ['reports', 'similarityReports']) {
    await assertSucceeds(getDoc(doc(db('faculty'), collection, 'private')));
    await assertFails(getDoc(doc(db('other'), collection, 'private')));
  }
});
test('membership, submission and claim ownership is enforced', async () => {
  for (const collection of ['memberships', 'submissions']) {
    await assertSucceeds(getDoc(doc(db('student'), collection, 'one')));
    await assertFails(getDoc(doc(db('other'), collection, 'one')));
  }
  await assertSucceeds(getDoc(doc(db('faculty'), 'submissions/one')));
  await assertSucceeds(getDoc(doc(db('admin'), 'memberships/one')));
  await assertSucceeds(getDoc(doc(db('other'), 'claims/one')));
  await assertFails(getDoc(doc(db('faculty'), 'claims/one')));
  await assertSucceeds(getDoc(doc(db('student'), 'matches/one')));
  await assertSucceeds(getDoc(doc(db('other'), 'matches/one')));
  await assertFails(getDoc(doc(db('faculty'), 'matches/one')));
});
test('role escalation, fake publishing and faculty direct answers cannot bypass backend', async () => {
  await assertFails(updateDoc(doc(db('student'), 'users/student'), {role: 'superadmin'}));
  await assertFails(setDoc(doc(db('faculty'), 'notes/forged'), {verdict: 'REAL', ownerId: 'faculty'}));
  await assertFails(setDoc(doc(db('faculty'), 'doubts/one/answers/two'), {text: 'Bypass'}));
  await assertFails(updateDoc(doc(db('admin'), 'users/student'), {role: 'faculty'}));
});
test('all documented collections reject direct create/update/delete for every role', async () => {
  const cfg = JSON.parse(await readFile('config/platform.json', 'utf8'));
  for (const role of ['student', 'faculty', 'admin', 'superadmin']) {
    for (const collection of cfg.collections) {
      await assertFails(setDoc(doc(db(role), collection, 'forged'), {ownerId: role, userId: role}));
    }
    await assertFails(updateDoc(doc(db(role), 'events/one'), {title: 'Changed'}));
    await assertFails(deleteDoc(doc(db(role), 'events/one')));
  }
});
test('unknown collections and nested paths default deny', async () => {
  await assertFails(getDoc(doc(db('admin'), 'secrets/one')));
  await assertFails(getDoc(doc(db('student'), 'users/student/private/one')));
});

import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {existsSync} from 'node:fs';
import {resolve} from 'node:path';
import {randomBytes} from 'node:crypto';
import {initializeTestEnvironment} from '@firebase/rules-unit-testing';
import {doc, getDoc, updateDoc} from 'firebase/firestore';

test('seed twice preserves existing profile edits and creates no duplicate documents', async () => {
  assert.match(process.env.FIRESTORE_EMULATOR_HOST || '', /^(127\.0\.0\.1|localhost):\d+$/);
  assert.match(process.env.FIREBASE_AUTH_EMULATOR_HOST || '', /^(127\.0\.0\.1|localhost):\d+$/);
  const localPython = resolve('.venv/Scripts/python.exe');
  const python = process.env.PYTHON || (existsSync(localPython) ? localPython : 'python');
  const env = {...process.env, SEED_DEMO_PASSWORD: randomBytes(24).toString('base64url'),
    FIREBASE_PROJECT_ID: 'demo-unisphere-ai'};
  function seed() {
    const result = spawnSync(python, ['scripts/seed.py'], {env, encoding: 'utf8', timeout: 60000});
    assert.equal(result.status, 0, result.stderr || result.error?.message);
    return JSON.parse(result.stdout);
  }
  const first = seed();
  assert.equal(first.created_users, 4, 'This integration test requires a fresh Auth emulator.');
  assert.equal(first.created_documents, 12);
  for (const role of ['student', 'faculty', 'admin', 'superadmin']) {
    const response = await fetch(`http://${env.FIREBASE_AUTH_EMULATOR_HOST}/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-key`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({email: `${role}@unisphere.example`, password: env.SEED_DEMO_PASSWORD, returnSecureToken: true})
    });
    assert.equal(response.status, 200, `Seeded ${role} must be able to log in.`);
    const account = await response.json();
    assert.equal(account.localId, `demo-${role}`);
    assert.ok(account.idToken);
  }
  const [host, port] = process.env.FIRESTORE_EMULATOR_HOST.split(':');
  const testEnv = await initializeTestEnvironment({projectId: 'demo-unisphere-ai', firestore: {host, port: +port}});
  try {
    await testEnv.withSecurityRulesDisabled(async context => {
      const ref = doc(context.firestore(), 'users/demo-student');
      await updateDoc(ref, {name: 'Preserve this edit', role: 'faculty'});
      const second = seed();
      assert.equal(second.created_users, 0);
      assert.equal(second.created_documents, 0);
      assert.equal(second.existing_documents_preserved, 12);
      const profile = (await getDoc(ref)).data();
      assert.equal(profile.name, 'Preserve this edit');
      assert.equal(profile.role, 'faculty');
      assert.equal(typeof profile.createdAt.toDate, 'function');
      // Restore the intentional test edit, not an application seed behavior.
      await updateDoc(ref, {name: 'Demo Student', role: 'student'});
    });
  } finally { await testEnv.cleanup(); }
});

import 'package:flutter_test/flutter_test.dart';
import 'package:unisphere_app/core/demo_api.dart';

void main() {
  test('demo has distinct student, faculty and admin identities', () async {
    final api = DemoApi();
    for (final role in ['student', 'faculty', 'admin']) {
      final user = await api.login('$role@demo.local', 'demo1234');
      expect(user['role'], role);
      expect((await api.get('/events') as List).isNotEmpty, true);
    }
  });

  test('demo rejects invalid password and student publication', () async {
    final api = DemoApi();
    await expectLater(api.login('student@demo.local', 'bad'), throwsStateError);
    await api.login('student@demo.local', 'demo1234');
    await expectLater(api.post('/notes', {'title': 'Sample', 'file': 'sample.txt'}), throwsStateError);
  });

  test('demo event join updates the visible event', () async {
    final api = DemoApi();
    await api.login('student@demo.local', 'demo1234');
    await api.post('/events/event1/join', {});
    final event = await api.get('/events/event1') as Map;
    expect(event['joined'], contains('student1'));
  });

  test('sample AI output is explicitly marked demo', () async {
    final api = DemoApi();
    await api.login('student@demo.local', 'demo1234');
    expect(api.scan({'text': 'Lorem ipsum filler'})['source'], 'demo');
    expect(api.scan({'text': 'Lorem ipsum filler'})['verdict'], 'FAKE');
  });
}

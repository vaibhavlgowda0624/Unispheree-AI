import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:unisphere_app/core/api.dart';
import 'package:unisphere_app/features/auth/presentation/auth.dart';
import 'package:unisphere_app/features/study/presentation/tools.dart';
import 'package:unisphere_app/features/campus/presentation/home.dart';

void main() {
  test('Role gates protect faculty upload and administration', () {
    expect(canPublish('student'), false);
    expect(canPublish('faculty'), true);
    expect(isAdmin('faculty'), false);
    expect(isAdmin('superadmin'), true);
  });
  test('Publish verdict labels enforce the three states', () {
    expect(publishLabel('REAL'), 'PUBLISH VERIFIED NOTE');
    expect(publishLabel('SUSPICIOUS'), 'PUBLISH WITH REVIEW WARNING');
    expect(publishLabel('FAKE'), 'FAKE NOTES — PUBLISHING BLOCKED');
  });
  testWidgets('Login validates empty credentials', (tester) async {
    await tester.pumpWidget(
        const ProviderScope(child: MaterialApp(home: AuthScreen())));
    await tester.tap(find.text('Sign in'));
    await tester.pump();
    expect(find.text('Enter a valid email'), findsOneWidget);
    expect(find.text('Use at least 6 characters'), findsOneWidget);
  });
  testWidgets('Flashcards reveal the answer when tapped', (tester) async {
    await tester.pumpWidget(const MaterialApp(
        home: Scaffold(
            body: FlashcardDeck(cards: [
      {'question': 'What is FIFO?', 'answer': 'First in first out'}
    ]))));
    expect(find.text('What is FIFO?'), findsOneWidget);
    await tester.tap(find.text('What is FIFO?'));
    await tester.pump();
    expect(find.text('First in first out'), findsOneWidget);
  });
  testWidgets('Integrity result displays evidence and advisory labels',
      (tester) async {
    await tester.pumpWidget(MaterialApp(
        home: Scaffold(
            body: SingleChildScrollView(
      child: IntegrityResult(data: {
        'score': 72.5,
        'p_real': .8,
        'predicted_subject': 'DBMS',
        'sub_scores': {'academic': 75, 'structure': 65},
        'flags': ['needs_review'],
        'concepts': ['normalization'],
        'preview': 'A relation can be normalized.',
        'overlap': [
          {
            'refId': 'note-1',
            'title': 'Relational design',
            'cosine': .7,
            'shingle_overlap': .4,
            'matched_sentences': ['A relation can be normalized.']
          }
        ],
        'paraphrase': {'paraphrase_likelihood': .6},
        'source': 'groq',
      }),
    ))));
    expect(find.textContaining('72.5 / 100'), findsOneWidget);
    expect(find.textContaining('Relational design'), findsOneWidget);
    expect(find.textContaining('Groq paraphrase advisory'), findsOneWidget);
  });
  testWidgets('Dashboard renders zero activity safely', (tester) async {
    await tester.pumpWidget(const MaterialApp(
        home: Scaffold(
            body: ActivityChart(data: {
      'events': 0,
      'clubs': 0,
      'notes': 0,
      'doubts': 0,
      'notifications': 0,
    }))));
    expect(find.byType(ActivityChart), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
  testWidgets('Lost item with invalid photo path uses designed fallback',
      (tester) async {
    await tester.pumpWidget(const ProviderScope(
        child: MaterialApp(
            home: Scaffold(
      body: AuthenticatedItemImage(path: 'https://untrusted.example/photo.png'),
    ))));
    expect(find.text('Item photo unavailable'), findsOneWidget);
  });
  testWidgets('Planner shows dated slots and overflow guidance',
      (tester) async {
    await tester.pumpWidget(const MaterialApp(
        home: Scaffold(
            body: SingleChildScrollView(
      child: PlannerResult(data: {
        'slots': [
          {
            'date': '2026-12-14',
            'taskId': 'a',
            'title': 'DBMS revision',
            'hours': 2
          }
        ],
        'warnings': ['Move one task to an earlier day'],
        'source': 'local',
      }),
    ))));
    expect(find.text('Your study timetable'), findsOneWidget);
    expect(find.text('DBMS revision'), findsOneWidget);
    expect(find.textContaining('Move one task'), findsOneWidget);
  });
}

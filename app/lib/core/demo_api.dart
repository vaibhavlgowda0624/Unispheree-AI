import 'dart:math';
import 'package:dio/dio.dart';
import 'demo_groq.dart';

/// Local, in-memory demonstration data. Never presented as measured AI output.
class DemoApi {
  DemoApi({DemoGroq? groq}) : groq = groq ?? DemoGroq() {
    final now = DateTime.now();
    data = {
      'events': [
        {'id': 'event1', 'title': 'AI Study Circle', 'description': 'Study smarter with your peers.', 'venue': 'Library Hall', 'date': now.add(const Duration(days: 2)).toIso8601String(), 'joined': <String>[]},
        {'id': 'event2', 'title': 'Campus Hack Night', 'description': 'Build and share an idea.', 'venue': 'Innovation Lab', 'date': now.add(const Duration(days: 6)).toIso8601String(), 'joined': <String>[]},
      ],
      'clubs': [
        {'id': 'club1', 'name': 'Coding Collective', 'description': 'Weekly projects, code reviews and peer learning.', 'category': 'Technology', 'memberCount': 18},
        {'id': 'club2', 'name': 'Campus Creators', 'description': 'Art, design and creative technology.', 'category': 'Creative', 'memberCount': 27},
      ],
      'notes': [
        {'id': 'note1', 'title': 'Database Normalization', 'subject': 'DBMS', 'tags': ['normalization', 'keys'], 'verdict': 'REAL', 'visibility': 'campus', 'ownerId': 'faculty1', 'preview': 'Normalization separates facts by dependencies to reduce update anomalies.'},
      ],
      'assignments': [
        {'id': 'assignment1', 'title': 'Relational Design Practice', 'subject': 'DBMS', 'description': 'Design a schema in third normal form.', 'dueDate': now.add(const Duration(days: 5)).toIso8601String()},
      ],
      'doubts': [
        {'id': 'doubt1', 'question': 'How does normalization prevent update anomalies?', 'subject': 'DBMS', 'status': 'ANSWERED', 'resolved': true, 'askedBy': 'student1', 'answers': [
          {'id': 'answer1', 'text': 'Each fact is stored in one relation according to its dependency, so updating it once avoids conflicting copies.', 'authorRole': 'faculty', 'accepted': true, 'votes': <String>[]}
        ]},
        {'id': 'doubt2', 'question': 'When should I use a B-tree index?', 'subject': 'DBMS', 'status': 'OPEN', 'resolved': false, 'askedBy': 'student1', 'answers': <Map<String, dynamic>>[]},
      ],
      'lostfound': [
        {'id': 'lost1', 'type': 'lost', 'description': 'Black umbrella near library', 'keywords': ['black', 'umbrella'], 'location': 'Library', 'status': 'open'},
        {'id': 'found1', 'type': 'found', 'description': 'Found a black umbrella', 'keywords': ['black', 'umbrella'], 'location': 'Library', 'status': 'open'},
      ],
      'notices': [
        {'id': 'notice1', 'title': 'Welcome to UniSphere', 'body': 'Your campus, study tools and community in one place.'},
      ],
      'notifications': [
        {'id': 'notification1', 'title': 'Your week at a glance', 'body': 'Check your planner and upcoming events.', 'read': false, 'type': 'reminder'},
      ],
      'reports': <Map<String, dynamic>>[],
      'claims': <Map<String, dynamic>>[],
      'users': [
        {'id': 'student1', 'uid': 'student1', 'name': 'Asha Student', 'email': 'student@demo.local', 'role': 'student', 'branch': 'Computer Applications', 'year': 2},
        {'id': 'faculty1', 'uid': 'faculty1', 'name': 'Dr. Mira Rao', 'email': 'faculty@demo.local', 'role': 'faculty', 'branch': 'Computer Applications'},
        {'id': 'admin1', 'uid': 'admin1', 'name': 'Sam Admin', 'email': 'admin@demo.local', 'role': 'admin'},
      ],
      'flashcards': <Map<String, dynamic>>[],
    };
  }

  late final Map<String, List<Map<String, dynamic>>> data;
  Map<String, dynamic>? user;
  int nextId = 10;
  final Map<String, dynamic> lastPlan = {};
  final DemoGroq groq;
  Future<dynamic> cloudOrSample(String route, Map<String, dynamic> body, dynamic Function() sample) async {
    if (!await groq.configured()) return sample();
    final task = switch (route) {
      '/summarize' => 'Summarize only the academic text. Return summary_sentences as a nonempty array of at most 6 strings.',
      '/flashcards' => 'Create grounded study flashcards. Return cards as an array of objects with type (cloze or qa), question, and answer strings. Use only supplied facts.',
      '/doubts/help' => 'Answer using only the accepted answers. Return suggestion as a string and cited_ids as an array containing only supplied doubtId values.',
      _ => '',
    };
    if (task.isEmpty) return sample();
    try {
      final result = await groq.ask(task, body, smart: route != '/flashcards');
      if (route == '/summarize' && result['summary_sentences'] is List) {
        final sentences = (result['summary_sentences'] as List).whereType<String>().where((s) => s.trim().isNotEmpty).take(6).toList();
        if (sentences.isNotEmpty) return {'summary_sentences': sentences, 'key_terms': <String>[], 'words_analysed': '${body['text'] ?? ''}'.trim().split(RegExp(r'\s+')).length, 'source': 'groq'};
      }
      if (route == '/flashcards' && result['cards'] is List) {
        final cards = (result['cards'] as List).whereType<Map>().where((c) => c['question'] is String && c['answer'] is String && '${c['question']}'.trim().isNotEmpty && '${c['answer']}'.trim().isNotEmpty).take(10).map((c) => {'type': c['type'] == 'qa' ? 'qa' : 'cloze', 'question': c['question'], 'answer': c['answer']}).toList();
        if (cards.isNotEmpty) return {'cards': cards, 'source': 'groq'};
      }
      if (route == '/doubts/help' && result['suggestion'] is String && result['cited_ids'] is List) {
        final allowed = (body['accepted_answers'] as List? ?? []).whereType<Map>().map((e) => '${e['doubtId']}').toSet();
        final cited = (result['cited_ids'] as List).map((e) => '$e').toSet();
        if (cited.isNotEmpty && allowed.containsAll(cited)) return {...result, 'source': 'groq'};
      }
    } catch (_) {}
    return sample();
  }

  String get role => '${user?['role'] ?? ''}';
  String get uid => '${user?['id'] ?? ''}';
  List<Map<String, dynamic>> collection(String name) => data[name] ??= [];
  Map<String, dynamic> find(String name, String id) => collection(name).firstWhere(
      (item) => '${item['id']}' == id,
      orElse: () => throw StateError('$name item was not found'));
  void need(bool allowed) {
    if (!allowed) throw StateError('This action is unavailable for $role.');
  }
  Map<String, dynamic> map(dynamic raw) {
    if (raw is Map) return Map<String, dynamic>.from(raw);
    if (raw is FormData) {
      return {
        for (final field in raw.fields) field.key: field.value,
        for (final file in raw.files) file.key: file.value.filename ?? 'sample.txt',
      };
    }
    return {};
  }
  String freshId() => 'demo${nextId++}';

  Future<Map<String, dynamic>> login(String email, String password) async {
    final found = collection('users').where((item) => item['email'] == email.trim().toLowerCase());
    if (password != 'demo1234' || found.isEmpty) {
      throw StateError('Use a demo account and password demo1234.');
    }
    user = found.first;
    return Map.of(user!);
  }

  Future<dynamic> get(String path) async {
    need(user != null);
    final parts = path.split('/').where((item) => item.isNotEmpty).toList();
    if (parts.isEmpty) throw StateError('Missing resource.');
    if (path == '/auth/profile') return Map.of(user!);
    if (path == '/dashboard/overview') {
      return {
        'events': collection('events').length, 'clubs': collection('clubs').length,
        'notes': collection('notes').length, 'doubts': collection('doubts').length,
        'assignments': collection('assignments').length,
      };
    }
    if (path == '/planner') return Map.of(lastPlan);
    if (path == '/lostfound/claims') {
      return List<Map<String, dynamic>>.from(collection('claims'));
    }
    if (parts.first == 'users') need(role == 'admin' || role == 'superadmin');
    if (parts.length == 1) return List<Map<String, dynamic>>.from(collection(parts.first));
    final kind = parts.first == 'lostfound' ? 'lostfound' : parts.first;
    final id = parts.first == 'lostfound' ? parts.elementAtOrNull(2) : parts[1];
    final item = find(kind, id ?? '');
    if (path.endsWith('/matches')) {
      final opposite = collection('lostfound').where((candidate) => candidate['type'] != item['type']);
      return {'matches': opposite.map((candidate) => {...candidate, 'score': .67, 'source': 'demo'}).toList()};
    }
    if (path.endsWith('/memberships') || path.endsWith('/gallery') || path.endsWith('/posts') || path.endsWith('/submissions')) return <Map<String, dynamic>>[];
    if (path.endsWith('/preview')) return {'text': item['preview'] ?? item['description'] ?? '', 'source': 'demo'};
    return Map.of(item);
  }

  Future<dynamic> patch(String path, dynamic raw) async {
    need(user != null);
    final body = map(raw);
    if (path == '/auth/profile') { user!.addAll(body); return Map.of(user!); }
    final parts = path.split('/').where((part) => part.isNotEmpty).toList();
    if (parts.length < 2) throw StateError('Missing item ID.');
    if (parts.first == 'users') need(role == 'admin' || role == 'superadmin');
    final item = find(parts.first, parts[1]);
    item.addAll(body);
    return Map.of(item);
  }

  Future<dynamic> post(String path, dynamic raw) async {
    final body = map(raw);
    if (path == '/auth/register') throw StateError('For the standalone demo, choose one of the demo roles below.');
    if (path == '/auth/forgot-password') return {'message': 'Demo accounts do not need password reset.', 'source': 'demo'};
    need(user != null);
    if (path == '/files') return {'url': '/api/files/${freshId()}', 'source': 'demo'};
    if (path == '/integrity/scan') {
      if (body.containsKey('file')) return scan(body);
      return cloudOrSample(path, {...body, 'ownerId': uid}, () => scan(body));
    }
    if (path == '/summarize') return cloudOrSample(path, body, () => summarize(body));
    if (path == '/flashcards') return cloudOrSample(path, body, () => flashcards(body));
    if (path == '/subject/predict') return {'subject': 'DBMS', 'confidence': .72, 'source': 'demo'};
    if (path == '/planner/build') return cloudOrSample(path, body, () => buildPlan(body));
    if (path == '/planner') { lastPlan..clear()..addAll(body); return Map.of(lastPlan); }
    if (path == '/flashcards/save') { final item = {...body, 'id': freshId()}; collection('flashcards').add(item); return item; }
    if (path == '/doubts/similar') {
      final candidates = collection('doubts').where((item) => item['subject'] == body['subject'])
          .map((item) => {'id': item['id'], 'question': item['question'], 'subject': item['subject']}).toList();
      return cloudOrSample(path, {...body, 'candidates': candidates}, () => sampleSimilar(body));
    }
    final parts = path.split('/').where((part) => part.isNotEmpty).toList();
    if (parts.isEmpty) throw StateError('Missing resource.');
    if (parts.length == 1) {
      final kind = parts.first;
      if (['events', 'clubs', 'notices'].contains(kind)) need(role == 'admin' || role == 'superadmin');
      if (['notes', 'assignments'].contains(kind)) need(['faculty', 'admin', 'superadmin'].contains(role));
      if (['doubts', 'lostfound'].contains(kind)) need(role == 'student');
      if ('${body['question'] ?? body['description'] ?? body['title'] ?? body['name'] ?? ''}'.trim().isEmpty) throw StateError('Add a title, question or description first.');
      if (kind == 'notes' && '${body['file'] ?? ''}'.isEmpty) throw StateError('Choose a note file.');
      if (kind == 'notes') {
        final result = scan(body);
        if (result['verdict'] == 'FAKE') throw StateError('FAKE NOTES — PUBLISHING BLOCKED');
        if (result['verdict'] == 'SUSPICIOUS' && body['confirmWarning'] != 'true') throw StateError('Confirm the review warning to publish.');
        body['verdict'] = result['verdict'];
        body['reviewWarning'] = result['verdict'] == 'SUSPICIOUS';
      }
      final item = {...body, 'id': freshId(), 'ownerId': uid};
      if (kind == 'doubts') { item['status'] = 'OPEN'; item['resolved'] = false; item['askedBy'] = uid; item['answers'] = <Map<String, dynamic>>[]; }
      collection(kind).insert(0, item);
      return item;
    }
    final kind = parts.first == 'lostfound' ? 'lostfound' : parts.first;
    final id = parts.first == 'lostfound' ? parts.elementAtOrNull(2) : parts[1];
    final item = find(kind, id ?? '');
    if (path.endsWith('/join')) {
      if (kind == 'events') { (item['joined'] as List).add(uid); return Map.of(item); }
      if (kind == 'clubs') return {'id': freshId(), 'clubId': id, 'userId': uid, 'status': 'PENDING'};
    }
    if (path.endsWith('/help')) {
      final accepted = collection('doubts').expand((doubt) => (doubt['answers'] as List? ?? [])
          .whereType<Map>().where((answer) => answer['accepted'] == true).map((answer) =>
          {'doubtId': doubt['id'], 'question': doubt['question'], 'answer': answer['text']})).toList();
      return cloudOrSample('/doubts/help', {'question': item['question'], 'subject': item['subject'], 'accepted_answers': accepted},
          () => {'suggestion': 'AI suggestion, not a faculty answer: Review the accepted answer for ${item['question'] ?? 'this topic'} and ask for clarification if needed.', 'cited_ids': ['doubt1'], 'source': 'demo'});
    }
    if (path.endsWith('/answers')) {
      need(role == 'faculty');
      if ('${body['text'] ?? ''}'.trim().isEmpty) throw StateError('Write an answer first.');
      final answer = {...body, 'id': freshId(), 'authorRole': 'faculty', 'accepted': false, 'votes': <String>[]};
      (item['answers'] as List).add(answer); item['status'] = 'ANSWERED';
      return answer;
    }
    if (path.endsWith('/claims')) {
      final claim = {'id': freshId(), 'itemId': id, 'claimantId': uid, 'status': 'PENDING', ...body};
      collection('claims').add(claim);
      return claim;
    }
    if (path.endsWith('/review')) { item['status'] = 'REVIEWED'; return Map.of(item); }
    if (path.endsWith('/gallery') || path.endsWith('/posts') || path.endsWith('/submissions')) return {...body, 'id': freshId()};
    if (path.endsWith('/like') || path.endsWith('/accept')) return {'status': 'ok', 'source': 'demo'};
    return {...body, 'source': 'demo'};
  }

  Map<String, dynamic> sampleSimilar(Map<String, dynamic> body) {
      final words = '${body['question'] ?? ''}'.toLowerCase().split(' ').where((word) => word.length > 3).toSet();
      final matches = collection('doubts').where((item) => item['subject'] == body['subject']).map((item) {
        final overlap = words.intersection('${item['question']}'.toLowerCase().split(' ').toSet()).length;
        return {'id': item['id'], 'question': item['question'], 'cosine': words.isEmpty ? 0.0 : overlap / words.length, 'source': 'demo'};
      }).where((item) => (item['cosine'] as double) > .25).toList();
      return {'similar': matches, 'source': 'demo'};
  }

  Map<String, dynamic> scan(Map<String, dynamic> body) {
    final text = '${body['text'] ?? body['file'] ?? ''}';
    final fake = RegExp(r'lorem ipsum|\bTODO\b|placeholder|asdf qwer|free money|fake', caseSensitive: false).hasMatch(text);
    // A demo filename alone contains no academic text. Show an illustrative
    // result and label it demo; connected mode scans the actual extracted file.
    final short = !body.containsKey('file') && text.length < 25;
    final verdict = fake || short ? 'FAKE' : 'REAL';
    return {'verdict': verdict, 'p_real': fake ? .08 : short ? .17 : .82, 'score': fake ? 13 : short ? 24 : 82,
      'sub_scores': {'academic': 75, 'structure': 70, 'coherence': 72, 'originality': 90, 'gibberish_penalty': fake ? 68 : 4},
      'flags': [if (fake) 'sample filler detected', if (short) 'too short'], 'concepts': ['DBMS'], 'predicted_subject': 'DBMS',
      'preview': text, 'overlap': <Map<String, dynamic>>[], 'paraphrase': null, 'source': 'demo'};
  }

  Map<String, dynamic> summarize(Map<String, dynamic> body) {
    final text = '${body['text'] ?? ''}'.trim();
    if (text.split(RegExp(r'\s+')).length < 60) throw StateError('Add at least 60 words to summarize.');
    final sentences = text.split(RegExp(r'(?<=[.!?])\s+')).where((s) => s.trim().isNotEmpty).take(6).toList();
    return {'summary_sentences': sentences, 'key_terms': ['study', 'concepts', 'review'], 'words_analysed': text.split(RegExp(r'\s+')).length, 'source': 'demo'};
  }

  Map<String, dynamic> flashcards(Map<String, dynamic> body) {
    final text = '${body['text'] ?? ''}'.trim();
    if (text.isEmpty) throw StateError('Paste study text first.');
    final chunks = text.split(RegExp(r'(?<=[.!?])\s+')).where((s) => s.trim().isNotEmpty).take(8).toList();
    final cards = chunks.map((sentence) {
      final first = sentence.split(' ').first;
      return {'type': 'cloze', 'question': sentence.replaceFirst(first, '_____'), 'answer': first};
    }).toList();
    return {'cards': cards, 'source': 'demo'};
  }

  Map<String, dynamic> buildPlan(Map<String, dynamic> body) {
    final tasks = (body['tasks'] as List? ?? []).whereType<Map>().toList();
    final hours = max(1, (body['hoursPerDay'] as num?)?.toInt() ?? 2);
    final today = DateTime.tryParse('${body['today'] ?? ''}') ?? DateTime.now();
    final slots = <Map<String, dynamic>>[];
    for (var i = 0; i < tasks.length; i++) {
      final task = tasks[i];
      slots.add({'date': today.add(Duration(days: i)).toIso8601String().substring(0, 10),
        'taskId': task['id'] ?? 'task$i', 'title': task['title'], 'hours': min(hours, (task['estimatedHours'] as num?)?.toInt() ?? 1)});
    }
    return {'slots': slots, 'warnings': <String>[], 'per_subject_hours': {for (final task in tasks) '${task['subject'] ?? 'General'}': hours},
      'explanation': 'Demo schedule. Connected mode uses the full deterministic planner.', 'source': 'demo'};
  }
}

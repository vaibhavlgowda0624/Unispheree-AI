import 'dart:math';

import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api.dart';

class ResultView extends StatelessWidget {
  final dynamic data;
  const ResultView({required this.data, super.key});
  @override
  Widget build(BuildContext context) {
    if (data is Map) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: (data as Map)
            .entries
            .where(
              (e) => !['filePath', 'refreshToken', 'idToken'].contains(e.key),
            )
            .map(
              (e) => Padding(
                padding: const EdgeInsets.symmetric(vertical: 6),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${e.key}',
                      style: Theme.of(context).textTheme.labelLarge,
                    ),
                    ResultView(data: e.value),
                  ],
                ),
              ),
            )
            .toList(),
      );
    }
    if (data is List) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: (data as List)
            .map(
              (e) => Card(
                child: Padding(
                  padding: const EdgeInsets.all(12),
                  child: ResultView(data: e),
                ),
              ),
            )
            .toList(),
      );
    }
    return SelectableText('${data ?? '—'}');
  }
}

class UploadButton extends StatelessWidget {
  final String label;
  final Future<void> Function(FormData) onSelected;
  const UploadButton({
    required this.label,
    required this.onSelected,
    super.key,
  });
  @override
  Widget build(BuildContext context) => OutlinedButton.icon(
        icon: const Icon(Icons.upload_file),
        label: Text(label),
        onPressed: () async {
          final selected = await FilePicker.platform.pickFiles(withData: true);
          if (selected == null) return;
          final file = selected.files.single;
          if (file.bytes == null) return;
          await onSelected(
            FormData.fromMap({
              'file': MultipartFile.fromBytes(file.bytes!, filename: file.name),
            }),
          );
        },
      );
}

Color verdictColor(String verdict) => verdict == 'REAL'
    ? Colors.green
    : verdict == 'SUSPICIOUS'
        ? Colors.amber
        : Colors.red;
String publishLabel(String verdict) => verdict == 'REAL'
    ? 'PUBLISH VERIFIED NOTE'
    : verdict == 'SUSPICIOUS'
        ? 'PUBLISH WITH REVIEW WARNING'
        : 'FAKE NOTES — PUBLISHING BLOCKED';

class ToolScreen extends ConsumerStatefulWidget {
  final String kind, title;
  const ToolScreen({required this.kind, required this.title, super.key});
  @override
  ConsumerState<ToolScreen> createState() => _ToolState();
}

class _ToolState extends ConsumerState<ToolScreen> {
  final text = TextEditingController();
  String mode = 'extractive';
  bool busy = false;
  dynamic result;
  String? error;
  @override
  void dispose() {
    text.dispose();
    super.dispose();
  }

  Future<void> run(String path, dynamic payload) async {
    if (payload is Map && '${payload['text'] ?? ''}'.trim().isEmpty) {
      setState(() => error = 'Add some text before continuing.');
      return;
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      result = await ref.read(apiProvider).post('/$path', payload);
    } catch (e) {
      error = message(e);
    }
    if (mounted) setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(widget.title)),
        body: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            TextField(
              controller: text,
              maxLines: 10,
              decoration: const InputDecoration(
                labelText: 'Paste academic text',
                alignLabelWithHint: true,
              ),
            ),
            const SizedBox(height: 16),
            if (widget.kind == 'summarize')
              DropdownButtonFormField<String>(
                initialValue: mode,
                items: [
                  'extractive',
                  'abstractive',
                ]
                    .map((m) => DropdownMenuItem(value: m, child: Text(m)))
                    .toList(),
                onChanged: (v) => setState(() => mode = v!),
              ),
            Wrap(
              spacing: 12,
              children: [
                FilledButton(
                  onPressed: busy
                      ? null
                      : () => run(widget.kind, {
                            'text': text.text,
                            if (widget.kind == 'summarize')
                              ...'mode k'.split(' ').asMap().map(
                                  (i, k) => MapEntry(k, i == 0 ? mode : 6)),
                          }),
                  child: Text(
                    widget.kind == 'summarize' ? 'Summarize' : 'Scan text',
                  ),
                ),
                if (widget.kind == 'summarize')
                  FilledButton.tonal(
                    onPressed: busy
                        ? null
                        : () => run('flashcards', {
                              'text': text.text,
                              'mode': 'all',
                              'max_cards': 10,
                            }),
                    child: const Text('Generate flashcards'),
                  ),
                if (widget.kind == 'integrity/scan')
                  UploadButton(
                    label: 'Scan uploaded document',
                    onSelected: (f) => run(widget.kind, f),
                  ),
              ],
            ),
            if (busy) const LinearProgressIndicator(),
            if (error != null)
              Text(error!, style: const TextStyle(color: Colors.redAccent)),
            if (result != null) ...[
              if (result is Map && result['source'] != null)
                Align(
                    alignment: Alignment.centerLeft,
                    child: Chip(
                      avatar: const Icon(Icons.info_outline, size: 17),
                      label: Text('Source: ${result['source']}'),
                    )),
              if (result is Map && result['verdict'] != null)
                Chip(
                  backgroundColor: verdictColor('${result['verdict']}'),
                  label: Text('${result['verdict']}'),
                ),
              if (result is Map && result['cards'] is List) ...[
                FlashcardDeck(cards: records(result['cards'])),
                TextButton(
                    onPressed: () async {
                      try {
                        await ref.read(apiProvider).post('/flashcards/save', {
                          'title': 'Study cards',
                          'cards': result['cards'],
                          'source': result['source'] ?? 'local'
                        });
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                              const SnackBar(
                                  content: Text('Flashcards saved')));
                        }
                      } catch (e) {
                        if (mounted) setState(() => error = message(e));
                      }
                    },
                    child: const Text('Save flashcards')),
              ] else if (result is Map && result['verdict'] != null)
                IntegrityResult(data: Map<String, dynamic>.from(result))
              else
                ResultView(data: result),
            ],
          ],
        ),
      );
}

class IntegrityResult extends StatelessWidget {
  const IntegrityResult({required this.data, super.key});
  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final scores = Map<String, dynamic>.from(data['sub_scores'] ?? {});
    final overlaps = records(data['overlap']);
    final flags = (data['flags'] as List?) ?? const [];
    final concepts = (data['concepts'] as List?) ?? const [];
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text(
          'Authenticity score: ${(data['score'] as num?)?.toStringAsFixed(1) ?? '—'} / 100',
          style: Theme.of(context).textTheme.titleLarge),
      Text(
          'Probability of real content: ${((data['p_real'] as num?)?.toDouble() ?? 0).toStringAsFixed(2)}'),
      Text('Predicted subject: ${data['predicted_subject'] ?? 'Unknown'}'),
      for (final entry in scores.entries) ...[
        const SizedBox(height: 10),
        Text('${entry.key}: ${entry.value}'),
        LinearProgressIndicator(
            value:
                ((entry.value as num?)?.toDouble() ?? 0).clamp(0, 100) / 100),
      ],
      if (flags.isNotEmpty) ...[
        const SizedBox(height: 12),
        Text('Flags: ${flags.join(', ')}',
            style: const TextStyle(color: Colors.amberAccent)),
      ],
      const SizedBox(height: 12),
      Text(
          'Concepts: ${concepts.isEmpty ? 'none detected' : concepts.join(', ')}'),
      const SizedBox(height: 12),
      Text('Preview', style: Theme.of(context).textTheme.titleMedium),
      SelectableText('${data['preview'] ?? ''}'),
      const SizedBox(height: 12),
      Text('Overlap evidence', style: Theme.of(context).textTheme.titleMedium),
      if (overlaps.isEmpty) const Text('No overlapping sources found.'),
      for (final overlap in overlaps)
        Card(
            child: ListTile(
          title: Text('${overlap['title'] ?? overlap['refId']}'),
          subtitle: Text(
              'Cosine: ${overlap['cosine']} · Shingles: ${overlap['shingle_overlap']}\n'
              '${(overlap['matched_sentences'] as List? ?? const []).join(' ')}'),
        )),
      if (data['paraphrase'] != null) ...[
        Text('Groq paraphrase advisory (not an academic decision)',
            style: Theme.of(context).textTheme.titleMedium),
        ResultView(data: data['paraphrase']),
      ],
      const Text(
          'These signals are advisory; faculty make the final academic decision.'),
      Text('Source: ${data['source'] ?? 'local'}'),
    ]);
  }
}

class FlashcardDeck extends StatefulWidget {
  final List<Map<String, dynamic>> cards;
  const FlashcardDeck({required this.cards, super.key});
  @override
  State<FlashcardDeck> createState() => _DeckState();
}

class _DeckState extends State<FlashcardDeck> {
  int index = 0;
  bool flipped = false;
  @override
  Widget build(BuildContext context) {
    if (widget.cards.isEmpty) {
      return const Text('No cards found. Add more descriptive text.');
    }
    final card = widget.cards[index % widget.cards.length];
    return Column(
      children: [
        GestureDetector(
          onTap: () => setState(() => flipped = !flipped),
          child: Card(
            child: Container(
              constraints: const BoxConstraints(minHeight: 200),
              alignment: Alignment.center,
              padding: const EdgeInsets.all(24),
              child: Text(
                '${card[flipped ? 'answer' : 'question']}',
                style: Theme.of(context).textTheme.headlineSmall,
              ),
            ),
          ),
        ),
        Text('Tap to flip · ${index + 1}/${widget.cards.length}'),
        Wrap(
          children: [
            TextButton(
              onPressed: () => setState(() {
                index = (index - 1) % widget.cards.length;
                flipped = false;
              }),
              child: const Text('Previous'),
            ),
            TextButton(
              onPressed: () => setState(() {
                index = Random().nextInt(widget.cards.length);
                flipped = false;
              }),
              child: const Text('Shuffle'),
            ),
            TextButton(
              onPressed: () => setState(() {
                index = (index + 1) % widget.cards.length;
                flipped = false;
              }),
              child: const Text('Next'),
            ),
          ],
        ),
      ],
    );
  }
}

class CreateScreen extends ConsumerStatefulWidget {
  final String path, title;
  const CreateScreen({required this.path, required this.title, super.key});
  @override
  ConsumerState<CreateScreen> createState() => _CreateState();
}

class _CreateState extends ConsumerState<CreateScreen> {
  final form = GlobalKey<FormState>();
  final fields = <String, TextEditingController>{};
  bool busy = false;
  String? error;
  dynamic scan;
  PlatformFile? file;
  String subject = 'DBMS', type = 'lost', visibility = 'campus';
  bool confirmed = false;
  List<String> get names => switch (widget.path) {
        'events' => ['title', 'description', 'venue', 'date'],
        'clubs' => ['name', 'description', 'category'],
        'notes' => ['title', 'tags'],
        'assignments' => ['title', 'description', 'dueDate'],
        'doubts' => ['question'],
        'lostfound' => ['description', 'location', 'keywords'],
        'notices' => ['title', 'body'],
        _ => ['title'],
      };
  @override
  void initState() {
    super.initState();
    for (final key in names) {
      fields[key] = TextEditingController();
    }
  }

  @override
  void dispose() {
    for (final c in fields.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> pick() async {
    final chosen = await FilePicker.platform.pickFiles(withData: true);
    if (chosen == null) return;
    setState(() {
      file = chosen.files.single;
      scan = null;
    });
    if (widget.path == 'notes') {
      setState(() => busy = true);
      try {
        scan = await ref.read(apiProvider).post(
              '/integrity/scan',
              FormData.fromMap({
                'file': MultipartFile.fromBytes(
                  file!.bytes!,
                  filename: file!.name,
                ),
              }),
            );
      } catch (e) {
        error = message(e);
      }
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> submit() async {
    if (!form.currentState!.validate()) return;
    final data = <String, dynamic>{
      for (final e in fields.entries) e.key: e.value.text.trim(),
      if (['notes', 'assignments', 'doubts'].contains(widget.path))
        'subject': subject,
      if (widget.path == 'lostfound') 'type': type,
      if (widget.path == 'lostfound')
        'keywords': fields['keywords']!
            .text
            .split(',')
            .map((word) => word.trim())
            .where((word) => word.isNotEmpty)
            .toList(),
      if (widget.path == 'notes') 'visibility': visibility,
    };
    setState(() {
      busy = true;
      error = null;
    });
    try {
      if (widget.path == 'doubts') {
        final similar = await ref.read(apiProvider).post('/doubts/similar', {
          'question': data['question'],
          'subject': subject,
        });
        if (!mounted) return;
        final proceed = await showDialog<bool>(
          context: context,
          builder: (c) => AlertDialog(
            title: const Text('Similar questions'),
            content: SingleChildScrollView(child: ResultView(data: similar)),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(c, false),
                child: const Text('Cancel'),
              ),
              FilledButton(
                onPressed: () => Navigator.pop(c, true),
                child: const Text('Ask anyway'),
              ),
            ],
          ),
        );
        if (proceed != true) return;
      }
      dynamic body = data;
      if (file != null && widget.path != 'notes') {
        final upload = await ref.read(apiProvider).post(
            '/files',
            FormData.fromMap({
              'file':
                  MultipartFile.fromBytes(file!.bytes!, filename: file!.name)
            }));
        final key = {
          'events': 'bannerUrl',
          'clubs': 'logoUrl',
          'lostfound': 'imageUrl',
          'assignments': 'filePath'
        }[widget.path];
        if (key != null) data[key] = upload['url'];
        body = data;
      }
      if (file != null && widget.path == 'notes') {
        body = FormData.fromMap({
          ...data,
          'file': MultipartFile.fromBytes(file!.bytes!, filename: file!.name),
          'confirmWarning': confirmed.toString(),
        });
      }
      await ref.read(apiProvider).post('/${widget.path}', body);
      if (mounted) Navigator.pop(context);
    } catch (e) {
      setState(() => error = message(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final verdict = '${scan?['verdict'] ?? 'FAKE'}';
    return Scaffold(
      appBar: AppBar(title: Text('Create ${widget.title}')),
      body: Form(
        key: form,
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            for (final key in names) ...[
              TextFormField(
                controller: fields[key],
                maxLines:
                    ['description', 'question', 'body'].contains(key) ? 4 : 1,
                decoration: InputDecoration(
                  labelText: key,
                  helperText: ['date', 'dueDate'].contains(key)
                      ? 'ISO date, e.g. 2026-12-20T10:00:00Z'
                      : null,
                ),
                validator: (v) =>
                    !['tags', 'keywords'].contains(key) && v!.trim().isEmpty
                        ? 'Required'
                        : null,
              ),
              const SizedBox(height: 16),
            ],
            if (['notes', 'assignments', 'doubts'].contains(widget.path))
              DropdownButtonFormField(
                initialValue: subject,
                items: [
                  'Python Programming',
                  'DBMS',
                  'Operating Systems',
                  'Data Structures',
                  'Computer Networks',
                  'Machine Learning',
                ]
                    .map((s) => DropdownMenuItem(value: s, child: Text(s)))
                    .toList(),
                onChanged: (v) => setState(() => subject = v!),
              ),
            if (widget.path == 'lostfound')
              SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'lost', label: Text('Lost')),
                  ButtonSegment(value: 'found', label: Text('Found')),
                ],
                selected: {type},
                onSelectionChanged: (v) => setState(() => type = v.first),
              ),
            if (widget.path == 'notes')
              DropdownButtonFormField<String>(
                initialValue: visibility,
                decoration: const InputDecoration(labelText: 'Visibility'),
                items: const [
                  DropdownMenuItem(value: 'campus', child: Text('Campus')),
                  DropdownMenuItem(value: 'private', child: Text('Private')),
                ],
                onChanged: (value) => setState(() => visibility = value!),
              ),
            if ([
              'notes',
              'assignments',
              'lostfound',
              'events',
              'clubs',
            ].contains(widget.path))
              OutlinedButton.icon(
                onPressed: busy ? null : pick,
                icon: const Icon(Icons.attach_file),
                label: Text(file?.name ?? 'Choose document or image'),
              ),
            if (scan != null) ResultView(data: scan),
            if (verdict == 'SUSPICIOUS')
              CheckboxListTile(
                value: confirmed,
                onChanged: (v) => setState(() => confirmed = v!),
                title: const Text('Publish with a review warning'),
              ),
            if (error != null)
              Text(error!, style: const TextStyle(color: Colors.redAccent)),
            if (busy) const LinearProgressIndicator(),
            FilledButton(
              style: widget.path == 'notes'
                  ? FilledButton.styleFrom(
                      backgroundColor: verdictColor(verdict),
                    )
                  : null,
              onPressed: busy ||
                      (widget.path == 'notes' &&
                          (scan == null ||
                              verdict == 'FAKE' ||
                              (verdict == 'SUSPICIOUS' && !confirmed)))
                  ? null
                  : submit,
              child: Text(
                widget.path == 'notes' ? publishLabel(verdict) : 'Save',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class PlannerScreen extends ConsumerStatefulWidget {
  const PlannerScreen({super.key});
  @override
  ConsumerState<PlannerScreen> createState() => _PlannerState();
}

class _PlannerState extends ConsumerState<PlannerScreen> {
  final title = TextEditingController(),
      due = TextEditingController(),
      hours = TextEditingController(text: '2');
  final tasks = <Map<String, dynamic>>[];
  double daily = 2;
  String taskType = 'assignment', taskSubject = 'DBMS';
  double difficulty = 3, confidence = 3;
  dynamic plan;
  String? error;
  bool busy = false;
  @override
  void dispose() {
    title.dispose();
    due.dispose();
    hours.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Study planner')),
        body: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            TextField(
              controller: title,
              decoration: const InputDecoration(labelText: 'Task title'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: due,
              decoration:
                  const InputDecoration(labelText: 'Due date YYYY-MM-DD'),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: hours,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: 'Estimated hours'),
            ),
            OutlinedButton(
              onPressed: () {
                if (title.text.trim().isEmpty ||
                    DateTime.tryParse(due.text) == null ||
                    double.tryParse(hours.text) == null) {
                  setState(
                    () => error = 'Enter a title, ISO date and numeric hours.',
                  );
                  return;
                }
                setState(() {
                  tasks.add({
                    'id': 'task-${tasks.length + 1}',
                    'title': title.text,
                    'type': taskType,
                    'dueDate': due.text,
                    'estimatedHours': double.parse(hours.text),
                    'difficulty': difficulty.round(),
                    'confidence': confidence.round(),
                    'subject': taskSubject,
                  });
                  title.clear();
                });
              },
              child: const Text('Add task'),
            ),
            for (final task in tasks)
              ListTile(
                title: Text('${task['title']}'),
                subtitle: Text(
                  '${task['dueDate']} · ${task['estimatedHours']} hours',
                ),
                trailing: IconButton(
                  icon: const Icon(Icons.delete),
                  onPressed: () => setState(() => tasks.remove(task)),
                ),
              ),
            DropdownButtonFormField<String>(
                initialValue: taskType,
                decoration: const InputDecoration(labelText: 'Task type'),
                items: ['assignment', 'exam', 'revision']
                    .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                    .toList(),
                onChanged: (v) => setState(() => taskType = v!)),
            TextField(
                decoration: const InputDecoration(
                    labelText: 'Subject', hintText: 'DBMS'),
                onChanged: (v) =>
                    taskSubject = v.trim().isEmpty ? 'General' : v.trim()),
            Text('Difficulty: ${difficulty.round()}'),
            Slider(
                value: difficulty,
                min: 1,
                max: 5,
                divisions: 4,
                onChanged: (v) => setState(() => difficulty = v)),
            Text('Confidence: ${confidence.round()}'),
            Slider(
                value: confidence,
                min: 1,
                max: 5,
                divisions: 4,
                onChanged: (v) => setState(() => confidence = v)),
            Text('Daily study budget: ${daily.toStringAsFixed(1)} hours'),
            Slider(
              value: daily,
              min: .5,
              max: 12,
              divisions: 23,
              onChanged: (v) => setState(() => daily = v),
            ),
            FilledButton(
              onPressed: busy || tasks.isEmpty
                  ? null
                  : () async {
                      setState(() => busy = true);
                      try {
                        plan =
                            await ref.read(apiProvider).post('/planner/build', {
                          'tasks': tasks,
                          'today': DateTime.now().toIso8601String().substring(
                                0,
                                10,
                              ),
                          'hoursPerDay': daily,
                          'events': [],
                          'explain': true,
                        });
                      } catch (e) {
                        error = message(e);
                      }
                      if (mounted) setState(() => busy = false);
                    },
              child: const Text('Build clash-aware plan'),
            ),
            if (busy) const LinearProgressIndicator(),
            if (error != null) Text(error!),
            if (plan != null) ...[
              PlannerResult(data: Map<String, dynamic>.from(plan)),
              FilledButton.tonal(
                onPressed: () async {
                  try {
                    await ref.read(apiProvider).post('/planner', plan);
                    setState(() => error = 'Plan saved');
                  } catch (e) {
                    setState(() => error = message(e));
                  }
                },
                child: const Text('Save plan'),
              ),
            ],
          ],
        ),
      );
}

class PlannerResult extends StatelessWidget {
  const PlannerResult({required this.data, super.key});
  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    final slots = records(data['slots']);
    final warnings = (data['warnings'] as List?) ?? const [];
    final grouped = <String, List<Map<String, dynamic>>>{};
    for (final slot in slots) {
      grouped.putIfAbsent('${slot['date']}', () => []).add(slot);
    }
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      const SizedBox(height: 20),
      Text('Your study timetable',
          style: Theme.of(context).textTheme.headlineSmall),
      const SizedBox(height: 8),
      if (grouped.isEmpty)
        const Text(
            'No study slots could be scheduled. Try adjusting deadlines or daily hours.'),
      for (final day in grouped.entries)
        Card(
            child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(day.key,
                        style: Theme.of(context).textTheme.titleMedium),
                    for (final slot in day.value)
                      ListTile(
                          dense: true,
                          contentPadding: EdgeInsets.zero,
                          leading: const Icon(Icons.check_circle_outline),
                          title: Text('${slot['title'] ?? slot['taskId']}'),
                          trailing: Text('${slot['hours']} h')),
                  ],
                ))),
      if (warnings.isNotEmpty)
        Card(
            child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Needs attention',
                        style: Theme.of(context).textTheme.titleMedium),
                    for (final warning in warnings) Text('• $warning'),
                  ],
                ))),
      if (data['explanation'] != null && '${data['explanation']}'.isNotEmpty)
        Padding(
            padding: const EdgeInsets.all(12),
            child: Text('${data['explanation']}')),
      Chip(
          label: Text(demoMode
              ? 'Demo preview'
              : 'Source: ${data['source'] ?? 'local'}')),
    ]);
  }
}

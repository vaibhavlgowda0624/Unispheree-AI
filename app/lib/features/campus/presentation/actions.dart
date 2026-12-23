import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/api.dart';
import '../../study/presentation/tools.dart';

class ResourceActions extends ConsumerStatefulWidget {
  final String path, id;
  final String? itemType;
  const ResourceActions(
      {required this.path, required this.id, this.itemType, super.key});
  @override
  ConsumerState<ResourceActions> createState() => _ActionsState();
}

class _ActionsState extends ConsumerState<ResourceActions> {
  dynamic result;
  String? error;
  bool busy = false;
  Future<void> call(String suffix, {Map<String, dynamic>? body}) async {
    setState(() => busy = true);
    try {
      final api = ref.read(apiProvider);
      result = body == null
          ? await api.get(
              '/${widget.path}${widget.path == 'lostfound' ? '/${widget.itemType}' : ''}/${widget.id}$suffix')
          : await api.post(
              '/${widget.path}${widget.path == 'lostfound' ? '/${widget.itemType}' : ''}/${widget.id}$suffix',
              body);
    } catch (e) {
      error = message(e);
    }
    if (mounted) setState(() => busy = false);
  }

  Future<void> input(String label, String suffix, List<String> keys) async {
    final controllers = {for (final key in keys) key: TextEditingController()};
    final values = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(label),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: controllers.entries
                .map(
                  (e) => Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: TextField(
                      controller: e.value,
                      decoration: InputDecoration(labelText: e.key),
                    ),
                  ),
                )
                .toList(),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, {
              for (final e in controllers.entries) e.key: e.value.text,
            }),
            child: const Text('Save'),
          ),
        ],
      ),
    );
    for (final c in controllers.values) {
      c.dispose();
    }
    if (values != null) await call(suffix, body: values);
  }

  @override
  Widget build(BuildContext context) {
    final role = '${ref.watch(sessionProvider)?['role']}';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            if (widget.path == 'clubs') ...[
              OutlinedButton(
                onPressed: () => call('/posts'),
                child: const Text('View posts'),
              ),
              OutlinedButton(
                onPressed: () => input('Club post', '/posts', ['content']),
                child: const Text('Write post'),
              ),
              OutlinedButton(
                onPressed: () => call('/gallery'),
                child: const Text('Gallery'),
              ),
              UploadButton(
                label: 'Upload gallery photo',
                onSelected: (f) async {
                  try {
                    final uploaded =
                        await ref.read(apiProvider).post('/files', f);
                    result = await ref.read(apiProvider).post(
                        '/clubs/${widget.id}/gallery',
                        {'url': uploaded['url'], 'type': 'image'});
                    setState(() {});
                  } catch (e) {
                    setState(() => error = message(e));
                  }
                },
              ),
              if (isAdmin(role))
                OutlinedButton(
                  onPressed: () => call('/memberships'),
                  child: const Text('Membership requests'),
                ),
            ],
            if (widget.path == 'lostfound')
              OutlinedButton(
                onPressed: () => call('/matches'),
                child: const Text('Ranked matches'),
              ),
            if (widget.path == 'assignments' && canPublish(role))
              OutlinedButton(
                onPressed: () => call('/submissions'),
                child: const Text('Review submissions'),
              ),
            if (widget.path == 'notes') ...[
              OutlinedButton(
                onPressed: () => call('/preview'),
                child: const Text('Preview'),
              ),
              OutlinedButton(
                onPressed: () async {
                  try {
                    final response = await ref
                        .read(apiProvider)
                        .dio
                        .get<List<int>>(
                          '/api/notes/${widget.id}/download',
                          options: Options(responseType: ResponseType.bytes),
                        );
                    await FilePicker.platform.saveFile(
                      fileName: 'note-${widget.id}',
                      bytes: Uint8List.fromList(response.data!),
                    );
                  } catch (e) {
                    setState(() => error = message(e));
                  }
                },
                child: const Text('Download'),
              ),
            ],
          ],
        ),
        if (busy) const LinearProgressIndicator(),
        if (error != null) Text(error!),
        if (result != null) ResultView(data: result),
        if (widget.path == 'clubs' && isAdmin(role) && result is List)
          for (final member
              in records(result).where((e) => e['status'] == 'PENDING'))
            ListTile(
                title: Text('${member['userId']}'),
                trailing: FilledButton(
                    onPressed: () =>
                        call('/memberships/${member['id']}/approve', body: {}),
                    child: const Text('Approve membership'))),
      ],
    );
  }
}

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:fl_chart/fl_chart.dart';
import 'package:dio/dio.dart';
import 'package:go_router/go_router.dart';
import 'dart:typed_data';

import '../../../core/api.dart';
import '../../study/presentation/tools.dart';
import 'actions.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final user = ref.watch(sessionProvider)!;
    final role = '${user['role']}';
    void open(Widget page) =>
        Navigator.push(context, MaterialPageRoute<void>(builder: (_) => page));
    final modules = <String, String>{
      'Events': 'events',
      'Clubs': 'clubs',
      'Notes': 'notes',
      'Assignments': 'assignments',
      'Lost & Found': 'lostfound',
      'Doubt forum': 'doubts',
      'Notices': 'notices',
      'Notifications': 'notifications',
      if (isAdmin(role)) 'Manage users': 'users',
      if (canPublish(role)) 'Flagged reports': 'reports',
    };
    return Scaffold(
      appBar: AppBar(
        title: const Text('UniSphere AI'),
        actions: [
          IconButton(
            tooltip: 'Profile',
            icon: const Icon(Icons.person),
            onPressed: () => open(const ProfileScreen()),
          ),
          IconButton(
            tooltip: 'Sign out',
            icon: const Icon(Icons.logout),
            onPressed: () async {
              await ref.read(apiProvider).logout();
              ref.read(sessionProvider.notifier).state = null;
            },
          ),
        ],
      ),
      body: Center(
          child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 1140),
              child: ListView(
                padding: const EdgeInsets.fromLTRB(20, 20, 20, 36),
                children: [
                  Wrap(
                      alignment: WrapAlignment.spaceBetween,
                      crossAxisAlignment: WrapCrossAlignment.center,
                      spacing: 12,
                      runSpacing: 12,
                      children: [
                        Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                  'Good to see you, ${user['name']?.toString().split(' ').first ?? 'there'}',
                                  style: Theme.of(context)
                                      .textTheme
                                      .headlineMedium
                                      ?.copyWith(fontWeight: FontWeight.w700)),
                              const SizedBox(height: 4),
                              Text(
                                  role == 'student'
                                      ? 'Your campus, classes and study tools in one place.'
                                      : role == 'faculty'
                                          ? 'Teach, share and answer questions with confidence.'
                                          : 'Keep the campus connected and moving.',
                                  style: Theme.of(context)
                                      .textTheme
                                      .bodyLarge
                                      ?.copyWith(color: Colors.white70)),
                            ]),
                        Chip(
                            avatar: const Icon(Icons.verified_user_outlined,
                                size: 18),
                            label: Text(
                                '${role[0].toUpperCase()}${role.substring(1)} workspace')),
                      ]),
                  const SizedBox(height: 22),
                  Card(
                    child: Container(
                      decoration: BoxDecoration(
                        borderRadius: BorderRadius.circular(22),
                        gradient: const LinearGradient(
                            colors: [Color(0xff453185), Color(0xff242347)],
                            begin: Alignment.topLeft,
                            end: Alignment.bottomRight),
                      ),
                      padding: const EdgeInsets.all(26),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Icon(Icons.auto_awesome,
                              color: Color(0xffe1d9ff), size: 31),
                          const SizedBox(height: 8),
                          Text('AI Study Companion',
                              style: Theme.of(context)
                                  .textTheme
                                  .headlineSmall
                                  ?.copyWith(fontWeight: FontWeight.w700)),
                          const Text(
                            'Understand your notes. Plan your time. Learn with confidence.',
                          ),
                          const SizedBox(height: 16),
                          Wrap(
                            spacing: 12,
                            runSpacing: 10,
                            children: [
                              FilledButton.icon(
                                onPressed: () => open(
                                  const ToolScreen(
                                    kind: 'integrity/scan',
                                    title: 'Integrity Sentinel',
                                  ),
                                ),
                                icon: const Icon(Icons.verified_user),
                                label: const Text('Scan notes'),
                              ),
                              FilledButton.tonal(
                                onPressed: () => open(
                                  const ToolScreen(
                                    kind: 'summarize',
                                    title: 'Study aids',
                                  ),
                                ),
                                child: const Text('Summary & Flashcards'),
                              ),
                              FilledButton.tonal(
                                onPressed: () => open(const PlannerScreen()),
                                child: const Text('Study planner'),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 24),
                  Text('Explore UniSphere',
                      style: Theme.of(context)
                          .textTheme
                          .titleLarge
                          ?.copyWith(fontWeight: FontWeight.w700)),
                  const SizedBox(height: 10),
                  Wrap(
                    spacing: 16,
                    runSpacing: 16,
                    children: modules.entries
                        .map(
                          (e) => SizedBox(
                            width: 240,
                            height: 138,
                            child: Card(
                              child: InkWell(
                                onTap: () => open(CollectionScreen(
                                    title: e.key, path: e.value)),
                                child: Padding(
                                  padding: const EdgeInsets.all(24),
                                  child: Column(
                                    crossAxisAlignment:
                                        CrossAxisAlignment.start,
                                    children: [
                                      Icon(
                                          switch (e.key) {
                                            'Events' =>
                                              Icons.event_available_outlined,
                                            'Clubs' => Icons.groups_outlined,
                                            'Notes' => Icons.menu_book_outlined,
                                            'Assignments' =>
                                              Icons.assignment_outlined,
                                            'Lost & Found' =>
                                              Icons.travel_explore_outlined,
                                            'Doubt forum' =>
                                              Icons.forum_outlined,
                                            'Notices' =>
                                              Icons.campaign_outlined,
                                            'Notifications' =>
                                              Icons.notifications_none,
                                            'Manage users' => Icons
                                                .admin_panel_settings_outlined,
                                            _ => Icons.grid_view,
                                          },
                                          color: Theme.of(context)
                                              .colorScheme
                                              .primary,
                                          size: 30),
                                      const Spacer(),
                                      Text(
                                        e.key,
                                        style: Theme.of(context)
                                            .textTheme
                                            .titleLarge,
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            ),
                          ),
                        )
                        .toList(),
                  ),
                  const SizedBox(height: 24),
                  const DashboardCard(),
                ],
              ))),
      bottomNavigationBar: NavigationBar(
        selectedIndex: 0,
        onDestinationSelected: (i) {
          if (i == 1) context.push('/events');
          if (i == 2) context.push('/clubs');
          if (i == 3) context.push('/more');
          if (i == 4) context.push('/profile');
        },
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home), label: 'Home'),
          NavigationDestination(icon: Icon(Icons.event), label: 'Events'),
          NavigationDestination(icon: Icon(Icons.groups), label: 'Clubs'),
          NavigationDestination(icon: Icon(Icons.apps), label: 'More'),
          NavigationDestination(icon: Icon(Icons.person), label: 'Profile'),
        ],
      ),
    );
  }
}

class MoreScreen extends ConsumerWidget {
  const MoreScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final role = '${ref.watch(sessionProvider)?['role']}';
    final destinations = <(String, Widget)>[
      ('Notes', const CollectionScreen(title: 'Notes', path: 'notes')),
      (
        'Assignments',
        const CollectionScreen(title: 'Assignments', path: 'assignments')
      ),
      (
        'Lost & Found',
        const CollectionScreen(title: 'Lost & Found', path: 'lostfound')
      ),
      (
        'Doubt forum',
        const CollectionScreen(title: 'Doubt forum', path: 'doubts')
      ),
      ('Notices', const CollectionScreen(title: 'Notices', path: 'notices')),
      (
        'Notifications',
        const CollectionScreen(title: 'Notifications', path: 'notifications')
      ),
      (
        'Integrity Sentinel',
        const ToolScreen(kind: 'integrity/scan', title: 'Integrity Sentinel')
      ),
      (
        'Summary & Flashcards',
        const ToolScreen(kind: 'summarize', title: 'Summary & Flashcards')
      ),
      ('Study planner', const PlannerScreen()),
      if (isAdmin(role))
        (
          'Manage users',
          const CollectionScreen(title: 'Manage users', path: 'users')
        ),
      if (canPublish(role))
        (
          'Flagged reports',
          const CollectionScreen(title: 'Flagged reports', path: 'reports')
        ),
    ];
    return Scaffold(
      appBar: AppBar(title: const Text('More')),
      body: ListView.builder(
        itemCount: destinations.length,
        itemBuilder: (context, index) {
          final destination = destinations[index];
          return ListTile(
            title: Text(destination.$1),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => Navigator.push(context,
                MaterialPageRoute<void>(builder: (_) => destination.$2)),
          );
        },
      ),
    );
  }
}

class DashboardCard extends ConsumerWidget {
  const DashboardCard({super.key});
  @override
  Widget build(BuildContext context, WidgetRef ref) => FutureBuilder<dynamic>(
        future: ref.read(apiProvider).get('/dashboard/overview'),
        builder: (context, s) {
          if (s.hasError) return Text(message(s.error!));
          if (!s.hasData) return const LinearProgressIndicator();
          return Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Academic workload & activity',
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  if (s.data is Map) ...[
                    const SizedBox(height: 12),
                    ActivityChart(data: Map<String, dynamic>.from(s.data)),
                  ],
                  ResultView(data: s.data),
                ],
              ),
            ),
          );
        },
      );
}

class ActivityChart extends StatelessWidget {
  const ActivityChart({required this.data, super.key});
  final Map<String, dynamic> data;

  @override
  Widget build(BuildContext context) {
    const labels = ['events', 'clubs', 'notes', 'doubts', 'notifications'];
    final counts =
        labels.map((name) => (data[name] as num?)?.toDouble() ?? 0).toList();
    final maximum = counts.reduce((a, b) => a > b ? a : b);
    final scheme = Theme.of(context).colorScheme;
    return SizedBox(
      height: 220,
      child: BarChart(
        BarChartData(
          minY: 0,
          maxY: maximum < 1 ? 1 : maximum * 1.15,
          gridData: const FlGridData(show: false),
          borderData: FlBorderData(show: false),
          titlesData: FlTitlesData(
            topTitles:
                const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            rightTitles:
                const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            leftTitles:
                const AxisTitles(sideTitles: SideTitles(showTitles: false)),
            bottomTitles: AxisTitles(
                sideTitles: SideTitles(
              showTitles: true,
              getTitlesWidget: (value, meta) {
                final index = value.toInt();
                if (index < 0 || index >= labels.length) {
                  return const SizedBox.shrink();
                }
                return Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(labels[index].substring(0, 3),
                      style: Theme.of(context).textTheme.labelSmall),
                );
              },
            )),
          ),
          barGroups: [
            for (var i = 0; i < counts.length; i++)
              BarChartGroupData(x: i, barRods: [
                BarChartRodData(
                  toY: counts[i],
                  color: scheme.primary,
                  width: 19,
                  borderRadius: BorderRadius.circular(5),
                )
              ]),
          ],
        ),
      ),
    );
  }
}

class CollectionScreen extends ConsumerStatefulWidget {
  final String title, path;
  const CollectionScreen({required this.title, required this.path, super.key});
  @override
  ConsumerState<CollectionScreen> createState() => _CollectionState();
}

class _CollectionState extends ConsumerState<CollectionScreen> {
  List<Map<String, dynamic>> items = [];
  bool busy = true;
  String? error;
  String query = '';
  String eventFilter = 'All';
  bool unresolvedOnly = false;
  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      items = records(await ref.read(apiProvider).get('/${widget.path}'));
    } catch (e) {
      error = message(e);
    }
    if (mounted) setState(() => busy = false);
  }

  bool get createAllowed {
    final role = '${ref.read(sessionProvider)?['role']}';
    return switch (widget.path) {
      'events' || 'clubs' || 'notices' => isAdmin(role),
      'notes' || 'assignments' => canPublish(role),
      'lostfound' || 'doubts' => role == 'student',
      _ => false,
    };
  }

  List<Map<String, dynamic>> get visibleItems => items.where((item) {
        if (!item.toString().toLowerCase().contains(query)) return false;
        if (widget.path == 'doubts' &&
            unresolvedOnly &&
            item['resolved'] == true) {
          return false;
        }
        if (widget.path == 'events') {
          if (eventFilter == 'Upcoming') {
            final date = DateTime.tryParse('${item['date'] ?? ''}');
            if (date == null || date.isBefore(DateTime.now())) return false;
          }
          if (eventFilter == 'Joined') {
            final user = ref.read(sessionProvider);
            final id = '${user?['id'] ?? user?['uid'] ?? ''}';
            if (item['joined'] is! List ||
                !(item['joined'] as List).contains(id)) {
              return false;
            }
          }
        }
        return true;
      }).toList();

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: Text(widget.title),
          actions: [
            IconButton(onPressed: load, icon: const Icon(Icons.refresh))
          ],
        ),
        floatingActionButton: createAllowed
            ? FloatingActionButton.extended(
                onPressed: () async {
                  await Navigator.push(
                    context,
                    MaterialPageRoute<void>(
                      builder: (_) =>
                          CreateScreen(path: widget.path, title: widget.title),
                    ),
                  );
                  load();
                },
                icon: const Icon(Icons.add),
                label: const Text('Create'),
              )
            : null,
        body: Center(
            child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 960),
                child: Column(
                  children: [
                    Padding(
                      padding: const EdgeInsets.all(16),
                      child: TextField(
                        decoration: const InputDecoration(
                          labelText: 'Search',
                          prefixIcon: Icon(Icons.search),
                        ),
                        onChanged: (v) =>
                            setState(() => query = v.toLowerCase()),
                      ),
                    ),
                    if (widget.path == 'events')
                      SingleChildScrollView(
                        scrollDirection: Axis.horizontal,
                        child: Row(children: [
                          for (final filter in ['All', 'Upcoming', 'Joined'])
                            Padding(
                              padding:
                                  const EdgeInsets.symmetric(horizontal: 4),
                              child: FilterChip(
                                label: Text(filter),
                                selected: eventFilter == filter,
                                onSelected: (_) =>
                                    setState(() => eventFilter = filter),
                              ),
                            ),
                        ]),
                      ),
                    if (widget.path == 'doubts')
                      SwitchListTile(
                        title: const Text('Unresolved only'),
                        value: unresolvedOnly,
                        onChanged: (value) =>
                            setState(() => unresolvedOnly = value),
                      ),
                    Expanded(
                      child: busy
                          ? const Center(child: CircularProgressIndicator())
                          : error != null
                              ? Center(
                                  child: Column(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Text(error!),
                                      TextButton(
                                          onPressed: load,
                                          child: const Text('Retry')),
                                    ],
                                  ),
                                )
                              : visibleItems.isEmpty
                                  ? Center(
                                      child: Column(
                                          mainAxisSize: MainAxisSize.min,
                                          children: [
                                          Icon(Icons.inbox_outlined,
                                              size: 52,
                                              color: Theme.of(context)
                                                  .colorScheme
                                                  .primary),
                                          const SizedBox(height: 14),
                                          Text(
                                              query.isEmpty
                                                  ? 'Nothing here yet'
                                                  : 'No matching results',
                                              style: Theme.of(context)
                                                  .textTheme
                                                  .titleMedium),
                                          const SizedBox(height: 6),
                                          Text(query.isEmpty
                                              ? 'New items will appear here.'
                                              : 'Try another search or filter.'),
                                        ]))
                                  : RefreshIndicator(
                                      onRefresh: load,
                                      child: ListView(
                                        children: visibleItems
                                            .map(
                                              (item) => Card(
                                                margin:
                                                    const EdgeInsets.symmetric(
                                                  horizontal: 16,
                                                  vertical: 6,
                                                ),
                                                child: ListTile(
                                                  contentPadding:
                                                      const EdgeInsets
                                                          .symmetric(
                                                          horizontal: 20,
                                                          vertical: 10),
                                                  leading: CircleAvatar(
                                                      child: Icon(
                                                          switch (widget.path) {
                                                    'events' =>
                                                      Icons.event_outlined,
                                                    'clubs' =>
                                                      Icons.groups_outlined,
                                                    'notes' => Icons
                                                        .description_outlined,
                                                    'assignments' =>
                                                      Icons.assignment_outlined,
                                                    'doubts' => Icons
                                                        .question_answer_outlined,
                                                    'lostfound' => Icons
                                                        .inventory_2_outlined,
                                                    'notifications' =>
                                                      Icons.notifications_none,
                                                    _ => Icons.article_outlined,
                                                  })),
                                                  title: Text(
                                                    '${item['title'] ?? item['name'] ?? item['question'] ?? item['description'] ?? item['type'] ?? 'Record'}',
                                                  ),
                                                  subtitle: Text(
                                                    '${item['subject'] ?? item['status'] ?? item['role'] ?? item['body'] ?? ''}',
                                                  ),
                                                  trailing: const Icon(
                                                      Icons.chevron_right),
                                                  onTap: () async {
                                                    await Navigator.push(
                                                      context,
                                                      MaterialPageRoute<void>(
                                                        builder: (_) =>
                                                            DetailScreen(
                                                          path: widget.path,
                                                          item: item,
                                                        ),
                                                      ),
                                                    );
                                                    load();
                                                  },
                                                ),
                                              ),
                                            )
                                            .toList(),
                                      ),
                                    ),
                    ),
                  ],
                ))),
      );
}

class DetailScreen extends ConsumerStatefulWidget {
  final String path;
  final Map<String, dynamic> item;
  const DetailScreen({required this.path, required this.item, super.key});
  @override
  ConsumerState<DetailScreen> createState() => _DetailState();
}

class _DetailState extends ConsumerState<DetailScreen> {
  dynamic result;
  String? error;
  bool busy = false;
  final text = TextEditingController();
  @override
  void dispose() {
    text.dispose();
    super.dispose();
  }

  Future<void> action(String suffix, dynamic data) async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      result = await ref.read(apiProvider).post(
          '/${widget.path}${widget.path == 'lostfound' ? '/${widget.item['type']}' : ''}/${widget.item['id']}$suffix',
          data);
    } catch (e) {
      error = message(e);
    }
    if (mounted) setState(() => busy = false);
  }

  @override
  Widget build(BuildContext context) {
    final role = '${ref.watch(sessionProvider)?['role']}';
    return Scaffold(
      appBar: AppBar(
        title: Text(
          '${widget.item['title'] ?? widget.item['name'] ?? 'Details'}',
        ),
      ),
      body: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          if (widget.path == 'lostfound' && widget.item['imageUrl'] != null)
            AuthenticatedItemImage(path: '${widget.item['imageUrl']}'),
          Card(
              child: Padding(
                  padding: const EdgeInsets.all(22),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                          '${widget.item['title'] ?? widget.item['name'] ?? widget.item['question'] ?? widget.item['description'] ?? 'Details'}',
                          style: Theme.of(context)
                              .textTheme
                              .headlineSmall
                              ?.copyWith(fontWeight: FontWeight.w700)),
                      const SizedBox(height: 10),
                      if (widget.item['description'] != null &&
                          widget.item['title'] != null)
                        SelectableText('${widget.item['description']}'),
                      if (widget.item['body'] != null)
                        SelectableText('${widget.item['body']}'),
                      const SizedBox(height: 12),
                      Wrap(spacing: 8, runSpacing: 8, children: [
                        if (widget.item['subject'] != null)
                          Chip(label: Text('${widget.item['subject']}')),
                        if (widget.item['status'] != null)
                          Chip(label: Text('${widget.item['status']}')),
                        if (widget.item['category'] != null)
                          Chip(label: Text('${widget.item['category']}')),
                        if (widget.item['date'] != null)
                          Chip(
                              avatar: const Icon(Icons.event, size: 16),
                              label: Text('${widget.item['date']}')),
                        if (widget.item['dueDate'] != null)
                          Chip(
                              avatar: const Icon(Icons.schedule, size: 16),
                              label: Text('Due ${widget.item['dueDate']}')),
                      ]),
                    ],
                  ))),
          ResourceActions(
              path: widget.path,
              id: widget.item["id"].toString(),
              itemType: widget.item["type"]?.toString()),
          if (error != null)
            Text(error!, style: const TextStyle(color: Colors.redAccent)),
          if (busy) const LinearProgressIndicator(),
          if (['events', 'clubs'].contains(widget.path))
            FilledButton(
              onPressed: busy ? null : () => action('/join', {}),
              child: const Text('Join / request membership'),
            ),
          if (widget.path == 'notifications')
            FilledButton(
                onPressed: () async {
                  try {
                    await ref.read(apiProvider).patch(
                        '/notifications/${widget.item['id']}', {'read': true});
                    if (mounted) setState(() => result = 'Marked read');
                  } catch (e) {
                    if (mounted) setState(() => error = message(e));
                  }
                },
                child: const Text('Mark read')),
          if (widget.path == 'doubts') ...[
            FilledButton.tonal(
              onPressed: busy ? null : () => action('/help', {}),
              child: const Text('Get AI help'),
            ),
            const Text('AI suggestions are not faculty answers.'),
            if (role == 'faculty') ...[
              TextField(
                controller: text,
                maxLines: 5,
                decoration: const InputDecoration(labelText: 'Faculty answer'),
              ),
              FilledButton(
                onPressed:
                    busy ? null : () => action('/answers', {'text': text.text}),
                child: const Text('Post faculty answer'),
              ),
            ],
            FutureBuilder<dynamic>(
              future: ref.read(apiProvider).get('/doubts/${widget.item['id']}'),
              builder: (c, s) => s.hasData
                  ? Column(children: [
                      ResultView(data: s.data),
                      for (final answer
                          in records(s.data is Map ? s.data['answers'] : []))
                        Wrap(children: [
                          const Chip(label: Text('FACULTY')),
                          TextButton(
                              onPressed: () =>
                                  action('/answers/${answer['id']}/like', {}),
                              child: const Text('Like')),
                          if (widget.item['askedBy'] ==
                                  ref.read(sessionProvider)?['id'] ||
                              widget.item['askedBy'] ==
                                  ref.read(sessionProvider)?['uid'])
                            TextButton(
                                onPressed: () => action(
                                    '/answers/${answer['id']}/accept', {}),
                                child: const Text('Accept answer'))
                        ])
                    ])
                  : s.hasError
                      ? Text(message(s.error!))
                      : const CircularProgressIndicator(),
            ),
          ],
          if (widget.path == 'lostfound') ...[
            TextField(
              controller: text,
              decoration: const InputDecoration(
                labelText: 'Explain your claim',
              ),
            ),
            FilledButton(
              onPressed:
                  busy ? null : () => action('/claims', {'message': text.text}),
              child: const Text('Submit claim'),
            ),
          ],
          if (widget.path == 'assignments' && role == 'student')
            UploadButton(
              label: 'Upload submission',
              onSelected: (file) async {
                setState(() => busy = true);
                try {
                  result = await ref.read(apiProvider).post(
                        '/assignments/${widget.item['id']}/submissions',
                        file,
                      );
                } catch (e) {
                  error = message(e);
                }
                if (mounted) setState(() => busy = false);
              },
            ),
          if (widget.path == 'users' && isAdmin(role))
            DropdownButtonFormField<String>(
              decoration: const InputDecoration(labelText: 'Change role'),
              items: [
                'student',
                'faculty',
                if (role == 'superadmin') ...'admin superadmin'.split(' '),
              ].map((r) => DropdownMenuItem(value: r, child: Text(r))).toList(),
              onChanged: (r) async {
                try {
                  result = await ref.read(apiProvider).patch(
                    '/users/${widget.item['id']}/role',
                    {'role': r},
                  );
                  setState(() {});
                } catch (e) {
                  setState(() => error = message(e));
                }
              },
            ),
          if (widget.path == 'reports' && canPublish(role))
            FilledButton(
              onPressed: () => action('/review', {'status': 'REVIEWED'}),
              child: const Text('Mark reviewed'),
            ),
          if (result != null) ResultView(data: result),
        ],
      ),
    );
  }
}

class AuthenticatedItemImage extends ConsumerWidget {
  const AuthenticatedItemImage({required this.path, super.key});
  final String path;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final api = ref.read(apiProvider);
    final relative = Uri.tryParse(path);
    if (relative == null ||
        relative.hasScheme ||
        !path.startsWith('/api/files/')) {
      return const ItemImageFallback();
    }
    return FutureBuilder<Response<List<int>>>(
      future: api.dio.get<List<int>>(path,
          options: Options(responseType: ResponseType.bytes)),
      builder: (context, snapshot) {
        if (!snapshot.hasData || snapshot.data?.data == null) {
          return const ItemImageFallback();
        }
        return Image.memory(Uint8List.fromList(snapshot.data!.data!),
            height: 220,
            fit: BoxFit.cover,
            errorBuilder: (_, __, ___) => const ItemImageFallback());
      },
    );
  }
}

class ItemImageFallback extends StatelessWidget {
  const ItemImageFallback({super.key});
  @override
  Widget build(BuildContext context) => Container(
        height: 180,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          color: Theme.of(context).colorScheme.surfaceContainerHighest,
          borderRadius: BorderRadius.circular(16),
        ),
        child: const Column(mainAxisSize: MainAxisSize.min, children: [
          Icon(Icons.inventory_2_outlined, size: 42),
          SizedBox(height: 8),
          Text('Item photo unavailable'),
        ]),
      );
}

class ProfileScreen extends ConsumerStatefulWidget {
  const ProfileScreen({super.key});
  @override
  ConsumerState<ProfileScreen> createState() => _ProfileState();
}

class _ProfileState extends ConsumerState<ProfileScreen> {
  final name = TextEditingController(), phone = TextEditingController();
  final groqKey = TextEditingController();
  bool groqConfigured = false, groqBusy = false;
  String? status;
  @override
  void initState() {
    super.initState();
    final user = ref.read(sessionProvider)!;
    name.text = '${user['name'] ?? ''}';
    phone.text = '${user['phone'] ?? ''}';
    if (demoMode) {
      ref.read(apiProvider).demo.groq.configured().then((value) {
        if (mounted) setState(() => groqConfigured = value);
      });
    }
  }

  @override
  void dispose() {
    name.dispose();
    phone.dispose();
    groqKey.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Profile & settings')),
        body: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            Text('${ref.watch(sessionProvider)?['email']}'),
            TextField(
              controller: name,
              decoration: const InputDecoration(labelText: 'Name'),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: phone,
              decoration: const InputDecoration(labelText: 'Phone'),
            ),
            FilledButton(
              onPressed: () async {
                try {
                  final u = await ref.read(apiProvider).patch('/auth/profile', {
                    'name': name.text,
                    'phone': phone.text,
                  });
                  ref.read(sessionProvider.notifier).state =
                      Map<String, dynamic>.from(u);
                  setState(() => status = 'Saved');
                } catch (e) {
                  setState(() => status = message(e));
                }
              },
              child: const Text('Save profile'),
            ),
            if (demoMode) ...[
              const SizedBox(height: 24),
              Text('Groq AI', style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 8),
              Text(groqConfigured
                  ? 'Key saved on this device. Study summaries, flashcards, and doubt help will try Groq when online.'
                  : 'Add a Groq API key to enable live study AI. Without one, labeled demo results remain available.'),
              const SizedBox(height: 12),
              TextField(
                controller: groqKey,
                obscureText: true,
                enableSuggestions: false,
                autocorrect: false,
                decoration: const InputDecoration(labelText: 'Groq API key', hintText: 'gsk_…'),
              ),
              const SizedBox(height: 8),
              Wrap(spacing: 8, children: [
                FilledButton(
                  onPressed: groqBusy ? null : () async {
                    setState(() { groqBusy = true; status = null; });
                    try {
                      await ref.read(apiProvider).demo.groq.saveKey(groqKey.text);
                      groqKey.clear();
                      if (mounted) setState(() { groqConfigured = true; status = 'Groq key saved on this device.'; });
                    } catch (e) {
                      if (mounted) setState(() => status = message(e));
                    } finally {
                      if (mounted) setState(() => groqBusy = false);
                    }
                  },
                  child: const Text('Save key'),
                ),
                OutlinedButton(
                  onPressed: !groqConfigured || groqBusy ? null : () async {
                    setState(() { groqBusy = true; status = null; });
                    try {
                      final ok = await ref.read(apiProvider).demo.groq.verify();
                      if (mounted) setState(() => status = ok ? 'Groq connection verified.' : 'Groq returned an unexpected response.');
                    } catch (_) {
                      if (mounted) setState(() => status = 'Groq connection failed. Check the key and network.');
                    } finally {
                      if (mounted) setState(() => groqBusy = false);
                    }
                  },
                  child: const Text('Test connection'),
                ),
                TextButton(
                  onPressed: !groqConfigured || groqBusy ? null : () async {
                    await ref.read(apiProvider).demo.groq.removeKey();
                    if (mounted) setState(() { groqConfigured = false; status = 'Groq key removed.'; });
                  },
                  child: const Text('Remove key'),
                ),
              ]),
              if (groqBusy) const LinearProgressIndicator(),
            ],
            for (final type in ['events', 'reminders', 'doubts', 'reports'])
              SwitchListTile(
                title: Text('$type notifications'),
                value: (ref.watch(sessionProvider)?['notificationSettings']
                        ?[type] ??
                    true) as bool,
                onChanged: (enabled) async {
                  final settings = Map<String, dynamic>.from(
                    ref.read(sessionProvider)?['notificationSettings'] ?? {},
                  );
                  settings[type] = enabled;
                  try {
                    await ref.read(apiProvider).patch('/auth/profile', {
                      'notificationSettings': settings,
                    });
                    ref.read(sessionProvider.notifier).state = {
                      ...ref.read(sessionProvider)!,
                      'notificationSettings': settings,
                    };
                  } catch (e) {
                    setState(() => status = message(e));
                  }
                },
              ),
            if (status != null) Text(status!),
          ],
        ),
      );
}

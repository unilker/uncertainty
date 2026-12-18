import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';

import '../app_state.dart';
import '../files.dart';
import '../theme.dart';
import 'project_screen.dart';

/// The projects saved with Save on a telephone or tablet, the one saved last first: opening, sharing and deleting
/// them. They are files of the documents folder of the application, which nothing else on the device shows.
class SavedProjectsScreen extends StatefulWidget {
  const SavedProjectsScreen({super.key});

  @override
  State<SavedProjectsScreen> createState() => _SavedProjectsScreenState();
}

class _SavedProjectsScreenState extends State<SavedProjectsScreen> {
  /// Null while the folder is read for the first time.
  List<SavedProject>? _projects;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    var projects = const <SavedProject>[];
    try {
      projects = await listSavedProjects();
    } on Object catch (e) {
      if (mounted) _message('$e');
    }
    if (mounted) setState(() => _projects = projects);
  }

  void _message(String text) => ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(text)));

  Future<void> _open(SavedProject f) async {
    final s = AppScope.of(context).s;
    final Map<String, dynamic> project;
    try {
      project = jsonDecode(await File(f.path).readAsString()) as Map<String, dynamic>;
    } on Object catch (e) {
      if (mounted) _message('${s['file_error']}: $e');
      return;
    }
    if (!mounted) return;
    await Navigator.of(context).push(
      MaterialPageRoute<void>(
        builder: (_) => ProjectScreen(project: project, filePath: f.path),
      ),
    );
    // The project may have been saved again: its title and date are read anew.
    if (mounted) await _load();
  }

  Future<void> _share(SavedProject f) async {
    try {
      await shareFile(f.path);
    } on Object catch (e) {
      if (mounted) _message('$e');
    }
  }

  Future<void> _delete(SavedProject f, String title) async {
    final s = AppScope.of(context).s;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(s['saved_delete_title']),
        content: Text('${title == f.name ? '' : '$title\n'}${f.name}\n\n${s['saved_delete_text']}'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text(s['cancel'])),
          FilledButton(key: const Key('saved-delete-confirm'), onPressed: () => Navigator.pop(context, true), child: Text(s['saved_delete'])),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await File(f.path).delete();
    } on Object catch (e) {
      if (mounted) _message('$e');
    }
    if (mounted) await _load();
  }

  @override
  Widget build(BuildContext context) {
    final s = AppScope.of(context).s;
    final theme = Theme.of(context);
    final c = theme.colorScheme;
    final dark = c.brightness == Brightness.dark;
    final dates = MaterialLocalizations.of(context);
    final projects = _projects;
    return Scaffold(
      appBar: AppBar(titleSpacing: isCompact(context) ? 0 : null, title: Text(s['saved_projects'])),
      body: projects == null
          ? const Center(child: CircularProgressIndicator())
          : Align(
              alignment: Alignment.topCenter,
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 880),
                child: ListView(
                  key: const Key('saved-list'),
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
                  children: [
                    if (projects.isEmpty)
                      Padding(
                        key: const Key('saved-empty'),
                        padding: const EdgeInsets.symmetric(vertical: 32),
                        child: Column(
                          children: [
                            Icon(Icons.save_outlined, size: 48, color: c.outline),
                            const SizedBox(height: 12),
                            Text(
                              s['saved_empty'],
                              textAlign: TextAlign.center,
                              style: theme.textTheme.bodyLarge?.copyWith(color: c.onSurfaceVariant),
                            ),
                          ],
                        ),
                      )
                    else
                      Card(
                        margin: EdgeInsets.zero,
                        clipBehavior: Clip.antiAlias,
                        child: Column(
                          children: [
                            for (final (i, f) in projects.indexed) ...[
                              if (i > 0) const Divider(height: 1, indent: 68),
                              _row(f, s.text(f.title), dates, theme, dark),
                            ],
                          ],
                        ),
                      ),
                    const SizedBox(height: 16),
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(Icons.info_outline, size: 18, color: c.onSurfaceVariant),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(s['saved_note'], style: theme.textTheme.bodySmall?.copyWith(color: c.onSurfaceVariant, height: 1.35)),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ),
    );
  }

  /// One saved project: its title over the name of its file and the time it was saved, and a menu.
  Widget _row(SavedProject f, String title, MaterialLocalizations dates, ThemeData theme, bool dark) {
    final s = AppScope.of(context).s;
    final c = theme.colorScheme;
    final when = '${dates.formatShortDate(f.modified)} ${dates.formatTimeOfDay(TimeOfDay.fromDateTime(f.modified), alwaysUse24HourFormat: true)}';
    // A file without a title, or one that is no project, goes by the name of its file.
    final shown = title.isEmpty ? f.name : title;
    return ListTile(
      key: Key('saved-${f.name}'),
      contentPadding: const EdgeInsets.fromLTRB(14, 4, 4, 4),
      leading: Container(
        width: 40,
        height: 40,
        decoration: BoxDecoration(color: dark ? c.primaryContainer : Brand.navy, borderRadius: BorderRadius.circular(10)),
        child: const Icon(Icons.description_outlined, size: 22, color: Colors.white),
      ),
      title: Text(
        shown,
        maxLines: 2,
        overflow: TextOverflow.ellipsis,
        style: theme.textTheme.titleSmall?.copyWith(color: c.primary, fontSize: 15, fontWeight: FontWeight.w600, height: 1.25),
      ),
      subtitle: Text(title.isEmpty ? when : '${f.name} · $when', style: theme.textTheme.bodySmall?.copyWith(color: c.onSurfaceVariant, height: 1.3)),
      trailing: PopupMenuButton<String>(
        key: Key('saved-menu-${f.name}'),
        onSelected: (v) => v == 'share' ? _share(f) : _delete(f, shown),
        itemBuilder: (_) => [
          PopupMenuItem(
            key: const Key('saved-share'),
            value: 'share',
            child: Row(children: [const Icon(Icons.share_outlined), const SizedBox(width: 12), Text(s['saved_share'])]),
          ),
          PopupMenuItem(
            key: const Key('saved-delete'),
            value: 'delete',
            child: Row(children: [const Icon(Icons.delete_outline), const SizedBox(width: 12), Text(s['saved_delete'])]),
          ),
        ],
      ),
      onTap: () => _open(f),
    );
  }
}

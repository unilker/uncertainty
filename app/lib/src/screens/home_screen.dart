import 'dart:convert';
import 'dart:io';

import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';

import '../app_state.dart';
import '../engine.dart';
import '../files.dart';
import '../library.dart';
import '../strings.dart';
import '../learn/guide.dart';
import '../theme.dart';
import '../widgets/overview.dart' show LevelChip;
import 'guide_screen.dart';
import 'project_screen.dart';
import 'saved_projects_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  late final Future<List<LibraryEntry>> _library = loadLibrary();
  late final Future<Lessons> _lessons = loadLessons();
  String _query = '';

  /// Shown level of the library (null: all levels).
  int? _level;

  /// Shown page of the narrow layout: 0 start, 1 example library.
  int _tab = 0;

  /// The kinds of project that can be started, in the order of the cards of the wide layout. The last number is
  /// the group of the narrow layout: 0 uncertainty evaluation, 1 calibration and conformity, 2 comparisons and
  /// quality control.
  List<_Start> _starts(S s) => [
    _Start(Icons.functions, s['new_model'], s['new_model_sub'], 'model', 0),
    _Start(Icons.science_outlined, s['new_topdown'], s['new_topdown_sub'], 'topdown', 0),
    _Start(Icons.groups_outlined, s['new_pt'], s['new_pt_sub'], 'proficiency', 2),
    _Start(Icons.show_chart, s['new_cal'], s['new_cal_sub'], 'calibration', 1),
    _Start(Icons.rule, s['new_cf'], s['new_cf_sub'], 'conformity', 1),
    _Start(Icons.hub_outlined, s['new_pe'], s['new_pe_sub'], 'precision', 2),
    _Start(Icons.scatter_plot_outlined, s['new_mv'], s['new_mv_sub'], 'multivariate', 0),
    _Start(Icons.stacked_line_chart, s['new_qc'], s['new_qc_sub'], 'control_chart', 2),
    _Start(Icons.grain, s['new_sp'], s['new_sp_sub'], 'sampling', 0),
    _Start(Icons.scale_outlined, s['new_ef'], s['new_ef_sub'], 'error_function', 1),
    _Start(Icons.handshake_outlined, s['new_cs'], s['new_cs_sub'], 'consensus', 2),
  ];

  void _start(_Start x) => _openProject(const Engine().template(x.template));

  void _openGuide([String? chapter]) => Navigator.of(context).push(MaterialPageRoute(builder: (_) => GuideScreen(initial: chapter)));

  /// The projects saved with Save on a telephone or tablet (see [isMobile]); a desktop has its save dialog instead.
  void _openSaved() => Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) => const SavedProjectsScreen()));

  void _openProject(Map<String, dynamic> project, {String? path, bool fromLibrary = false}) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => ProjectScreen(project: deepCopy(project), filePath: path, fromLibrary: fromLibrary),
      ),
    );
  }

  Future<void> _openFile() async {
    final s = AppScope.of(context).s;
    const group = XTypeGroup(label: 'JSON', extensions: ['json']);
    final file = await openFile(acceptedTypeGroups: [group]);
    if (file == null || !mounted) return;
    try {
      final project = jsonDecode(await File(file.path).readAsString()) as Map<String, dynamic>;
      // On Android and iOS the dialog returns a copy of the chosen file in a temporary folder of the application.
      // Save must not write to that copy, which nothing shows and the system may remove: the project is opened
      // without a path, so that Save puts it with the saved projects.
      _openProject(project, path: isMobile ? null : file.path);
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('${s['file_error']}: $e')));
    }
  }

  void _about() {
    final s = AppScope.of(context).s;
    Map<String, dynamic>? v;
    String? error;
    try {
      v = const Engine().version();
    } on Object catch (e) {
      error = e.toString();
    }
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        icon: const AppLogo(size: 96),
        title: Text(s['app']),
        content: SelectableText(
          error ??
              '${v!['name']} ${v['version']}\n\nİlker Ün, TÜBİTAK UME\nORCID 0000-0001-5089-4602\n\n'
                  'GPL-3.0-or-later\n\n${s['cite']}:\n${v['citation']}',
        ),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text(s['close']))],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final s = app.s;
    final compact = isCompact(context);
    final language = TextButton(
      key: const Key('language'),
      style: TextButton.styleFrom(foregroundColor: Theme.of(context).appBarTheme.foregroundColor),
      onPressed: app.toggleLanguage,
      child: Text(app.lang == 'en' ? 'TR' : 'EN'),
    );
    final about = IconButton(tooltip: s['about'], onPressed: _about, icon: const Icon(Icons.info_outline));
    return Scaffold(
      appBar: AppBar(
        leading: const Padding(padding: EdgeInsets.all(10), child: AppLogo()),
        leadingWidth: 52,
        titleSpacing: 4,
        title: Text(compact ? s['app'] : s['app_full']),
        actions: [
          language,
          // On a narrow screen the guide is a destination of the bar at the bottom.
          if (!compact) IconButton(key: const Key('open-guide'), tooltip: s['guide'], onPressed: _openGuide, icon: const Icon(Icons.menu_book_outlined)),
          about,
        ],
      ),
      bottomNavigationBar: compact
          ? DecoratedBox(
              decoration: BoxDecoration(
                border: Border(top: BorderSide(color: Theme.of(context).colorScheme.outlineVariant)),
              ),
              child: NavigationBar(
                selectedIndex: _tab,
                onDestinationSelected: (i) => i == 2 ? _openGuide() : setState(() => _tab = i),
                destinations: [
                  NavigationDestination(
                    key: const Key('nav-start'),
                    icon: const Icon(Icons.home_outlined),
                    selectedIcon: const Icon(Icons.home),
                    label: s['nav_start'],
                  ),
                  NavigationDestination(
                    key: const Key('nav-examples'),
                    icon: const Icon(Icons.collections_bookmark_outlined),
                    selectedIcon: const Icon(Icons.collections_bookmark),
                    label: s['nav_examples'],
                  ),
                  NavigationDestination(key: const Key('nav-guide'), icon: const Icon(Icons.menu_book_outlined), label: s['guide_short']),
                ],
              ),
            )
          : null,
      body: FutureBuilder<List<LibraryEntry>>(
        future: _library,
        builder: (context, snap) => FutureBuilder<Lessons>(
          future: _lessons,
          builder: (context, lessonSnap) {
            final library = _libraryWidgets(context, snap, lessonSnap.data, compact);
            if (compact) {
              return IndexedStack(
                index: _tab,
                children: [
                  ListView(key: const PageStorageKey('home-start'), padding: const EdgeInsets.fromLTRB(16, 16, 16, 24), children: _startWidgets(context)),
                  ListView(key: const PageStorageKey('home-library'), padding: const EdgeInsets.fromLTRB(16, 16, 16, 24), children: library),
                ],
              );
            }
            return ListView(
              padding: const EdgeInsets.all(16),
              children: [
                _GuideBanner(onOpen: () => _openGuide()),
                const SizedBox(height: 16),
                // A card of its own above the grid: a thirteenth card would leave the rows of the grid ragged.
                if (isMobile) ...[
                  SizedBox(
                    height: 84,
                    child: _ActionCard(
                      key: const Key('saved-projects'),
                      icon: Icons.save_outlined,
                      title: s['saved_projects'],
                      subtitle: s['saved_projects_sub'],
                      onTap: _openSaved,
                      accent: true,
                    ),
                  ),
                  const SizedBox(height: 16),
                ],
                _ActionGrid(
                  heading: s['start_heading'],
                  cards: [
                    for (final x in _starts(s)) _ActionCard(icon: x.icon, title: x.title, subtitle: x.subtitle, onTap: () => _start(x)),
                    _ActionCard(icon: Icons.folder_open, title: s['open'], subtitle: s['open_sub'], onTap: _openFile, accent: true),
                  ],
                ),
                const SizedBox(height: 24),
                ...library,
              ],
            );
          },
        ),
      ),
    );
  }

  /// The start page of the narrow layout: the invitation to the guide, the saved projects (on a telephone), opening
  /// a file and the kinds of project in three groups.
  List<Widget> _startWidgets(BuildContext context) {
    final s = AppScope.of(context).s;
    final starts = _starts(s);
    return [
      _GuideBanner(onOpen: () => _openGuide(), compact: true),
      const SizedBox(height: 12),
      _RowCard(
        rows: [
          if (isMobile)
            _StartRow(
              key: const Key('saved-projects'),
              icon: Icons.save_outlined,
              title: s['saved_projects'],
              subtitle: s['saved_projects_sub'],
              onTap: _openSaved,
              accent: true,
            ),
          _StartRow(key: const Key('open-file'), icon: Icons.folder_open, title: s['open'], subtitle: s['open_sub'], onTap: _openFile, accent: true),
        ],
      ),
      const SizedBox(height: 20),
      _Heading(s['start_heading']),
      for (final (g, label) in [s['group_uncertainty'], s['group_calibration'], s['group_comparison']].indexed) ...[
        _GroupLabel(label),
        _RowCard(
          rows: [
            for (final x in starts.where((x) => x.group == g))
              _StartRow(key: Key('start-${x.template}'), icon: x.icon, title: x.title, subtitle: x.subtitle, onTap: () => _start(x)),
          ],
        ),
      ],
    ];
  }

  /// The example library: heading, search, levels and the examples by field.
  List<Widget> _libraryWidgets(BuildContext context, AsyncSnapshot<List<LibraryEntry>> snap, Lessons? lessons, bool compact) {
    final s = AppScope.of(context).s;
    final entries = snap.data ?? const <LibraryEntry>[];
    final q = _query.trim().toLowerCase();
    var shown = q.isEmpty ? entries : entries.where((e) => e.searchText.contains(q)).toList();
    if (_level != null && lessons != null) shown = shown.where((e) => lessons.forId(e.id)?.level == _level).toList();
    final fields = <String, List<LibraryEntry>>{};
    for (final e in shown) {
      fields.putIfAbsent(e.field ?? '', () => []).add(e);
    }
    final levels = [
      for (final l in [null, 1, 2, 3])
        ChoiceChip(
          key: Key('level-${l ?? 'all'}'),
          label: Text(l == null ? s['all_levels'] : levelName(l, s.lang)),
          selected: _level == l,
          showCheckmark: !compact,
          onSelected: (_) => setState(() => _level = l),
        ),
    ];
    return [
      _Heading('${s['library']} (${entries.length} ${s['examples']})'),
      SizedBox(height: compact ? 12 : 8),
      TextField(
        key: const Key('search'),
        decoration: InputDecoration(prefixIcon: const Icon(Icons.search), hintText: s['search']),
        onChanged: (v) => setState(() => _query = v),
      ),
      const SizedBox(height: 8),
      if (compact)
        // One line that scrolls sideways, so that the examples start higher.
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (final (i, chip) in levels.indexed)
                Padding(
                  padding: EdgeInsets.only(left: i == 0 ? 0 : 8),
                  child: chip,
                ),
            ],
          ),
        )
      else
        Wrap(spacing: 8, runSpacing: 4, children: levels),
      const SizedBox(height: 8),
      if (snap.hasError) Text('${snap.error}'),
      if (snap.hasData && shown.isEmpty)
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 24),
          child: Center(
            child: Text(s['no_examples'], style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant)),
          ),
        ),
      for (final f in fields.entries)
        Padding(
          padding: const EdgeInsets.only(bottom: 8),
          child: ExpansionTile(
            key: PageStorageKey('field-${f.key}-${q.isNotEmpty}-$_level'),
            initiallyExpanded: q.isNotEmpty || _level != null,
            leading: compact ? _FieldIcon(f.key) : null,
            title: compact
                ? Row(
                    children: [
                      Expanded(
                        child: Text(s.field(f.key), style: const TextStyle(fontWeight: FontWeight.w600)),
                      ),
                      _Count(f.value.length),
                    ],
                  )
                : Text('${s.field(f.key)} (${f.value.length})'),
            tilePadding: EdgeInsets.symmetric(horizontal: compact ? 12 : 16),
            children: [
              for (final e in f.value)
                if (compact)
                  _ExampleRow(
                    title: s.text(e.metadata['title']),
                    method: e.methodLabel,
                    level: lessons?.forId(e.id)?.level,
                    onTap: () => _openProject(e.project, fromLibrary: true),
                  )
                else
                  ListTile(
                    title: Text(s.text(e.metadata['title'])),
                    subtitle: Text('${e.id} · ${e.methodLabel}'),
                    trailing: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        if (lessons?.forId(e.id) case final l?) LevelChip(level: l.level),
                        const Icon(Icons.chevron_right),
                      ],
                    ),
                    onTap: () => _openProject(e.project, fromLibrary: true),
                  ),
            ],
          ),
        ),
    ];
  }
}

/// One kind of project that can be started from the home screen.
class _Start {
  const _Start(this.icon, this.title, this.subtitle, this.template, this.group);
  final IconData icon;
  final String title;
  final String subtitle;

  /// Name of the template of the engine.
  final String template;
  final int group;
}

/// The logo of the application (assets/logo/logo.svg, rendered to PNG by
/// tools/logo/render_icons.js).
class AppLogo extends StatelessWidget {
  const AppLogo({super.key, this.size});
  final double? size;

  @override
  Widget build(BuildContext context) =>
      Image.asset('assets/logo/logo.png', width: size, height: size, filterQuality: FilterQuality.medium, semanticLabel: 'logo');
}

/// Invitation to the guide, at the top of the home screen. On a narrow screen it is a navy panel with the text
/// above the button; on a wide one a light band with the button beside the text.
class _GuideBanner extends StatelessWidget {
  const _GuideBanner({required this.onOpen, this.compact = false});
  final VoidCallback onOpen;
  final bool compact;

  @override
  Widget build(BuildContext context) {
    final s = AppScope.of(context).s;
    final theme = Theme.of(context);
    final c = theme.colorScheme;
    if (compact) {
      return Container(
        key: const Key('guide-banner'),
        clipBehavior: Clip.antiAlias,
        decoration: BoxDecoration(
          gradient: const LinearGradient(begin: Alignment.topLeft, end: Alignment.bottomRight, colors: [Brand.navyDark, Brand.navy, Brand.navyLight]),
          borderRadius: BorderRadius.circular(16),
        ),
        child: Stack(
          children: [
            Positioned(right: -22, bottom: -30, child: Icon(Icons.school_outlined, size: 150, color: Colors.white.withValues(alpha: 0.08))),
            Padding(
              padding: const EdgeInsets.fromLTRB(18, 18, 18, 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    s['guide_banner_title'],
                    style: theme.textTheme.titleLarge?.copyWith(color: Colors.white, fontWeight: FontWeight.w700, height: 1.2),
                  ),
                  const SizedBox(height: 6),
                  Text(s['guide_banner_text'], style: theme.textTheme.bodyMedium?.copyWith(color: Colors.white.withValues(alpha: 0.88), height: 1.35)),
                  const SizedBox(height: 14),
                  FilledButton.icon(
                    style: FilledButton.styleFrom(backgroundColor: Brand.red, foregroundColor: Colors.white),
                    onPressed: onOpen,
                    icon: const Icon(Icons.menu_book_outlined),
                    label: Text(s['guide_open']),
                  ),
                ],
              ),
            ),
          ],
        ),
      );
    }
    return Container(
      key: const Key('guide-banner'),
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
      decoration: BoxDecoration(
        color: c.primaryContainer,
        borderRadius: BorderRadius.circular(12),
        border: Border(left: BorderSide(color: c.secondary, width: 5)),
      ),
      child: Wrap(
        crossAxisAlignment: WrapCrossAlignment.center,
        spacing: 16,
        runSpacing: 10,
        children: [
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.school_outlined, size: 36, color: c.primary),
              const SizedBox(width: 14),
              // Flexible: in a window narrower than the text, the text is wrapped and not cut.
              Flexible(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 720),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        s['guide_banner_title'],
                        style: theme.textTheme.titleMedium?.copyWith(color: c.primary, fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 2),
                      Text(s['guide_banner_text']),
                    ],
                  ),
                ),
              ),
            ],
          ),
          FilledButton.icon(onPressed: onOpen, icon: const Icon(Icons.menu_book_outlined), label: Text(s['guide_open'])),
        ],
      ),
    );
  }
}

/// A card of rows separated by thin lines (narrow layout).
class _RowCard extends StatelessWidget {
  const _RowCard({required this.rows});
  final List<Widget> rows;

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      child: Column(
        children: [
          for (final (i, r) in rows.indexed) ...[if (i > 0) const Divider(height: 1, indent: 68), r],
        ],
      ),
    );
  }
}

/// The name of a group of project kinds (narrow layout).
class _GroupLabel extends StatelessWidget {
  const _GroupLabel(this.text);
  final String text;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.fromLTRB(4, 16, 4, 8),
      child: Text(
        text,
        style: theme.textTheme.labelLarge?.copyWith(color: theme.colorScheme.onSurfaceVariant, fontWeight: FontWeight.w700, letterSpacing: 0.3),
      ),
    );
  }
}

/// One action of the start page of the narrow layout: an icon, a title and a line of explanation.
class _StartRow extends StatelessWidget {
  const _StartRow({super.key, required this.icon, required this.title, required this.subtitle, required this.onTap, this.accent = false});
  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  /// Shown in red: an action other than starting a new project.
  final bool accent;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final c = theme.colorScheme;
    final dark = c.brightness == Brightness.dark;
    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(14, 12, 8, 12),
        child: Row(
          children: [
            Container(
              width: 40,
              height: 40,
              decoration: BoxDecoration(color: accent ? Brand.red : (dark ? c.primaryContainer : Brand.navy), borderRadius: BorderRadius.circular(10)),
              child: Icon(icon, size: 22, color: Colors.white),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: theme.textTheme.titleSmall?.copyWith(color: c.primary, fontSize: 15, fontWeight: FontWeight.w600, height: 1.25),
                  ),
                  const SizedBox(height: 2),
                  Text(
                    subtitle,
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: theme.textTheme.bodySmall?.copyWith(color: c.onSurfaceVariant, height: 1.3),
                  ),
                ],
              ),
            ),
            Icon(Icons.chevron_right, color: c.outline),
          ],
        ),
      ),
    );
  }
}

/// The icon of a field of the library (narrow layout).
class _FieldIcon extends StatelessWidget {
  const _FieldIcon(this.field);
  final String field;

  static const _icons = {
    'chemistry': Icons.science_outlined,
    'electrical': Icons.bolt_outlined,
    'flow': Icons.water_drop_outlined,
    'general': Icons.fact_check_outlined,
    'length': Icons.straighten,
    'mass': Icons.scale_outlined,
    'physical': Icons.bubble_chart_outlined,
    'pressure': Icons.speed,
    'temperature': Icons.thermostat,
  };

  @override
  Widget build(BuildContext context) {
    final c = Theme.of(context).colorScheme;
    return Container(
      width: 36,
      height: 36,
      decoration: BoxDecoration(color: c.primaryContainer, borderRadius: BorderRadius.circular(9)),
      child: Icon(_icons[field] ?? Icons.folder_outlined, size: 20, color: c.onPrimaryContainer),
    );
  }
}

/// The number of examples of a field (narrow layout).
class _Count extends StatelessWidget {
  const _Count(this.n);
  final int n;

  @override
  Widget build(BuildContext context) {
    final c = Theme.of(context).colorScheme;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 2),
      decoration: BoxDecoration(color: c.surfaceContainerHigh, borderRadius: BorderRadius.circular(20)),
      child: Text(
        '$n',
        style: TextStyle(color: c.onSurfaceVariant, fontSize: 12, fontWeight: FontWeight.w600),
      ),
    );
  }
}

/// One example of the library in the narrow layout: the title over its level and method.
class _ExampleRow extends StatelessWidget {
  const _ExampleRow({required this.title, required this.method, required this.level, required this.onTap});
  final String title;
  final String method;
  final int? level;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final c = theme.colorScheme;
    return InkWell(
      onTap: onTap,
      child: Container(
        decoration: BoxDecoration(
          border: Border(top: BorderSide(color: c.outlineVariant)),
        ),
        padding: const EdgeInsets.fromLTRB(16, 11, 6, 11),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: theme.textTheme.bodyLarge?.copyWith(fontSize: 15, height: 1.3)),
                  const SizedBox(height: 6),
                  Wrap(
                    spacing: 8,
                    runSpacing: 4,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      if (level case final l?) LevelChip(level: l),
                      Text(method, style: theme.textTheme.bodySmall?.copyWith(color: c.onSurfaceVariant)),
                    ],
                  ),
                ],
              ),
            ),
            Icon(Icons.chevron_right, color: c.outline),
          ],
        ),
      ),
    );
  }
}

class _ActionGrid extends StatelessWidget {
  const _ActionGrid({required this.cards, this.heading});
  final List<_ActionCard> cards;
  final String? heading;

  static const double _minWidth = 320;
  static const double _height = 120;
  static const double _gap = 14;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (heading != null) ...[_Heading(heading!), const SizedBox(height: 12)],
        LayoutBuilder(
          builder: (context, box) {
            // The largest column count that fits and divides the number of cards, so that no row is ragged.
            final fit = ((box.maxWidth + _gap) / (_minWidth + _gap)).floor().clamp(1, 6);
            var columns = fit;
            while (columns > 1 && cards.length % columns != 0) {
              columns--;
            }
            final width = (box.maxWidth - _gap * (columns - 1)) / columns;
            return Wrap(
              spacing: _gap,
              runSpacing: _gap,
              children: [for (final c in cards) SizedBox(width: width, height: _height, child: c)],
            );
          },
        ),
      ],
    );
  }
}

/// A heading with a red bar.
class _Heading extends StatelessWidget {
  const _Heading(this.text);
  final String text;

  @override
  Widget build(BuildContext context) {
    final style = Theme.of(context).textTheme.titleLarge;
    return Row(
      children: [
        Container(
          width: 4,
          height: 24,
          decoration: BoxDecoration(color: Brand.redBright, borderRadius: BorderRadius.circular(2)),
        ),
        const SizedBox(width: 10),
        Expanded(child: Text(text, style: style)),
      ],
    );
  }
}

class _ActionCard extends StatefulWidget {
  const _ActionCard({super.key, required this.icon, required this.title, required this.subtitle, required this.onTap, this.accent = false});
  final IconData icon;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  /// Shown in red: an action other than starting a new project.
  final bool accent;

  @override
  State<_ActionCard> createState() => _ActionCardState();
}

class _ActionCardState extends State<_ActionCard> {
  bool _hover = false;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final c = theme.colorScheme;
    final dark = c.brightness == Brightness.dark;
    return MouseRegion(
      onEnter: (_) => setState(() => _hover = true),
      onExit: (_) => setState(() => _hover = false),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 150),
        decoration: BoxDecoration(
          color: c.surface,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: _hover ? c.secondary : c.outlineVariant, width: _hover ? 1.5 : 1),
          boxShadow: [
            BoxShadow(
              color: (dark ? Colors.black : Brand.navy).withValues(alpha: _hover ? 0.16 : 0.06),
              blurRadius: _hover ? 16 : 8,
              offset: const Offset(0, 3),
            ),
          ],
        ),
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            hoverColor: c.secondary.withValues(alpha: 0.04),
            splashColor: c.secondary.withValues(alpha: 0.12),
            onTap: widget.onTap,
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Container(
                  width: 5,
                  decoration: BoxDecoration(
                    color: _hover || widget.accent ? c.secondary : c.primary,
                    borderRadius: const BorderRadius.horizontal(left: Radius.circular(11)),
                  ),
                ),
                const SizedBox(width: 14),
                Center(
                  child: Container(
                    width: 48,
                    height: 48,
                    decoration: BoxDecoration(
                      color: widget.accent ? Brand.red : (dark ? c.primaryContainer : Brand.navy),
                      borderRadius: BorderRadius.circular(12),
                    ),
                    child: Icon(widget.icon, size: 26, color: Colors.white),
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(0, 14, 14, 14),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          widget.title,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: theme.textTheme.titleMedium?.copyWith(color: c.primary, height: 1.2),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          widget.subtitle,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: theme.textTheme.bodySmall?.copyWith(color: c.onSurfaceVariant, height: 1.3),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

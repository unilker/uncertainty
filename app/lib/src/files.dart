// Saving files on desktop and mobile platforms.
//
// Desktop platforms have a save dialog. Android and iOS do not: projects are
// saved in the application's documents folder, and files meant to leave the
// device (reports, "Save as") are handed to the system share sheet, from
// which the user can store them in Files/Drive or send them.
//
// The documents folder is inside the application: no file manager and no
// file dialog of the system shows it (Android: app_flutter in the internal
// storage of the application; iOS: Documents, which the Files app does not
// list for this application). The application therefore lists the projects
// saved there itself ([listSavedProjects], the screen "Saved projects").

import 'dart:convert';
import 'dart:io';

import 'package:file_selector/file_selector.dart';
import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';
import 'package:share_plus/share_plus.dart';

/// Set by the tests to try the behaviour of a telephone on another platform.
bool? mobileOverride;

bool get isMobile => mobileOverride ?? (Platform.isAndroid || Platform.isIOS);

/// Where to save a new file named [name]: a path chosen in the save dialog
/// (desktop; null if cancelled) or a path in the documents folder (mobile).
///
/// On a mobile device the path is one that no saved project has yet: `x.json`,
/// or `x-2.json`, `x-3.json`, … if that file exists. A project saved for the
/// first time so never replaces another one: every new project is suggested
/// as `project.json`, and an example of the library under its identifier each
/// time it is opened.
Future<String?> chooseSavePath(String name, XTypeGroup group) async {
  if (isMobile) {
    final dir = await getApplicationDocumentsDirectory();
    await dir.create(recursive: true);
    final dot = name.lastIndexOf('.');
    final ext = dot < 0 ? '' : name.substring(dot);
    // No character that ends the name of a file or is refused in one; a name of its own if nothing is left.
    var base = (dot < 0 ? name : name.substring(0, dot)).replaceAll(RegExp(r'[/\\:*?"<>|\x00-\x1f]'), '-').trim();
    if (base.isEmpty) base = 'project';
    var path = p.join(dir.path, '$base$ext');
    for (var i = 2; await File(path).exists(); i++) {
      path = p.join(dir.path, '$base-$i$ext');
    }
    return path;
  }
  final loc = await getSaveLocation(suggestedName: name, acceptedTypeGroups: [group]);
  return loc?.path;
}

/// A project saved in the documents folder of the application (mobile).
class SavedProject {
  const SavedProject({required this.path, required this.modified, this.title});

  final String path;

  /// When the file was last written.
  final DateTime modified;

  /// The title in the metadata of the project (a text, or texts by language);
  /// null if the file has none or cannot be read as a project.
  final Object? title;

  /// The name of the file.
  String get name => p.basename(path);
}

/// The projects saved with Save on a mobile device: the `.json` files of the
/// documents folder, the one saved last first.
Future<List<SavedProject>> listSavedProjects() async {
  final dir = await getApplicationDocumentsDirectory();
  if (!await dir.exists()) return const [];
  final projects = <SavedProject>[];
  await for (final f in dir.list()) {
    if (f is! File || p.extension(f.path).toLowerCase() != '.json') continue;
    Object? title;
    try {
      final project = jsonDecode(await f.readAsString());
      if (project is Map && project['metadata'] is Map) title = (project['metadata'] as Map)['title'];
    } on Object {
      // Not a project: listed under the name of its file, so that it can still be shared or deleted.
    }
    projects.add(SavedProject(path: f.path, modified: (await f.stat()).modified, title: title));
  }
  projects.sort((a, b) {
    final byDate = b.modified.compareTo(a.modified);
    return byDate != 0 ? byDate : a.name.compareTo(b.name);
  });
  return projects;
}

/// Opens the share sheet with the file [path] (mobile only).
Future<void> shareFile(String path) => SharePlus.instance.share(ShareParams(files: [XFile(path)], title: p.basename(path)));

/// Writes [text] to a temporary file named [name] and opens the share sheet
/// (mobile only).
Future<void> shareText(String name, String text) async {
  final dir = await getTemporaryDirectory();
  final file = File(p.join(dir.path, name));
  await file.writeAsString(text);
  await shareFile(file.path);
}

/// Writes [bytes] to a temporary file named [name] and opens the share sheet
/// (mobile only).
Future<void> shareBytes(String name, List<int> bytes) async {
  final dir = await getTemporaryDirectory();
  final file = File(p.join(dir.path, name));
  await file.writeAsBytes(bytes);
  await shareFile(file.path);
}

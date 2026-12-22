// Tests of the interface. The engine library must be built first:
//   cargo build --release -p uncertainty-ffi

import 'dart:convert';
import 'dart:io';

import 'package:file_selector_platform_interface/file_selector_platform_interface.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:path_provider_platform_interface/path_provider_platform_interface.dart';
import 'package:share_plus_platform_interface/share_plus_platform_interface.dart';
import 'package:uncertainty_app/main.dart';
import 'package:uncertainty_app/src/app_state.dart';
import 'package:uncertainty_app/src/engine.dart';
import 'package:uncertainty_app/src/files.dart';
import 'package:uncertainty_app/src/format.dart';
import 'package:uncertainty_app/src/learn/explain.dart';
import 'package:uncertainty_app/src/learn/guide.dart';
import 'package:uncertainty_app/src/learn/markdown_view.dart';
import 'package:uncertainty_app/src/strings.dart';
import 'package:uncertainty_app/src/widgets/charts.dart';
import 'package:uncertainty_app/src/widgets/calibration_editor.dart';
import 'package:uncertainty_app/src/widgets/conformity_editor.dart';
import 'package:uncertainty_app/src/widgets/consensus_editor.dart';
import 'package:uncertainty_app/src/widgets/control_chart_editor.dart';
import 'package:uncertainty_app/src/widgets/error_function_editor.dart';
import 'package:uncertainty_app/src/widgets/fields.dart';
import 'package:uncertainty_app/src/widgets/precision_editor.dart';
import 'package:uncertainty_app/src/widgets/proficiency_editor.dart';
import 'package:uncertainty_app/src/widgets/results_view.dart';
import 'package:uncertainty_app/src/widgets/sampling_editor.dart';

import '../tool/write_learning_docs.dart' show learningDocs, readText;

/// Pumps until [finder] matches, letting real asynchronous work (asset
/// loading, the engine isolate) progress in between.
Future<void> pumpUntilFound(WidgetTester tester, Finder finder, {int attempts = 100}) async {
  for (var i = 0; i < attempts; i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 100)));
    await tester.pump();
    if (finder.evaluate().isNotEmpty) break;
  }
  await tester.pumpAndSettle();
}

/// Pumps until [done] holds, letting real asynchronous work (reading and writing files) progress in between.
Future<void> pumpUntil(WidgetTester tester, bool Function() done, {int attempts = 200}) async {
  for (var i = 0; i < attempts && !done(); i++) {
    await tester.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 20)));
    await tester.pump();
  }
  await tester.pumpAndSettle();
}

/// The size of the screen as the application sees it, not only of the surface it is drawn on.
void useScreen(WidgetTester tester, Size size) {
  tester.view.devicePixelRatio = 1.0;
  tester.view.physicalSize = size;
  addTearDown(tester.view.reset);
}

/// The documents and temporary folders of a telephone, in a folder of the test.
class TestFolders extends PathProviderPlatform {
  TestFolders(this.root);
  final String root;

  @override
  Future<String?> getApplicationDocumentsPath() async => '$root/documents';

  @override
  Future<String?> getTemporaryPath() async => '$root/tmp';
}

/// A share sheet that records what it is given.
class TestShareSheet extends SharePlatform {
  final shared = <ShareParams>[];

  @override
  Future<ShareResult> share(ShareParams params) async {
    shared.add(params);
    return const ShareResult('', ShareResultStatus.success);
  }
}

/// A file dialog in which the file [path] is chosen.
class TestFileDialog extends FileSelectorPlatform {
  TestFileDialog(this.path);
  final String path;

  @override
  Future<XFile?> openFile({List<XTypeGroup>? acceptedTypeGroups, String? initialDirectory, String? confirmButtonText}) async => XFile(path);
}

/// Scrolls the home screen down to the library and waits until it is loaded.
Future<void> showLibrary(WidgetTester tester) async {
  await tester.pump();
  await tester.scrollUntilVisible(find.byKey(const Key('search')), 300, scrollable: find.byType(Scrollable).first);
  await pumpUntilFound(tester, find.textContaining(RegExp(r'Example library \([1-9]|Örnek kütüphanesi \([1-9]')));
}

/// Types [query] into the search field of the library, which may be below
/// the cards of the home screen.
Future<void> searchLibrary(WidgetTester tester, String query) async {
  await tester.scrollUntilVisible(find.byKey(const Key('search')), 300, scrollable: find.byType(Scrollable).first);
  await tester.enterText(find.byKey(const Key('search')), query);
}

void main() {
  setUpAll(() {
    final name = Platform.isWindows
        ? 'uncertainty_ffi.dll'
        : Platform.isMacOS
        ? 'libuncertainty_ffi.dylib'
        : 'libuncertainty_ffi.so';
    engineLibraryPath = Platform.environment['UNCERTAINTY_FFI'] ?? '${Directory.current.path}/../target/release/$name';
  });

  group('format', () {
    test('numbers and percentages', () {
      expect(fmtNum(1002.69972, 6, 'en'), '1002.70');
      expect(fmtNum(1002.69972, 6, 'tr'), '1002,70');
      expect(fmtNum(9.999, 3, 'en'), '10.0');
      expect(fmtNum(2.5e-7, 2, 'en'), '2.5 × 10⁻⁷');
      expect(fmtEstimate(50000838, 31.7, 'en'), '50000838');
      expect(fmtEstimate(1002.69972, 0.86, 'tr'), '1002,70');
      expect(fmtNum(double.infinity, 3, 'en'), '∞');
      expect(fmtPct(0.9545, 4, 'tr'), '%95,45');
      expect(fmtPct(0.594, 3, 'en'), '59.4 %');
    });

    test('parsing typed data', () {
      expect(parseNum('0,05'), 0.05);
      expect(parseList('1.5\n2,5  3'), [1.5, 2.5, 3.0]);
      expect(parseList('1, 2, 3'), [1.0, 2.0, 3.0]);
      expect(parseList('1 x'), isNull);
      expect(parsePairs('7.46\t7.25\n9,01 9,17\n'), [
        [7.46, 7.25],
        [9.01, 9.17],
      ]);
      expect(parsePairs('1 2 3'), isNull);
    });

    test('test points of an error function need four values', () {
      final (rows, bad) = parseTestPoints('0\t0\t0\t0,0416\n50.000067 50.000006 0.0142 0.0512');
      expect(bad, isNull);
      expect(rows![1], [50.000067, 50.000006, 0.0142, 0.0512]);
      expect(parseTestPoints('1 2 3').$2, 1);
      expect(parseTestPoints('x 1 2 3 4').$2, 1);
      final ef = {
        'points': [
          {'indication': 1.5, 'error': 0.2, 'u_reference': 0.01, 'u_indication': 0.02},
        ],
      };
      expect(pointsUseReference(ef), isFalse);
      expect(testPointsToText(ef, 'tr'), '1,5\t0,2\t0,01\t0,02');
    });

    test('consensus results: name, value, u and optional dof', () {
      final (r, bad) = parseConsensusResults('UME\t2,150\t0,030\nNIST; 1.984; 0.020; 12\n');
      expect(bad, isNull);
      expect(r!.length, 2);
      expect(r[0], {'name': 'UME', 'value': 2.15, 'u': 0.03});
      expect(r[1]['dof'], 12);
      expect(parseConsensusResults('A 1 0\nB 2 0.1').$2, 1);
      expect(parseConsensusResults('A 1 0.1\nB 2').$2, 2);
      expect(consensusResultsToText({'results': r}, 'tr'), 'UME\t2,15\t0,03\nNIST\t1,984\t0,02\t12');
    });

    test('duplicate samples need four values per target', () {
      final (r, bad) = parseDuplicates('A4\t787\t769\t811\t780\n\nB7; 338; 327; 651; 563');
      expect(bad, isNull);
      expect(r!.$1, ['A4', 'B7']);
      expect(r.$2[1], [338, 327, 651, 563]);
      expect(parseDuplicates('1 2 3 4\n\n1 2 3').$2, 3);
      expect(
        duplicatesToText({
          'duplicates': [
            [1.5, 2, 3, 4],
          ],
          'labels': ['x'],
        }, 'tr'),
        'x\t1,5\t2\t3\t4',
      );
    });

    test('control-chart runs with optional labels', () {
      final (r1, bad1) = parseRuns('4-Dec\t1,02\n5-Dec; 0.98\n');
      expect(bad1, isNull);
      expect(r1!.$1, ['4-Dec', '5-Dec']);
      expect(r1.$2, [
        [1.02],
        [0.98],
      ]);
      final (r2, _) = parseRuns('7.1 7.1 7.0\n6.9 6.7 6.8');
      expect(r2!.$1, isEmpty);
      expect(r2.$2[1], [6.9, 6.7, 6.8]);
      expect(parseRuns('1.0\nday x').$2, 2);
      expect(
        runsToText({
          'values': [1.5, 2],
          'labels': ['a', 'b'],
        }, 'tr'),
        'a\t1,5\nb\t2',
      );
    });
  });

  group('engine', () {
    test('templates evaluate and errors are reported', () {
      const e = Engine();
      expect(e.version()['version'], isNotEmpty);
      for (final kind in ['model', 'topdown', 'calibration', 'conformity', 'precision', 'multivariate']) {
        final p = e.template(kind);
        expect(e.validate(p), isNull);
        final r = e.evaluateSync(p, const EvaluateOptions(lang: 'tr', trials: 10000));
        expect(
          (r['reported'] as List).first,
          contains(switch (kind) {
            'conformity' => 'p_c',
            'precision' => 's_R',
            'multivariate' => 'u(R)',
            _ => '±',
          }),
        );
      }
      // Localised warnings and the Kragten view come from the engine.
      final h1 = jsonDecode(File('../library/length/gum-h1-end-gauge.json').readAsStringSync()) as Map<String, dynamic>;
      final w = e.evaluateSync(h1, const EvaluateOptions(lang: 'tr', skipMcm: true));
      expect((w['warnings'] as List).single, contains('alpha_s, theta_bar, Delta için duyarlılık katsayısı'));
      final a1 = jsonDecode(File('../library/chemistry/quam-a1-cadmium-standard.json').readAsStringSync()) as Map<String, dynamic>;
      final k = e.evaluateSync(a1, const EvaluateOptions(skipMcm: true));
      expect((k['results']['gum']['kragten']['combined_standard_uncertainty'] as num).toDouble(), closeTo(0.8633, 0.00005));
      // Units in the budget: of each input and of its sensitivity coefficient (the purity P has the unit one).
      final budget = k['results']['gum']['budget'] as List;
      expect([for (final b in budget) b['unit']], ['1', 'mg', 'mL']);
      expect([for (final b in budget) b['sensitivity_unit']], ['mg/L', '(mg/L)/mg', '(mg/L)/mL']);
      // The spreadsheet verification workbook (an .xlsx file is a ZIP archive: "PK").
      final x = e.evaluateSync(a1, const EvaluateOptions(lang: 'tr', skipMcm: true, xlsx: true));
      expect(x['xlsx_supported'], isTrue);
      expect(base64Decode(x['xlsx_base64'] as String).take(2), [0x50, 0x4b]);
      expect(hasVerificationWorkbook(a1), isTrue);
      expect(hasVerificationWorkbook(e.template('calibration')), isFalse);
      final bad = e.template('model')..remove('model');
      expect(e.validate(bad), contains('model'));
      expect(() => e.evaluateSync(bad, const EvaluateOptions()), throwsA(isA<EngineException>()));
    });
  });

  testWidgets('open a library example and calculate it', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1200, 900));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    expect(find.textContaining('Example library (284'), findsOneWidget);

    await searchLibrary(tester, 'quam-a1-cadmium-standard-volume');
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Cadmium standard with the volume sub-model'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Cadmium standard with the volume sub-model'));
    await tester.pumpAndSettle();
    expect(find.text('Input quantities'), findsNothing); // on the overview tab
    expect(find.textContaining('QUAM Example A1'), findsWidgets);

    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.textContaining('c_Cd = (1002.7 ± 1.7) mg/L'));
    expect(find.textContaining('c_Cd = (1002.7 ± 1.7) mg/L'), findsOneWidget);

    // The budget shows the units: the sensitivity coefficients with theirs, the output unit in the heading of the contributions.
    final list = find.descendant(of: find.byKey(const Key('results-list')), matching: find.byType(Scrollable)).first;
    await tester.scrollUntilVisible(find.text('Contribution [mg/L]'), 400, scrollable: list);
    expect(find.text('Contribution [mg/L]'), findsOneWidget);
    expect(find.textContaining('(mg/L)/mg'), findsOneWidget); // sensitivity coefficient of the mass m

    // The language switch re-labels the interface.
    await tester.tap(find.text('TR'));
    await tester.pumpAndSettle();
    expect(find.text('Sonuçlar'), findsOneWidget);
  });

  testWidgets('Monte Carlo numbers that do not exist for the output quantity are marked', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1200, 2400));
    const e = Engine();
    Map<String, dynamic> project(double dof) => {
          'format': 'uncertainty-calculations/project',
          'version': 1,
          'metadata': {
            'id': 't',
            'title': {'en': 't', 'tr': 't'},
          },
          'model': {
            'output': {'name': 'Y', 'expression': 'X'},
            'inputs': [
              {
                'name': 'X',
                'distribution': {'type': 't', 'mean': 10.0, 'scale': 1.0, 'dof': dof},
              },
            ],
            'correlations': [],
          },
          'analysis': {
            'gum': <String, dynamic>{},
            'mcm': {'trials': 20000, 'seed': 1},
          },
        };
    Future<void> show(Map<String, dynamic> r) async {
      await tester.pumpWidget(MaterialApp(home: Scaffold(body: ResultsView(response: r, stale: false, strings: const S('en')))));
      await tester.pumpAndSettle();
    }

    const mark = 'does not converge and is not to be reported';
    // Neither an expectation nor a finite variance (ν = 0.5): the estimate, the standard uncertainty and the
    // half-width about the estimate are marked, and the median is given.
    final none = e.evaluateSync(project(0.5), const EvaluateOptions());
    expect(none['results']['mcm']['estimate_exists'], isFalse);
    expect(none['results']['mcm']['standard_uncertainty_exists'], isFalse);
    await show(none);
    expect(find.textContaining(mark, skipOffstage: false), findsNWidgets(3));
    expect(find.text('Median', skipOffstage: false), findsOneWidget);
    // The tolerance of the comparison is then formed from u_c(y), and the row says so.
    expect(none['results']['validation']['tolerance_from'], 'gum');
    expect(find.textContaining('(formed from u_c(y))', skipOffstage: false), findsOneWidget);

    // An expectation without a finite variance (ν = 1.5): only the standard uncertainty is marked.
    final mean = e.evaluateSync(project(1.5), const EvaluateOptions());
    expect(mean['results']['mcm']['estimate_exists'], isTrue);
    expect(mean['results']['mcm']['standard_uncertainty_exists'], isFalse);
    await show(mean);
    expect(find.textContaining(mark, skipOffstage: false), findsOneWidget);
    expect(find.text('Median', skipOffstage: false), findsNothing);

    // Both exist (ν = 5): nothing is marked, and the tolerance is formed from the Monte Carlo standard uncertainty.
    final both = e.evaluateSync(project(5), const EvaluateOptions());
    expect(both['results']['mcm']['estimate_exists'], isTrue);
    expect(both['results']['mcm']['standard_uncertainty_exists'], isTrue);
    expect(both['results']['validation']['tolerance_from'], 'mcm');
    await show(both);
    expect(find.textContaining(mark, skipOffstage: false), findsNothing);
    expect(find.textContaining('(formed from u_c(y))', skipOffstage: false), findsNothing);

    // A standard deviation that exists but that the trials do not determine (1/X with a denominator whose
    // distribution reaches zero): its row says so, and the tolerance is formed from u_c(y).
    final reciprocal = project(5);
    reciprocal['model'] = {
      'output': {'name': 'Y', 'expression': '1/X'},
      'inputs': [
        {
          'name': 'X',
          'distribution': {'type': 'normal', 'mean': 0.3, 'sd': 0.1},
        },
      ],
      'correlations': [],
    };
    (reciprocal['analysis'] as Map)['mcm'] = {'trials': 1000000, 'seed': 1};
    final imprecise = e.evaluateSync(reciprocal, const EvaluateOptions());
    expect([for (final w in imprecise['results']['mcm']['warnings'] as List) w['code']], ['imprecise_standard_uncertainty']);
    expect(imprecise['results']['mcm']['standard_uncertainty_exists'], isTrue);
    // Several warnings of one method are shown together (the result of the GUM uncertainty framework carries three).
    expect((imprecise['warnings'] as List).length, 3);
    await show(imprecise);
    expect(find.textContaining('• ', skipOffstage: false), findsNWidgets(4));
    expect(find.textContaining('not determined by the trials', skipOffstage: false), findsOneWidget);
    expect(find.textContaining(mark, skipOffstage: false), findsNothing);
    expect(find.textContaining('(formed from u_c(y))', skipOffstage: false), findsOneWidget);
  });

  testWidgets('a Monte-Carlo-only project keeps the GUM switched off', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1200, 900));
    final state = AppState('en');
    await tester.pumpWidget(UncertaintyApp(state: state));
    await showLibrary(tester);
    await searchLibrary(tester, 'nist-tn1900-e11');
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Microwave step attenuator, U-shaped inputs (NIST TN 1900 E11)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Microwave step attenuator, U-shaped inputs (NIST TN 1900 E11)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Settings'));
    await tester.pumpAndSettle();
    final gumSwitch = find.widgetWithText(SwitchListTile, 'Evaluate with the GUM framework');
    expect(tester.widget<SwitchListTile>(gumSwitch).value, isFalse);
    expect(find.text('Coverage factor k'), findsNothing);

    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.textContaining('30.04'), attempts: 600);
    expect(find.textContaining('30.04'), findsWidgets);
    expect(find.text('Monte Carlo method (JCGM 101)'), findsOneWidget);
    expect(find.text('GUM uncertainty framework (JCGM 100)'), findsNothing);
  });

  test('proficiency results are read from pasted lines', () {
    final (rows, bad) = parseResults('L04\t0,013\t0,003\t2\tAMA\nL17 <0.015\nL23;0.0135;0.00108;1.732\n\nL08 0.044');
    expect(bad, isNull);
    expect(rows!.length, 4);
    expect(rows[0], {'lab': 'L04', 'value': 0.013, 'expanded': 0.003, 'k': 2.0, 'method': 'AMA'});
    expect(rows[1], {'lab': 'L17', 'less_than': 0.015});
    expect(rows[2]['k'], 1.732);
    expect(rows[3], {'lab': 'L08', 'value': 0.044});
    expect(parseResults('L01 abc').$2, 1);
    expect(resultsToText(rows, 'en').split('\n').first, 'L04\t0.013\t0.003\t2\tAMA');
  });

  testWidgets('a proficiency test round shows the scores of ISO 13528 E.4', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'iso13528-e4');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('Mercury in animal feed'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('pt-results')), findsOneWidget);
    expect(find.textContaining('L17\t<0.015'), findsOneWidget);

    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.text('Performance statistics'));
    expect(find.text('-4.70'), findsWidgets); // z of L04 and L05, Table E.7
    expect(find.text('-7.10'), findsOneWidget); // ζ of L04
    final list = find.ancestor(of: find.text('Performance statistics'), matching: find.byType(Scrollable)).first;
    await tester.scrollUntilVisible(find.text('z scores (±2 warning, ±3 action)'), 400, scrollable: list);
    expect(find.byType(ZScoreChart), findsOneWidget);
  });

  test('calibration points are read from pasted lines', () {
    final (rows, bad) = parseNamedRows('M1\t4,5\t0,045\t0,1969\t0,003938\n18.75 0.1875 0.7874 0.015748\n', const ['x', 'u_x', 'y', 'u_y'], 'M');
    expect(bad, isNull);
    expect(rows![0], {'name': 'M1', 'x': 4.5, 'u_x': 0.045, 'y': 0.1969, 'u_y': 0.003938});
    expect(rows[1]['name'], 'M2');
    expect(parseNamedRows('S1 0.2', const ['y', 'u_y'], 'S').$2, 1);
    expect(namedRowsToText(rows, const ['x', 'u_x', 'y', 'u_y'], 'tr').split('\n').first, 'M1\t4,5\t0,045\t0,1969\t0,003938');
  });

  testWidgets('a calibration in both variables reproduces ISO 6143 Example 1', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'iso6143-b1');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('NO in N₂ by UV absorption'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('cal-points')), findsOneWidget);
    expect(find.textContaining('M2\t18.75\t0.1875'), findsOneWidget);

    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.text('Contents of the mixtures'));
    expect(find.text('14.409 µmol/mol'), findsOneWidget); // Table B.6
    expect(find.text('0.35599 µmol/mol'), findsOneWidget);
    expect(find.textContaining('Γ ≤ 2'), findsOneWidget);
    final list = find.ancestor(of: find.text('Contents of the mixtures'), matching: find.byType(Scrollable)).first;
    await tester.scrollUntilVisible(find.text('Weighted deviations (x and y) with the limits ±2'), 400, scrollable: list);
    expect(find.byType(ZScoreChart), findsOneWidget);
  });

  test('measured values for a conformity assessment are read from pasted lines', () {
    final (rows, bad) = parseMeasured('car A 105\ncar B\t108,5\t2,2\n\nS3;1.5;0.1');
    expect(bad, isNull);
    expect(rows, [
      {'name': 'car A', 'value': 105.0},
      {'name': 'car B', 'value': 108.5, 'u': 2.2},
      {'name': 'S3', 'value': 1.5, 'u': 0.1},
    ]);
    expect(parseMeasured('only-a-name').$2, 1);
  });

  testWidgets('global risks of JCGM 106 9.5.3 in the results', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'jcgm106-9.5-precision');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('Precision resistors'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('cf-rule')), findsOneWidget);
    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.text('Global risks'));
    expect(find.text('0.99 %'), findsOneWidget); // R_C, JCGM 106: 1 %
    expect(find.text('6.9 %'), findsOneWidget); // R_P: 7 %
    expect(find.text('guarded acceptance'), findsOneWidget);
  });

  test('results and exclusions of a precision experiment are read from pasted lines', () {
    final (cells, bad) = parseCells('L1 1,02 1,05\nLab 2\t0.98\t1.00\n\nL3;1.07;-;1.04');
    expect(bad, isNull);
    expect(cells!.map((e) => e.key).toList(), ['L1', 'Lab 2', 'L3']);
    expect(cells[0].value, [1.02, 1.05]);
    expect(cells[2].value, [1.07, 1.04]);
    expect(parseCells('L1 1\nL1 2').$2, 2);
    expect(parseCells('L1 x').$2, 1);
    final (ex, bad2) = parseExclusions('1\n6; 5\n2; 3; 1; wrong sample; relabelled');
    expect(bad2, isNull);
    expect(ex, [
      {'laboratory': '1'},
      {'laboratory': '6', 'level': '5'},
      {'laboratory': '2', 'level': '3', 'result': 1, 'reason': 'wrong sample; relabelled'},
    ]);
    expect(parseExclusions('1; 2; zero').$2, 1);
    expect(exclusionsToText(ex!, 'en'), '1\n6; 5\n2; 3; 1; wrong sample; relabelled');
  });

  testWidgets('the creosote oil experiment of ISO 5725-2 C.3 flags laboratory 1', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'iso5725-2-c3-creosote-oil');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('outlying laboratory and precision relationships'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('pe-cells-0')), findsOneWidget);
    final editor = find.descendant(of: find.byType(PrecisionEditor), matching: find.byType(Scrollable)).first;
    await tester.scrollUntilVisible(find.byKey(const Key('pe-exclude')), 400, scrollable: editor);
    expect(find.byKey(const Key('pe-exclude')), findsOneWidget);
    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.text('Stragglers and outliers (all results)'));
    expect(find.text('outlier **'), findsNWidgets(2)); // Grubbs, laboratory 1 at levels 3 and 4
    expect(find.text('0.3368 %'), findsOneWidget); // s_r at level 4, Table C.18: 0.337
  });

  testWidgets('a model with several outputs (JCGM 102 9.4) shows its correlation matrix', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'jcgm102-9.4-resistance-reactance-alternative');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('t covariance'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Model'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('mv-implicit')), findsOneWidget);
    expect(find.textContaining('Indication values: V, I, phi'), findsOneWidget);
    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.text('GUM uncertainty framework (JCGM 102)'));
    expect(find.text('0.130 Ω'), findsWidgets); // u(R), Table 11, Alt. GUF
    expect(find.text('-0.588'), findsWidgets); // r(R, X)
  });

  testWidgets('the zinc control chart of Nordtest TR 569 Table 1', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'tr569-table1-zinc');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('Zinc in water: X-chart'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('qc-data')), findsOneWidget);
    expect(find.byKey(const Key('qc-basis')), findsOneWidget);
    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.byKey(const Key('control-chart')));
    expect(find.text('60 control values: 57 within the warning limits, 3 between warning and action limits (in control), 0 out of control.'), findsOneWidget);
    expect(find.text('65.474 µg/L'), findsWidgets); // upper warning limit
  });

  testWidgets('degrees of equivalence of the 60Co comparison by procedure', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'nicob-co60');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('in 19 laboratories'));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.text('Consensus value (DerSimonian–Laird)'), attempts: 1200);
    final list = find.descendant(of: find.byKey(const Key('results-list')), matching: find.byType(Scrollable)).first;
    await tester.scrollUntilVisible(find.byKey(const Key('cs-bilateral-by-procedure')), 400, scrollable: list);
    final text = tester.widget<Text>(find.byKey(const Key('cs-bilateral-by-procedure'))).data!;
    expect(text, contains('DerSimonian–Laird 9/171'));
    expect(text, contains('Linear Pool 0/171'));
    expect(find.text('Degrees of equivalence by procedure'), findsOneWidget);
  });

  testWidgets('lead in soil by the duplicate method of Eurachem UfS Example A2', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'ufs-a2');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('Lead in contaminated top soil'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('sp-data')), findsOneWidget);
    expect(find.byKey(const Key('sp-method')), findsOneWidget);
    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.text('Uncertainty from sampling'));
    expect(find.text('136.6 mg/kg'), findsOneWidget); // s_meas, Figure A2.2
    expect(find.text('2.621'), findsOneWidget); // F_U, measurement
  });

  testWidgets('the error function of EURAMET cg-18 H4 with s_m = 0.05 mg', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'cg18-h4-400g-error-function-sm-0.05');
    await tester.pumpAndSettle();
    await tester.tap(find.textContaining('error approximation function with s_m = 0.05 mg'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('ef-data')), findsOneWidget);
    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.byKey(const Key('ef-chi')));
    expect(find.text('0.00083839'), findsOneWidget); // a₁, H4.4
    expect(find.textContaining('χ² test passed (C2.2-2a): χ² = 7.32, ν = 8'), findsOneWidget);
  });

  testWidgets('top-down forms show and edit the raw data', (tester) async {
    await tester.binding.setSurfaceSize(const Size(1400, 1000));
    await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
    await showLibrary(tester);
    await searchLibrary(tester, 'nordtest-8-bod-pt');
    await tester.pumpAndSettle();
    await tester.tap(find.text('BOD in wastewater: control chart and proficiency tests'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Data'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('s_R (%)').first, 300, scrollable: find.byType(Scrollable).last);
    expect(find.text('s_R (%)'), findsNWidgets(3)); // one per proficiency-test round
    expect(find.text('proficiency tests'), findsOneWidget);

    await tester.tap(find.byKey(const Key('run')));
    await pumpUntilFound(tester, find.textContaining('U = 10 % (k = 2.00)'));
    expect(find.textContaining('U = 10 % (k = 2.00)'), findsOneWidget);
  });

  group('guide', () {
    List<Map<String, dynamic>> library() => [
      for (final i in jsonDecode(File('assets/library.json').readAsStringSync()) as List) ((i as Map)['project'] as Map).cast<String, dynamic>(),
    ];
    String idOf(Map<String, dynamic> p) => (p['metadata'] as Map)['id'] as String;

    test('every library example has a lesson', () {
      final lessons = parseLessons(File('assets/guide/lessons.json').readAsStringSync());
      for (final p in library()) {
        expect(lessons.forId(idOf(p)), isNotNull, reason: idOf(p));
      }
      for (final l in lessons.items) {
        expect([1, 2, 3], contains(l.level), reason: l.prefix);
        expect(l.inLang('en'), isNotEmpty);
        expect(l.inLang('tr'), isNotEmpty);
      }
    });

    test("the beginner's guide under docs/ is what the tool writes", () {
      // docs/guide/beginner/ is written from the library and the guide of the application; after a change of
      // either: dart run tool/write_learning_docs.dart (from the app directory).
      for (final e in learningDocs().entries) {
        final file = File('../docs/guide/beginner/${e.key}');
        expect(file.existsSync() ? readText(file.path) : null, e.value, reason: e.key);
      }
    });

    test('links of the guide point to existing chapters, anchors and examples', () {
      final ids = {for (final p in library()) idOf(p)};
      Set<String> anchors(String text) => {for (final m in RegExp(r'\{#([\w-]+)\}').allMatches(text)) m.group(1)!};
      for (final lang in ['en', 'tr']) {
        for (final ch in guideChapters) {
          final text = File('assets/guide/$lang/$ch.md').readAsStringSync();
          expect(text.startsWith('# '), isTrue, reason: '$lang/$ch');
          expect(
            anchors(text),
            anchors(File('assets/guide/${lang == 'en' ? 'tr' : 'en'}/$ch.md').readAsStringSync()),
            reason: 'anchors of $ch differ between languages',
          );
          for (final m in RegExp(r'\]\(([^)\s]+)\)').allMatches(text)) {
            final target = m.group(1)!;
            if (target.startsWith('http')) continue;
            if (target.startsWith('example:')) {
              expect(ids, contains(target.substring(8)), reason: '$lang/$ch → $target');
              continue;
            }
            final parts = target.split('#');
            if (parts.first == examplesChapter) continue;
            expect(guideChapters, contains(parts.first), reason: '$lang/$ch → $target');
            if (parts.length > 1) {
              expect(anchors(File('assets/guide/$lang/${parts.first}.md').readAsStringSync()), contains(parts[1]), reason: '$lang/$ch → $target');
            }
          }
        }
      }
    });

    test('every project of the library can be explained in both languages', () {
      for (final p in library()) {
        for (final lang in ['en', 'tr']) {
          final md = explainProject(p, lang);
          expect(md, isNotEmpty, reason: idOf(p));
          expect(md.replaceAll('null detector', '').contains('null'), isFalse, reason: '${idOf(p)} $lang');
        }
      }
      // The certificate of the 10 kg weight: u = U/k.
      final weight = library().firstWhere((p) => idOf(p) == 'ea402-s2-weight-10kg');
      expect(explainProject(weight, 'en'), contains('u = U/k = 45/2 = 22.5 mg'));
      expect(explainProject(weight, 'tr'), contains('u = U/k = 45/2 = 22,5 mg'));
    });

    testWidgets('the guide opens from the home screen and moves between chapters', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1200, 900));
      await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
      await pumpUntilFound(tester, find.byKey(const Key('open-guide')));
      await tester.tap(find.byKey(const Key('open-guide')));
      await pumpUntilFound(tester, find.text('1. Start here'));
      expect(find.text('1. Start here'), findsWidgets);
      await tester.ensureVisible(find.byKey(const Key('guide-next')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('guide-next')));
      await tester.pumpAndSettle();
      expect(find.text('2. What is measurement uncertainty?'), findsWidgets);
      await tester.enterText(find.byKey(const Key('guide-search')), 'Welch');
      await tester.pumpAndSettle();
      expect(find.widgetWithText(ListTile, '3. The key words in plain language'), findsOneWidget);
      expect(find.widgetWithText(ListTile, '1. Start here'), findsNothing);
    });

    testWidgets('a library example explains itself step by step', (tester) async {
      await tester.binding.setSurfaceSize(const Size(1200, 900));
      await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
      await showLibrary(tester);
      await searchLibrary(tester, 'ea402-s2-weight-10kg');
      await tester.pumpAndSettle();
      await tester.tap(find.text('Calibration of a 10 kg weight'));
      await pumpUntilFound(tester, find.byKey(const Key('learn-lesson')));
      expect(find.text('Calibrating a weight'), findsOneWidget);
      expect(find.textContaining('u = U/k = 45/2 = 22.5 mg'), findsOneWidget);
    });
  });

  // The layout of a telephone held upright (narrower than 600 logical pixels). A widget that does not fit fails
  // these tests, because the test environment reports every overflow as an error.
  group('narrow screen', () {
    void usePhone(WidgetTester tester) => useScreen(tester, const Size(412, 892));

    testWidgets('start page, example library and calculation on a telephone', (tester) async {
      await tester.binding.setSurfaceSize(null);
      usePhone(tester);
      await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
      await pumpUntilFound(tester, find.byKey(const Key('nav-examples')));

      // The start page: the guide, a project file and the kinds of project in three groups.
      expect(find.byKey(const Key('guide-banner')), findsOneWidget);
      expect(find.byKey(const Key('open-file')), findsOneWidget);
      expect(find.byKey(const Key('start-model')), findsOneWidget);
      expect(find.text('Uncertainty evaluation'), findsOneWidget);
      expect(find.byKey(const Key('open-guide')), findsNothing); // the guide is in the bar at the bottom
      final start = find.byType(Scrollable).first;
      await tester.scrollUntilVisible(find.byKey(const Key('start-consensus')), 300, scrollable: start);
      expect(find.text('Comparisons and quality control'), findsOneWidget);

      // The example library is a page of its own.
      await tester.tap(find.byKey(const Key('nav-examples')));
      await pumpUntilFound(tester, find.textContaining('Example library (284'));
      expect(find.text('Chemistry'), findsOneWidget);
      expect(find.text('143'), findsOneWidget);
      await tester.enterText(find.byKey(const Key('search')), 'quam-a1-cadmium-standard-volume');
      await tester.pumpAndSettle();
      await tester.tap(find.text('Cadmium standard with the volume sub-model'));
      await tester.pumpAndSettle();

      // The project: the calculation is started from the bar at the bottom, not from a floating button.
      expect(find.byType(FloatingActionButton), findsNothing);
      for (final tab in ['Model', 'Settings', 'JSON']) {
        await tester.tap(find.text(tab));
        await tester.pumpAndSettle();
      }
      await tester.tap(find.byKey(const Key('run')));
      await pumpUntilFound(tester, find.textContaining('c_Cd = (1002.7 ± 1.7) mg/L'));
      expect(find.textContaining('c_Cd = (1002.7 ± 1.7) mg/L'), findsOneWidget);

      // A table of two columns is a list of names and values; the budget, too wide for the screen, one card per
      // input quantity. Nothing is scrolled sideways.
      final list = find.descendant(of: find.byKey(const Key('results-list')), matching: find.byType(Scrollable)).first;
      // After the reported result comes the warning that the Monte Carlo method does not validate the GUM interval
      // of this example at two digits, then the table of the result.
      await tester.scrollUntilVisible(find.byKey(const Key('warning')), 100, scrollable: list);
      expect(find.textContaining('does not validate the coverage interval'), findsOneWidget);
      await tester.scrollUntilVisible(find.text('Expanded uncertainty'), 100, scrollable: list);
      expect(find.text('Expanded uncertainty'), findsOneWidget);
      await tester.scrollUntilVisible(find.text('Uncertainty budget'), 300, scrollable: list);
      await tester.drag(list, const Offset(0, -500));
      await tester.pumpAndSettle();
      expect(find.byType(DataTable), findsNothing);
      expect(find.text('Contribution [mg/L]'), findsWidgets);
      for (var i = 0; i < 12; i++) {
        await tester.drag(list, const Offset(0, -700));
        await tester.pumpAndSettle();
      }
      expect(find.text('Comparison with reference values'), findsOneWidget);

      // The language is in the menu.
      await tester.tap(find.byType(PopupMenuButton<String>));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('menu-language')));
      await tester.pumpAndSettle();
      expect(find.text('Sonuçlar'), findsOneWidget);
      expect(find.text('Hesapla'), findsOneWidget);
    });

    testWidgets('the guide on a telephone', (tester) async {
      await tester.binding.setSurfaceSize(null);
      usePhone(tester);
      await tester.pumpWidget(UncertaintyApp(state: AppState('tr')));
      await pumpUntilFound(tester, find.byKey(const Key('nav-guide')));
      expect(find.text('Ana sayfa'), findsOneWidget);
      await tester.tap(find.byKey(const Key('nav-guide')));
      await pumpUntilFound(tester, find.textContaining('1. '));
      // Every chapter is laid out in full, tables included, and none overflows.
      final next = find.byKey(const Key('guide-next'));
      var chapters = 1;
      while (next.evaluate().isNotEmpty && chapters < 40) {
        await tester.ensureVisible(next);
        await tester.pumpAndSettle();
        await tester.tap(next);
        await tester.pumpAndSettle();
        chapters++;
      }
      expect(chapters, greaterThan(5));
      expect(tester.takeException(), isNull);
    });
  });

  group('tablet', () {
    // The fonts of the development kit instead of the font of the test environment, whose letters are all as wide
    // as they are high: whether a table fits depends on the real width of its text. False if they are not found.
    Future<bool> useRealFonts() async {
      final root = Platform.environment['FLUTTER_ROOT'];
      final candidates = [
        '${File(Platform.resolvedExecutable).parent.parent.parent.path}/material_fonts',
        if (root != null) '$root/bin/cache/artifacts/material_fonts',
      ];
      for (final dir in candidates) {
        final files = [
          for (final name in const ['Regular', 'Medium', 'Bold', 'Italic']) File('$dir/Roboto-$name.ttf'),
        ];
        if (!files.every((f) => f.existsSync())) continue;
        final loader = FontLoader('Roboto');
        for (final f in files) {
          loader.addFont(Future.value(ByteData.sublistView(f.readAsBytesSync())));
        }
        await loader.load();
        return true;
      }
      return false;
    }

    // No table, chart or line of the page below [of] can be scrolled sideways: everything fits the screen.
    void expectNothingScrollsSideways(WidgetTester tester, Finder of) {
      final sideways = find.descendant(
        of: of,
        matching: find.byWidgetPredicate((w) => w is Scrollable && (w.axisDirection == AxisDirection.right || w.axisDirection == AxisDirection.left)),
      );
      for (final e in sideways.evaluate()) {
        final position = ((e as StatefulElement).state as ScrollableState).position;
        expect(position.maxScrollExtent, 0, reason: 'something is wider than the screen');
      }
    }

    // Opens the cadmium example from the library of the wide layout and calculates it.
    Future<Finder> calculateExample(WidgetTester tester) async {
      await pumpUntilFound(tester, find.textContaining('(284'));
      final page = find.byType(Scrollable).first;
      await tester.scrollUntilVisible(find.byKey(const Key('search')), 300, scrollable: page);
      await tester.enterText(find.byKey(const Key('search')), 'quam-a1-cadmium-standard-volume');
      await tester.pumpAndSettle();
      final example = find.textContaining('quam-a1-cadmium-standard-volume ·');
      await tester.scrollUntilVisible(example, 200, scrollable: page);
      await tester.tap(example);
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('run')));
      await pumpUntilFound(tester, find.textContaining('c_Cd = (1002'));
      return find.descendant(of: find.byKey(const Key('results-list')), matching: find.byType(Scrollable)).first;
    }

    testWidgets('a tablet held upright: the wide layout, and no table is cut', (tester) async {
      await tester.binding.setSurfaceSize(null);
      useScreen(tester, const Size(744, 1133));
      // Turkish: the longer texts.
      await tester.pumpWidget(UncertaintyApp(state: AppState('tr')));
      await pumpUntilFound(tester, find.byKey(const Key('open-guide')));
      expect(find.byKey(const Key('nav-examples')), findsNothing);
      // The text of the banner is wrapped inside the banner.
      final banner = tester.getRect(find.byKey(const Key('guide-banner')));
      final text = tester.getRect(find.textContaining('Kılavuz, ilk fikirden'));
      expect(text.right, lessThanOrEqualTo(banner.right));

      final list = await calculateExample(tester);
      // The budget is too wide for this screen: one card per input quantity, two side by side.
      await tester.scrollUntilVisible(find.text('Belirsizlik bütçesi'), 300, scrollable: list);
      for (var i = 0; i < 14; i++) {
        expectNothingScrollsSideways(tester, find.byKey(const Key('results-list')));
        await tester.drag(list, const Offset(0, -700));
        await tester.pumpAndSettle();
      }
      expect(find.text('Referans değerlerle karşılaştırma'), findsOneWidget);
    });

    testWidgets('a tablet held on its side: the budget fits as a table', (tester) async {
      await tester.binding.setSurfaceSize(null);
      useScreen(tester, const Size(1024, 768));
      if (!await useRealFonts()) {
        markTestSkipped('the fonts of the development kit were not found');
        return;
      }
      await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
      await pumpUntilFound(tester, find.byKey(const Key('open-guide')));
      final list = await calculateExample(tester);
      // The budget with all its columns, with less space between them than in a wider window.
      await tester.scrollUntilVisible(find.text('Contribution [mg/L]'), 100, scrollable: list);
      expect(find.text('Contribution [mg/L]'), findsOneWidget);
      expect(find.ancestor(of: find.text('Contribution [mg/L]'), matching: find.byType(DataTable)), findsOneWidget);
      for (var i = 0; i < 14; i++) {
        expectNothingScrollsSideways(tester, find.byKey(const Key('results-list')));
        await tester.drag(list, const Offset(0, -500));
        await tester.pumpAndSettle();
      }
    });

    testWidgets('a small tablet held upright uses the layout for telephones', (tester) async {
      await tester.binding.setSurfaceSize(null);
      useScreen(tester, const Size(600, 960));
      await tester.pumpWidget(UncertaintyApp(state: AppState('tr')));
      await pumpUntilFound(tester, find.byKey(const Key('nav-examples')));
      expect(find.byKey(const Key('open-guide')), findsNothing);
      expect(find.byKey(const Key('start-model')), findsOneWidget);
    });

    testWidgets('the guide on a tablet and in a window: no table is cut', (tester) async {
      await tester.binding.setSurfaceSize(null);
      for (final size in const [Size(744, 1133), Size(1280, 800)]) {
        useScreen(tester, size);
        await tester.pumpWidget(UncertaintyApp(key: ValueKey(size), state: AppState('tr')));
        await pumpUntilFound(tester, find.byKey(const Key('open-guide')));
        await tester.tap(find.byKey(const Key('open-guide')));
        await pumpUntilFound(tester, find.textContaining('1. '));
        final next = find.byKey(const Key('guide-next'));
        var chapters = 1;
        while (chapters < 40) {
          expectNothingScrollsSideways(tester, find.byType(MarkdownView));
          if (next.evaluate().isEmpty) break;
          await tester.ensureVisible(next);
          await tester.pumpAndSettle();
          await tester.tap(next);
          await tester.pumpAndSettle();
          chapters++;
        }
        expect(chapters, greaterThan(5));
        expect(tester.takeException(), isNull);
      }
    });
  });

  // Android and iOS have no save dialog: Save keeps a project in the documents folder of the application, which no
  // file dialog of the system reaches. The list of saved projects is the way back to it.
  group('saved projects on a telephone or tablet', () {
    late Directory root;
    late Directory documents;
    late PathProviderPlatform folders;
    late FileSelectorPlatform dialog;
    final sheet = TestShareSheet();

    // The plugin keeps the first share sheet it is given.
    setUpAll(() => SharePlatform.instance = sheet);

    setUp(() {
      root = Directory.systemTemp.createTempSync('kapsam-test');
      documents = Directory('${root.path}/documents')..createSync();
      Directory('${root.path}/tmp').createSync();
      folders = PathProviderPlatform.instance;
      dialog = FileSelectorPlatform.instance;
      PathProviderPlatform.instance = TestFolders(root.path);
      mobileOverride = true;
      sheet.shared.clear();
    });

    tearDown(() {
      mobileOverride = null;
      PathProviderPlatform.instance = folders;
      FileSelectorPlatform.instance = dialog;
      root.deleteSync(recursive: true);
    });

    File saved(String name) => File('${documents.path}/$name');
    List<String> savedNames() => [for (final f in documents.listSync()) f.uri.pathSegments.last]..sort();
    Finder titleField() => find.descendant(of: find.widgetWithText(Labeled, 'Title (English)'), matching: find.byType(TextFormField));

    // The arrow of the bar at the top, in either language.
    Future<void> back(WidgetTester tester) async {
      await tester.tap(find.byType(BackButton));
      await tester.pumpAndSettle();
    }

    // Saves the open project, waits for the message that names the file [name] and lets the message leave again.
    Future<void> save(WidgetTester tester, String name, {String tooltip = 'Save'}) async {
      await tester.tap(find.byTooltip(tooltip));
      await pumpUntilFound(tester, find.textContaining(': $name'));
      expect(find.textContaining(': $name'), findsOneWidget);
      await tester.pump(const Duration(seconds: 5));
      await tester.pumpAndSettle();
    }

    testWidgets('a project saved with Save is listed, opens again with its content, is shared and deleted', (tester) async {
      await tester.binding.setSurfaceSize(null);
      useScreen(tester, const Size(412, 892));
      await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
      await pumpUntilFound(tester, find.byKey(const Key('saved-projects')));

      // Nothing is saved yet.
      await tester.tap(find.byKey(const Key('saved-projects')));
      await pumpUntilFound(tester, find.byKey(const Key('saved-empty')));
      await back(tester);

      // A new project with a title of its own is saved. A new project has no identifier: its file is project.json.
      await tester.tap(find.byKey(const Key('start-model')));
      await tester.pumpAndSettle();
      await tester.enterText(titleField(), 'Pipette 10 mL');
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Save'));
      await pumpUntilFound(tester, find.textContaining('project.json'));
      expect(find.textContaining('Saved projects'), findsOneWidget); // the message says where the project is
      expect(find.textContaining(documents.path), findsNothing); // and not a path that no file manager shows
      expect(saved('project.json').readAsStringSync(), contains('Pipette 10 mL'));
      await tester.pump(const Duration(seconds: 5));
      await tester.pumpAndSettle();
      await back(tester);

      // A second new project does not replace the first, and Save pressed twice in a row writes one file.
      await tester.tap(find.byKey(const Key('start-model')));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Save'));
      await save(tester, 'project-2.json');
      expect(savedNames(), ['project-2.json', 'project.json']);
      expect(saved('project.json').readAsStringSync(), contains('Pipette 10 mL'));
      expect(saved('project-2.json').readAsStringSync(), contains('New measurement'));
      // Saving it again writes to its own file.
      await tester.enterText(titleField(), 'Flask 100 mL');
      await tester.pumpAndSettle();
      await save(tester, 'project-2.json');
      expect(savedNames(), ['project-2.json', 'project.json']);
      expect(saved('project-2.json').readAsStringSync(), contains('Flask 100 mL'));
      await back(tester);

      // Both are in the list, with their titles and the names of their files.
      await tester.tap(find.byKey(const Key('saved-projects')));
      await pumpUntilFound(tester, find.byKey(const Key('saved-project.json')));
      expect(find.byKey(const Key('saved-empty')), findsNothing);
      expect(find.text('Pipette 10 mL'), findsOneWidget);
      expect(find.text('Flask 100 mL'), findsOneWidget);
      expect(find.textContaining('project-2.json'), findsOneWidget);

      // The first opens with its content; Save writes to the file it came from, and the list follows.
      await tester.tap(find.text('Pipette 10 mL'));
      await pumpUntilFound(tester, find.byKey(const Key('run')));
      expect(find.widgetWithText(TextFormField, 'Pipette 10 mL'), findsOneWidget);
      await tester.enterText(titleField(), 'Pipette 5 mL');
      await tester.pumpAndSettle();
      await save(tester, 'project.json');
      expect(savedNames(), ['project-2.json', 'project.json']);
      expect(saved('project.json').readAsStringSync(), contains('Pipette 5 mL'));
      await back(tester);
      await pumpUntil(tester, () => find.text('Pipette 10 mL').evaluate().isEmpty); // the folder is read again
      expect(find.text('Pipette 5 mL'), findsOneWidget);
      expect(find.text('Flask 100 mL'), findsOneWidget);

      // Share hands the file to the share sheet.
      await tester.tap(find.byKey(const Key('saved-menu-project.json')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('saved-share')));
      await pumpUntil(tester, () => sheet.shared.isNotEmpty);
      final file = sheet.shared.single.files!.single;
      expect(file.path, endsWith('project.json'));
      expect(File(file.path).readAsStringSync(), saved('project.json').readAsStringSync());

      // Delete asks first; the other project stays.
      await tester.tap(find.byKey(const Key('saved-menu-project-2.json')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('saved-delete')));
      await tester.pumpAndSettle();
      expect(saved('project-2.json').existsSync(), isTrue);
      await tester.tap(find.byKey(const Key('saved-delete-confirm')));
      await pumpUntil(tester, () => find.byKey(const Key('saved-project-2.json')).evaluate().isEmpty);
      expect(savedNames(), ['project.json']);
      expect(find.byKey(const Key('saved-project.json')), findsOneWidget);
      expect(tester.takeException(), isNull);
    });

    testWidgets('a library example saved twice gives two files; the list in Turkish', (tester) async {
      await tester.binding.setSurfaceSize(null);
      useScreen(tester, const Size(412, 892));
      await tester.pumpWidget(UncertaintyApp(state: AppState('tr')));
      await pumpUntilFound(tester, find.byKey(const Key('nav-examples')));
      for (final name in ['ea402-s2-weight-10kg.json', 'ea402-s2-weight-10kg-2.json']) {
        await tester.tap(find.byKey(const Key('nav-examples')));
        await pumpUntilFound(tester, find.textContaining('Örnek kütüphanesi (284'));
        await tester.enterText(find.byKey(const Key('search')), 'ea402-s2-weight-10kg');
        await tester.pumpAndSettle();
        await tester.tap(find.text("10 kg'lık bir ağırlığın kalibrasyonu"));
        await tester.pumpAndSettle();
        await save(tester, name, tooltip: 'Kaydet');
        await back(tester);
      }
      expect(savedNames(), ['ea402-s2-weight-10kg-2.json', 'ea402-s2-weight-10kg.json']);
      await tester.tap(find.byKey(const Key('nav-start')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('saved-projects')));
      await pumpUntilFound(tester, find.byKey(const Key('saved-ea402-s2-weight-10kg.json')));
      expect(find.text('Kayıtlı projeler'), findsOneWidget);
      expect(find.text("10 kg'lık bir ağırlığın kalibrasyonu"), findsNWidgets(2));
      expect(tester.takeException(), isNull);
    });

    testWidgets('a tablet lists the projects of the folder; a file that is no project is named and can be deleted', (tester) async {
      await tester.binding.setSurfaceSize(null);
      useScreen(tester, const Size(1024, 768));
      // Files that an earlier version left in the folder: a project, and a file that cannot be read as one.
      final project = const Engine().template('calibration');
      (project['metadata'] as Map)['title'] = {'en': 'Thermometer T-17'};
      saved('thermometer.json').writeAsStringSync(jsonEncode(project));
      saved('broken.json').writeAsStringSync('{ not a project');
      saved('notes.txt').writeAsStringSync('not listed');
      await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
      await pumpUntilFound(tester, find.byKey(const Key('open-guide'))); // the wide layout
      await tester.tap(find.byKey(const Key('saved-projects')));
      await pumpUntilFound(tester, find.byKey(const Key('saved-thermometer.json')));
      expect(find.text('Thermometer T-17'), findsOneWidget);
      expect(find.byKey(const Key('saved-broken.json')), findsOneWidget);
      expect(find.textContaining('notes.txt'), findsNothing);

      await tester.tap(find.byKey(const Key('saved-broken.json')));
      await pumpUntilFound(tester, find.textContaining('The file could not be read'));
      expect(find.byKey(const Key('run')), findsNothing);
      await tester.tap(find.byKey(const Key('saved-menu-broken.json')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('saved-delete')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const Key('saved-delete-confirm')));
      await pumpUntil(tester, () => find.byKey(const Key('saved-broken.json')).evaluate().isEmpty);
      expect(savedNames(), ['notes.txt', 'thermometer.json']);

      await tester.tap(find.text('Thermometer T-17'));
      await pumpUntilFound(tester, find.byKey(const Key('run')));
      await tester.tap(find.text('Data'));
      await tester.pumpAndSettle();
      expect(find.byKey(const Key('cal-points')), findsOneWidget);
      expect(tester.takeException(), isNull);
    });

    testWidgets('a file opened with the dialog of the system is saved in the application, not in the copy the dialog made', (tester) async {
      await tester.binding.setSurfaceSize(null);
      useScreen(tester, const Size(412, 892));
      // On Android and iOS the dialog returns a copy of the chosen file in a temporary folder of the application.
      final source = File('../library/chemistry/quam-a1-cadmium-standard.json').readAsStringSync();
      final copy = File('${root.path}/tmp/cadmium.json')..writeAsStringSync(source);
      FileSelectorPlatform.instance = TestFileDialog(copy.path);
      await tester.pumpWidget(UncertaintyApp(state: AppState('en')));
      await pumpUntilFound(tester, find.byKey(const Key('open-file')));
      await tester.tap(find.byKey(const Key('open-file')));
      await pumpUntilFound(tester, find.byKey(const Key('run')));
      await tester.enterText(titleField(), 'Cadmium, my laboratory');
      await tester.pumpAndSettle();
      await save(tester, 'quam-a1-cadmium-standard.json');
      expect(savedNames(), ['quam-a1-cadmium-standard.json']);
      expect(saved('quam-a1-cadmium-standard.json').readAsStringSync(), contains('Cadmium, my laboratory'));
      expect(copy.readAsStringSync(), source);
      expect(tester.takeException(), isNull);
    });

    testWidgets('a desktop has no list of saved projects: its projects are where its save dialog put them', (tester) async {
      mobileOverride = false;
      await tester.binding.setSurfaceSize(null);
      for (final size in const [Size(412, 892), Size(1200, 900)]) {
        useScreen(tester, size);
        await tester.pumpWidget(UncertaintyApp(key: ValueKey(size), state: AppState('en')));
        await pumpUntilFound(tester, find.byKey(const Key('guide-banner')));
        expect(find.byKey(const Key('saved-projects')), findsNothing);
      }
    });
  });
}

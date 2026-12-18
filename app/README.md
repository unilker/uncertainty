# KAPSAM — graphical interface / grafik arayüz

Flutter application (desktop and mobile) on top of the Rust engine. The
interface edits the JSON project file and sends it to the engine through a
small C interface (`ffi/`, functions `uc_evaluate`, `uc_validate`,
`uc_template`, `uc_version`); every calculation is done by the validated
Rust core, so the application, the command-line tool and the reports always
agree.

Features: the 284 validated library examples (search, open, recalculate);
new measurement models, top-down evaluations, proficiency test rounds
(ISO 13528), calibrations with uncertainties in both variables (ISO 6143),
interlaboratory precision experiments (ISO 5725-2), models with several
outputs (JCGM 102) and conformity assessments (JCGM 106, also attached to a model result); editing of inputs and
distributions, direct entry of raw validation data (control-chart series,
duplicate pairs, points of a precision model), bias, recovery and further
components; GUM, Monte Carlo and reporting settings; the complete JSON file
with validation; results with the reported statement, budget, variance
shares, Monte Carlo histogram with the GUM density, validation of the GUM
result and comparison with reference values; export of HTML and Markdown
reports; English and Turkish.

## Build

Requirements: Flutter (stable, ≥ 3.47), Rust (≥ 1.75).

| Platform | Status | Steps |
|---|---|---|
| Linux | built and tested | needs clang, cmake, ninja, GTK 3 development files; `flutter build linux --release` (the CMake build runs `cargo build --release -p uncertainty-ffi` and bundles `libuncertainty_ffi.so`) |
| Windows | built and tested by the *Package* workflow on `windows-latest` (all widget tests pass against `uncertainty_ffi.dll`; zip with the executable, the engine DLL and the library) | Visual Studio with the C++ desktop workload, Rust (MSVC); `flutter build windows --release` (the CMake build runs cargo and bundles `uncertainty_ffi.dll`) |
| Android | APK built and checked (engine for arm64-v8a, armeabi-v7a, x86_64) | Android SDK with NDK 28.2, Rust targets `aarch64-linux-android armv7-linux-androideabi x86_64-linux-android`; `flutter build apk --release` (the Gradle task `buildEngine` cross-compiles the engine with the NDK's clang and packages it as `jniLibs`) |
| macOS | built by the *Package* workflow on `macos-latest` (widget tests against `libuncertainty_ffi.dylib`; universal arm64/x86_64 app with the engine linked statically) | Xcode, Rust targets `aarch64-apple-darwin x86_64-apple-darwin`; `tool/build_engine_apple.sh macos`, then `flutter build macos --release` (`macos/Runner/Configs/Engine.xcconfig` links `target/apple/macos/libuncertainty_ffi.a` with `-force_load`) |
| iOS | unsigned device build by the *Package* workflow | Xcode, Rust targets `aarch64-apple-ios aarch64-apple-ios-sim x86_64-apple-ios`; `tool/build_engine_apple.sh ios`, then `flutter build ios` (`ios/Flutter/Engine.xcconfig` links the static library for the device or the simulator); signing needs an Apple developer account |

The *Package* workflow (`.github/workflows/package.yml`; release tags `v*`
or *Run workflow*) builds the Windows zip, the Linux bundle, the Android
APK, the macOS application and an unsigned iOS build and attaches them to the
run as artifacts. The macOS application is not notarised (open it with
right-click → Open the first time). The APK is signed with the release
key of the project when the repository has it as secrets, and with the debug
key of the build otherwise; only packages signed with the same key install
over one another
([docs/android-signing.md](../docs/android-signing.md)). The Windows build needs the
Microsoft Visual C++ runtime, which is present on most systems (otherwise
install the Visual C++ Redistributable).

```sh
cd app
flutter pub get
flutter test          # needs the engine in ../target/release (cargo build --release -p uncertainty-ffi)
flutter run -d linux
```

Command line: `kapsam [project.json] [--run] [--lang en|tr]` opens a
project (and calculates it).

The example library is bundled as `assets/library.json`; after changing
`../library`, run `dart run tool/bundle_library.dart` (the Rust test suite
fails while the bundle is out of date).

## Where projects are saved

On Windows, Linux and macOS *Save* asks for the place with the save dialog
of the system, and *Open project file* opens any `.json` file.

Android and iOS have no save dialog. There *Save* writes the project to the
documents folder of the application (Android: `app_flutter` in the internal
storage of the application; iOS: its `Documents` folder), which no file
manager and no file dialog of the system shows. On these platforms the home
screen therefore has *Saved projects*
(`lib/src/screens/saved_projects_screen.dart`, in both layouts): the `.json`
files of that folder with title, file name and date, the one saved last
first. A project opens from the list with its content, and *Save* then
writes to the file it came from; *Share* hands a copy to the share sheet of
the system and *Delete* removes the file after a question.

- A project saved for the first time gets a name that no saved project has:
  the identifier of the project, or `project` for a new project, which has
  none (`project.json`, `project-2.json`, …). *Save* so never replaces
  another project.
- *Open project file* receives a copy of the chosen file from the system, in
  a temporary folder of the application. A project opened in this way and
  saved is added to the saved projects; the copy and the chosen file are
  not written to.
- *Save as…* and the export of a report hand the file to the share sheet.
- The saved projects exist only inside the application: removing the
  application deletes them. Installing a later version over the present one
  keeps them, and they are listed there, including those saved by a version
  without the list.

The widget tests cover this (`test/widget_test.dart`, group *saved projects
on a telephone or tablet*) with a folder of the test in the place of the
documents folder; nothing was tried on a device.

## Appearance

One design on every platform: navy and red (`lib/src/theme.dart`). The layout
follows the width of the window, not the platform. Below 700 logical pixels
(`isCompact`: telephones, small tablets held upright) the layout for telephones
is used: a bar at the bottom of the home screen (Home, Examples, Guide), the
kinds of project in groups, the calculation started from a bar at the bottom of
a project, and the tables of the results as lists and cards instead of tables
scrolled sideways. Wider windows (desktop, tablets, a telephone held sideways)
keep the desktop layout; below 840 logical pixels (`mediumWidth`: tablets held
upright) a table of the results that does not fit is rearranged in the same
way. The widget tests cover these sizes (`test/widget_test.dart`, groups
*narrow screen* and *tablet*).

The logo is `assets/logo/logo.svg`. `node tools/logo/render_icons.js` (from the
repository root; needs playwright and ImageMagick) writes from it the logo of
the interface and the icons of Windows, macOS, iOS and Android, and the mark on
the launch screens of Android and iOS; change the logo there and run the script
instead of replacing single files.

---

Rust motoru üzerinde Flutter uygulaması (masaüstü ve mobil). Arayüz JSON proje
dosyasını düzenler ve küçük bir C arayüzüyle motora gönderir; tüm hesaplar
doğrulanmış Rust çekirdeğinde yapılır. Derleme adımları yukarıdaki tablodadır;
Linux sürümü derlenmiş ve test edilmiştir; Android APK'sı, Windows paketi, macOS uygulaması ve imzasız iOS
derlemesi *Package* iş akışıyla üretilir. iOS'un imzalanması ve dağıtımı Apple geliştirici hesabı gerektirir.
Android paketi, depo sırlarında tanımlıysa projenin sürüm anahtarıyla, değilse derlemenin hata ayıklama anahtarıyla
imzalanır; yalnızca aynı anahtarla imzalanan paketler birbirinin üzerine kurulur
([docs/android-signing.md](../docs/android-signing.md)).

Projelerin kaydedildiği yer: Windows, Linux ve macOS'ta *Kaydet* yeri sistemin kaydetme penceresiyle sorar. Android
ve iOS'ta böyle bir pencere yoktur; *Kaydet* projeyi uygulamanın belgeler klasörüne yazar ve bu klasörü hiçbir dosya
yöneticisi ya da sistem penceresi göstermez. Bu platformlarda ana ekranda bu yüzden *Kayıtlı projeler* bulunur
(iki düzende de): klasördeki `.json` dosyaları başlık, dosya adı ve tarihle, son kaydedilen en üstte listelenir;
bir proje listeden içeriğiyle açılır ve *Kaydet* geldiği dosyaya yazar; *Paylaş* bir kopyayı sistemin paylaşım
sayfasına verir, *Sil* dosyayı sorduktan sonra kaldırır. İlk kez kaydedilen bir proje, kayıtlı hiçbir projenin
taşımadığı bir ad alır (`project.json`, `project-2.json`, …); *Kaydet* böylece başka bir projenin üzerine yazmaz.
*Proje dosyası aç* ile açılan bir dosya kaydedildiğinde kayıtlı projelere eklenir. Kayıtlı projeler yalnızca
uygulamanın içindedir: uygulama kaldırılırsa silinirler; sonraki bir sürüm mevcut sürümün üzerine kurulursa
yerlerinde kalır ve listede görünürler. Bu davranış widget testleriyle denetlenmiştir, bir cihazda denenmemiştir.

Görünüm: her platformda aynı tasarım (lacivert ve kırmızı). Düzen platforma değil pencere genişliğine göre seçilir:
700 mantıksal pikselden dar ekranlarda (telefonlar, dik tutulan küçük tabletler) telefon düzeni kullanılır (ana
ekranda alt çubuk, gruplanmış proje türleri, projede altta *Hesapla* çubuğu, sonuç tablolarının liste ve kart
görünümü); daha geniş pencereler (masaüstü, tabletler) masaüstü düzenini korur ve 840 pikselin altında (dik tutulan
tabletler) ekrana sığmayan sonuç tabloları aynı biçimde yeniden düzenlenir. Logo tek kaynaktan (`assets/logo/logo.svg`) üretilir: depo kökünde
`node tools/logo/render_icons.js` arayüz logosunu, Windows, macOS, iOS ve Android simgelerini ve açılış
ekranlarındaki işareti yazar.

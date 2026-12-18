# Android: signing key and updates / İmza anahtarı ve güncelleme

## Türkçe

**Neden sabit bir anahtar?** Android, kurulu bir uygulamanın üzerine yeni bir sürümü yalnızca iki paket de aynı
anahtarla imzalanmışsa kurar. 0.1.2 ve önceki sürümlerde APK, derlemeyi yapan makinenin hata ayıklama (debug)
anahtarıyla imzalanıyordu. Bu anahtar `Package` iş akışının her çalışmasında yeniden üretildiği için hiçbir sürüm
bir öncekinin üzerine kurulamıyor, önce eski sürümün kaldırılması gerekiyordu. Android'de *Kaydet* projeleri
uygulamanın özel klasörüne yazar; uygulama kaldırılınca bu projeler de silinir.

**Kullanıcılar için.** Sabit anahtarla imzalanan ilk sürüm, imzası farklı olduğu için önceki sürümün üzerine
kurulamaz: önceki sürümün son bir kez kaldırılması gerekir. Uygulamayı kaldırmadan önce, saklamak istediğiniz
projeyi *Farklı kaydet…* ile uygulamanın dışına alın: dosya sistemin paylaşım ekranına verilir ve oradan
Dosyalar'a ya da Drive'a kaydedilebilir ya da gönderilebilir. Sonraki sürümler kurulu sürümün üzerine kurulur ve
kayıtlı projeler yerinde kalır.

**Anahtarın oluşturulması (depo sahibi, bir kez).** Anahtar dosyası (keystore) ve parolaları depoda bulunmaz;
depo sahibi oluşturur ve depo sırları olarak tanımlar.

1. Deponun dışındaki bir klasörde anahtar dosyasını oluşturun (`keytool` JDK ile gelir):

   ```sh
   keytool -genkeypair -v -keystore kapsam-release.jks -storetype PKCS12 -keyalg RSA -keysize 4096 -validity 10000 -alias kapsam
   ```

   `keytool` bir parola (en az altı karakter) ve sertifikaya yazılacak adları (ad, kurum, ülke kodu) sorar.
   Geçerlilik 10000 gündür (yaklaşık 27 yıl). PKCS12 türünde anahtarın parolası dosyanın parolasıyla aynıdır.
2. Dosyayı tek satırlık base64 metnine çevirin:

   ```sh
   base64 -w 0 kapsam-release.jks > kapsam-release.b64       # Linux
   base64 -i kapsam-release.jks -o kapsam-release.b64        # macOS
   ```

   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes('kapsam-release.jks')) | Set-Content kapsam-release.b64   # Windows
   ```

3. Depo ayarlarında *Settings → Secrets and variables → Actions → New repository secret* ile dört sırrı tanımlayın:

   | Sır | Değer |
   |---|---|
   | `ANDROID_KEYSTORE` | `kapsam-release.b64` dosyasının içeriği |
   | `ANDROID_KEYSTORE_PASSWORD` | anahtar dosyasının parolası |
   | `ANDROID_KEY_ALIAS` | anahtarın adı (alias; yukarıdaki komutta `kapsam`) |
   | `ANDROID_KEY_PASSWORD` | anahtarın parolası (PKCS12 için dosyanın parolasıyla aynı) |

4. `kapsam-release.b64` dosyasını silin. `kapsam-release.jks` dosyasını ve parolasını deponun dışında, güvenli ve
   yedekli bir yerde saklayın. GitHub bir sırrın değerini geri göstermez; anahtar kaybolursa yeni bir anahtar
   gerekir ve bütün kullanıcılar uygulamayı bir kez daha kaldırmak zorunda kalır. Dosyayı ve parolaları depoya
   eklemeyin, e-postayla göndermeyin.
5. `Package` iş akışını çalıştırın (*Actions → Package → Run workflow*). `android` işinin *Check the signature* adımı
   APK'nın sertifikasını yazar (`Signer #1 certificate SHA-256 digest`) ve bu sertifika anahtar dosyasındaki
   sertifika değilse iş başarısız olur. Aynı özet, iki nokta ile ayrılmış ve büyük harflerle, şu komutun `SHA256:`
   satırındadır:

   ```sh
   keytool -list -v -keystore kapsam-release.jks -alias kapsam
   ```

**Sürüm kodu.** Android, sürüm kodu kurulu olandan küçük olan bir paketi de kurmaz. Sürüm kodu,
`app/pubspec.yaml` dosyasının `version:` satırında `+` işaretinden sonraki derleme numarasıdır (0.1.2 sürümünde
`0.1.2+3`); şimdiye kadar olduğu gibi her sürümde artırılır.

**Sırlar tanımlı değilse.** Bir çatalda (fork) ya da sırlar tanımlanmadan önce iş akışı yine çalışır: APK,
çalıştırıcının hata ayıklama anahtarıyla imzalanır ve çalışmanın özetinde bir uyarı görünür. Böyle bir paket
yalnızca uygulamanın başka imzalı bir derlemesi kurulu olmayan cihaza kurulabilir. `ANDROID_KEYSTORE` tanımlı,
diğer üç sırdan biri eksikse derleme hata verir; paket sessizce hata ayıklama anahtarıyla imzalanmaz.

**Yerel derleme.** `flutter build apk --release` ayar yapılmadan makinenin hata ayıklama anahtarıyla imzalar.
Sürüm anahtarıyla imzalamak için `ANDROID_KEYSTORE_PATH` (anahtar dosyasının yolu), `ANDROID_KEYSTORE_PASSWORD`,
`ANDROID_KEY_ALIAS` ve `ANDROID_KEY_PASSWORD` ortam değişkenlerini tanımlayın ya da git'in izlemediği
`app/android/key.properties` dosyasını yazın (ortam değişkenleri önceliklidir; göreli bir `storeFile` yolu
`app/android/app` klasörüne göredir):

```properties
storeFile=/path/to/kapsam-release.jks
storePassword=…
keyAlias=kapsam
keyPassword=…
```

## English

**Why a fixed key?** Android installs a new version over an installed application only if both packages are signed
with the same key. Up to and including version 0.1.2 the APK was signed with the debug key of the build machine.
That key is generated anew in every run of the `Package` workflow, so no version could be installed over the one
before it: the earlier version had to be removed first. On Android *Save* writes projects to the private folder of the
application, and removing the application deletes them.

**For users.** The first version signed with the fixed key has another signature than the versions before it and
cannot be installed over them: the earlier version has to be removed one last time. Before removing it, take a
project that you want to keep out of the application with *Save as…*: the file is handed to the share sheet of the
system, from which it can be stored in Files or Drive, or sent. Later versions are installed over the installed
one, and the saved projects stay.

**Creating the key (repository owner, once).** The keystore and its passwords are not in the repository; the owner
creates them and stores them as repository secrets.

1. Create the keystore in a folder outside the repository (`keytool` is part of the JDK):

   ```sh
   keytool -genkeypair -v -keystore kapsam-release.jks -storetype PKCS12 -keyalg RSA -keysize 4096 -validity 10000 -alias kapsam
   ```

   `keytool` asks for a password (six characters or more) and for the names written into the certificate (name,
   organisation, country code). The certificate is valid for 10000 days (about 27 years). In a PKCS12 keystore the
   password of the key is the password of the keystore.
2. Encode the file as base64 on one line:

   ```sh
   base64 -w 0 kapsam-release.jks > kapsam-release.b64       # Linux
   base64 -i kapsam-release.jks -o kapsam-release.b64        # macOS
   ```

   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes('kapsam-release.jks')) | Set-Content kapsam-release.b64   # Windows
   ```

3. In the settings of the repository, *Settings → Secrets and variables → Actions → New repository secret*, create
   four secrets:

   | Secret | Value |
   |---|---|
   | `ANDROID_KEYSTORE` | the content of `kapsam-release.b64` |
   | `ANDROID_KEYSTORE_PASSWORD` | the password of the keystore |
   | `ANDROID_KEY_ALIAS` | the alias of the key (`kapsam` in the command above) |
   | `ANDROID_KEY_PASSWORD` | the password of the key (for PKCS12 the same as the password of the keystore) |

4. Delete `kapsam-release.b64`. Keep `kapsam-release.jks` and its password outside the repository, in a safe place
   and with a backup. GitHub does not show the value of a secret again; if the key is lost, a new key is needed and
   every user has to remove the application once more. Do not commit the file or the passwords and do not send them
   by e-mail.
5. Run the `Package` workflow (*Actions → Package → Run workflow*). The step *Check the signature* of the job
   `android` prints the certificate of the APK (`Signer #1 certificate SHA-256 digest`) and fails if it is not the
   certificate of the keystore. The same digest, with colons and capital letters, is in the line `SHA256:` of

   ```sh
   keytool -list -v -keystore kapsam-release.jks -alias kapsam
   ```

**Version code.** Android also refuses a package whose version code is lower than that of the installed one. The
version code is the build number after `+` in the line `version:` of `app/pubspec.yaml` (`0.1.2+3` in version
0.1.2); it is raised with every release, as it has been so far.

**Without the secrets.** In a fork, or before the secrets exist, the workflow still runs: the APK is signed with
the debug key of the runner and the summary of the run shows a warning. Such a package can only be installed on a
device that has no build of the application with another signature. If `ANDROID_KEYSTORE` exists and one of the
other three secrets is missing, the build stops with an error; the package is not silently signed with the debug
key.

**Local builds.** Without configuration `flutter build apk --release` signs with the debug key of the machine. To
sign with the release key, set the environment variables `ANDROID_KEYSTORE_PATH` (the path of the keystore),
`ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` and `ANDROID_KEY_PASSWORD`, or write the file
`app/android/key.properties`, which git ignores (the environment variables come first; a relative path in
`storeFile` is relative to `app/android/app`):

```properties
storeFile=/path/to/kapsam-release.jks
storePassword=…
keyAlias=kapsam
keyPassword=…
```

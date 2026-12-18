# Android: the key that signs the package / Paketi imzalayan anahtar

## Türkçe

**Neden sabit bir anahtar?** Android, bir uygulamanın yeni sürümünü ancak eski sürümle aynı anahtarla imzalanmışsa
onun üzerine kurar. Sürüm anahtarı tanımlı değilken paket, derlemeyi yapan makinenin hata ayıklama (debug)
anahtarıyla imzalanır; `Package` iş akışının her çalışması yeni bir makinede yeni bir anahtar üretir. Bu yüzden
v0.1.2 ve öncesinin paketleri birbirinin üzerine kurulamaz: eski sürüm önce kaldırılmalıdır. Uygulamayı kaldırmak,
içinde *Kaydet* ile saklanan projeleri siler: bu projeler uygulamanın kendi belgeler klasöründedir ve cihazdaki
hiçbir dosya yöneticisi onları göstermez.

**Anahtarı oluşturma (bir kez, depo sahibi).** Anahtar bu depoya ve hiçbir derleme kaydına yazılmaz; depo sahibi
kendi bilgisayarında, JDK ile gelen `keytool` aracıyla oluşturur:

```
keytool -genkeypair -v -keystore kapsam-release.keystore -alias kapsam -keyalg RSA -keysize 4096 -validity 10000
```

`keytool` bir parola ile ad ve kurum bilgisini sorar. Ad ve kurum sertifikaya yazılır ve her pakette görünür;
parola yalnızca anahtar deposunu korur. Dosya PKCS12 biçimindedir: anahtarın ayrı bir parolası yoktur.

**Depo sırları.** GitHub'da *Settings → Secrets and variables → Actions → New repository secret*:

| Sır | Değer |
|---|---|
| `ANDROID_KEYSTORE` | anahtar deposu dosyasının base64 hali |
| `ANDROID_KEYSTORE_PASSWORD` | anahtar deposunun parolası |
| `ANDROID_KEY_ALIAS` | anahtarın adı (yukarıdaki komutta `kapsam`) |
| `ANDROID_KEY_PASSWORD` | yalnızca anahtarın ayrı bir parolası varsa; yoksa tanımlanmaz |

Dosyanın base64 hali: Windows PowerShell'de
`[Convert]::ToBase64String([IO.File]::ReadAllBytes("$PWD\kapsam-release.keystore")) | Set-Clipboard`, macOS'ta
`base64 -i kapsam-release.keystore | pbcopy`, Linux'ta `base64 -w 0 kapsam-release.keystore`.

**İş akışı ne yapar?** Sırlar tanımlıysa `Package` iş akışı anahtar deposunu geçici bir dosyaya açar, paketi bu
anahtarla imzalar, paketin sertifikasının anahtarın sertifikası olduğunu denetler (`app/tool/android_signature.sh`;
değilse çalışma başarısız olur) ve sertifikanın SHA-256 özetini çalışmanın özetine yazar. Sırlar tanımlı değilse
paket eskisi gibi hata ayıklama anahtarıyla imzalanır ve çalışma bunu bir uyarıyla bildirir. Sırların yalnızca bir
kısmı tanımlıysa derleme durur: sürüm için hazırlanan bir paket yanlışlıkla hata ayıklama anahtarıyla imzalanmaz.

**Anahtarı saklama.** Anahtar deposu dosyası ve parolası en az iki güvenli yerde saklanmalıdır; GitHub sırları geri
okunamaz, depo bir yedek değildir. Anahtar kaybolursa yeni sürümler eskilerin üzerine kurulamaz ve herkes
uygulamayı bir kez daha kaldırıp kurmak zorunda kalır. Anahtar başkasının eline geçerse, o kişi KAPSAM'ın üzerine
kurulan bir paket imzalayabilir.

**Bu anahtarla imzalanan ilk sürüm.** Önceki sürümler başka anahtarlarla imzalandığı için ilk sürüm de onların
üzerine kurulamaz: eski sürüm son bir kez kaldırılır. Saklanacak projeler önce uygulamanın dışına gönderilmelidir.
v0.1.2 ve öncesinde bu yalnızca açık olan proje için yapılabilir (*Farklı kaydet…*): *Kaydet* ile saklanıp
kapatılmış bir proje o sürümlerde yeniden açılamaz ve uygulama kaldırılınca kaybolur. *Kayıtlı projeler* listesi
olan sürümlerde (v0.1.3 ve sonrası) kayıtlı her proje listeden açılır ve *Paylaş* ile dışarı gönderilir. Sonraki
sürümler birbirinin üzerine kurulur ve projeler yerinde kalır; listede görünürler.

**Bir paketi denetleme.** Android SDK'nın `apksigner verify --print-certs kapsam-android.apk` komutu sertifikanın
SHA-256 özetini yazar; aynı anahtarla imzalanan her sürümde bu özet aynıdır.

**Kendi bilgisayarında imzalı derleme.** Aynı dört değer ortam değişkenleriyle (`ANDROID_KEYSTORE_FILE`,
`ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`) ya da git'in yok saydığı
`app/android/key.properties` dosyasıyla verilir (`storeFile`, `storePassword`, `keyAlias`, `keyPassword`;
göreli bir `storeFile` yolu `app/android/app` klasöründen başlar). Hiçbiri verilmezse `flutter build apk --release`
hata ayıklama anahtarıyla imzalar.

## English

**Why one fixed key?** Android installs a new version of an application over an earlier one only if both are signed
with the same key. Without a release key the package is signed with the debug key of the machine that builds it,
and every run of the `Package` workflow makes a new key on a new machine. The packages of v0.1.2 and earlier
therefore do not install over one another: the earlier version has to be removed first, and removing the
application deletes the projects saved in it with *Save*, which are in the documents folder of the application
itself, where no file manager of the device shows them.

**Creating the key (once, by the owner of the repository).** The key is written neither to this repository nor to
any build log; the owner creates it on a computer of their own, with `keytool` of the JDK:

```
keytool -genkeypair -v -keystore kapsam-release.keystore -alias kapsam -keyalg RSA -keysize 4096 -validity 10000
```

`keytool` asks for a password and for a name and an organisation. Name and organisation are written into the
certificate and are visible in every package; the password protects the keystore only. The file has the format
PKCS12: the key has no password of its own.

**Repository secrets.** On GitHub, *Settings → Secrets and variables → Actions → New repository secret*:

| Secret | Value |
|---|---|
| `ANDROID_KEYSTORE` | the keystore file in base64 |
| `ANDROID_KEYSTORE_PASSWORD` | the password of the keystore |
| `ANDROID_KEY_ALIAS` | the name of the key (`kapsam` in the command above) |
| `ANDROID_KEY_PASSWORD` | only if the key has a password of its own; otherwise not set |

The file in base64: in Windows PowerShell
`[Convert]::ToBase64String([IO.File]::ReadAllBytes("$PWD\kapsam-release.keystore")) | Set-Clipboard`, on macOS
`base64 -i kapsam-release.keystore | pbcopy`, on Linux `base64 -w 0 kapsam-release.keystore`.

**What the workflow does.** With the secrets, the `Package` workflow writes the keystore to a temporary file, signs
the package with the key, checks that the certificate of the package is the certificate of the key
(`app/tool/android_signature.sh`; the run fails otherwise) and writes the SHA-256 digest of the certificate to the
summary of the run. Without the secrets the package is signed with the debug key as before, and the run says so in
a warning. With only some of the secrets the build stops: a package meant for release is never signed with the
debug key by mistake.

**Keeping the key.** Keep the keystore file and its password in at least two safe places; GitHub secrets cannot be
read back, and the repository is not a backup. If the key is lost, new versions do not install over the existing
ones, and everybody has to remove and install the application once more. If the key reaches somebody else, that
person can sign a package that installs over KAPSAM.

**The first version signed with the key.** The earlier versions are signed with other keys, so the first version
does not install over them either: the earlier version is removed one last time. Projects to be kept have to be
sent out of the application before. In v0.1.2 and earlier this is possible only for the project that is open
(*Save as…*): a project saved with *Save* and closed cannot be opened again in those versions and is lost when
the application is removed. Versions with the list *Saved projects* (v0.1.3 and later) open every saved project
from that list and send it out with *Share*. Later versions install over one another, and the projects stay where
they are and appear in the list.

**Checking a package.** `apksigner verify --print-certs kapsam-android.apk` (Android SDK) prints the SHA-256 digest
of the certificate; it is the same for every version signed with the same key.

**A signed build on a developer's machine.** The same four values are given in the environment
(`ANDROID_KEYSTORE_FILE`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`) or in the file
`app/android/key.properties`, which git ignores (`storeFile`, `storePassword`, `keyAlias`, `keyPassword`; a
relative `storeFile` starts at `app/android/app`). With none of them `flutter build apk --release` signs with the
debug key.

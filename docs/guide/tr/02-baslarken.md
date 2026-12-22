# 2. Başlarken

## 2.1 Kurulum

Hesaplama çekirdeği ve komut satırı aracı Rust ile yazılmıştır. Hazır derlenmiş sürümler yayımlanana kadar
kaynak koddan derleyiniz (Rust 1.75 veya üzeri):

```sh
git clone https://github.com/unilker/uncertainty
cd uncertainty
cargo build --release
# araç: target/release/kapsam
```

`cargo test`, kütüphanedeki her örnek dahil doğrulama takımını çalıştırır.

## 2.2 Komut satırı aracı

| Komut | Amaç |
|---|---|
| `kapsam run <proje.json>` | bir projeyi hesaplar ve rapor yazar |
| `kapsam check <dosyalar veya klasörler>` | projeleri hesaplar ve kayıtlı referans değerleriyle karşılaştırır (başarısızlıkta, kayıtlı bir referans değer karşılaştırılmadığında da, çıkış kodu 1) |
| `kapsam template [--topdown \| --proficiency \| --calibration \| --conformity \| --precision \| --multivariate \| --control-chart]` | başlangıç için en küçük proje dosyasını yazdırır |
| `kapsam catalogue <dosyalar veya klasörler>` | bu rehberin çözümlü örnekler bölümünü yazar |
| `kapsam --version`, `--help` | sürüm, atıf ve yardım |

`run` seçenekleri:

| Seçenek | Anlamı |
|---|---|
| `--lang en` / `--lang tr` | rapor dili (varsayılan İngilizce) |
| `--format md`, `html`, `json`, `pdf` | Markdown, grafikli bağımsız HTML, makinece okunabilir sonuçlar veya PDF belgesi (A4, grafiksiz); varsayılan olarak `--output` dosyasının uzantısından, aksi halde Markdown |
| `--output DOSYA` (`-o`) | raporu dosyaya yazar |
| `--no-mcm` | Monte Carlo hesabını atlar |
| `--trials N` | sabit Monte Carlo deneme sayısı (projedekini geçersiz kılar; `global_trials` veren bir uygunluk projesinde o sayıyı da, 11) |
| `--seed S` | rastgele sayı tohumu (projedekini geçersiz kılar) |
| `--strict` | sonuç GUM belirsizlik yaklaşımının veya Monte Carlo yönteminin bir uyarısını taşıyorsa, tahmin ölçülen büyüklüğün fiziksel sınırlarının dışındaysa ya da Monte Carlo yöntemiyle karşılaştırma sonucu doğrulamıyorsa — ister çürütsün (`not_validated`) ister kararsız bıraksın (`validation_inconclusive`, 4.4) — çıkış kodu 1. Rapor yine yazılır; uyarılar kodlarıyla birlikte, raporun dili ne olursa olsun İngilizce olarak standart hata akışında yinelenir (böyle bir sonucu görülmeden ileriye aktarmaması gereken betikler için). Seçenek, bir veya birden çok çıktı büyüklüğü olan ölçüm modeli projeleriyle ilgilidir; diğer proje türlerinin sonuçları böyle uyarılar taşımaz ve seçenek onlarda hiçbir şeyi değiştirmez |

`check` seçenekleri:

| Seçenek | Anlamı |
|---|---|
| `--no-mcm` | Monte Carlo hesaplarını ve bunların referans değerlerini atlar |
| `--lab YOL` | laboratuvarın kendi projeleri (dosya veya klasör); raporda ayrı bir bölümde verilir |
| `--report DOSYA` | yazılım doğrulama raporu yazar: DOSYA `.pdf` ile bitiyorsa PDF, `.html` ile bitiyorsa HTML, aksi halde Markdown |
| `--lang en` / `--lang tr` | doğrulama raporunun dili |

Doğrulama raporu, yazılımın kullanımdan önce ve değişikliklerden sonra yayımlanmış çözümlü örneklere karşı
doğrulanmasının kaydıdır. Laboratuvarın yazılımı amaçlanan kullanım için geçerli kılmasının (validasyon, ISO/IEC
17025:2017 7.11.2) girdilerinden biridir; validasyon laboratuvarın kendi modellerini, verilerini ve prosedürlerini
de kapsar. Rapor yazılımı sürüm, git commit'i ve tarihi (derleme kaydedilmemiş değişiklik
içeriyorsa "-modified"), derleyici ve platformla tanımlar; tarih, seçenekler ve denetlenen dosya kümesinin SHA-256
özeti de yer alır. Sonuçlar yönteme göre özetlenir. Her proje kaynağı, karşılaştırılan değer sayısı, farkın
toleransa en büyük oranı ve dosyanın SHA-256 özetinin ilk on iki onaltılık basamağıyla listelenir (dosya girdileri, referans değerleri ve tohum,
deneme sayısı, yuvarlama gibi ayarları içerir). Laboratuvarın `--lab` ile verilen kendi projeleri ayrı bir bölümdedir. Toleransı dışında kalan değerler ayrıca sıralanır. Rapor, kontrol eden kişinin imzası için bir
satırla biter. Bir laboratuvar genellikle yeni bir sürümü kurduktan sonra

```sh
kapsam check library --lab projelerim --report dogrulama.pdf --lang tr
```

komutunu çalıştırır ve raporu dosyalar. Her hesap raporu da yazılım kimliği ve değerlendirilen projenin SHA-256
özetiyle biter; böylece teknik kayıt (7.5) bir sonucu girdilerine ve doğrulanmış derlemeye bağlar.
Kütüphane örnekleri uygulamayı yayımlanmış değerlere karşı doğrular (verification, VIM 2.44); laboratuvarın kendi
belirlediği referans değerli projeleri laboratuvarın kendi örneklerini rapora katar. Yazılımın laboratuvarın
kapsamı için uygunluğunun gösterilmesi (validation, VIM 2.45) laboratuvarın görevidir.

## 2.3 İlk hesaplama

Kütüphanedeki `library/chemistry/quam-a1-cadmium-standard.json` örneği, EURACHEM/CITAC QUAM Örnek A1'dir:
kadmiyum kalibrasyon standardının hazırlanması.

```sh
kapsam run library/chemistry/quam-a1-cadmium-standard.json --lang tr -o a1.html
```

Rapor sırasıyla şunları içerir:

1. **Ölçüm modeli** — formül, c_Cd = 1000 · m · P / V, varsa ara büyüklüklerle.
2. **Girdi büyüklükleri** — her girdinin birimi, ona atanan olasılık dağılımı ve dağılımın dayandığı bilgi
   (örneğin "0,9999 ± 0,0001", dikdörtgen).
3. **Belirsizlik bütçesi** — her girdinin tahmini, standart belirsizliği, serbestlik derecesi, duyarlılık
   katsayısı, katkısı |cᵢ|u(xᵢ) ve birleşik varyanstaki payı.
4. **Sonuç** — tahmin, birleşik standart belirsizlik, etkin serbestlik derecesi, kapsam faktörü, kapsam
   olasılığı, genişletilmiş belirsizlik ve ifadesiyle birlikte raporlanan sonuç.
5. **Grafikler** (HTML) — birleşik varyansa katkılar; GUM olasılık yoğunluğu ve iki kapsam aralığıyla birlikte
   Monte Carlo histogramı.
6. **Monte Carlo yöntemi** — deneme sayısı, tohum, tahmin, standart sapma, kapsam aralıkları ve GUM sonucunun
   doğrulanması (JCGM 101 Madde 8).
7. **Açıklama ve notlar** — projede saklanan adım adım açıklama ve kaynağa ilişkin notlar.
8. **Referans değerlerle karşılaştırma** — kütüphane örneklerinde, kayıtlı her referans değer toleransıyla.
9. **Kaynaklar, yöntemler ve atıf.**

## 2.4 Kendi projeniz

```sh
kapsam template > projem.json            # ölçüm modeli
kapsam template --topdown > topdown.json  # validasyon verilerinden top-down
```

Dosyayı herhangi bir metin düzenleyiciyle düzenleyip (biçim [7. bölümde](07-proje-dosyasi.md) açıklanmıştır)
çalıştırınız. Yanlış yazılmış bir alan adı veya tutarsız bir tanım (örneğin bir girdi için hem `sd` hem
`expanded`) sessizce geçilmez, hata olarak bildirilir.

Bir projeyle birlikte referans değerler saklamak için (örneğin bir validasyon çalışmasının sonuçları) `expected`
bölümü ekleyiniz; `kapsam check` program veya dosya her değiştiğinde projeyi doğrular.

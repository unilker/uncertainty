# 4. Monte Carlo yöntemi

JCGM 101:2008 (GUM Ek 1), *belirsizliklerin* yayılımı yerine *dağılımların* yayılımını kullanır: her girdinin
olasılık dağılımından rastgele değerler çekilir, model her çekiliş için hesaplanır ve çıktının elde edilen
değerleri onun olasılık dağılımını tanımlar. Doğrusallaştırma, normal çıktı varsayımı veya etkin serbestlik
derecesi gerekmez.

## 4.1 Adımlar (JCGM 101 Madde 7)

1. Her girdi büyüklüğüne bir olasılık dağılımı atanır (3. bölümdeki bilgilerle; kurallar JCGM 101 Madde 6'da).
2. Deneme sayısı M seçilir.
3. M adet girdi vektörü çekilir; korelasyonlu normal girdiler birlikte çekilir (kovaryans matrisinin Cholesky
   çarpanı).
4. Model her vektör için hesaplanır.
5. M çıktı değerinden tahmin (ortalama), standart belirsizlik (standart sapma) ve istenen kapsam olasılığı için
   bir kapsam aralığı hesaplanır.

Program, JCGM 101'in önerdiği rastgele sayı üretecini (geliştirilmiş Wichmann–Hill, Ek C.3), normal değerler
için Box–Muller dönüşümünü ve diğer dağılımlar için Ek C'deki üreteçleri kullanır. Her çalıştırma
**yeniden üretilebilirdir**: tohum (`"seed"`, varsayılan 1) ve deneme sayısı raporda yazılıdır.

### Monte Carlo yönteminde A tipi girdiler

n gözlem için JCGM 101 (6.4.9), n − 1 serbestlik dereceli, ortalaması x̄ ve ölçeği s/√n olan ölçekli ve
kaydırılmış bir t dağılımı atar. Bu dağılımın standart sapması (s/√n)·√((n − 1)/(n − 3)) olup s/√n'den
büyüktür; n ≤ 3 için varyansı sonsuzdur: Monte Carlo standart sapması bu durumda kararsızdır, kapsam aralığı
ise iyi tanımlıdır (kütüphanedeki EA-4/02 S6 örneğine bakınız).

NIST TN 1900 başka bir gelenek kullanır: t dağılımını standart sapması s/√n olacak şekilde yeniden ölçekler
(ölçek s/√n · √((n − 3)/(n − 1))). İki gelenek aynı veriler için farklı Monte Carlo sonuçları verir. TN 1900'ü
yeniden üretmek için bir `t` girdisine yeniden ölçeklenmiş ölçeği girin; GUM yaklaşımı bir `t` girdisinin
ölçeğini standart belirsizliği olarak aldığından bu projeler yalnızca Monte Carlo yöntemini çalıştırır
(kütüphanedeki TN 1900 E11 ve E13).

### Korelasyonlu girdiler

Korelasyonlar normal dağılımlı girdiler için desteklenir. Program, normal olmayan girdiler arasındaki
korelasyonları sessizce yok saymak yerine yaymayı reddeder (JCGM 101 genel bir yöntem vermez; bunun yerine ortak
etkiyi açıkça modelleyiniz). Korelasyonlu girdiler, korelasyon matrislerinin Cholesky çarpanıyla çekilir ve
ardından standart belirsizlikleriyle ölçeklenir; böylece ne çok küçük ne de çok büyük bir standart belirsizlik
basamak kaybettirir. Tam ±1 olan bir katsayı bir girdiyi diğerinin katı yapar; buna yakın bir katsayı,
örneğin 1 − 10⁻¹⁴, verildiği gibi kullanılır ve 1 sayılmaz. Sınırı çarpanlara ayırmanın yuvarlaması belirler:
±1'e yaklaşık 9 × 10⁻¹⁶'dan daha yakın bir katsayı (iki büyüklük için), yani on beş anlamlı basamağa kadar ±1
olan bir katsayı, ±1 olarak örneklenir; bu sınırın hemen üstünde katsayının bıraktığı varyans, 1 − r²,
yaklaşık %3 ile bilinir. Bir sonuç ±1'den bu kadar küçük bir farka bağlıysa yayılım yasası da basamak
kaybeder ve bunu `cancellation` uyarısıyla (3.9) bildirir.

## 4.2 Deneme sayısı

* **Sabit:** `"trials": 1000000` (varsayılan). JCGM 101 7.2.2, M = 10⁶'nın %95'lik bir kapsam aralığını
  çoğunlukla bir veya iki anlamlı ondalık basamağa kadar doğru vermesinin beklenebileceğini belirtir.
* **Uyarlamalı** (JCGM 101 7.9): `"adaptive": { "ndig": 2 }`. Denemeler max(100/(1 − p), 10⁴) denemelik
  partiler halinde eklenir; tahmin, standart belirsizlik ve iki aralık uç noktası için parti sonuçlarının
  ortalamasının standart sapmasının iki katı δ'yı aşmayıncaya kadar sürer (7.9.4). δ, u(y)'nin `ndig` anlamlı
  basamaktaki sayısal toleransıdır. `"tolerance_divisor": 5` bunun yerine δ/5'i ister; JCGM 101 8.2, GUM
  belirsizlik yaklaşımını doğrulamakta kullanılacak sonuçlar için bunu şart koşar. Yöntem iki partiye gerek
  duyar: bunun altındaki bir `max_trials` tek partinin sonucu olarak değil, hata olarak bildirilir. Bir parti
  daha `max_trials` sınırını (varsayılan 10⁷) aşacaksa yöntem durur; sonuçlar o ana kadar kararlı hâle
  gelmemişse sonuç `not_converged` uyarısını taşır (4.6).

7.9.4'ün kuralı parti sonuçlarının ortalamasının saçılımını sınırlar; raporlanan sonuçlar ise bütün değerlerin
birlikte verdiği sonuçlardır (7.9.4 k). Tahmin, standart belirsizlik ve olasılıksal simetrik aralığın uç
noktaları için ikisi örtüşür. En kısa aralık için örtüşmez: bütün değerlerin aralığının uç noktaları
M^(−1/3) ile (4.3), yani parti uç noktalarının ortalamasından daha yavaş yakınsar. u(y) = 9,7 olan (δ = 0,05)
iki normal büyüklüğün toplamında yöntem 4,35 × 10⁶ denemede durmuştur; raporlanan uç noktaların standart
hataları o anda hâlâ 0,07'dir. Sonuçlar bu standart hataları verir (4.3) ve 4.4'teki karşılaştırma onları
kullanır; dolayısıyla kurala göre kararlı hâle gelmiş bir çalıştırma karşılaştırmayı yine de karara
bağlamayabilir.

Monte Carlo sonuçları örnekleme gürültüsü taşır. Programın doğrulamasında Monte Carlo değerlerinin
toleransları, tekrarlı çalıştırmalarla ölçülen bu gürültünün yaklaşık beş standart sapmasıdır
(`core/examples/mcm_dispersion.rs`). Kapsam aralıklarının uç noktaları için bu gürültüyü sonuçların kendisi
bildirir (4.3).

## 4.3 Kapsam aralıkları

* **Olasılıksal simetrik** aralık: p = %95 için %2,5 ve %97,5 kantilleri (JCGM 101 7.7.2).
* **En kısa** aralık: değerlerin p kesrini içeren tüm aralıkların en kısası. Asimetrik bir dağılımda simetrik
  aralıktan farklıdır — alttan sıfırla sınırlı bir büyüklükte (JCGM 101 9.4, karşılaştırma kaybı) alt ucu sıfır
  olabilir.

`"interval": "shortest"` (varsayılan) veya `"symmetric"` ile seçiniz. Simetrik ve tek tepeli bir çıktı
dağılımında ikisi de aynı aralığı tahmin eder, ancak simetrik aralığın örnekleme gürültüsü çok daha azdır;
kütüphane dağılımın simetrik olduğunun bilindiği yerlerde (JCGM 101 9.2, 9.3) onu kullanır. Yoğunluğu iki
ucunda en büyük olan simetrik bir dağılımın (U biçimli: her değeri alabilen bir fazın sinüsü ya da böyle bir
girdinin baskın olduğu bir çıktı) iki en kısa aralığı vardır. Her biri dağılımın bir ucuna dayanır ve 1 − p
kesrini öbür uçta bırakır; bir çalıştırmanın ikisinden hangisini vereceği rastgele sayılara bağlıdır. Böyle
bir çıktı için olasılıksal simetrik aralığı isteyiniz.

Monte Carlo yönteminin kapsam olasılığı varsayılan olarak GUM sonucununkine eşittir (t dağılımıyla %95, k = 2
ile %95,45); böylece ikisi karşılaştırılabilir.

**Uç noktaların standart hataları.** Bir Monte Carlo aralığının uç noktaları birer tahmindir; sonuçlar bunların
standart hatalarını verir (`mcm.symmetric_interval_se`, `mcm.shortest_interval_se`; raporda doğrulama
satırında):

* olasılıksal simetrik aralık için bir kantilin standart hatası, yani √(a(1 − a)/M) bölü oradaki olasılık
  yoğunluğu; yoğunluk, sıranın dört standart hatası içindeki sıralı değerlerden alınır;
* en kısa aralık için, örneklemin bloklarının en kısa aralıklarının uç noktalarındaki saçılımdan; üç blok
  boyu için alınır ve örneklemin tümüne genişletilir. 8 × 100/(1 − p) denemeden azında (p = %95 için 16 000)
  blok sayısı yetmez ve standart hata verilmez.

Simetrik aralığın uç noktaları M^(−1/2) hızıyla yakınsar. Örneklem üzerinde bir aramayla bulunan en kısa
aralığın uç noktaları ise düzgün bir dağılımda ancak M^(−1/3) hızıyla yakınsar; olasılık yoğunluğunun düz
olduğu yerde hiç yakınsamaz: dikdörtgen bir dağılımın içinde doğru uzunluktaki her aralık en kısa aralıktır.
Normal dağılımlı bir çıktıda 10⁶ denemeyle standart hatalar simetrik aralık için yaklaşık 0,003 u(y), en kısa
aralık için yaklaşık 0,012 u(y)'dir.

## 4.4 GUM sonucunun doğrulanması (JCGM 101 Madde 8)

y ± U aralığının uç noktaları Monte Carlo aralığının uç noktalarından en fazla δ sayısal toleransı kadar
farklıysa GUM sonucu **doğrulanmış** olur (JCGM 101 8.1.3):

* u(y) n_dig anlamlı basamakla c × 10ˡ olarak yazılır; δ = ½ × 10ˡ;
* d_low = |y − U − y_low|, d_high = |y + U − y_high|;
* d_low ≤ δ ve d_high ≤ δ ise doğrulanmıştır.

n_dig, `"validation_ndig"` ile belirlenir (varsayılan 2). u(y), Monte Carlo yönteminin verdiği değerdir. Çıktı
büyüklüğünün sonlu varyansı yoksa (4.6) böyle bir değer de yoktur; denemeler bu değeri belirlemiyorsa
(`imprecise_standard_uncertainty` uyarısı, 4.6) başka bir çalıştırma başka bir değer verir: iki durumda da δ,
GUM belirsizlik yaklaşımının u_c(y) değerinden oluşturulur; rapor bunu belirtir.

Bu kural, kendisi yeterince kesinleşmiş Monte Carlo sonuçlarını varsayar: JCGM 101 8.2 bu sonuçları δ/5
sayısal toleransıyla ister. Bu sağlanmadığında kararı rastgele sayılar verir. JCGM 101 9.2.3.4 bunu gösterir —
uyarlamalı bir çalıştırma modeli doğrular, bir diğeri doğrulamaz — ve bunu Monte Carlo yönteminin stokastik
doğasının ara sıra görülen bir sonucu olarak niteler. 10⁶ deneme ve en kısa aralıkla bir uç noktanın standart
hatası (4.3) 0,012 u(y)'dir; iki anlamlı basamak için δ ise 0,005 u(y) ile 0,05 u(y) arasındadır. Yalnız bu
kuralla, GUM sonucunun tam olduğu bir durum, u(y) = 9,7 olan (δ = 0,05) iki normal büyüklüğün toplamı, 1'den
20'ye kadar tohumların 16'sında "doğrulanmadı" sonucunu verir. Program bu nedenle her d farkını, Monte Carlo
uç noktasının s standart hatasını göz önüne alarak δ ile karşılaştırır ve üç karardan birini verir:

| Karar | Uç noktalar için koşul |
|---|---|
| doğrulandı | ikisi de tolerans içindedir: 2s ≤ δ/5 ise d ≤ δ, değilse d + 2s ≤ δ |
| doğrulanmadı | biri tolerans dışındadır: 2s ≤ δ/5 ise d > δ, değilse d − 2s > δ |
| karar verilemedi | ikisi de gösterilememiştir: bir fark δ'nın 2s yakınındadır veya deneme sayısı standart hata için yetersizdir |

Monte Carlo sonuçları 8.2'nin koşulunu sağlıyorsa bu, 8.1.3'ün basılı kuralıdır. İki sonucun yuvarlama
hatasından, yani ε = 2,2 × 10⁻¹⁶ ile 64 ε Σ|c_i u(x_i)| değerinden büyük olmayan bir fark, δ ne olursa olsun
tolerans içindedir: yuvarlama düzeyinde sıfır olan iki sonuç, u(y) ve onunla birlikte δ sıfır olduğunda da
uyuşur. Bütün duyarlılık katsayılarının sıfır hesaplandığı yerde bu payın kendisi sıfırdır: tam aritmetikte
sabit olan bir modelde (sin²X + cos²X) u_c(y) sıfırdır, Monte Carlo değerleri model değerinin yuvarlaması
kadar, değerin yaklaşık 10⁻¹⁶'sı kadar saçılır ve yuvarlama düzeyinde ikisi de sıfır olan iki sonuç için karar
“doğrulanmadı” olur. Rapor δ, d_low, d_high değerlerini, standart hataları ve kararı yazar; makinece
okunabilir sonuçlar bunları `validation` altında, `verdict` alanıyla (`validated`, `not_validated` veya
`inconclusive`; `validated` yalnız ilkinde `true`'dur) verir.

**Karar verilemeyen** bir karşılaştırma GUM sonucunun aleyhine bir kanıt değildir. Raporlanan sonucun ifadesi
değişmez; sonuç `validation_inconclusive` uyarısını taşır (3.9). Bu uyarı karşılaştırmayı neyin karara
bağlayacağını belirtir. Kararın beklendiği deneme sayısını, bu çalıştırmanın standart hatalarından ve bu
hataların azalma hızından — olasılıksal simetrik aralıkta M^(−1/2), en kısa aralıkta M^(−1/3) (4.3) — tahmin
eder ve bu sayının sabit deneme sayısı olarak verilmesini önerir; 10⁹'un üzerindeki bir sayı, bir
çalıştırmanın kaldırabileceğinden fazla olarak bildirilir. En kısa aralık istenmişse, simetrik ve tek tepeli
bir çıktı dağılımında aynı aralığı çok daha küçük standart hatalarla tahmin eden olasılıksal simetrik aralığı;
birden çok anlamlı basamak istenmişse daha az basamağı da anar (bir basamak eksiği için δ on kat büyüktür). En
kısa aralık için çare uyarlamalı yöntem değildir: kuralı bu standart hataları sınırlamaz (4.2).

**Doğrulanmayan** bir sonuç için JCGM 101 8.1.1, bunun yerine Monte Carlo yönteminin veya uygun başka bir
yaklaşımın kullanılmasının değerlendirilmesini önerir. Program bu kararı kullanıcı yerine vermez: raporlanan
sonucun ifadesi yine GUM belirsizlik yaklaşımının y ± U değerini verir; ardından Monte Carlo yönteminin aralığı
doğrulamadığını söyleyen, bu öneriye atıf yapan ve Monte Carlo sonucunu — tahminini, standart belirsizliğini
ve kendi kapsam olasılığıyla kapsam aralığını — veren bir cümle gelir. Sonuç ayrıca iki farkı ve δ'yı veren,
farklı olan uç noktayı belirten `not_validated` uyarısını taşır (3.9). Çok çıktılı modellerde de aynısı
geçerlidir (13.4).

İki anlamlı basamakla karşılaştırma katıdır. Örnek kütüphanesinde GUM sonucu Monte Carlo yöntemiyle
karşılaştırılan 113 ölçüm modelinden, projelerde kayıtlı tohumlar ve deneme sayılarıyla 15'i doğrulanır,
58'i doğrulanmaz — bunların 47'si GUM sonucunun başka hiçbir uyarısını taşımaz — ve 40'ında karar verilemez.
Başka beş tohumla 17 model, karar verilemedi ile iki karardan biri arasında değişir; hiçbiri doğrulandı ile
doğrulanmadı arasında değişmez (kayıt: `docs/research/validation-verdicts.md`).

## 4.5 GUM yaklaşımının yetersiz kaldığı durumlar

Kütüphane klasik durumları içerir:

| Durum | Örnek | Ne olur |
|---|---|---|
| tek baskın dikdörtgen girdi | JCGM 101 9.2.4; EA-4/02 S9, S10 | çıktı neredeyse dikdörtgendir; %95 için ±2u çok geniştir |
| tahmin değerinde sıfır duyarlılık katsayıları | JCGM 101 9.3 (kütle), 9.4 (karşılaştırma kaybı) | birinci mertebe GUM belirsizliğin çoğunu kaçırır |
| belirgin asimetrik çıktı | JCGM 101 9.4 | simetrik ±U anlamsızdır; en kısa aralık sıfırdan başlar |
| bir bölümde büyük bağıl belirsizlikler | QUAM A4 | çıktı çarpıktır; ortalama ve medyan farklıdır |

Bu durumlarda GUM sonucu güvenilir değildir, 4.4'teki karşılaştırma bunu gösterir ve değerlendirilmesi gereken
Monte Carlo sonucudur (JCGM 101 8.1.1); GUM sonucu modelin denetimi ve bütçenin okunması için yararlı kalır.

## 4.6 Monte Carlo sonucunun uyarıları

Monte Carlo yöntemi, değeri hesaplanabilen her model için bir sayı verir. Bu sayılara güvenilmemesi gereken
dört durum (ilk üçü standart belirsizlik için) sonuçla birlikte bildirilir (raporda "Uyarılar" başlığı altında,
makinece okunabilir sonuçlarda `mcm.warnings` alanında ve `kapsam run --strict` ile, 2.2):

| Uyarı (kod) | Koşul | Anlamı |
|---|---|---|
| `infinite_variance_input` | bir girdinin t dağılımında ν ≤ 2 (iki veya üç gözlemli A tipi değerlendirme) ve model bu girdinin kuyruklarını çıktıya aktarır | varyans yoktur (JCGM 101 6.4.9.4 onu yalnız ν > 2 için tanımlar): model değerlerinin standart sapması yakınsamaz ve bir standart belirsizlik değildir; rapor bunu işaretler ve sonucun ifadesi standart belirsizlik vermez; ν ≤ 1 için aynısı ortalama için de geçerlidir ve medyan verilir; kapsam aralığı geçerliliğini korur |
| `slow_convergence_input` | bir girdinin t dağılımında 2 < ν < 4 | dördüncü moment yoktur: u(y), M^(−1/2) yerine M^(−(1 − 2/ν)) hızıyla, ν = 3 için M^(−1/3) hızıyla yakınsar; 10⁶ denemeyle t₃ dağılımlı bir büyüklüğün u değeri çalıştırmalar arasında yaklaşık %0,9 değişir (normal dağılımlı bir büyüklükte %0,08); tahmin ve kapsam aralığı olağan hızla yakınsar |
| `imprecise_standard_uncertainty` | u(y)'nin standart hatası, model değerlerinin basıklık fazlası κ ile u·√((κ + 2)/(4M)), u(y)'nin %1'ini aşar ve ilk uyarı verilmemiştir (orada daha çok deneme işe yaramaz) | deneme sayısı çıktının kuyrukları için yetersizdir (varsayılan 10⁶ denemeyle: κ > 398); M ile büyüyen çok büyük bir κ, sonlu varyansı olmayan bir çıktıya işaret eder; tipik olarak dağılımı sıfırı içeren bir payda |
| `not_converged` | uyarlamalı yöntem, bir parti daha `max_trials` sınırını aşacağı için sonuçlar kararlı hâle gelmeden durmuştur | sonuçlar istenen `ndig` anlamlı basamağa kadar belirlenmemiştir: daha çok denemeye izin veriniz |

İlk ikisi girdi dağılımlarından çıkar; üçüncüsü model değerlerinden tahmin edilir ve modelin ürettiği ağır
kuyrukları da bulur. ν = 4 için yavaşlama yalnızca logaritmiktir ve uyarı verilmez.
`tools/research/heavy_tail_convergence.py` bu hızları ölçer; tablo `docs/research/robustness.md` içindedir.

Raporun verdikleri, var olan momentleri izler. Sonlu varyans yoksa standart belirsizlik yakınsamayan bir sayı
olarak işaretlenir, tahmin etrafındaki aralığın yarı genişliği U/u oranı olmadan verilir ve GUM sonucuyla
karşılaştırmanın toleransı u_c(y)'den oluşturulur (4.4). Beklenen değer de yoksa (ν ≤ 1) tahmin ve onun
etrafındaki yarı genişlik de işaretlenir ve medyan verilir. Üçüncü uyarıda standart belirsizlik, başka bir
çalıştırmanın farklı vereceği bir sayıdır: denemelerle belirlenmemiş olarak işaretlenir, U/u oranı verilmez,
sonucun ifadesi onu vermez ve karşılaştırmanın toleransı yine u_c(y)'den oluşturulur.

ν ≤ 2 için model de incelenir, çünkü bir model böyle bir girdinin katkısını sınırlayabilir: arctan(X) veya
doygunluğa ulaşan bir yanıt, X'in kuyrukları ne olursa olsun sonlu varyanslıdır. Program modeli girdinin iki
kuyruğunda da çok uzakta (tahminden 10⁶ – 10¹² ölçek parametresi ötede; diğer girdiler tahmin değerlerinde ve
iki yana birer standart belirsizlik uzakta) hesaplar ve model değeri orada en az |ξ|^(ν/2) hızıyla, yani
varyansın ıraksadığı hızla büyümeyi sürdürüyorsa uyarıyı verir. Her uzaklıkta yakındaki 64 noktadaki en büyük
değişim alınır; böylece salınan bir model zarfıyla değerlendirilir: X·sin X her uzaklıkta sıfırları olmasına
karşın kuyrukları çıktıya aktarır, sin X aktarmaz. Çok çıktılı bir modelin girdileri için bu inceleme
yapılmaz; ileti bunun yerine koşulu belirtir. Serbestlik derecesi birden küçük bir t dağılımı (`dof` değeri
1'in altında bir `t` girdisi) diğerleri gibi örneklenir.

Uyarılar girdilerden ve örneklemden bulunur; ikisinin de göstermediği bir durum bildirilmez. Dağılımı sıfırı
yalnızca uzak kuyruğunda içeren normal bir büyüklüğün tersinin (x = 1 ve u = 0,1 ile 1/X) varyansı yoktur;
ama 10⁶ çekilişlik bir örneklem sıfıra yakın değer içermez ve bunu göstermez. Bu durum bilinen sınırlamalar
kaydındadır (`docs/research/known-limitations.md`, madde 11).

İki durum sayı yerine hatayla sonuçlanır: bir veya daha çok denemede sonlu olmayan model değeri (model,
girdilerin desteğinin tamamında tanımlı değildir; ileti sayıyı verir) ve kayan noktalı sayıların aralığı
dışında kalan ortalama veya standart sapma.

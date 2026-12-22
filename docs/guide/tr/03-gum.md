# 3. GUM belirsizlik yaklaşımı

Bu bölüm, ölçüm belirsizliğinin JCGM 100:2008'e (GUM) göre değerlendirilmesini programda uygulandığı biçimiyle
özetler. Aksi belirtilmedikçe madde numaraları GUM'a aittir.

## 3.1 Ölçülen büyüklük ve ölçüm modeli

İlk adım **ölçülen büyüklüğü** — ölçülmesi amaçlanan büyüklüğü — tanımlamak ve onu bir **ölçüm modeliyle**
ifade etmektir:

$$Y = f(X_1, X_2, \dots, X_N).$$

Xᵢ girdi büyüklükleri sonucu etkileyen her şeyi içerir: okumalar, kalibrasyon değerleri, sistematik etkiler
için düzeltmeler, referans değerler, fiziksel sabitler (GUM 4.1). En iyi tahmini sıfır olan bir düzeltme de
girdi büyüklüğüdür, çünkü belirsizliği Y'nin belirsizliğine katkıda bulunur.

Proje dosyasında model formül olarak yazılır:

```json
"output": { "name": "c_Cd", "unit": "mg/L", "expression": "1000 * m * P / V" }
```

İfadelerde `+ - * /`, üs alma (`^` veya `**` ya da `pow(x, y)`), parantezler, `pi` sabiti ve `sqrt`, `exp`,
`ln`, `log10`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sinh`, `cosh`, `tanh`, `abs` fonksiyonları
ve dört bölgeli ters tanjant `atan2(y, x)` kullanılabilir. Adlar her alfabeden harf, rakam ve `_` içerebilir (örneğin `ρ_a`, `dV_cal`). Uzun modeller
**ara büyüklüklerle** daha okunaklı olur; bunlar modele sembolik olarak açılır (hiçbir yaklaşıklık yoktur):

```json
"intermediates": [ { "name": "V", "expression": "V_nom + dV_cal + dV_rep + dV_temp" } ]
```

## 3.2 Girdilerin standart belirsizlikleri

Her girdi büyüklüğü, hakkındaki bilgiyi ifade eden bir olasılık dağılımıyla tanımlanır; tahmini xᵢ bu
dağılımın beklenen değeri, **standart belirsizliği** u(xᵢ) ise standart sapmasıdır (GUM 4.1.6, 3.3.5).

### A tipi değerlendirme

Aynı koşullarda bir büyüklüğün n bağımsız gözlemi q₁ … qₙ için (GUM 4.2):

$$\bar q = \frac{1}{n}\sum q_k,\qquad s(q) = \sqrt{\frac{\sum (q_k-\bar q)^2}{n-1}},\qquad u(\bar q) = \frac{s(q)}{\sqrt n},\qquad \nu = n-1.$$

Standart sapma daha önceki, daha büyük bir çalışmadan biliniyorsa (ν_p serbestlik dereceli birleştirilmiş
standart sapma s_p), mevcut n gözlemin ortalamasının belirsizliği ν_p serbestlik derecesiyle s_p/√n'dir
(GUM 4.2.4). Programda: `"type": "type_a", "observations": [...]` veya `"type": "type_a_pooled", "mean": ...,
"pooled_sd": ..., "pooled_dof": ..., "n": ...`.

### B tipi değerlendirme

Diğer bilgiler — sertifikalar, şartnameler, el kitapları, deneyim — varsayılan bir dağılım aracılığıyla
standart belirsizliğe dönüştürülür (GUM 4.3). a sınırların yarı genişliği olmak üzere:

| Bilgi | Dağılım | Standart belirsizlik | `type` |
|---|---|---|---|
| k kapsam faktörüyle genişletilmiş belirsizlik U (sertifika) | normal | U/k | `expanded` ve `k` ile `normal` |
| standart belirsizlik verilmiş | normal | u | `sd` ile `normal` |
| ±a sınırları, her değer eşit olasılıklı | dikdörtgen | a/√3 | `rectangular` |
| ±a sınırları, merkeze yakın değerler daha olası | üçgen | a/√6 | `triangular` |
| ±a sınırları, yarı genişliği βa olan düz tepe | yamuk | a√((1 + β²)/6) | `trapezoidal` (`beta`) |
| ±a sınırları yalnızca ±d ile biliniyor | eğrisel yamuk (JCGM 101 6.4.3) | √(a²/3 + d²/9) | `curvilinear_trapezoid` (`d`) |
| ±a arasında sinüzoidal değişim (örn. periyodik sıcaklık, RF uyumsuzluğu) | ark sinüs (U biçimli) | a/√2 | `arcsine` |
| t dağılımlı bilgi (ölçek s, ν serbestlik derecesi) | ölçekli ve kaydırılmış t | s (GUM yaklaşımında) | `t` |
| yalnızca beklenen değeri bilinen negatif olmayan büyüklük | üstel | beklenen değere eşit | `exponential` |
| negatif olmayan büyüklük, biçim α ve ölçek θ | gama | √α · θ | `gamma` |
| tam bilinen (tanımlı sabit) | — | 0 | `constant` |

Sınırlar `"lower"`/`"upper"` ya da `"value"`/`"half_width"` olarak girilebilir.

**B tipi belirsizliğin güvenilirliği.** Standart belirsizliğin kendisi yalnızca Δu/u bağıl kesinliğiyle
biliniyorsa ν ≈ ½ (Δu/u)⁻² serbestlik derecesi atanır (GUM G.4.2): %10 → ν = 50, %25 → ν = 8, %50 → ν = 2.
Proje dosyasında bu, girdinin `"dof"` alanıdır.

## 3.3 Duyarlılık katsayıları

Tahmin değerlerinde hesaplanan cᵢ = ∂f/∂Xᵢ duyarlılık katsayısı, bir girdinin belirsizliğini çıktının
belirsizliğine katkıya dönüştürür (GUM 5.1.3). Program modelin türevini **sembolik** olarak alır; bu nedenle
katsayılar kesindir (Kragten gibi tablolama yöntemleri sonlu farklar kullanır ve doğrusal olmayan modellerde
biraz farklı sonuç verir; QUAM A4 ve A5 notlarına bakınız). Her katsayının sembolik ifadesi JSON sonuçlarında
yer alır.

**Kragten görünümü.** Yayımlanmış birçok örnek (özellikle EURACHEM/CITAC QUAM) Kragten'in tablolama yöntemiyle
(QUAM Ek E.2) hesaplanmıştır; bu yöntem türevin yerine Δᵢ = f(…, xᵢ + u(xᵢ), …) − f(x) sonlu farkını kullanır.
`"gum": { "kragten": true }` ile program bu sütunu bütçeye ekler ve Kragten u_c değerini kesin birinci mertebe
değerin yanında verir. QUAM tablolama örneklerinde (A1–A5) basılı değerleri basılı tüm basamaklarda yeniden
üretir; bu, o değerlerle kesin yayılım yasası arasındaki küçük farkların yalnızca sonlu farklardan kaynaklandığını
gösterir.

Saf bir çarpım veya bölüm Y = c · X₁^{p₁} X₂^{p₂} ⋯ için bağıl belirsizlikler doğrudan birleşir:
(u(y)/y)² = Σ pᵢ² (u(xᵢ)/xᵢ)² (GUM 5.1.6).

## 3.4 Belirsizliğin yayılımı yasası

Girdi belirsizlikleri aralığında yeterince doğrusal bir model için (GUM 5.1.2, 5.2.2):

$$u_c^2(y) = \sum_{i=1}^{N} c_i^2\,u^2(x_i) + 2\sum_{i=1}^{N-1}\sum_{j=i+1}^{N} c_i c_j\, u(x_i)\,u(x_j)\, r(x_i,x_j).$$

**Belirsizlik bütçesi** her girdi için uᵢ(y) = cᵢ u(xᵢ) katkısını ve bunun birleşik varyanstaki payını,
uᵢ²(y)/u_c²(y), listeler. En büyük paylar, ölçümde iyileştirmenin nerede emeğe değeceğini gösterir. Projede
birimler verilmişse bütçe her girdinin birimini, her duyarlılık katsayısının birimini (çıktı birimi bölü girdi
birimi, örneğin (mg/L)/mg; birimi bir olan, `"unit": "1"`, bir girdi için çıktı birimi) ve katkılar sütununun
başlığında çıktı birimini gösterir. JSON sonuçlarında bunlar her bütçe satırının `unit` ve `sensitivity_unit`
alanlarıdır. Birimi verilmemiş bir girdi boyutsuz sayılmaz: duyarlılık katsayısı birimsiz gösterilir.

**Korelasyonlar.** Ortak etkilere bağlı girdiler (aynı terazi, aynı referans standardı, ortak sıcaklık)
korelasyonludur. Korelasyon katsayılarını `"correlations"` içine giriniz. Çoğu zaman ortak etkiyi kendi başına
bir girdi büyüklüğü olarak açıkça modellemek korelasyonu ortadan kaldırmanın daha iyi yoludur — IDMS örneği
(QUAM A7) kütle ayrımı çarpanlarıyla bunu yapar. Katsayılar bir korelasyon matrisi oluşturmalıdır (birkaç
basamakla verilen katsayılar için 10⁻¹² içinde pozitif yarı tanımlı); böyle olmayan bir matris veya farklı
değerlerle iki kez verilen bir çift hatadır. Denetim, ±1'e çok yakın bir katsayıyı Monte Carlo yöntemi gibi
(4.1) verildiği şekliyle alır.

**Birbirini götüren katkılar.** r = ±1 ile iki katkı birbirini götürebilir: belirsizlikleri eşit olan
Y = X₁ − X₂ için u_c(y) = 0'dır. Program yukarıdaki toplamın çarpımlarını yuvarlama hatası olmadan oluşturur
ve aralarında yuvarlama yapmadan toplar; böylece küçük bir üçüncü katkı, birbirini götüren iki büyük katkının
yanında kaybolmaz. Geriye kalan, cᵢu(xᵢ) katkılarının kendi yuvarlamasıdır; u_c(y)'nin altıdan az anlamlı
basamağı kaldığında sonuç, kalan basamak sayısını veren `cancellation` uyarısını taşır. Tam olarak sıfır çıkan bir
toplam uyarı taşımaz: u_c(y) = 0 bu durumda verilen sayılar için yayılma yasasının sonucudur ve sıfır standart
belirsizlik kendi başına bakılması gereken bir işarettir (6.5).

## 3.5 Doğrusal olmayan modeller ve ikinci mertebe terimler

Model belirgin biçimde doğrusal değilse birinci mertebe yayılım yasası yetersiz kalabilir. GUM (5.1.2 notu)
bağımsız, normal dağılımlı girdiler için en önemli ikinci mertebe terimleri verir:

$$u_c^2(y) = \sum_i c_i^2 u^2(x_i) + \sum_i\sum_j \left[\tfrac12\left(\frac{\partial^2 f}{\partial x_i\,\partial x_j}\right)^2 + \frac{\partial f}{\partial x_i}\frac{\partial^3 f}{\partial x_i\,\partial x_j^2}\right] u^2(x_i)\,u^2(x_j).$$

Bu terimler özellikle, girdinin belirsizliği olduğu halde **duyarlılık katsayısı tahmin değerlerinde sıfırsa**
önemlidir — tipik olarak beklenen değerleri sıfır olan iki büyüklüğün çarpımı, örneğin bir sıcaklık sapması ile
genleşme katsayıları farkı (GUM H.1, EA-4/02 S4 ve S13, JCGM 101 9.3). Birinci mertebe sonuç bu katkıyı tamamen
yok sayar. **Program bu durumu algılar:** belirsizliği olan bir girdinin duyarlılık katsayısı sıfır olduğu halde ikinci
mertebe terimlerle katkıda bulunuyorsa rapor uyarır ve birinci mertebe değerlendirmenin kaçırdığı varyans payını
belirtir (GUM H.1'de %12). Terimleri `"gum": { "higher_order": true }` ile etkinleştiriniz; program bu durumda
notun normal dağılımlı girdiler varsaydığı konusunda uyarır. Bu durumlarda güvenilir denetim Monte Carlo yöntemidir (4. bölüm).

**Tahmin.** GUM'un 1. düzeltmesi (JCGM 100:2008/Amd.1:2026) 4.1.4'e not 1'i ekler: doğrusal olmama belirginse
Taylor serisinin ikinci mertebe terimi tahmine de eklenmelidir:

$$y = f(x_1, \dots, x_N) + \tfrac12\sum_i\sum_j \frac{\partial^2 f}{\partial x_i\,\partial x_j}\,u(x_i, x_j).$$

Bu, GUM Denklem (H.10)'dur; bağımsız girdilerde yalnızca ∂²f/∂xᵢ² u²(xᵢ) terimleri kalır. Program bu terimi her zaman
hesaplar (JSON sonuçlarında `second_order_estimate_term`). `"higher_order": true` ile terimi y'ye ekler ve aralığı
düzeltilmiş tahmine ortalar. Seçenek kapalıyken terim u_c(y)'nin onda birini aşarsa rapor uyarır. JCGM 101 9.4'ün
karşılaştırma kaybı δY = X₁² + X₂² için düzeltilmiş tahmin analitik ortalamaya eşittir (x₁ = 0'da 50·10⁻⁶); birinci
mertebe tahmin 0 ise geçersizdir (JCGM 101 9.4.2.2.8). GUM H.1'de terim, Amd.1'in belirttiği gibi sıfırdır.

**İlişkili girdiler.** GUM yüksek mertebe varyans terimlerini yalnızca bağımsız girdiler için verir; bu nedenle GUM-5
Örnek 16 ilişkili yansıma katsayılarına bunları uygulamaz. Kovaryans matrisi Σ olan normal dağılımlı girdiler için
aynı Taylor açılımı şunu verir:

$$u_c^2(y) = \mathbf c^\top\Sigma\,\mathbf c + \tfrac12\,\mathrm{tr}\big((H\Sigma)^2\big) + \sum_{i,j,k,l} c_l\,f_{ijk}\,\Sigma_{li}\,\Sigma_{jk}$$

(Mana ve Pennecchi, *Metrologia* 44 (2007) 246). Burada H ikinci türevler matrisi, f_ijk ise üçüncü türevlerdir.
Program bunu `"higher_order": true` olduğunda her zaman kullanır; bağımsız girdilerde 5.1.2 notuna indirgenir.
r = 0,9 olan karşılaştırma kaybı için x₁ = 0, 0,010 ve 0,050'de u = 67, 121 ve 505·10⁻⁶ verir; bunlar GUM-5
Tablo 16.2'nin analitik değerleridir.

**Serinin yetmediği yer.** Yüksek mertebe terimler bir serinin sonraki terimleridir ve negatif olabilir.
Y = X − X³/6 modelinde x = 0 ve u(x) = 2 için birinci mertebe varyans 4, üçüncü türevi içeren terim −16'dır:
toplam bir varyans değildir. Program bu durumda iki sayıyı da veren bir hata ile durur. Böyle bir model
`"higher_order": true` olmadan (o zaman `beyond_second_order` uyarısı verilir, 3.9) ve Monte Carlo yöntemiyle
değerlendirilir.

## 3.6 Serbestlik dereceleri ve Welch–Satterthwaite formülü

Birleşik standart belirsizliğin **etkin serbestlik derecesi** (GUM G.4.1, Eş. G.2b):

$$\nu_\text{eff} = \frac{u_c^4(y)}{\sum_i u_i^4(y)/\nu_i}.$$

ν = ∞ olan girdiler (B tipi değerlendirmelerin çoğu) paydaya katkıda bulunmaz. Program, t dağılımına bakmadan
önce varsayılan olarak ν_eff'i bir alt tam sayıya keser; bu, GUM'un verdiği iki yoldan biridir (G.4.1 not 1:
ara değer bulma veya kesme). `"dof_rounding": "exact"` kesirli değeri kullanır. Üç ayrıntı. Bir tam sayıdan
yalnızca aritmetiğin yuvarlaması kadar ayrılan bir değer (tam sayının 10⁻¹² yakınında; örneğin 4 için
3,9999999999999996) bir alttaki değil o tam sayıdır. 1'in altındaki bir değer olduğu gibi kullanılır, çünkü
kesme 0 serbestlik derecesi verirdi. ν_eff ayrıca bağımsız bileşenler için geçerli olan sınırlar içinde
tutulur: Σνᵢ'den büyük (Eş. G.2c) ve en küçük νᵢ'den, her girdinin en az bir serbestlik derecesi varsa 1'den
küçük alınmaz. Formül bu sınırların dışına yalnızca sonlu ν'li korelasyonlu girdiler u_c(y)'de birbirini
götürdüğünde çıkar — aşağıdaki durum; formül bu durumda geçerli değildir ve program uyarır — ve orada verdiği
değer (örneğin ν_eff = 0,1; %95 için kapsam faktörü 1,7 × 10¹²) ölçüm hakkında bir şey söylemez.

**İlişkili girdiler.** G.2b eşitliği girdilerin bağımsız olduğunu varsayar. Sonlu ν'li iki girdi ilişkiliyse
program eşitliği yine uygular ve uyarır. Bir durum ise tam olarak ele alınır: bir analitin ve iç standardının
eşli okumalarının ortalamaları gibi **aynı veri kümesinden** değerlendirilen girdiler, ortak ν'li bir
*topluluk* (ensemble) oluşturur. Modelde `"ensembles": [["AE", "AISE"]]` olarak tanımlanan topluluk, paydada
tek bileşen sayılır. Bu bileşenin varyansı kovaryanslar dahil Σ_{i,j∈E} c_i c_j u(x_i, x_j), serbestlik
derecesi ise ortak ν'dir (Willink, *Metrologia* 44 (2007) 340, §4.1.1). Bu nedenle tek bir topluluk, korelasyon
ne olursa olsun tam olarak kendi ν'sini verir. Topluluk içindeki ya da ν'si sonsuz iki girdi arasındaki
korelasyonlar uyarı vermez. Kütüphanedeki `gum5-e2-benzo-a-pyrene` ve `gum5-e2-benzo-a-pyrene-ensemble`
projeleri farkı gösterir: ν_eff = 5,2'ye karşı 2,1; k = 2,5'e karşı 4,1.

## 3.7 Kapsam faktörü ve genişletilmiş belirsizlik

**Genişletilmiş belirsizlik** U = k u_c(y), ölçülen büyüklüğe makul olarak atfedilebilecek değerlerin büyük
bir p kesrini içermesi beklenen y ± U aralığını tanımlar (GUM 6.2, 6.3).

* `"coverage_probability": 0.95` (varsayılan) ile k = t_p(ν_eff), iki taraflı Student t kantilidir (GUM G.3,
  G.4). ν_eff = ∞ için k = 1,96.
* EA-4/02, t(∞) = 2'nin tam olarak sağlandığı p = %95,45'i kullanır; Tablo E.1
  `"coverage_probability": 0.9545` ile yeniden üretilir.
* `"coverage_factor": 2` ile faktör sabittir ve program normal dağılım varsayımı altında karşılık gelen kapsam
  olasılığını (%95,45) belirtir.

**Normal varsayımı geçerli olmadığında.** Normal olmayan tek bir bileşen baskınsa çıktı dağılımı normalden çok
uzaktır ve k = 2 ciddi biçimde yanlış olabilir. EA-4/02 (S9, S10) bir veya iki baskın dikdörtgen katkı için
kural verir (yamuk çıktı; tek dikdörtgen terim için k = 1,65, β = 0,33 için 1,83); ancak genel ve daha
güvenilir çözüm, kapsam aralığını doğrudan veren Monte Carlo yöntemidir.

UKAS M3003 (Ek C) yaygın bir durumu, örneğin dijital bir göstergenin çözünürlüğü gibi tek bir baskın
dikdörtgen terimi, diğer terimleri normal kabul ederek ele alır. `"dominant_rectangular": true` ile program en
büyük dikdörtgen katkı u_R'yi bulur, u_N = √(u_c² − u_R²) alır ve iki dağılımın konvolüsyonu için
P(|R + N| ≤ k u_c) = p eşitliğini çözer. Bu, p = %95,45 için M3003 C.7 tablosunu yeniden üretir: u_N = 0 için
k = 1,65, u_N/u_R = 0,35 için 1,77, 0,70 için 1,90 ve dikdörtgen terim artık baskın değilken 2,00. Rapor girdiyi
ve oranı belirtir. M3003 C.5 örneğinde (`m3003-c5-dvm-dominant-rectangular` kütüphane projesi) Monte Carlo
aralığı bulunan y ± U ile uyuşur.

## 3.8 Bütçenin okunması

* Tek bir girdinin **varyans payı** %100'e yakınsa sonuç o girdi kadar iyidir; diğerleri önemsizdir. %2'lik bir
  katkıyı iyileştirmek hiçbir şeyi değiştirmez.
* Belirsiz bir girdinin **sıfır duyarlılık katsayısı** bir uyarı işaretidir: ikinci mertebe terimlerin veya
  Monte Carlo yönteminin gerekip gerekmediğini kontrol ediniz (3.5). Girdi bir standart belirsizlik kadar
  değiştiğinde model değeri değiştiği hâlde ikinci mertebe terim de sıfırsa (0'da |x| gibi bir köşe, bir
  basamak, 0'da x³), program belirsizliğin yayılımı yasasının bu katkıyı görmediğini bildirir (`unseen_dependence`); bu
  katkıyı yalnızca Monte Carlo yöntemi değerlendirir.
* **İşaretli katkılar** (cᵢu(xᵢ) < 0) yalnızca korelasyonlar aracılığıyla önem taşır; kareleri toplanır.
* Yaklaşık 10'un altındaki **etkin serbestlik dereceleri** kapsam faktörünü belirgin biçimde artırır; baskın A
  tipi girdinin daha fazla gözlemi bunu azaltır.

İncelenecek örnekler: QUAM A1–A3 (çarpımlar ve bölümler), A7 (33 girdili büyük bir model), GUM H.1 (serbestlik
dereceleri ve %99 kapsam), EA-4/02 S4 ve S13 (ikinci mertebe terimler), S12 (Welch–Satterthwaite).

## 3.9 GUM sonucunun uyarıları

Belirsizliğin yayılımı yasası, tahmin değerlerinde türevi alınabilen her model için bir sayı verir. Bu sayıya güvenilmemesi
gereken durumlar sonuçla birlikte bildirilir: raporda "Uyarılar" başlığı altında, makinece okunabilir
sonuçlarda her biri bir `code` ve bir `message` ile `gum.warnings` alanında.

| Uyarı (kod) | Koşul | Ne yapılmalı |
|---|---|---|
| `zero_sensitivity` | belirsizliği olan bir girdinin duyarlılık katsayısı tahmin değerlerinde sıfırdır ve model orada eğridir; yüksek mertebe terimler olmadan ileti, birinci mertebe değerlendirmenin kaçırdığı varyans payını verir (3.5) | yüksek mertebe terimleri etkinleştiriniz veya Monte Carlo yöntemini kullanınız |
| `zero_sensitivity` (yüksek mertebe terimlerle) | u_c(y) yalnız yüksek mertebe terimlerden gelir: bu terimlerin Welch–Satterthwaite formülünde serbestlik derecesi yoktur ve kapsam faktörü normal dağılımınkidir; çıktı büyüklüğünün bu dağılıma uyması gerekmez | kapsam aralığını Monte Carlo yöntemiyle doğrulayınız |
| `nonlinear_estimate` | tahminin ikinci mertebe terimi u_c(y)'nin onda birini aşar ve yüksek mertebe terimler etkin değildir (etkinken terim tahminin parçasıdır, 3.5) | yüksek mertebe terimleri etkinleştiriniz veya Monte Carlo yöntemini kullanınız |
| `unseen_dependence` | bir girdi bir standart belirsizlik kadar değiştiğinde model değeri u_c(y)'nin onda birinden fazla değişir, ancak birinci ve ikinci türevleri tahmin değerlerinde sıfırdır: bir köşe (0'da \|x\|), bir basamak, 0'da x³ | Monte Carlo yöntemini kullanınız |
| `beyond_second_order` | girdiler tek tek, çiftler hâlinde veya hep birlikte bir standart belirsizlik kadar değiştiğinde üçüncü veya daha yüksek mertebeden terimler model değerini u_c(y)'nin onda birinden fazla değiştirir (sıfırda X₁²·X₂: bütün birinci ve ikinci türevler sıfırdır; yüksek mertebe terimlerle de onlarsız da u_c(y) = 0) | Monte Carlo yöntemini kullanınız; GUM'un yüksek mertebe terimleri bu terimlerin yalnız bir bölümünü içerir |
| `cancellation` | katkılar korelasyon yoluyla birbirini götürür ve u_c(y)'nin altıdan az anlamlı basamağı kalır (3.4) | korelasyon katsayılarını denetleyiniz veya modeli birbirini götürmeyen büyüklük cinsinden yazınız |
| `model_rounding` | model değerinin yuvarlama hatası u_c(y)'nin onda birini aşar: modelde büyük terimler birbirini götürür (tahminleri 10¹⁵ u dolayında olan X₁ − X₂) veya tahminler belirsizliklerine göre o kadar büyüktür ki yaklaşık 16 anlamlı basamak taşıyan kayan noktalı sayılar bu belirsizlikleri çözemez | modeli ve girdileri bir referans değerden farklar cinsinden yazınız; ileti hatanın büyüklüğünü verir; tahmin ve Monte Carlo yönteminin model değerleri bu kadar belirsizdir |
| `undefined_near_estimates` | tahminlerden bir standart belirsizlik veya bunun yarısı kadar uzakta, girdi büyüklüklerinin alabileceği değerlerde modelin sonlu bir değeri yoktur (tahmini sıfırın bir standart belirsizlikten az üstünde olan √X veya ln X; tahmini sıfırdan bir standart belirsizlik uzakta olan 1/X) | modeli veya girdilerin dağılımlarını, örneğin sınırlı bir dağılım kullanarak gözden geçiriniz; yayılım yasası modeli yalnız tahminlerde kullanır; Monte Carlo yöntemi ise model değeri sonlu olmayan bir denemede durur |
| `higher_order_non_gaussian` | yüksek mertebe terimler normal olmayan girdilerle istenmiştir (3.5) | Monte Carlo yöntemiyle doğrulayınız |
| `welch_satterthwaite_correlated` | Welch–Satterthwaite formülü sonlu serbestlik dereceli korelasyonlu girdilere uygulanmıştır (3.6) | etkin serbestlik derecesi yaklaşıktır |
| `estimate_outside_bounds` | tahmin, ölçülen büyüklük için verilen fiziksel sınırların dışındadır (çıktının `lower_bound`, `upper_bound` alanları, 6.3b) | y ± U aralığı sınırlarda kesilir veya hiçbir bölümü sınırların içinde değilse verilmez; sınırlarla kısıtlanmış Monte Carlo sonucunun raporlanmasını değerlendiriniz. Monte Carlo yöntemi çalıştırılmamışsa ve tahmin sınırların U'dan daha fazla dışındaysa model ile sınırlar birbiriyle çelişir: modeli, girdileri ve sınırları gözden geçiriniz (bir Monte Carlo çalıştırması sınırların içinde kalan model değerleri gerektirir; yoksa hata ile sonlanır) |
| `not_validated` | Monte Carlo yöntemi çalıştırılmıştır ve kapsam aralığını doğrulamamaktadır (4.4) | JCGM 101 8.1.1'in önerdiği gibi bunun yerine Monte Carlo sonucunun kullanılmasını değerlendiriniz; sonuç ifadesi bunu belirtir ve o sonucu verir |
| `validation_inconclusive` | Monte Carlo yöntemi çalıştırılmıştır ve denemeleri kapsam aralığının doğrulanıp doğrulanmadığına karar vermeye yetmemektedir (4.4) | ileti, kararın beklendiği deneme sayısını tahmin eder: deneme sayısını sabit olarak bu değere çıkarınız, önerildiği yerde olasılıksal simetrik aralığı kullanınız veya anlamlı basamak sayısını azaltınız; GUM belirsizlik yaklaşımının sonucu geçerliliğini korur |

`unseen_dependence` ve `beyond_second_order` türev kullanılmadan, model tahmin değerlerinden bir standart
belirsizlik (ve yarısı) uzakta hesaplanarak bulunur: her girdi için, her girdi çifti için iki bağıl işaretle
(belirsizliği olan en çok 48 girdiye kadar) ve, böyle üç veya daha çok girdi varsa, hepsi birlikte ve ayrıca on
beş sabit işaret örüntüsü için. Bunlar birer yoklamadır, kanıt değildir: incelenen bütün yönlerde sıfır olan bir
terim bulunmaz ve bir model, bir standart belirsizlikten daha uzakta doğrusallıktan çok ayrılabilir. GUM
sonucunun denetimi yine Monte Carlo yöntemiyle karşılaştırmadır (4.4). Çok çıktılı bir modelde aynı uyarılar her
çıktı için verilir; örtük bir modelde ise `not_linear` (13.2). Sonuç bu uyarılardan birini taşıdığında `kapsam
run --strict` 1 çıkış koduyla biter (2.2).

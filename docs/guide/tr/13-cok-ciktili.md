# 13. Birden çok çıktı büyüklüğü (JCGM 102)

Birçok ölçüm aynı girdi büyüklüklerinden birden fazla sonuç verir. Örnekler: bir empedansın direnci ve
reaktansı, karmaşık bir büyüklüğün genliği ve fazı, tek bir kalibre termometreyle ölçülen birkaç sıcaklık. Bu
sonuçların tahminleri koreledir; onları kullanan sonraki bir hesap standart belirsizliklerin yanında
kovaryanslara da ihtiyaç duyar. `multivariate` bölümü bu amaçla JCGM 102:2011'i (GUM Ek 2) uygular. Bu Ekin
6., 7. ve 9. maddelerindeki örneklerle doğrulanmıştır (`jcgm102-*` kütüphane projeleri).

## 13.1 Modeller

- **Açık model** Y = f(X): `model` bölümünde olduğu gibi her çıktının kendi ölçüm fonksiyonu vardır.
- **Örtük model** h(Y, X) = 0 (`"implicit": true`): her çıktı için girdilerde ve çıktılarda sıfıra eşit bir
  denklem ve bir başlangıç değeri verilir. Program denklemleri kesin türevlerle Newton yöntemiyle çözer.
  Örneğin direnç termometresinin R₀(1 + Aθ + Bθ²) − r R_S = 0 denklemi θ için bir formüle dönüştürülmek
  zorunda değildir (9.5.2.4 not).

Girdi büyüklükleri bir model projesindeki gibi belirtilir. Bunlara ek olarak girdiler n takım eşzamanlı
gösterge değerinden oluşan bir seriden gelebilir (`indications`, 5.3.2). Tahminleri ortalamalardır.
Kareler ve çarpımlar toplamı matrisi M kovaryans matrisini verir:

- GUM yaklaşımı için U_x = M/(n(n − 1)) (`"covariance": "mean"`) veya çok değişkenli t dağılımının kovaryans
  matrisi, ν = n − N ile M/((ν − 2)n) (`"covariance": "t"`, 9.4.2.5);
- Monte Carlo yöntemi için S = M/ν ile çok değişkenli t dağılımından, t_ν(x̄, S/n), çekilişler (5.3.2.4).

İfadelerde dört bölgeli ters tanjant `atan2(y, x)` kullanılabilir. Bu fonksiyon karmaşık bir büyüklüğün
fazını (−π, π] aralığında verir (9.3.1.1 not).

## 13.2 GUM belirsizlik yaklaşımı (Madde 6)

U_y = C_x U_x C_xᵀ; burada C_x, ∂f_j/∂X_i duyarlılık katsayılarının m × N matrisidir (formül 3). Örtük
modelde C_y = ∂h/∂Y ve C_x = ∂h/∂X ile C_y U_y C_yᵀ = C_x U_x C_xᵀ'dir (formül 8). Program
∂Y/∂X = −C_y⁻¹ C_x duyarlılıklarını C_y'nin tersini alarak değil, doğrusal sistemi çözerek bulur (Ek B).

Rapor şunları verir:

- tahminler ve standart belirsizlikleri;
- korelasyon matrisi;
- duyarlılık matrisi;
- N(y, U_y) Gauss dağılımı için iki %95 kapsam bölgesi (6.5):
  - **hiper-elipsoit** (η − y)ᵀ U_y⁻¹ (η − y) ≤ k_p²; k_p², χ²_m dağılımının p-kantilidir (Tablo 1: m = 2
    için 2,45);
  - **hiper-dikdörtgen** y_j ± k_q u(y_j); m aralığın her birinin kapsam olasılığı q = 1 − (1 − p)/m'dir
    (Tablo 2: m = 2 için 2,24). Bu bölgenin kapsam olasılığı en az p'dir.

İki çıktı varsa her iki bölgenin alanı da verilir.

U_y'nin elemanları birbirini götürebilen çarpımların toplamıdır (r(X₁, X₂) = 1 ile Y = X₁ − X₂). Bunlar tek
çıktılı modeldeki gibi oluşturulur (3.4): her çarpım yuvarlama hatası olmadan, toplam terimleri arasında
yuvarlama yapılmadan. Böylece U_y yapısı gereği simetriktir ve bir varyans, terimlerinin yuvarlaması yüzünden
negatif çıkmaz.

**Uyarılar.** Belirsizliğin yayılımı yasası burada birinci mertebedendir; JCGM 102 yüksek mertebe terim vermez. Yasanın
göremediği durumlar her çıktı için tek çıktılı modelin uyarılarıyla bildirilir (3.9); her ileti çıktının adıyla
başlar: `zero_sensitivity`, `nonlinear_estimate`, `unseen_dependence`, `beyond_second_order` ve `cancellation`.
Örtük bir modelde Y_j için iki kez türevi alınabilecek bir ifade yoktur. Bunun yerine model, tahmin
değerlerinden bir standart belirsizlik uzakta, aynı yönlerde (her girdi, girdi çiftleri, hepsi birlikte) çözülür
ve her çıktı, duyarlılık katsayılarının verdiği değerle karşılaştırılır; u(y_j)'nin onda birini aşan bir fark
ya da u(y_j) = 0 iken herhangi bir fark `not_linear` olarak bildirilir. Makinece okunabilir sonuçlarda uyarılar,
her biri `output`, `code` ve `message` ile `multivariate.gum.warnings` alanındadır; iletiler çıktının standart
belirsizliğini, u(Y_j)'yi adlandırır. Çare Monte Carlo yöntemidir; korelasyon katsayılarının veya modelin
biçiminin gözden geçirilmesini isteyen `cancellation` (3.9) bunun dışındadır. JCGM 102 9.3'teki koordinat
dönüşümü bunları gösterir: u = 0,01 ile (0,001; 0) noktasında genlik `nonlinear_estimate` ve
`beyond_second_order`, faz `zero_sensitivity` ve `unseen_dependence` uyarılarını taşır ve Monte Carlo yöntemi
iki kapsam bölgesini de doğrulamaz.

## 13.3 Monte Carlo yöntemi (Madde 7)

Girdilerin aynı çekilişleri tüm çıktılar için hesaplanır; böylece çıktılar arasındaki korelasyonlar doğrudan
çekilişlerden çıkar. Tahmin ve kovaryans matrisi, çekilişlerin ortalaması ve örnek kovaryans matrisidir
(7.6). Kapsam faktörleri şöyle bulunur:

- **k_p** (7.7.2): her çekiliş U_y = LLᵀ ile ẙ_r = L⁻¹(y_r − y) biçimine dönüştürülür. k_p, çekilişlerin p
  oranının aşmadığı |ẙ_r| uzaklığıdır.
- **k_q** (7.7.3): aynı yöntem, max_j |y_j,r − y_j|/u(y_j) uzaklığıyla.
- **en küçük kapsam bölgesi**, iki çıktı için (7.7.4): alanı 100 × 100'lük bir ağ üzerinde yaklaşık olarak
  hesaplanır.
- **GUM bölgelerinin kapsaması**: Monte Carlo çekilişlerinin bu bölgelerin içine düşen oranı.

Uyarlamalı yöntem (7.8.3) her biri max(10⁴, 100/(1 − p)) denemelik en az on bir parti çalıştırır. Parti
sonuçlarının ortalamasının standart sapmasının iki katı her sonuç için sayısal tolerans içinde kaldığında
durur: tahminler, standart belirsizlikler, korelasyon matrisinin en büyük özdeğeri, k_p ve k_q. On bir partiye
izin vermeyen bir `max_trials` hatadır; bir parti daha `max_trials` sınırını aşacağı için sonuçlar kararlı
hâle gelmeden duran yöntem `not_converged` uyarısını verir (4.6).

## 13.4 Doğrulama (Madde 8)

Her iki yöntem aynı kapsam olasılığıyla çalıştırıldığında GUM sonuçları Monte Carlo sonuçlarıyla
karşılaştırılır (8.3). Karşılaştırılan büyüklükler y_j, u(y_j), korelasyon matrisinin λ_maks değeri, k_p ve
k_q'dur. Toleranslar Monte Carlo değerlerinden `validation_ndig` anlamlı basamakla (varsayılan 2) oluşturulur.

Tek çıktılı modelde olduğu gibi (4.4) bir fark, denemelerin Monte Carlo sonucunda bıraktığı standart hata göz
önüne alınarak toleransıyla karşılaştırılır; JCGM 102 8.3 not 3, Monte Carlo sonuçlarını toleransların beşte
biriyle ister. Standart hatalar çekilişlerin bloklarından bulunur: her blok, çalıştırmanın tümü gibi özetlenir
ve blok sonuçlarının standart sapmasının blok sayısının kareköküne bölümü standart hatadır (en az
100/(1 − p) çekilişlik en çok 64 blok; böyle sekizden az blok varsa standart hata yoktur ve hiçbir şey karara
bağlanmaz). Rapordaki tablo her karşılaştırmanın farkını, toleransını, standart hatasını ve sonucunu —
tolerans içinde, tolerans dışında veya karar verilemedi — verir; rapor hiper-elipsoit ve hiper-dikdörtgen için
kararı belirtir: doğrulandı, doğrulanmadı veya karar verilemedi. Bir bölgenin kararı, kapsam faktörünün
yanında tahminleri, standart belirsizlikleri ve λ_maks değerini de kapsar. Örneğin dikdörtgen ortak etkili
toplamalı modelde (9.2.3) tahminler, belirsizlikler ve korelasyon uyuşur, ancak kapsam bölgelerinin hiçbiri
uyuşmaz: GUM'un k_p değeri 2,45, Monte Carlo yöntemininki 2,38'dir.

Sonuçlar tek çıktılı modeldeki gibi verilir: GUM belirsizlik yaklaşımının sonuçları ve, Monte Carlo yöntemi
bunları doğrulamıyorsa, yanlarında o yöntemin sonuçları; ayrıca farklı olan büyüklükleri adlandıran ve JCGM 102
8.1'in Monte Carlo sonuçlarının kullanılmasının değerlendirilmesi önerisine atıf yapan `not_validated` uyarısı
(`multivariate.gum.warnings` içinde, `"output": null` ile). Karar verilemeyen bir karşılaştırma GUM belirsizlik
yaklaşımının sonuçlarını olduğu gibi bırakır ve `validation_inconclusive` uyarısını verir; bu uyarı karara
bağlanmayan büyüklükleri adlandırır ve kararın beklendiği deneme sayısını tahmin eder (bu standart hatalar
M^(−1/2) ile azalır); bu sayının sabit deneme sayısı olarak verilmesini veya anlamlı basamak sayısının
azaltılmasını önerir. `kapsam run --strict`, başka her uyarıda olduğu gibi bu ikisinde de 1 çıkış koduyla
biter.

## 13.5 Dikkat edilecek noktalar

- Bir çıktı diğerlerine tam olarak bağlıysa U_y tekildir ve hiper-elipsoit tanımlı değildir. Örneğin
  empedans için Z² = R² + X²'dir (9.4.2.3 not 2). Belirsizliğin yayılımı yasası bir çıktıya sıfır standart
  belirsizlik verdiğinde de durum aynıdır. Program bu durumda bir kapsam faktörü yerine tekilliği bildirir
  (`k_ellipsoid` `null` olur), k_p'yi karşılaştırmanın dışında bırakır ve hiper-dikdörtgeni verir. Yalnız GUM
  belirsizlik yaklaşımı için tekil olan bir kovaryans matrisi, Monte Carlo yönteminin hiper-elipsoidini
  yerinde bırakır.
- Gösterge değerleri azsa çok değişkenli t dağılımının kuyrukları kalındır. ν < 4 için Monte Carlo standart
  sapmaları ve korelasyonları M^(−1/2) yerine M^(−(1 − 2/ν)) hızıyla yakınsar: 9.4'te (ν = 3) 10⁶ denemeyle
  1–6 tohumları u(R) için 0,128 Ω ile 0,136 Ω arasında değerler verir, tek tek tohumlar çok daha büyük
  değerler verebilir (207 tohumuyla 0,249 Ω). Program bu girdileri bir uyarıda adlandırır (4.6); ν ≤ 2 için
  kovaryans matrisi yoktur.
- Modelin bir tekilliği yakınında GUM sonuçları büyüklük mertebeleri kadar yanlış olabilir; sıfıra yakın
  karmaşık bir büyüklüğün fazında olduğu gibi (9.3). Bu durumda elips ve dikdörtgen uygun kapsam bölgeleri
  değildir (9.3.4.4).
- Ekte bulunan noktalar araştırma günlüğüne kaydedilmiştir (F50, F51):
  - 7.7.2 örneğinde basılı matrisler Cholesky çarpanının ve tersinin devrikleridir;
  - Tablo 8'deki 6. takım, 1–5. takımların yuvarlanmış ortalamasıdır.

# Kullanılabilirlik testi planı

> **Kısaca:** 5 kişiye uygulamada 6 görev verilir; yaparken aklından geçenleri sesli söylemesi istenir, moderatör susup not alır. Sonunda 10 soruluk SUS anketi doldurulur.

## 1. Amaç

1. Kullanıcı bir bağışı bulup talep edebiliyor mu?
2. Talebinin hangi aşamada olduğunu ve buluşmanın nerede olduğunu anlıyor mu?
3. Teslim kodunun ne işe yaradığını anlıyor mu?
4. İlan vermeyi yardımsız bitirebiliyor mu?
5. "Haftalık başvuru hakkı" anlaşılıyor mu?
6. Uygulama ona güvenli hissettiriyor mu?

Ayrıca değerlendirmedeki iki bulgu sınanır: tanıtım panelinin ilanları aşağı itmesi (B9) ve okunmamış sayısının fark edilmesi (B2).

## 2. Hazırlık

- Bilgisayarda API demo veriyle çalışsın (`python -m tools.seed_demo`, `uvicorn api.main:create_app --factory --host 0.0.0.0`).
- Katılımcı telefonundan bilgisayarın ağ adresine girer ya da uygulama yayındaki adresten açılır.
- Her katılımcıdan önce veritabanı demo hâline döndürülür (önceki katılımcının talebi kalmasın).
- Hesap: **ayse@demo.destekol.com.tr**, parola **Demo12345** (Ayşe'nin bağışçı hikâyesi), G4 için **mehmet@demo.destekol.com.tr**.

## 3. Katılımcılar (5 kişi)

Proje ekibinden olmasın; ekip ekranları zaten biliyor.

| Kod | Profil | Persona |
|---|---|---|
| K1 | Üniversite öğrencisi | Mehmet |
| K2 | Üniversite öğrencisi, teknolojiyle arası pek iyi değil | Mehmet |
| K3 | 20-35 yaş, çalışan | Ayşe |
| K4 | 45 yaş üstü | Ayşe / Zeynep |
| K5 | Dernek ya da öğrenci kulübü gönüllüsü | Zeynep |

Nielsen'in araştırmasına göre 5 kullanıcı, sorunların büyük kısmını ortaya çıkarmaya yeter.

## 4. Görevler

Görevler **ekrandaki kelimeleri kullanmadan** okunur ("Talep et'e bas" denmez).

| # | Görev (katılımcıya okunur) | Hesap | Başarı ölçütü | Hedef süre |
|---|---|---|---|---|
| G1 | "Bir dernek erzak kolisi dağıtıyor. Ailen için 2 tane iste." | Ayşe | Erzak kolisinde 2 adetlik talep gönderildi | 60 sn |
| G2 | "Bu hafta daha kaç kez bir şey isteyebileceğini bul." | Ayşe | Hak sayısını doğru söyledi (İlanlarım) | 30 sn |
| G3 | "Montunu isteyen biri var. Onunla nerede buluşacaksın?" | Ayşe | "PTT Sivas Merkez Şube" dedi | 40 sn |
| G4 | "Buluşma yerine geldin. Montu alabilmek için ne göstermen gerekiyor?" | Mehmet | "Teslim kodumu göster"i açtı | 30 sn |
| G5 | "Evde kullanmadığın bir çalışma sandalyesi var. Bağışlamak için ilan ver." | Ayşe | Formu bitirip gönderdi | 120 sn |
| G6 | "Sana gelen son haberlerin neler olduğuna bak." | Ayşe | Bildirimleri açtı (zili buldu) | 20 sn |

**K5 için ek görev (masaüstü):** "Derneğinize gelen talepleri bulun ve birini onaylayın." (Dernek hesabıyla, `dernek@demo.destekol.com.tr`)

## 5. Moderatör metni

> "Katıldığın için teşekkürler. Bugün Destekol adında bir bağış uygulamasını deneyeceğiz. **Test edilen sen değilsin, uygulama.** Zorlandığın her yer bizim düzeltmemiz gereken bir yer.
>
> Sana birkaç görev vereceğim. Yaparken aklından geçenleri sesli söylersen çok yardımcı olur: 'Şuraya basacağım çünkü...', 'Bu ne demek anlamadım...' gibi. Ben çoğunlukla sessiz kalacağım, çünkü gerçek hayatta yanında kimse olmayacak.
>
> Notlarda adın geçmeyecek. Ekranı kaydetmemde sakınca var mı?"

**Görev sırasında:** Takılınca hemen yardım edilmez, "Burada ne bekliyordun?" diye sorulur. 2 dakikayı geçen ya da bırakılan görev "başarısız" sayılır. "Doğru mu yaptım?" sorusuna "Sence oldu mu?" diye karşılık verilir.

**Görevlerden sonra:**
1. "Bu uygulamayı kullanırken kendini güvende hissettin mi? Neden?"
2. "En kafa karıştırıcı şey neydi?"
3. "Bir arkadaşına bu uygulamayı nasıl anlatırdın?"

## 6. Ölçülecekler

| Ölçüt | Nasıl | Hedef |
|---|---|---|
| Görev başarısı | Başarılı / yardımla / başarısız | Her görevde en az 4/5 |
| Süre | Kronometre | Tablodaki hedef |
| Hata | Yanlış sayfaya gitme, yanlış butona basma | Görev başı ortalama ≤ 1 |
| SUS puanı | Aşağıdaki anket | ≥ 68 |

## 7. SUS anketi

1 (kesinlikle katılmıyorum) ile 5 (kesinlikle katılıyorum) arası.

| # | İfade |
|---|---|
| 1 | Bu uygulamayı sık sık kullanmak isterim. |
| 2 | Uygulamayı gereksiz yere karmaşık buldum. |
| 3 | Uygulamanın kullanımı kolaydı. |
| 4 | Bu uygulamayı kullanabilmek için teknik birinin yardımına ihtiyaç duyarım. |
| 5 | Uygulamadaki özelliklerin iyi bir araya getirildiğini düşünüyorum. |
| 6 | Uygulamada çok fazla tutarsızlık olduğunu düşünüyorum. |
| 7 | Çoğu insanın bu uygulamayı çok hızlı öğreneceğini düşünüyorum. |
| 8 | Uygulamayı kullanmayı çok zahmetli buldum. |
| 9 | Uygulamayı kullanırken kendimden emin hissettim. |
| 10 | Kullanmaya başlamadan önce çok şey öğrenmem gerekti. |

**Hesaplama:** tek numaralı sorularda (puan − 1), çift numaralılarda (5 − puan); 10 sonucu topla, 2,5 ile çarp. Sonuç 0-100; 68 ortalamadır.

Örnek: 4, 2, 5, 1, 4, 2, 4, 1, 4, 2 → tekler 3+4+3+3+3 = 16, çiftler 3+4+3+4+3 = 17 → (16 + 17) × 2,5 = **82,5**.

Sonuçlar [`test-sonuclari-sablonu.md`](test-sonuclari-sablonu.md) kopyalanarak yazılır. Sonuçlar yalnız gerçek oturumlardan girilir.

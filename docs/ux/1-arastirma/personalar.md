# Personalar

> **Persona nedir?** Hedef kullanıcı grubunu temsil eden, adı ve hikâyesi olan kurgusal kişi. Ekip "kullanıcı" gibi soyut bir kelime yerine "Mehmet bunu anlar mı?" diye somut soru sorabilsin diye kullanılır.
>
> **Dürüstlük notu:** Bunlar **proto-persona**: gerçek kullanıcı görüşmesinden değil, uygulamanın kapsamından ve demo verisindeki kişilerden çıkarılan **varsayımlar**. Kullanılabilirlik testinde ([`../5-test/kullanilabilirlik-test-plani.md`](../5-test/kullanilabilirlik-test-plani.md)) gerçek kişilerle sınanacak; yanlış çıkanlar düzeltilecek.
>
> İsimler bilerek demo hesaplarla aynı (`tools/seed_demo.py`): ekran görüntüleri, personalar ve testler aynı hikâyeyi anlatır.

## Ayşe Kaya: fazlası olan komşu

| | |
|---|---|
| **Durum** | 23 yaşında, Sivas Merkez'de yaşıyor, çalışıyor |
| **Teknoloji** | Akıllı telefonu her gün kullanıyor; alışveriş ve ilan uygulamalarına alışkın |
| **Destekol'da** | Kışlık mont ve ders kitabı bağışlıyor; gerektiğinde erzak alabilir |

**Hedefleri:** Kullanmadığı eşyanın çöpe gitmeden işe yaraması; bunu birkaç dakikada yapmak.

**Kaygıları:** "Yabancı biri evime mi gelecek?", "Telefon numaram görünecek mi?", "Verdiğim şey gerçekten ihtiyacı olana mı gidiyor?"

**Uygulamada karşılığı:** İlan formu tek ekran ve varsayılanlar dolu; buluşma güvenli noktada, konum ~1 km yuvarlanmış; iletişim uygulama içi mesajla; teslimde puan ve "İlk Adım" rozeti.

## Mehmet Demir: ihtiyacını söylemeye çekinen öğrenci

| | |
|---|---|
| **Durum** | Üniversite öğrencisi, yurtta, bütçesi kısıtlı |
| **Teknoloji** | Telefonu çok iyi kullanıyor; bilgisayarı yok |
| **Destekol'da** | Çoğunlukla alıyor: mont talebi, "Ders için dizüstü bilgisayar" ihtiyaç ilanı |

**Hedefleri:** Ders için gereken şeye ulaşmak; bunu "yardım dilenen" gibi hissetmeden yapmak.

**Kaygıları:** "İhtiyacımı herkesin önünde yazmak utandırıcı.", "Talebim onaylandı mı, ne zaman alacağım?", "Gidemezsem başım derde girer mi?"

**Uygulamada karşılığı:** Eşit dil ("İhtiyacım var", "destek teklifi"); öğrenci rozeti olumlu kimlik; talep kartında tokalaşma çubuğu ve bildirimler; haftalık hak İlanlarım'da görünür; vazgeçmek için "İptal".

## Zeynep Arslan: dernek gönüllüsü

| | |
|---|---|
| **Durum** | Örnek Yardım Derneği'nde gönüllü koordinatör |
| **Teknoloji** | Masaüstünde e-posta ve tablo; telefonda mesajlaşma |
| **Destekol'da** | "Erzak kolisi, 20 adet" gibi toplu bağışları dağıtıyor |

**Hedefleri:** Kolileri adil dağıtmak, kimin ne aldığını kayıt altında tutmak, mesajlaşma gruplarındaki dağınıklıktan kurtulmak.

**Kaygıları:** "Talep eden gelmezse koli boşa bekliyor.", "Aynı kişi her hafta tekrar mı istiyor?"

**Uygulamada karşılığı:** Kurumsal hesap; adetli ilan ve kısmi talep; masaüstünde iki panelli talep ekranı; "Karşı taraf gelmedi" ile stoğun geri dönmesi; haftalık hak adaleti sunucu tarafında sağlıyor.

## Yönetici

**Hedefleri:** Platformu güvenli tutmak; kararlarını tutarlı ve gerekçeli vermek.

**Kaygıları:** Çok sayıda ilanı hızlı incelerken hata yapmak; kararının sonradan sorgulanması.

**Uygulamada karşılığı:** Yönetim sekmeleri (özet, ilan onayı, kimlik, şikâyetler, kullanıcılar, kategoriler, güvenli noktalar, denetim); ret gerekçesi kullanıcıya bildirimle gidiyor; denetim kaydı değiştirilemez.

# Kullanıcı yolculukları

> **Nedir?** Kullanıcının bir hedefe giderken geçtiği aşamalar; her aşamada ne yaptığı, ne düşündüğü, nerede zorlanabileceği ve uygulamanın buna verdiği cevap. Son satır, aşamanın hangi ekranda yaşandığını gösterir ([`../3-ekranlar/`](../3-ekranlar/README.md)).
>
> "Açık nokta" satırı, değerlendirmedeki bulgulara bağlanır ([`../4-degerlendirme/sezgisel-degerlendirme.md`](../4-degerlendirme/sezgisel-degerlendirme.md)).

## 1. Ayşe montunu bağışlıyor (veren)

| Aşama | Karar | İlan | Talep gelir | Buluşma | Teslim | Sonrası |
|---|---|---|---|---|---|---|
| **Yapar** | Dolaptaki 3 montu fark eder | "Fazlam var" ile ilan açar | Bildirim gelir, Mehmet'in talebini onaylar | Güvenli nokta seçer, mesajlaşır | Mehmet'in QR'ını okutur | Puan verir, puan ve rozet kazanır |
| **Düşünür** | "Biri kullansın." | "Uzun sürmesin." | "Bu kişi güvenilir mi?" | "Yabancıyla buluşmak..." | "Gerçekten o mu?" | "İyi bir şey yaptım." |
| **Uygulamanın cevabı** | Tanıtım paneli iki niyeti ayırır | Tek ekran form, varsayılanlar dolu | Talep notu ("Beden M uygun."), kişinin profili | Orta noktaya en yakın kamuya açık nokta | Tek kullanımlık kod, yoksa PIN | 10 puan / adet, İlk Adım rozeti |
| **Açık nokta** | — | Adet seçici ekran okuyucuda adsız (B1) | Zildeki sayı okunmuyor (B2) | Saat seçilmezse "gelmedi" yolu kapalı (B4) | — | — |
| **Ekran** | `01`, `03` | `06` | `08`, `09` | `09` | `09` | `12` |

## 2. Mehmet mont istiyor ve dizüstü arıyor (alan)

| Aşama | Arama | Talep | Bekleme | Buluşma | Teslim |
|---|---|---|---|---|---|
| **Yapar** | Keşfet'te "Giyim" süzer | Adet ve not yazıp "Talep et" | Bildirimleri izler | Mesajla saati konuşur | "Teslim kodumu göster" |
| **Düşünür** | "Yakınımda var mı?" | "Hakkım yeter mi?" | "Onaylandı mı?" | "Gidemezsem ne olur?" | — |
| **Uygulamanın cevabı** | Süzgeçler, "Yakınımda" | Haftalık hak İlanlarım'da görünür; doğrulanmadıysa yönlendirme | "Talebiniz kabul edildi" bildirimi, tokalaşma çubuğu | Talebi iptal edebilir; stok iade edilir | QR ve PIN yalnız ona görünür |
| **Açık nokta** | Tanıtım paneli ilanları aşağı itiyor (B9) | Biçim hatasında anlamsız mesaj (B5) | — | — | — |
| **Ekran** | `03` | `04` | `11`, `08` | `10` | `10` |

Dizüstü bulunamazsa Mehmet "İhtiyacım var" ilanı açar; Ayşe destek teklif eder. Bu durumda roller tersine döner: Mehmet **alan**, Ayşe **veren** olur ve puanı Ayşe kazanır.

## 3. Dernek 20 erzak kolisini dağıtıyor (kurum)

| Aşama | Toplu ilan | Talepleri değerlendirme | Buluşmalar | Gelmeyenler |
|---|---|---|---|---|
| **Yapar** | 20 adetlik tek ilan, hijyen beyanı | Masaüstünde iki panelde onay / ret | PIN ile teslim | Gelmeyeni bildirir |
| **Uygulamanın cevabı** | Adetli ilan, "20 / 20 adet" | Liste + ayrıntı yan yana | Windows'ta kamera yok, PIN girilir | Stok otomatik geri döner, şikâyet seçeneği |
| **Açık nokta** | — | — | — | Buton sunucu izin vermeden görünüyor (B3) |
| **Ekran** | `06` | masaüstü `02` | masaüstü `02` | — |

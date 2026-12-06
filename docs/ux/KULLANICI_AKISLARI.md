# Kullanıcı akışları

> Ekranlar arasındaki yol ve kararlar. Şemalar Mermaid ile yazıldı; GitHub bunları kendiliğinden çizer. Talep ve ilan durumları `docs/DATABASE.md`'deki durum makineleriyle aynıdır; burada kullanıcının **ekranda ne gördüğü** eklendi.

## 1. Kayıt ve doğrulama

```mermaid
flowchart TD
    A([Uygulamayı açar]) --> B{Hesabı var mı?}
    B -->|Hayır| C[Hesap aç: bireysel ya da kurumsal, KVKK onayı]
    B -->|Göz atmak istiyor| G([Misafir olarak Keşfet])
    B -->|Evet| L[Giriş]
    C --> D["Hoş geldin bildirimi: hesabınızı doğrulayın"]
    L --> K([Keşfet])
    D --> V[Hesap doğrulama ekranı]
    V --> E[E-posta kodu] --> T[SMS kodu]
    T --> K
    V -.isteğe bağlı.-> S[Öğrenci e-postası: rozet]
    V -.isteğe bağlı.-> I[T.C. başvurusu: yönetici onaylarsa haftalık hak 3'ten 6'ya]
    G -->|Talep etmek isterse| L
```

## 2. Bağışı talep etmek ve teslim almak

```mermaid
flowchart TD
    A([Keşfet]) --> B[İlan detayı]
    B --> C{Doğrulanmış mı, haftalık hakkı var mı?}
    C -->|Hayır| D[Doğrulamaya yönlendirme ya da hak uyarısı]
    C -->|Evet| E[Talep et: adet + not]
    E --> F["İlan sahibine bildirim: Bağışınıza talep var"]
    F --> G{İlan sahibi karar verir}
    G -->|Reddeder| H(["Talep edene: Talebiniz yanıtlandı"])
    G -->|Onaylar| I["Stok ayrılır, QR/PIN oluşur. Talep edene: Talebiniz kabul edildi"]
    I --> J[Güvenli nokta ve isteğe bağlı saat seçilir, karşı tarafa bildirim]
    J --> K{Buluşma}
    K -->|Vazgeçti| L([İptal: stok geri döner, karşı tarafa bildirim])
    K -->|Gelmedi, saat + 30 dk geçti| M([Gelmedi: stok geri döner, gelmeyene bildirim])
    K -->|Buluştular| N{Veren kodu okutur}
    N -->|Kamera yok / QR okunmadı| O[PIN girilir] --> P
    N -->|QR| P(["Teslim tamamlandı: iki tarafa bildirim, veren 10 puan/adet, rozet"])
    P --> R[Karşılıklı puan; yorum iki taraf da puanlayınca açılır]
```

## 3. İhtiyaç ilanında roller

```mermaid
flowchart LR
    A["Mehmet: İhtiyacım var (dizüstü)"] --> B["Ayşe destek teklif eder"]
    B --> C["Mehmet'e: İhtiyacınıza destek teklifi"]
    C --> D{Mehmet kabul eder}
    D --> E["Ayşe = veren (QR'ı okutur, puanı alır). Mehmet = alan (kodu gösterir)"]
```

Teklif etmek Ayşe'nin haftalık hakkından düşmez; Mehmet'in ihtiyaç ilanı açması düşer.

## 4. Talebin durumları ve ekrandaki adları

```mermaid
stateDiagram-v2
    [*] --> PENDING: Talep gönderildi
    PENDING --> APPROVED: İlan sahibi onayladı
    PENDING --> REJECTED: Reddedildi ya da ilan bitti
    PENDING --> CANCELLED: Talep eden vazgeçti
    APPROVED --> DELIVERED: QR/PIN okutuldu
    APPROVED --> CANCELLED: İptal ya da gelmedi
    DELIVERED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
```

| Durum | Ekranda | Kime ne bildirilir |
|---|---|---|
| PENDING | "Bekliyor" | İlan sahibine: "Bağışınıza talep var" / "İhtiyacınıza destek teklifi" |
| APPROVED | "Kabul edildi" | Talep edene: "Talebiniz kabul edildi" |
| DELIVERED | "Teslim edildi" | İki tarafa: "Teslim tamamlandı" |
| REJECTED | Geçmiş listesinde | Talep edene: "Talebiniz yanıtlandı" ya da "İlan kapandı" |
| CANCELLED | Geçmiş listesinde | Karşı tarafa: "Talep iptal edildi" / gelmeyene: "Buluşmaya gelinmedi bildirimi" |

Bu bildirimlerin doğru kişiye, doğru ekrana açılarak gittiği otomatik testle sınanıyor: `tests/ux/test_notification_journey.py`.

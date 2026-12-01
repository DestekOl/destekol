-- 0001: Hesaplar, adresler ve tek kullanımlık doğrulama kodları.
--
-- Bu dosya projenin temelidir: diğer bütün tablolar (ilan, talep, mesaj...) users tablosuna bağlanır.
-- Zaman damgaları her yerde UTC ve sabit genişlikli TEXT olarak tutulur (2026-11-30T17:36:53.123Z).
-- Sabit genişlik sayesinde metin sıralaması ile zaman sıralaması aynı olur, ayrıca tarih tipine gerek kalmaz.
-- Tüm tablolar STRICT: sütun tipine uymayan değer (ör. INTEGER sütununa "abc") SQLite tarafından reddedilir.

-- ---------------------------------------------------------------------------------------------------------
-- users: sisteme giriş yapan herkesin (bireysel veya kurumsal) tek kaydı.
-- Neden var: bağışı veren de alan da aynı tablodaki kişidir, rol talebe göre değişir (v_requests görünümü).
-- E-posta, telefon, öğrenci ve kimlik onayları user_verifications ve identity_applications tablolarındadır.
-- Hepsini tek satırda okumak için v_users görünümü (0006) vardır.
-- İlişkiler: addresses, verification_codes, listings, requests... hepsi 1:N ile users'a bağlanır.
-- Trigger'lar (0007): trg_delivery_statistics given_count, received_count ve points sütunlarını günceller.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE users (
    -- Birincil anahtar. INTEGER PRIMARY KEY SQLite'ta rowid ile aynı olduğu için ekstra indeks gerektirmez.
    id                    INTEGER PRIMARY KEY,
    -- Hesap türü: bireysel kişi mi, dernek/vakıf gibi kurum mu? Kurumlar da ilan açabilir.
    account_type          TEXT NOT NULL DEFAULT 'INDIVIDUAL' CHECK (account_type IN ('INDIVIDUAL', 'ORGANIZATION')),
    -- Kurum adı. Yalnız kurumsal hesapta dolu olur (tablonun sonundaki CHECK bunu zorunlu kılar).
    organization_name     TEXT CHECK (organization_name IS NULL OR length(organization_name) BETWEEN 2 AND 120),
    -- Ad ve soyad. trim() ile yalnız boşluktan oluşan "   " gibi değerler boş sayılıp reddedilir.
    first_name            TEXT NOT NULL CHECK (length(trim(first_name)) BETWEEN 1 AND 60),
    last_name             TEXT NOT NULL CHECK (length(trim(last_name)) BETWEEN 1 AND 60),
    -- E-posta adresi. Hep küçük harf saklanır, böylece Ali@x.com ile ali@x.com iki ayrı hesap olamaz.
    -- LIKE deseni en az "a@b.c" biçimini ister: bir karakter, @, bir karakter, nokta, bir karakter.
    email                 TEXT NOT NULL UNIQUE CHECK (email = lower(email) AND email LIKE '%_@_%._%'),
    -- Cep telefonu, +905XXXXXXXXX biçiminde 13 karakter. Zorunlu değil ama doluysa tekil olmalı.
    -- NOT GLOB '*[^0-9]*' "rakam olmayan karakter yok" demektir, yani + işaretinden sonrası yalnız rakamdır.
    phone                 TEXT UNIQUE CHECK (
        phone IS NULL OR (length(phone) = 13 AND phone LIKE '+905%' AND substr(phone, 2) NOT GLOB '*[^0-9]*')
    ),
    -- Parola özeti (hash). Düz parola hiçbir zaman saklanmaz, sızıntıda bile geri çevrilemez.
    password_hash         TEXT NOT NULL,
    -- Parola değişince veya hesap askıya alınınca artırılır: öncesinde verilmiş tüm oturum anahtarları geçersiz olur.
    token_version         INTEGER NOT NULL DEFAULT 0,
    -- Bağış vermek ve almak hesabın rolü değil, talebin rolüdür. Ayrı rol yalnız yönetim için vardır.
    role                  TEXT NOT NULL DEFAULT 'USER' CHECK (role IN ('USER', 'ADMIN')),
    -- Hesap durumu. DELETED kayıt silinmez, yalnız işaretlenir: geçmiş talepler ve puanlar bozulmasın diye.
    status                TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'SUSPENDED', 'DELETED')),
    -- Askıya alma veya silme nedeni (yönetici notu). Normal hesapta boştur.
    status_reason         TEXT,

    -- Verilen toplam adet. Yalnız trigger'lar günceller (0007), elle değiştirilmez.
    -- v_counter_drift görünümü bu sayaçların gerçek teslimlerle tuttuğunu kanıtlar.
    given_count           INTEGER NOT NULL DEFAULT 0 CHECK (given_count >= 0),
    -- Alınan toplam adet. Yine yalnız trigger günceller.
    received_count        INTEGER NOT NULL DEFAULT 0 CHECK (received_count >= 0),
    -- Toplanan puan. Puan kuralı point_rules tablosundan okunur, negatife düşemez.
    points                INTEGER NOT NULL DEFAULT 0 CHECK (points >= 0),

    -- KVKK aydınlatma metninin kabul edildiği an. Kayıt için zorunludur, yasal kanıt olarak saklanır.
    kvkk_accepted_at      TEXT NOT NULL,
    -- Kaydın oluşturulduğu an (UTC, sabit genişlikli metin).
    created_at            TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),

    -- Tablo düzeyinde kural: kurumsal hesabın kurum adı olmak zorunda, bireysel hesabın ise olmamak zorunda.
    -- İki taraf da doğru/yanlış ifadesi olduğu için eşitlik her iki yanlışı birden yakalar.
    CHECK ((account_type = 'ORGANIZATION') = (organization_name IS NOT NULL))
) STRICT;

-- ---------------------------------------------------------------------------------------------------------
-- user_verifications: kişinin kanıtladığı iletişim adresleri (e-posta, telefon, öğrenci e-postası).
-- Neden ayrı tablo: doğrulanmamış kişide boş sütun tutulmaz, satır varsa kanal doğrulanmıştır, yoksa değildir.
-- Yeni bir kanal (ör. kurumsal e-posta) users tablosuna sütun eklemeden gelir. users ile 1:N, kanal başına en çok bir satır.
-- Trigger (0007): trg_users_contact_changed, e-posta veya telefon değişince ilgili satırı siler.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE user_verifications (
    -- Doğrulamanın sahibi.
    user_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Doğrulanan kanal. Kimlik burada değildir, çünkü o kodla değil yönetici incelemesiyle onaylanır.
    channel     TEXT NOT NULL CHECK (channel IN ('email', 'phone', 'edu')),
    -- Kanıtlanan adres veya numara. Öğrenci e-postası yalnız burada durur.
    target      TEXT NOT NULL,
    -- Doğrulandığı an.
    verified_at TEXT NOT NULL,
    -- Kişi başına kanal başına tek doğrulama.
    PRIMARY KEY (user_id, channel),
    -- Aynı adres iki hesapta doğrulanmış olamaz (ör. tek öğrenci e-postasıyla iki öğrenci rozeti alınamaz).
    UNIQUE (channel, target)
) STRICT, WITHOUT ROWID;

-- ---------------------------------------------------------------------------------------------------------
-- identity_applications: T.C. kimlik başvuruları. Her başvuru ayrı satırdır, ret geçmişi kaybolmaz (users ile 1:N).
-- Neden ayrı tablo: çoğu kişi hiç başvurmaz, kimlik bilgisi de yalnız bu tabloda durarak hesap verisinden ayrılır.
-- T.C. kimlik numarası asla saklanmaz: HMAC özeti (tc_hash) aynı kişinin ikinci hesabını engeller,
-- maske (tc_masked) yalnız ekranda göstermek içindir.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE identity_applications (
    id           INTEGER PRIMARY KEY,
    -- Başvuran kişi.
    user_id      INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Başvurunun durumu: inceleniyor, onaylandı, reddedildi. Hiç başvurmayan kişinin satırı yoktur.
    status       TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    -- Kimlikte yazan ad soyad (yönetici karşılaştırması için).
    full_name    TEXT NOT NULL,
    -- T.C. numarasının gizli anahtarlı özeti. UNIQUE: aynı kimlikle iki hesap açılamaz.
    -- Ret anında boşaltılır ki numaranın gerçek sahibi başka bir hesapla başvurabilsin.
    tc_hash      TEXT UNIQUE,
    -- Ekranda gösterilen maskeli T.C. numarası (ör. 123*****01).
    tc_masked    TEXT NOT NULL,
    -- Doğum yılı. Yalnız yıl tutulur, tam doğum tarihi kişisel veri olduğu için saklanmaz.
    birth_year   INTEGER NOT NULL CHECK (birth_year BETWEEN 1900 AND 2100),
    -- Başvurunun yapıldığı an.
    submitted_at TEXT NOT NULL,
    -- Kararı veren yönetici, karar anı ve notu (ör. ret nedeni). İnceleme bitene kadar boştur.
    reviewed_by  INTEGER REFERENCES users (id),
    reviewed_at  TEXT,
    note         TEXT,
    -- İncelenen başvurunun karar anı ve karar vereni vardır, bekleyeninki yoktur.
    CHECK ((status = 'PENDING') = (reviewed_at IS NULL)),
    CHECK ((reviewed_at IS NULL) = (reviewed_by IS NULL)),
    -- Reddedilen başvurunun özeti silinir, diğerlerininki zorunludur.
    CHECK ((status = 'REJECTED') = (tc_hash IS NULL))
) STRICT;

-- Kişinin aynı anda en çok bir geçerli (bekleyen veya onaylı) başvurusu olabilir. Reddedilenler geçmiş olarak birikir.
CREATE UNIQUE INDEX uq_identity_open ON identity_applications (user_id) WHERE status <> 'REJECTED';

-- "Kişinin son başvurusu" sorgusu (v_users) için.
CREATE INDEX ix_identity_user ON identity_applications (user_id, id);

-- Yönetici paneli "inceleme bekleyen kimlikler" listesini sık çeker (status = 'PENDING').
CREATE INDEX ix_identity_status ON identity_applications (status);

-- ---------------------------------------------------------------------------------------------------------
-- addresses: bir kişinin kayıtlı adresleri ve harita koordinatları. users ile 1:N.
-- Neden var: ilan açarken kişi kayıtlı adreslerinden birini seçer, konum bilgisi buradan kopyalanır.
-- Kişi silinirse adresleri de silinir (ON DELETE CASCADE), çünkü adresin kişisiz anlamı yoktur.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE addresses (
    id           INTEGER PRIMARY KEY,
    -- Adresin sahibi. CASCADE: kullanıcı kaydı tamamen silinirse adresleri de gider.
    user_id      INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Kullanıcının verdiği kısa ad ("Ev", "İş"). Aynı kişide tekrar edemez (tablo sonundaki UNIQUE).
    title        TEXT NOT NULL CHECK (length(title) BETWEEN 2 AND 40),
    -- İl.
    city         TEXT NOT NULL,
    -- İlçe.
    district     TEXT NOT NULL,
    -- Mahalle. Zorunlu değildir.
    neighborhood TEXT,
    -- Sokak, bina ve daire gibi açık adres satırı. Zorunlu değildir, gizlilik için ilanda gösterilmez.
    line         TEXT,
    -- Enlem. Dünya üzerinde -90 ile 90 arasında olmalıdır, saçma koordinat (ör. 500) kaydedilemez.
    latitude     REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    -- Boylam. -180 ile 180 arasındadır.
    longitude    REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    -- Varsayılan adres mi? SQLite'ta mantıksal tip yok, 0 ve 1 kullanılır, CHECK başka değeri engeller.
    is_default   INTEGER NOT NULL DEFAULT 0 CHECK (is_default IN (0, 1)),
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    -- Ayşe iki adresine de "Ev" derse hangisinin kastedildiği belli olmaz, bu yüzden başlık kişi başına tekildir.
    UNIQUE (user_id, title)
) STRICT;

-- Kişi başına en çok bir varsayılan adres olabilir. Kısmi (partial) tekil indeks: yalnız is_default = 1
-- olan satırlar indekse girer. Ayşe ikinci bir adresi de varsayılan yapmaya çalışırsa SQLite reddeder,
-- yani bu kural uygulamadaki bir hataya veya aynı anda gelen iki isteğe karşı da çalışır.
CREATE UNIQUE INDEX uq_addresses_default ON addresses (user_id) WHERE is_default = 1;

-- ---------------------------------------------------------------------------------------------------------
-- verification_codes: e-posta, telefon, öğrenci e-postası ve parola sıfırlama için tek kullanımlık kodlar.
-- Neden var: kodun düz hali değil yalnız özeti saklanır, süresi dolar ve deneme sayısı sınırlıdır.
-- users ile 1:N. Kişi silinirse kodları da silinir (CASCADE).
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE verification_codes (
    id          INTEGER PRIMARY KEY,
    -- Kodun gönderildiği kişi.
    user_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Kodun amacı: email, phone, edu doğrulaması veya reset (parola sıfırlama).
    channel     TEXT NOT NULL CHECK (channel IN ('email', 'phone', 'edu', 'reset')),
    -- Kodun gönderildiği adres veya numara. Kod gönderildikten sonra kişi e-postasını değiştirirse
    -- eski adrese giden kodun yeni adresi doğrulamasına izin vermemek için saklanır.
    target      TEXT NOT NULL,
    -- Kodun özeti. Veritabanı sızsa bile 6 haneli kod doğrudan okunamaz.
    code_hash   TEXT NOT NULL,
    -- Yanlış deneme sayısı. Belli bir sayıyı aşan kod kullanılamaz, böylece 6 haneli kod kaba kuvvetle bulunamaz.
    attempts    INTEGER NOT NULL DEFAULT 0,
    -- Son geçerlilik anı. Bu andan sonra kod doğru bile olsa kabul edilmez.
    expires_at  TEXT NOT NULL,
    -- Kodun kullanıldığı an. Dolu ise kod harcanmıştır, ikinci kez kullanılamaz.
    consumed_at TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

-- "Bu kişinin bu kanaldaki en son kodu" sorgusu için. created_at en sona konmuştur ki sıralama indeksle yapılsın.
-- Aynı indeks kodu çok sık isteyen kişiyi sınırlamak (son 1 dakikada kaç kod) için de kullanılır.
CREATE INDEX ix_verification_codes_lookup ON verification_codes (user_id, channel, created_at);

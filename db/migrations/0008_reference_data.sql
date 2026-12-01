-- 0008: Uygulamanın her kurulumda ihtiyaç duyduğu başlangıç satırları (referans veri).
-- Sunum amaçlı örnek kullanıcı ve ilanlar burada değil tools/seed_demo.py içindedir: bunlar sistemin çalışması için
-- şarttır, demo ise isteğe bağlıdır.

-- Kategoriler. Sütunlar: kod, ekran adı, açıklama, simge, çabuk bozulur mu (1 = evet), sıra.
-- Yemek çabuk bozulan olduğu için ilanı kısa ömürlüdür ve hijyen beyanı ister. Kategoriler sonradan yönetici
-- panelinden eklenip pasife alınabilir, bu yüzden bu liste yalnız başlangıçtır.
INSERT INTO categories (code, name, description, icon, perishable, sort_order) VALUES
    ('FOOD',      'Yemek & Erzak',       'Kuru gıda, erzak kolisi ve yemek',             'utensils', 1, 10),
    ('TEXTILE',   'Giyim & Ayakkabı',    'Kışlık, yazlık kıyafet ve ayakkabılar',        'shirt',    0, 20),
    ('TECH',      'Teknoloji',           'Telefon, bilgisayar ve küçük ev aletleri',     'laptop',   0, 30),
    ('FURNITURE', 'Mobilya & Ev Eşyası', 'Beyaz eşya, koltuk, masa ve ev gereçleri',     'sofa',     0, 40),
    ('BOOK',      'Kitap & Kırtasiye',   'Ders kitapları, romanlar ve okul malzemeleri', 'book',     0, 50),
    ('OTHER',     'Diğer',               'Diğer bağış kategorileri',                     'box',      0, 90);

-- Puan kuralı: teslim edilen her adet için 10 puan. trg_delivery_statistics trigger'ı bu satırı okur, yani ödülü
-- değiştirmek için trigger'a değil yalnız bu değere dokunmak yeterlidir.
INSERT INTO point_rules (code, points) VALUES ('DELIVERY_PER_UNIT', 10);

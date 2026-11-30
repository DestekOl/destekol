-- Rows the application needs on every installation. Demo data lives in tools/seed_demo.py.

INSERT INTO categories (code, name, description, icon, perishable, sort_order) VALUES
    ('FOOD',      'Yemek & Erzak',       'Kuru gıda, erzak kolisi ve yemek',             'utensils', 1, 10),
    ('TEXTILE',   'Giyim & Ayakkabı',    'Kışlık, yazlık kıyafet ve ayakkabılar',        'shirt',    0, 20),
    ('TECH',      'Teknoloji',           'Telefon, bilgisayar ve küçük ev aletleri',     'laptop',   0, 30),
    ('FURNITURE', 'Mobilya & Ev Eşyası', 'Beyaz eşya, koltuk, masa ve ev gereçleri',     'sofa',     0, 40),
    ('BOOK',      'Kitap & Kırtasiye',   'Ders kitapları, romanlar ve okul malzemeleri', 'book',     0, 50),
    ('OTHER',     'Diğer',               'Diğer bağış kategorileri',                     'box',      0, 90);

INSERT INTO point_rules (code, points) VALUES ('DELIVERY_PER_UNIT', 10);

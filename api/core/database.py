"""sqlite3 üzerinde ince yardımcılar: bağlantı, işlem (transaction) ve kısa sorgu fonksiyonları.

Katman: çekirdek (repository'lerin altyapısı). Ham SQL yazılır, ORM yoktur. Güvenlik kuralı: tablo ve sütun
adları yalnız kodun içinden gelir, kullanıcıdan gelen değerler ise her zaman "?" ile bağlanır. Böylece
SQL enjeksiyonu mümkün olmaz. Veritabanının trigger ve kısıt hataları da burada Türkçe iş hatalarına çevrilir.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from api.config.messages import DB_CONSTRAINTS, DB_TRIGGER_PREFIX
from api.core.errors import AppError
from api.core.text import fold
from db.migrate import open_connection

Row = dict[str, Any]


def connect(path: Path) -> sqlite3.Connection:
    """Ayarları yapılmış bir bağlantı açar ve SQL içinde kullanılacak fold() fonksiyonunu tanıtır.

    fold(): SQLite kendi lower() fonksiyonuyla "İ" ve "I" harflerini Türkçe'ye uygun küçültemez; arama bu yüzden
    Python tarafındaki fold ile yapılır.
    """
    conn = open_connection(path)
    conn.create_function("fold", 1, fold, deterministic=True)
    return conn


def _translate(exc: sqlite3.IntegrityError) -> AppError | None:
    """Veritabanı hatasını kullanıcıya gösterilebilir iş hatasına çevirir, tanımıyorsa None döner.

    Trigger hataları "destekol:<anahtar>" ile başlar. Tekil ve kontrol kısıtları ise SQLite'ın hata metnine
    göre messages.py içindeki tablodan bulunur. HTTP 409 (çakışma) olarak döner.
    """
    text = str(exc)
    if text.startswith(DB_TRIGGER_PREFIX):
        return AppError(text[len(DB_TRIGGER_PREFIX):], 409)
    key = DB_CONSTRAINTS.get(text)
    return AppError(key, 409) if key else None


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[None]:
    """Ya hep ya hiç: işlem içindeki bütün yazmalar birlikte kaydedilir ya da birlikte geri alınır.

    IMMEDIATE yazma kilidini başta alır: işlem içinde okuduğumuz bir değer (ör. kalan stok) biz yazana kadar
    başkası tarafından değiştirilemez. İç içe çağrı dıştaki işleme katılır: servisler birbirini çağırsa da
    tek bir COMMIT olur.
    """
    if conn.in_transaction:
        yield
        return
    # Bu satırdan sonra hata çıkarsa aşağıdaki ROLLBACK yarım kalan her şeyi geri alır.
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
        conn.execute("COMMIT")
    except sqlite3.IntegrityError as exc:
        # Kısıt veya trigger reddi: geri al, bilinen bir kural ise anlaşılır hataya çevir.
        conn.execute("ROLLBACK")
        translated = _translate(exc)
        if translated is None:
            raise
        raise translated from exc
    except BaseException:
        conn.execute("ROLLBACK")
        raise


def one(conn: sqlite3.Connection, sql: str, *params: Any) -> Row | None:
    """Tek satır döndürür (sözlük olarak), sonuç yoksa None."""
    row = conn.execute(sql, params).fetchone()
    return dict(row) if row else None


def many(conn: sqlite3.Connection, sql: str, *params: Any) -> list[Row]:
    """Bütün sonuç satırlarını sözlük listesi olarak döndürür."""
    return [dict(row) for row in conn.execute(sql, params)]


def scalar(conn: sqlite3.Connection, sql: str, *params: Any) -> Any:
    """İlk satırın ilk sütununu döndürür (ör. COUNT sonucu), satır yoksa None."""
    row = conn.execute(sql, params).fetchone()
    return row[0] if row else None


def insert(conn: sqlite3.Connection, table: str, **values: Any) -> int:
    """Verilen sütun değerleriyle satır ekler ve yeni satırın id'sini döndürür. Değerler "?" ile bağlanır."""
    columns = ", ".join(values)
    marks = ", ".join("?" * len(values))
    return conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({marks})", tuple(values.values())).lastrowid


def update(conn: sqlite3.Connection, table: str, row_id: int, *, key: str = "id", **values: Any) -> None:
    """Verilen sütunları günceller. Hiç değer verilmediyse sorgu çalıştırılmaz."""
    if not values:
        return
    assignments = ", ".join(f"{column} = ?" for column in values)
    conn.execute(f"UPDATE {table} SET {assignments} WHERE {key} = ?", (*values.values(), row_id))


class Where:
    """İsteğe bağlı süzgeçleri toplar: `where.add("city = ?", city)` şehir None ise süzgeci hiç eklemez.

    Böylece "şehir verildiyse süz" mantığı her sorguda if-else yazmadan kurulur, sorgu metni yine ? ile bağlı kalır.
    """

    def __init__(self) -> None:
        """Boş bir süzgeç listesi kurar."""
        self._parts: list[str] = []
        self.params: list[Any] = []

    def add(self, sql: str, *params: Any) -> "Where":
        """Parametrelerin hepsi doluysa koşulu ekler. Zincirleme çağrı için kendini döndürür."""
        if all(p is not None for p in params):
            self._parts.append(sql)
            self.params.extend(params)
        return self

    @property
    def sql(self) -> str:
        """Koşulları AND ile birleştirip WHERE ile başlatır. Hiç koşul yoksa boş metin verir."""
        return "WHERE " + " AND ".join(self._parts) if self._parts else ""

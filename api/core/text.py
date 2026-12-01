"""Metin yardımcıları: Türkçe'ye duyarlı küçük harf, LIKE kalıbı ve görünen ad.

Katman: çekirdek. Arama (ilan başlığı, yönetici araması) ve herkese açık kullanıcı adı üretimi için kullanılır.
"""
from __future__ import annotations

# Türkçe'de büyük İ küçük i, büyük I ise küçük ı olur. Python'un lower() işlevi bunu doğru yapmaz, önce biz çeviririz.
_TURKISH = str.maketrans({"İ": "i", "I": "ı"})
# Kullanıcının yazdığı % ve _ jokerleri düz karakter sayılır (aksi halde "%" yazan herkesi eşleştirirdi).
# SQL tarafı aynı ters bölü ile ESCAPE der.
_LIKE_LITERALS = str.maketrans({c: "\\" + c for c in "\\%_"})


def fold(value: str | None) -> str | None:
    """Türkçe'ye duyarlı küçük harfe çevirme. SQLite'ın kendi lower() ve LIKE'ı yalnız ASCII harfleri bilir (Çay ile çay eşleşmez)."""
    return None if value is None else value.translate(_TURKISH).lower()


def like_pattern(value: str) -> str:
    """LIKE ? ESCAPE sorgusu için "içerir" kalıbı: aranan metnin iki yanına % koyar."""
    return f"%{value.translate(_LIKE_LITERALS)}%"


def squeeze(value: str) -> str:
    """Art arda gelen boşlukları, satır sonlarını ve sekmeleri tek boşluğa indirir, baştaki ve sondakini atar."""
    return " ".join(value.split())


def display_name(user: dict) -> str:
    """Herkese açık ad: kurumsa kurum adı, değilse ad ve soyadın baş harfi (Ayşe K.). Tam ad gizli kalır."""
    if user.get("organization_name"):
        return user["organization_name"]
    return f"{user['first_name']} {user['last_name'][0]}."

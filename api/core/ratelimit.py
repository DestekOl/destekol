"""Başarısız deneme sınırlayıcı (kaba kuvvet saldırılarına karşı).

Katman: çekirdek. Giriş parolası ve teslim PIN'i gibi tahmin edilebilecek şeylerde kullanılır. Bellek içindedir:
uygulama yeniden başlayınca sayaçlar sıfırlanır, birden çok sunucuda ortak değildir (bu proje tek sunucu içindir).
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Callable


class FailureLimiter:
    """Kayan pencereli hata sayacı: bir anahtarın (ör. e-posta) pencere içinde `max_failures` hatası varsa kilitlenir.

    Sabit pencere yerine kayan pencere seçildi: pencerenin sonunda sayaç sıfırlanıp saldırgana yeni hak vermez.
    """

    def __init__(self, max_failures: int, window_seconds: int, clock: Callable[[], float] = time.monotonic) -> None:
        """En çok kaç hataya izin verildiğini, pencere süresini ve (testlerde değiştirilebilen) saati alır."""
        self._max = max_failures
        self._window = window_seconds
        self._clock = clock
        self._failures: dict[str, deque[float]] = defaultdict(deque)
        # FastAPI isteklerin bir kısmını ayrı iş parçacıklarında çalıştırır; sözlüğe aynı anda yazılmasın diye kilit.
        self._lock = threading.Lock()

    def _prune(self, key: str) -> deque[float]:
        """Pencerenin dışına çıkmış eski hataları siler ve kalanları döndürür."""
        events = self._failures[key]
        cutoff = self._clock() - self._window
        while events and events[0] <= cutoff:
            events.popleft()
        return events

    def retry_after(self, key: str) -> int:
        """Anahtarın kilidinin açılmasına kalan saniye. Kilitli değilse 0."""
        with self._lock:
            events = self._prune(key)
            if len(events) < self._max:
                return 0
            return max(1, int(events[0] + self._window - self._clock()) + 1)

    def record_failure(self, key: str) -> None:
        """Bir başarısız deneme kaydeder."""
        with self._lock:
            self._prune(key).append(self._clock())

    def reset(self, key: str) -> None:
        """Başarılı girişten sonra sayacı temizler: doğru parola yazan kişi önceki hatalarla cezalandırılmaz."""
        with self._lock:
            self._failures.pop(key, None)

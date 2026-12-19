import csv
import os
import threading
import time
from datetime import datetime

try:
    import winsound   # Windows'ta hazır gelir
except ImportError:
    winsound = None

# Uyarı türü -> (frekans Hz, süre ms). Her uyarının sesi farklı.
SOUNDS = {
    "NO_FACE": (800, 400),
    "MULTI_FACE": (1000, 400),
    "LOOK_AWAY": (1200, 400),
    "PHONE": (1500, 600),
}


class AlertManager:
    """Bir durum belirli süre devam ederse uyarı üretir, sesli uyarı verir ve CSV'ye yazar."""

    def __init__(self, log_path="logs/alerts.csv", cooldown=5.0, sound=True):
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        self.log_path = log_path
        self.cooldown = cooldown      # aynı uyarı en sık kaç saniyede bir loglanır/öter
        self.sound = sound            # False yaparsanız sessiz çalışır
        self._start = {}              # durumun başladığı an
        self._last_logged = {}
        self.counts = {}              # uyarı türü -> adet
        if not os.path.exists(log_path):
            with open(log_path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(["timestamp", "alert", "detail"])

    def _play_sound(self, name):
        if not self.sound or winsound is None:
            return
        freq, duration = SOUNDS.get(name, (1000, 400))
        # Ayrı thread: bip sesi sırasında kamera görüntüsü donmasın
        threading.Thread(target=winsound.Beep, args=(freq, duration),
                         daemon=True).start()

    def update(self, name, condition, min_duration, detail=""):
        """Durum min_duration saniyedir sürüyorsa True döner (uyarı aktif)."""
        now = time.time()
        if not condition:
            self._start.pop(name, None)
            return False
        start = self._start.setdefault(name, now)
        if now - start < min_duration:
            return False
        if now - self._last_logged.get(name, 0) >= self.cooldown:
            self._last_logged[name] = now
            self.counts[name] = self.counts.get(name, 0) + 1
            self._play_sound(name)
            with open(self.log_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(
                    [datetime.now().strftime("%Y-%m-%d %H:%M:%S"), name, detail]
                )
        return True
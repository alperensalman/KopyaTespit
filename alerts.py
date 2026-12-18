import csv
import os
import time
from datetime import datetime


class AlertManager:
    """Bir durum belirli süre devam ederse uyarı üretir ve CSV'ye yazar."""

    def __init__(self, log_path="logs/alerts.csv", cooldown=5.0):
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        self.log_path = log_path
        self.cooldown = cooldown      
        self._start = {}             
        self._last_logged = {}
        self.counts = {}              
        if not os.path.exists(log_path):
            with open(log_path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(["timestamp", "alert", "detail"])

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
            with open(self.log_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(
                    [datetime.now().strftime("%Y-%m-%d %H:%M:%S"), name, detail]
                )
        return True
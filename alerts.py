import csv
import os
import threading
import time
from datetime import datetime

try:
    import winsound   
except ImportError:
    winsound = None

SOUNDS = {
    "NO_FACE": (800, 400),
    "MULTI_FACE": (1000, 400),
    "LOOK_AWAY": (1200, 400),
    "PHONE": (1500, 600),
}

_beep_lock = threading.Lock()


def _beep(freq, duration):
    if _beep_lock.acquire(blocking=False):
        try:
            winsound.Beep(freq, duration)
        except RuntimeError:
            pass
        finally:
            _beep_lock.release()


class AlertManager:

    def __init__(self, log_path="logs/alerts.csv", cooldown=5.0, sound=True):
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        self.log_path = log_path
        self.cooldown = cooldown
        self.sound = sound
        self._start = {}
        self._last_logged = {}
        self._clock = None
        self.counts = {}
        
        self.on_alert = None          
        self.current_frame = None     
        if not os.path.exists(log_path):
            with open(log_path, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(["timestamp", "alert", "detail"])

    def set_time(self, seconds):
        self._clock = seconds

    def _now(self):
        return self._clock if self._clock is not None else time.time()

    def _play_sound(self, name):
        if not self.sound or winsound is None:
            return
        freq, duration = SOUNDS.get(name, (1000, 400))
        threading.Thread(target=_beep, args=(freq, duration),
                         daemon=True).start()

    def update(self, name, condition, min_duration, detail=""):
        now = self._now()
        if not condition:
            self._start.pop(name, None)
            return False
        start = self._start.setdefault(name, now)
        if now - start < min_duration:
            return False
        last = self._last_logged.get(name)
        if last is None or now - last >= self.cooldown:
            self._last_logged[name] = now
            self.counts[name] = self.counts.get(name, 0) + 1
            self._play_sound(name)
            with open(self.log_path, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(
                    [datetime.now().strftime("%Y-%m-%d %H:%M:%S"), name, detail]
                )
            if self.on_alert is not None:
                try:
                    self.on_alert(name, detail, self.current_frame)
                except Exception as hata:
                    print("Mobil bildirim hatasi:", hata)
        return True

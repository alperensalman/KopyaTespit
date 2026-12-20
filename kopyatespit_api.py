import logging
import socket
import threading
import time
from datetime import datetime

from flask import Flask, Response, jsonify, request

try:
    import cv2
except ImportError:  
    cv2 = None

GECERLI_TURLER = {"TELEFON", "COKLU_YUZ", "BAS_CEVIRME", "GOZ_KAYMA", "YUZ_YOK", "DIGER"}
EN_FAZLA_OLAY = 500        
EN_FAZLA_GORUNTU = 100     
GORUNTU_GENISLIGI = 480    

app = Flask(__name__)
logging.getLogger("werkzeug").setLevel(logging.ERROR)  

_kilit = threading.Lock()
_olaylar = []              
_goruntuler = {}           
_sonraki_id = 1
_son_bildirim = {}         
_durum = {
    "aktif": True,
    "sinav_no": 1,
    "baslangic": datetime.now().strftime("%H:%M:%S"),
}


def _saat():
    return datetime.now().strftime("%H:%M:%S")


def ihlal_bildir(tur, mesaj="", ogrenci="Bilinmiyor", kare=None, bekleme_sn=5.0):
    global _sonraki_id
    tur = str(tur).upper()
    if tur not in GECERLI_TURLER:
        tur = "DIGER"

    simdi = time.time()
    with _kilit:
        if not _durum["aktif"]:
            return None
        anahtar = (tur, ogrenci)
        if simdi - _son_bildirim.get(anahtar, 0) < bekleme_sn:
            return None
        _son_bildirim[anahtar] = simdi

        olay_id = _sonraki_id
        _sonraki_id += 1

    jpeg = _jpeg_olustur(kare) if kare is not None else None

    with _kilit:
        _olaylar.append({
            "id": olay_id,
            "zaman": _saat(),
            "tur": tur,
            "mesaj": mesaj,
            "ogrenci": ogrenci,
            "goruntu_var": jpeg is not None,
        })
        if jpeg is not None:
            _goruntuler[olay_id] = jpeg
        del _olaylar[:-EN_FAZLA_OLAY]
        for eski in sorted(_goruntuler)[:-EN_FAZLA_GORUNTU]:
            del _goruntuler[eski]

    print(f"[KopyaGözetmen API] #{olay_id} {tur} - {ogrenci}: {mesaj}")
    return olay_id


def _jpeg_olustur(kare):
    if cv2 is None:
        return None
    try:
        y, g = kare.shape[:2]
        if g > GORUNTU_GENISLIGI:
            oran = GORUNTU_GENISLIGI / g
            kare = cv2.resize(kare, (GORUNTU_GENISLIGI, int(y * oran)))
        basarili, kodlu = cv2.imencode(".jpg", kare, [cv2.IMWRITE_JPEG_QUALITY, 75])
        return kodlu.tobytes() if basarili else None
    except Exception as hata:
        print("[KopyaGözetmen API] Görüntü kodlanamadı:", hata)
        return None


def sinav_aktif_mi():
    return _durum["aktif"]


def _durum_json():
    with _kilit:
        return {**_durum, "toplam_ihlal": len(_olaylar)}


@app.get("/api/durum")
def durum():
    return jsonify(_durum_json())


@app.get("/api/olaylar")
def olaylar():
    son_id = request.args.get("son_id", default=0, type=int)
    with _kilit:
        yeniler = [o for o in _olaylar if o["id"] > son_id]
    return jsonify({"olaylar": yeniler})


@app.get("/api/goruntu/<int:olay_id>")
def goruntu(olay_id):
    with _kilit:
        jpeg = _goruntuler.get(olay_id)
    if jpeg is None:
        return jsonify({"hata": "görüntü bulunamadı"}), 404
    return Response(jpeg, mimetype="image/jpeg")


@app.post("/api/sinav/baslat")
def sinav_baslat():
    with _kilit:
        _olaylar.clear()
        _goruntuler.clear()
        _son_bildirim.clear()
        _durum["aktif"] = True
        _durum["sinav_no"] += 1
        _durum["baslangic"] = _saat()
    print(f"[KopyaGözetmen API] Sınav #{_durum['sinav_no']} telefondan başlatıldı")
    return jsonify(_durum_json())


@app.post("/api/sinav/bitir")
def sinav_bitir():
    with _kilit:
        _durum["aktif"] = False
    print(f"[KopyaGözetmen API] Sınav #{_durum['sinav_no']} telefondan bitirildi")
    return jsonify(_durum_json())


def yerel_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))  
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def sunucuyu_baslat(port=5000):
    is_parcacigi = threading.Thread(
        target=lambda: app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False),
        daemon=True,
    )
    is_parcacigi.start()
    print("=" * 60)
    print(f" KopyaGözetmen sunucusu çalışıyor.")
    print(f" Telefondaki uygulamaya şu IP'yi yazın:  {yerel_ip()}   (port {port})")
    print("=" * 60)
    return is_parcacigi


if __name__ == "__main__":
    
    sunucuyu_baslat()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass

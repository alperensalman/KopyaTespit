# Sınav Gözetim Sistemi (Görüntü İşleme Final Projesi)

Webcam veya video görüntüsünden sınav sırasındaki şüpheli davranışları tespit eden sistem.

## Özellikler
- Yüz bulunamadı uyarısı (öğrenci kameradan çıktı veya yüzünü kapattı)
- Birden fazla kişi uyarısı
- Baş yönü tahmini ile ekran dışına bakış uyarısı
- YOLOv8 ile telefon tespiti
- Her uyarı türü için farklı tonda sesli uyarı
- Tüm uyarılar `logs/alerts.csv` dosyasına zaman damgasıyla kaydedilir

## Yöntemler
| Görev | Yöntem |
|---|---|
| Yüz sayısı ve yüz noktaları | MediaPipe Face Mesh |
| Baş yönü (yaw/pitch) | Face Mesh noktaları + OpenCV `solvePnP` |
| Telefon tespiti | YOLOv8n (COCO veri seti, "cell phone" sınıfı) |
| Yanlış alarmı azaltma | Her uyarı için minimum süre eşiği ve tekrar bekleme süresi |

Eşik değerleri `main.py` başında ayarlanabilir: yüz yok 3 sn, birden fazla kişi 1 sn, ekran dışına bakış 3 sn (yaw/pitch 25°), telefon 1 sn.

## Proje Yapısı

KopyaTespit/
├── main.py            # Ana program (kamera/video, uyarı mantığı)
├── alerts.py          # Uyarı yönetimi, sesli uyarı ve CSV kaydı
├── head_pose.py       # Baş yönü tahmini
├── phone_detector.py  # YOLO ile telefon tespiti
├── requirements.txt
└── README.md


## Kurulum ve Çalıştırma
Python 3.11 önerilir.


python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py                      # kamera ile
python main.py --video test1.mp4    # video ile


Çıkmak için görüntü penceresindeyken `q` tuşuna basın. İlk çalıştırmada YOLO modeli (`yolov8n.pt`) otomatik indirilir.

## Mobil Uygulama Entegrasyonu (KopyaGözetmen)
`python main.py --api` ile çalıştırıldığında uyarılar yerel ağda bir Flask sunucusu
üzerinden Android uygulamasına (KopyaGözetmen) HTTP/JSON ile iletilir. Uygulama ihlal
anının görüntüsünü, bildirimi ve sınav raporunu gösterir.

## Test Sonuçları
Dört kısa test videosu çekilmiş ve `python main.py --video <dosya>` ile çalıştırılmıştır. Uyarı sayıları programın oturum özetinden alınmıştır.

| Test videosu | Senaryo | Beklenen uyarı | Sistemin ürettiği uyarı | Yanlış alarm | Kaçan olay |
|---|---|---|---|---|---|
| test1 | Normal davranış | Yok | Yok | Yok | - |
| test2 | Başı sağa/sola çevirme | LOOK_AWAY | LOOK_AWAY (3 adet) | Yok | Yok |
| test3 | Telefon gösterme | PHONE | PHONE (3 adet) | Yok | Yok |
| test4 | İkinci kişinin görüntüye girmesi | MULTI_FACE | MULTI_FACE (1 adet) | Yok | Yok |

Test senaryolarında beklenen davranışların tamamı tespit edilmiş, normal davranış videosunda yanlış alarm üretilmemiştir. Testler az sayıda ve kısa videoyla yapıldığı için sonuçlar genel bir doğruluk oranı olarak değil, sistemin temel senaryolarda çalıştığının göstergesi olarak değerlendirilmelidir.

## Sınırlılıklar ve Etik
- Sistem "kopya çekti" demez, yalnızca "şüpheli davranış" işaretler. Yanlış alarm mümkündür (örneğin düşünürken tavana bakmak).
- Başarı ışığa, kamera açısına ve yüzün kadrajdaki boyutuna bağlıdır. Eşik değerleri ortama göre ayarlanmalıdır.
- Video modunda süreler videonun kendi zaman bilgisine göre hesaplanır.
- Kamera görüntüsü kişisel veridir (KVKK). Gerçek bir sınavda kullanılacaksa kişilerin bilgilendirilmesi ve onayının alınması gerekir.


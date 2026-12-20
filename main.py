import argparse
import cv2
import mediapipe as mp
from alerts import AlertManager
from head_pose import estimate_head_pose
from phone_detector import PhoneDetector

NO_FACE_SECONDS = 3.0
MULTI_FACE_SECONDS = 1.0
LOOK_AWAY_SECONDS = 3.0
PHONE_SECONDS = 1.0
YAW_LIMIT = 25
PITCH_LIMIT = 25
PHONE_EVERY_N_FRAMES = 5
API_TUR = {"NO_FACE": "YUZ_YOK", "MULTI_FACE": "COKLU_YUZ",
           "LOOK_AWAY": "BAS_CEVIRME", "PHONE": "TELEFON"}
API_MESAJ = {"NO_FACE": "Öğrenci kadrajdan çıktı",
             "MULTI_FACE": "Kadrajda birden fazla kişi var",
             "LOOK_AWAY": "Öğrenci ekran dışına bakıyor",
             "PHONE": "Cep telefonu algılandı"}


def draw_alerts(frame, messages):
    for i, msg in enumerate(messages):
        cv2.putText(frame, msg, (10, 30 + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", default=None,
                        help="Kamera yerine video dosyası kullan")
    parser.add_argument("--api", action="store_true",
                        help="Mobil uygulama için sunucuyu başlat")
    args = parser.parse_args()

    cap = cv2.VideoCapture(args.video if args.video else 0)
    mesh = mp.solutions.face_mesh.FaceMesh(
        max_num_faces=3, min_detection_confidence=0.6,
        min_tracking_confidence=0.6)
    phone_detector = PhoneDetector()
    alerts = AlertManager()
    if args.api:
        from kopyatespit_api import sunucuyu_baslat, ihlal_bildir
        sunucuyu_baslat(port=5000)
        alerts.on_alert = lambda ad, detay, kare: ihlal_bildir(
            API_TUR.get(ad, "DIGER"), API_MESAJ.get(ad, detay),
            ogrenci="Sıra 1", kare=kare)
    phone_boxes, frame_idx = [], 0

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if args.video:
            alerts.set_time(cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0)
        alerts.current_frame = frame
        h, w = frame.shape[:2]
        result = mesh.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        faces = result.multi_face_landmarks or []

        looking_away = False
        for face in faces:
            xs = [lm.x * w for lm in face.landmark]
            ys = [lm.y * h for lm in face.landmark]
            cv2.rectangle(frame, (int(min(xs)), int(min(ys))),
                          (int(max(xs)), int(max(ys))), (0, 255, 0), 2)

        if faces:
            pose = estimate_head_pose(faces[0].landmark, w, h)
            if pose:
                pitch, yaw, _ = pose
                looking_away = abs(yaw) > YAW_LIMIT or abs(pitch) > PITCH_LIMIT
                cv2.putText(frame, f"yaw:{yaw:.0f} pitch:{pitch:.0f}",
                            (10, h - 15), cv2.FONT_HERSHEY_SIMPLEX,
                            0.6, (255, 255, 0), 2)

        frame_idx += 1
        if frame_idx % PHONE_EVERY_N_FRAMES == 0:
            phone_boxes = phone_detector.detect(frame)
        for (x1, y1, x2, y2) in phone_boxes:
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)

        messages = []
        if alerts.update("NO_FACE", len(faces) == 0, NO_FACE_SECONDS):
            messages.append("UYARI: Yuz bulunamadi")
        if alerts.update("MULTI_FACE", len(faces) > 1, MULTI_FACE_SECONDS,
                         f"{len(faces)} yuz"):
            messages.append("UYARI: Birden fazla kisi")
        if alerts.update("LOOK_AWAY", looking_away, LOOK_AWAY_SECONDS):
            messages.append("UYARI: Ekran disina bakis")
        if alerts.update("PHONE", len(phone_boxes) > 0, PHONE_SECONDS):
            messages.append("UYARI: Telefon tespit edildi")

        draw_alerts(frame, messages)
        cv2.imshow("Sinav Gozetim Sistemi", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Oturum ozeti (uyari turu -> adet):", alerts.counts)
    print("Islenen kare sayisi:", frame_idx)


if __name__ == "__main__":
    main()
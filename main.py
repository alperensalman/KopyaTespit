import cv2
import mediapipe as mp
from alerts import AlertManager

NO_FACE_SECONDS = 3.0
MULTI_FACE_SECONDS = 1.0


def draw_alerts(frame, messages):
    for i, msg in enumerate(messages):
        cv2.putText(frame, msg, (10, 30 + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)


def main():
    cap = cv2.VideoCapture(0)
    detector = mp.solutions.face_detection.FaceDetection(
        model_selection=0, min_detection_confidence=0.6)
    alerts = AlertManager()

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        h, w = frame.shape[:2]
        result = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        faces = result.detections or []

        for d in faces:
            bb = d.location_data.relative_bounding_box
            x, y = int(bb.xmin * w), int(bb.ymin * h)
            cv2.rectangle(frame, (x, y),
                          (x + int(bb.width * w), y + int(bb.height * h)),
                          (0, 255, 0), 2)

        messages = []
        if alerts.update("NO_FACE", len(faces) == 0, NO_FACE_SECONDS):
            messages.append("UYARI: Yuz bulunamadi")
        if alerts.update("MULTI_FACE", len(faces) > 1, MULTI_FACE_SECONDS,
                         f"{len(faces)} yuz"):
            messages.append("UYARI: Birden fazla kisi")

        draw_alerts(frame, messages)
        cv2.imshow("Sinav Gozetim Sistemi", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Oturum ozeti:", alerts.counts)


if __name__ == "__main__":
    main()
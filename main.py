import cv2
import mediapipe as mp
from alerts import AlertManager
from head_pose import estimate_head_pose

NO_FACE_SECONDS = 3.0
MULTI_FACE_SECONDS = 1.0
LOOK_AWAY_SECONDS = 3.0
YAW_LIMIT = 25     # sağa/sola bakış eşiği (derece)
PITCH_LIMIT = 25   # yukarı/aşağı bakış eşiği (derece)


def draw_alerts(frame, messages):
    for i, msg in enumerate(messages):
        cv2.putText(frame, msg, (10, 30 + i * 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)


def main():
    cap = cv2.VideoCapture(0)
    mesh = mp.solutions.face_mesh.FaceMesh(
        max_num_faces=3, min_detection_confidence=0.6,
        min_tracking_confidence=0.6)
    alerts = AlertManager()

    while True:
        ok, frame = cap.read()
        if not ok:
            break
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

        messages = []
        if alerts.update("NO_FACE", len(faces) == 0, NO_FACE_SECONDS):
            messages.append("UYARI: Yuz bulunamadi")
        if alerts.update("MULTI_FACE", len(faces) > 1, MULTI_FACE_SECONDS,
                         f"{len(faces)} yuz"):
            messages.append("UYARI: Birden fazla kisi")
        if alerts.update("LOOK_AWAY", looking_away, LOOK_AWAY_SECONDS):
            messages.append("UYARI: Ekran disina bakis")

        draw_alerts(frame, messages)
        cv2.imshow("Sinav Gozetim Sistemi", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    print("Oturum ozeti:", alerts.counts)


if __name__ == "__main__":
    main()
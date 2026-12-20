from ultralytics import YOLO

PHONE_CLASS_ID = 67  


class PhoneDetector:
    def __init__(self, conf=0.45):
        self.model = YOLO("yolov8n.pt")  
        self.conf = conf

    def detect(self, frame):
        res = self.model(frame, classes=[PHONE_CLASS_ID],
                         conf=self.conf, verbose=False)[0]
        return [tuple(map(int, b.xyxy[0])) for b in res.boxes]

from pathlib import Path

from ultralytics import YOLO


class YoloHandPose:
    def __init__(self, weights, device):
        if not Path(weights).is_file():
            raise FileNotFoundError(f"Bobot YOLO Hand Pose tidak ditemukan: {weights}. Lihat README bagian HTS.")
        self.model = YOLO(weights, task="pose")
        self.exported = Path(weights).suffix.lower() == ".onnx"
        if not self.exported and tuple(self.model.model.yaml.get("kpt_shape", ())) != (21, 3):
            raise ValueError("HTS memerlukan bobot YOLO Pose dengan 21 titik tangan.")
        self.device = device

    def process(self, frame, people):
        height, width = frame.shape[:2]
        crops = []
        targets = []
        for person in people:
            points = person["keypoints"]
            if person["track_id"] is None or len(points) < 17:
                continue
            for elbow, wrist, side in ((7, 9, "LEFT"), (8, 10, "RIGHT")):
                wrist_x, wrist_y, score = points[wrist]
                if score < .50:
                    continue
                elbow_x, elbow_y, _ = points[elbow]
                radius = max(20, int(.75 * ((wrist_x-elbow_x)**2 + (wrist_y-elbow_y)**2)**.5))
                left, top = max(0, int(wrist_x)-radius), max(0, int(wrist_y)-radius)
                right, bottom = min(width, int(wrist_x)+radius), min(height, int(wrist_y)+radius)
                if right <= left or bottom <= top:
                    continue
                crops.append(frame[top:bottom, left:right])
                targets.append((person["track_id"], side, wrist_x-left, wrist_y-top, radius))
        if not crops:
            return []
        hands = []
        options = dict(device="cpu" if self.exported else self.device, conf=.35, verbose=False)
        if self.exported:
            results = (self.model.predict(crop, imgsz=640, **options)[0] for crop in crops)
        else:
            results = self.model.predict(crops, imgsz=320, **options)
        for result, (person_id, side, wrist_x, wrist_y, radius) in zip(results, targets):
            if result.keypoints is None:
                continue
            candidates = result.keypoints.data.cpu().tolist()
            nearby = [points for points in candidates if len(points) == 21 and points[0][2] >= .45]
            distance = lambda points: (points[0][0]-wrist_x)**2 + (points[0][1]-wrist_y)**2
            if nearby:
                points = min(nearby, key=distance)
                if distance(points) <= (.45 * radius)**2:
                    hands.append(dict(person_id=person_id, label=side, normalized_landmarks=points))
        return hands

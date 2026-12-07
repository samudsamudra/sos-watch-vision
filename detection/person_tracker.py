import time
from ultralytics import YOLO
from detection.body_evidence import has_body_evidence


class PersonTracker:
    def __init__(
        self,
        model_path="yolo26n-pose.pt",
        device=0,
        image_size=640,
        confidence=0.35,
        tracker_config="bytetrack.yaml",
    ):
        self.model = YOLO(model_path, task="pose")
        self.device = device
        self.image_size = image_size
        self.confidence = confidence
        self.tracker_config = tracker_config

    def process(self, frame):
        start = time.perf_counter()

        results = self.model.track(
            source=frame,
            persist=True,
            tracker=self.tracker_config,
            imgsz=self.image_size,
            conf=self.confidence,
            classes=[0],  # COCO class 0 = person
            device=self.device,
            verbose=False,
        )

        elapsed_ms = (time.perf_counter() - start) * 1000
        result = results[0] if results else None

        people = []
        if result is not None and result.boxes is not None:
            poses = result.keypoints.data.cpu().tolist() if result.keypoints is not None else []
            for index, box in enumerate(result.boxes):
                coords = box.xyxy[0].detach().cpu().tolist()
                points = poses[index] if index < len(poses) else []
                if not has_body_evidence(coords, points):
                    continue
                confidence = float(box.conf[0].detach().cpu().item())

                track_id = None
                if box.id is not None:
                    track_id = int(box.id[0].detach().cpu().item())

                people.append({
                    "xyxy": tuple(int(value) for value in coords),
                    "confidence": confidence,
                    "track_id": track_id,
                    "keypoints": points,
                })

        speed = {}
        if result is not None and getattr(result, "speed", None):
            speed = result.speed

        return {
            "people": people,
            "count": len(people),
            "elapsed_ms": elapsed_ms,
            "preprocess_ms": speed.get("preprocess", 0.0),
            "inference_ms": speed.get("inference", 0.0),
            "postprocess_ms": speed.get("postprocess", 0.0),
        }

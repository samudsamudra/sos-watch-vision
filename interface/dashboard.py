import ctypes
import time
import cv2
import numpy as np


ARM_CONNECTIONS = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10)]


def get_screen_resolution():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        pass
    user32 = ctypes.windll.user32
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def resize_contain(frame, target_width, target_height):
    """
    Fit the complete camera frame inside the display without cropping.
    Empty space is letterboxed so HUD text and detections remain visible.
    """
    source_height, source_width = frame.shape[:2]
    scale = min(
        target_width / source_width,
        target_height / source_height,
    )

    resized_width = max(1, int(round(source_width * scale)))
    resized_height = max(1, int(round(source_height * scale)))

    resized = cv2.resize(
        frame,
        (resized_width, resized_height),
        interpolation=cv2.INTER_LINEAR,
    )

    # Dark neutral background for any unused display area.
    canvas = np.zeros((target_height, target_width, 3), dtype=frame.dtype)

    x = (target_width - resized_width) // 2
    y = (target_height - resized_height) // 2
    canvas[y:y + resized_height, x:x + resized_width] = resized

    return canvas


class Dashboard:
    def __init__(self, window_name="SOS WATCH", fullscreen=True):
        self.window_name = window_name
        self.fullscreen = fullscreen
        self.arm_segments = {}
        self.screen_width, self.screen_height = get_screen_resolution()

    def open(self):
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        if self.fullscreen:
            cv2.setWindowProperty(
                self.window_name, cv2.WND_PROP_FULLSCREEN,
                cv2.WINDOW_FULLSCREEN,
            )

    def render(self, frame, result, camera_resolution, fps=0.0, gestures=None, pending_alerts=None, dark=False):
        output = frame.copy()
        gestures = gestures or []
        now = time.monotonic()
        self.arm_segments = {key: value for key, value in self.arm_segments.items()
                             if now - value[0] <= .35}

        # Red boxes identify people whose hands reached SOS Candidate or above.
        gesture_by_person = {
            g["person_id"]: g for g in gestures if g.get("person_id") is not None
        }
        for person in result["people"]:
            x1, y1, x2, y2 = person["xyxy"]
            confidence = person["confidence"]
            track_id = person["track_id"]
            gesture = gesture_by_person.get(track_id)
            candidate = bool(gesture and gesture["candidate"])
            confirmed = bool(gesture and gesture["confirmed"])
            observed = bool(gesture and gesture["level"] == 1)
            color = (0, 0, 255) if candidate else (0, 210, 255) if observed else (0, 255, 0)
            thickness = 4 if confirmed else (3 if candidate else 2)
            label = f"ID {track_id} | PERSON {confidence:.2f}" if track_id is not None else f"PERSON {confidence:.2f}"
            if candidate or observed:
                label += f" | {gesture['level_name']}"
            cv2.rectangle(output, (x1, y1), (x2, y2), color, thickness)
            cv2.putText(
                output, label, (x1, max(y1 - 10, 22)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2, cv2.LINE_AA,
            )

            points = person["keypoints"]
            if len(points) >= 17:
                for start, end in ARM_CONNECTIONS:
                    segment_key = (track_id, start, end)
                    if min(points[start][2], points[end][2]) >= .55:
                        first = tuple(map(int, points[start][:2]))
                        second = tuple(map(int, points[end][:2]))
                        cv2.line(output, first, second, color, 2, cv2.LINE_AA)
                        if track_id is not None:
                            self.arm_segments[segment_key] = (now, first, second)
                    elif track_id is not None and segment_key in self.arm_segments:
                        _, first, second = self.arm_segments[segment_key]
                        cv2.line(output, first, second, (145, 145, 145), 1, cv2.LINE_AA)

        for gesture_index, gesture in enumerate(gestures):
            who = f"PERSON {gesture['person_id']}" if gesture.get("person_id") is not None else "UNASSIGNED"
            status_text = f"{who}: L{gesture['level']} {gesture['level_name']} | CYCLES {gesture['cycles']}/5"
            status_y = 265 + gesture_index * 34
            status_color = (0, 0, 255) if gesture["candidate"] else (0, 220, 255)
            cv2.putText(
                output, status_text, (25, status_y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.58, status_color, 2, cv2.LINE_AA,
            )
        height, width = output.shape[:2]
        if pending_alerts:
            person_id, timestamp = next(reversed(pending_alerts.items()))
            tracked = any(person["track_id"] == person_id for person in result["people"])
            location = "LIVE" if tracked else "LAST SEEN"
            cv2.rectangle(output, (0, height-42), (width, height), (40, 24, 155), -1)
            cv2.putText(output, f"SOS ({len(pending_alerts)}) ID {person_id} {timestamp} {location} | A: ACK ALL",
                        (12, height-14), cv2.FONT_HERSHEY_SIMPLEX, .55, (255, 255, 255), 2, cv2.LINE_AA)
        hud_lines = [
            (f"FPS: {fps:.1f}", 40, (255, 255, 255)),
            (f"YOLO INFERENCE: {result['inference_ms']:.1f} ms", 78, (255, 255, 255)),
            (f"PEOPLE: {result['count']}", 116, (0, 255, 0)),
            ("CAHAYA RENDAH" if dark else "POSE: YOLO", 154, (0, 210, 255)),
            (f"CAMERA: {width}x{height}", 192, (255, 255, 255)),
            (f"GESTURE ENGINE: MULTI-LEVEL", 226, (0, 220, 255)),
        ]
        for text, y, color in hud_lines:
            cv2.putText(
                output, text, (25, y), cv2.FONT_HERSHEY_SIMPLEX,
                0.75, color, 2, cv2.LINE_AA,
            )
        return output

    def show(self, frame):
        display = resize_contain(frame, self.screen_width, self.screen_height)
        cv2.imshow(self.window_name, display)

    def read_key(self):
        return cv2.waitKey(1) & 0xFF

    def close(self):
        cv2.destroyAllWindows()

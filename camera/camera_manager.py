import cv2


class CameraManager:
    def __init__(self, camera_index=0, resolutions=None, fps_target=30):
        self.camera_index = camera_index
        self.resolutions = resolutions or [(1280, 720), (640, 480)]
        self.fps_target = fps_target
        self.cap = None
        self.width = 0
        self.height = 0
        self.backend = "unknown"

    def open(self):
        # DirectShow dipilih karena hasil benchmark webcam Windows sebelumnya stabil.
        self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)

        if not self.cap.isOpened():
            self.cap.release()
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_ANY)

        if not self.cap.isOpened():
            raise RuntimeError(
                f"Tidak dapat membuka kamera index {self.camera_index}."
            )

        self.cap.set(cv2.CAP_PROP_FPS, self.fps_target)

        selected = None
        for requested_width, requested_height in self.resolutions:
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, requested_width)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, requested_height)

            # Buang beberapa frame agar driver selesai menerapkan mode.
            frame = None
            for _ in range(5):
                ok, frame = self.cap.read()
                if not ok:
                    frame = None
                    break

            if frame is None:
                continue

            actual_height, actual_width = frame.shape[:2]
            selected = (actual_width, actual_height)

            # Terima mode aktual yang valid. Driver boleh fallback dari request,
            # misalnya request 1080p tetapi webcam mengeluarkan 720p.
            if actual_width > 0 and actual_height > 0:
                break

        if selected is None:
            self.release()
            raise RuntimeError("Kamera terbuka tetapi tidak menghasilkan frame.")

        self.width, self.height = selected
        self.backend = self.cap.getBackendName()
        return self

    def read(self):
        if self.cap is None or not self.cap.isOpened():
            return False, None
        return self.cap.read()

    def release(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

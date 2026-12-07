# Camera index 0 biasanya webcam utama. Ubah ke 1, 2, dst. jika perlu.
CAMERA_INDEX = 0

# CameraManager mencoba resolusi dari terbesar ke terkecil.
# Webcam yang diuji sebelumnya memberikan maksimum aktual 1280x720.
CAMERA_RESOLUTIONS = [
    (1920, 1080),
    (1280, 720),
    (640, 480),
]

CAMERA_FPS_TARGET = 30

# Model COCO Nano yang sudah diuji terpisah.
MODEL_PATH = "yolo26n-pose.pt"

# 0 = CUDA GPU pertama; gunakan "cpu" untuk fallback manual.
DEVICE = "cpu"

IMAGE_SIZE = 640
CONFIDENCE = 0.35

# ByteTrack sudah terintegrasi di Ultralytics, tidak perlu package terpisah.
TRACKER_CONFIG = "bytetrack.yaml"

WINDOW_NAME = "SOS WATCH - PHASE 1"
FULLSCREEN = True

# MediaPipe hand landmark model
HAND_MODEL_PATH = "models/hand_landmarker.task"
HAND_MAX_NUM = 4
HAND_DETECTION_CONFIDENCE = 0.5
HAND_PRESENCE_CONFIDENCE = 0.5
HAND_TRACKING_CONFIDENCE = 0.5


# Open-close palm SOS gesture recognition
GESTURE_EXTENDED_RATIO = 1.18
GESTURE_OPEN_FINGERS_REQUIRED = 4
GESTURE_CLOSED_FINGERS_MAX = 1
GESTURE_STABLE_FRAMES = 3
GESTURE_CYCLES_REQUIRED = 3
GESTURE_CYCLE_WINDOW_SECONDS = 6.0
GESTURE_ALERT_HOLD_SECONDS = 3.0


# Multi-level SOS verification thresholds (experimental defaults)
SOS_OBSERVATION_CYCLES = 1
SOS_CANDIDATE_CYCLES = 2
SOS_CONFIRMED_CYCLES = 3
SOS_ALERT_CYCLES = 5
SOS_OBSERVATION_WINDOW_SECONDS = 6.0
SOS_CANDIDATE_WINDOW_SECONDS = 8.0
SOS_CONFIRMATION_WINDOW_SECONDS = 10.0
SOS_ALERT_COOLDOWN_SECONDS = 60.0
SOS_STATE_TIMEOUT_SECONDS = 12.0

import time
import cv2
import torch

from config.settings import (
    CAMERA_INDEX, CAMERA_RESOLUTIONS, CAMERA_FPS_TARGET,
    MODEL_PATH, DEVICE, IMAGE_SIZE, CONFIDENCE, TRACKER_CONFIG,
    WINDOW_NAME, FULLSCREEN,
    SOS_OBSERVATION_CYCLES, SOS_CANDIDATE_CYCLES,
    SOS_CONFIRMED_CYCLES, SOS_ALERT_CYCLES,
    SOS_OBSERVATION_WINDOW_SECONDS, SOS_CANDIDATE_WINDOW_SECONDS,
    SOS_CONFIRMATION_WINDOW_SECONDS, SOS_ALERT_COOLDOWN_SECONDS,
    SOS_STATE_TIMEOUT_SECONDS,
)
from camera.camera_manager import CameraManager
from detection.person_tracker import PersonTracker
from recognition.arm_wave import ArmWaveRecognizer
from interface.dashboard import Dashboard


def main():
    if DEVICE == 0 and not torch.cuda.is_available():
        raise RuntimeError(
            "CUDA tidak tersedia. Periksa instalasi PyTorch CUDA "
            "atau ubah DEVICE menjadi 'cpu' di config/settings.py."
        )

    if torch.cuda.is_available():
        print(f"[GPU] {torch.cuda.get_device_name(0)}")
        print(
            "[VRAM] "
            f"{torch.cuda.get_device_properties(0).total_memory / 1024**3:.2f} GB"
        )

    camera = CameraManager(
        camera_index=CAMERA_INDEX,
        resolutions=CAMERA_RESOLUTIONS,
        fps_target=CAMERA_FPS_TARGET,
    )
    tracker = PersonTracker(
        model_path=MODEL_PATH,
        device=DEVICE,
        image_size=IMAGE_SIZE,
        confidence=CONFIDENCE,
        tracker_config=TRACKER_CONFIG,
    )
    gesture_recognizer = ArmWaveRecognizer(
        observation_cycles=SOS_OBSERVATION_CYCLES,
        candidate_cycles=SOS_CANDIDATE_CYCLES,
        confirmed_cycles=SOS_CONFIRMED_CYCLES,
        alert_cycles=SOS_ALERT_CYCLES,
        observation_window_seconds=SOS_OBSERVATION_WINDOW_SECONDS,
        candidate_window_seconds=SOS_CANDIDATE_WINDOW_SECONDS,
        confirmation_window_seconds=SOS_CONFIRMATION_WINDOW_SECONDS,
        alert_cooldown_seconds=SOS_ALERT_COOLDOWN_SECONDS,
        state_timeout_seconds=SOS_STATE_TIMEOUT_SECONDS,
    )
    dashboard = Dashboard(
        window_name=WINDOW_NAME,
        fullscreen=FULLSCREEN,
    )

    fps = 0.0
    fps_frames = 0
    fps_window_start = time.perf_counter()
    pending_alerts = {}

    try:
        camera.open()
        dashboard.open()
        print(f"[CAMERA] Actual resolution: {camera.width}x{camera.height}")
        print(f"[CAMERA] Backend: {camera.backend}")
        print("[INFO] YOLO Pose + ByteTrack + Multi-Level SOS Verification aktif.")
        print("[INFO] Angkat lengan di atas bahu dan lambaikan. Tekan Q atau ESC untuk keluar.")

        while True:
            ok, frame = camera.read()
            if not ok:
                print("[WARN] Frame kamera gagal dibaca.")
                break

            person_result = tracker.process(frame)
            gestures = gesture_recognizer.update(person_result['people'])
            for gesture in gestures:
                if gesture["new_alert"]:
                    pending_alerts[gesture["person_id"]] = time.strftime("%H:%M:%S")
            sample = frame[::16, ::16]
            dark = float(sample.mean(axis=(0, 1)) @ [.0722, .7152, .2126]) < 45

            fps_frames += 1
            now = time.perf_counter()
            elapsed = now - fps_window_start
            if elapsed >= 1.0:
                fps = fps_frames / elapsed
                fps_frames = 0
                fps_window_start = now

            display_frame = dashboard.render(
                frame=frame,
                result=person_result,
                camera_resolution=(camera.width, camera.height),
                fps=fps,
                gestures=gestures,
                pending_alerts=pending_alerts,
                dark=dark,
            )
            dashboard.show(display_frame)

            key = dashboard.read_key()
            if key in (ord("a"), ord("A")):
                pending_alerts.clear()
            if key in (ord("q"), ord("Q"), 27):
                break

    finally:
        camera.release()
        dashboard.close()
        print("[INFO] SOS Watch Phase 4 dihentikan.")


if __name__ == "__main__":
    main()

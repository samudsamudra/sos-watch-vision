import argparse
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
from recognition.hts import HTSRecognizer
from interface.dashboard import Dashboard


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hand-pose", nargs="?", const="hts-hand-pose.onnx", metavar="WEIGHTS",
                        help="Mode HTS dengan bobot YOLO tangan 21 titik")
    args = parser.parse_args()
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
    hand_detector = None
    if args.hand_pose:
        from detection.yolo_hand_pose import YoloHandPose

        hand_detector = YoloHandPose(args.hand_pose, DEVICE)
    recognizer_type = HTSRecognizer if hand_detector else ArmWaveRecognizer
    gesture_recognizer = recognizer_type(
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
    hands, gestures = [], []

    try:
        camera.open()
        dashboard.open()
        print(f"[CAMERA] Actual resolution: {camera.width}x{camera.height}")
        print(f"[CAMERA] Backend: {camera.backend}")
        print("[INFO] YOLO Pose + ByteTrack + Multi-Level SOS Verification aktif.")
        instruction = "Hadapkan empat jari ke kamera, kepalkan, lalu buka lagi." if hand_detector else "Angkat lengan di atas bahu dan lambaikan."
        print(f"[INFO] {instruction} Tekan Q atau ESC untuk keluar.")

        while True:
            ok, frame = camera.read()
            if not ok:
                print("[WARN] Frame kamera gagal dibaca.")
                break

            person_result = tracker.process(frame)
            people = person_result["people"]
            if hand_detector:
                sample = hand_detector.process(frame, people)
                if sample is not None:
                    hands = sample
                    gestures = gesture_recognizer.update(hands)
                else:
                    gestures = [dict(gesture, new_alert=False) for gesture in gestures]
            else:
                gestures = gesture_recognizer.update(people)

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
                hands=hands,
                hand_ms=hand_detector.inference_ms if hand_detector else None,
            )
            dashboard.show(display_frame)

            key = dashboard.read_key()
            if key in (ord("q"), ord("Q"), 27):
                break

    finally:
        camera.release()
        dashboard.close()
        print("[INFO] SOS Watch Phase 4 dihentikan.")


if __name__ == "__main__":
    main()

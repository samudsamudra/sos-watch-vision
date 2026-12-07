# SOS Watch - Phase 4: YOLO Pose

## Levels (experimental defaults)
- L0 NORMAL: no completed open-close cycle
- L1 OBSERVATION: 1 cycle within 6 seconds
- L2 SOS CANDIDATE: 2 cycles within 8 seconds; assigned person's box turns red
- L3 CONFIRMED PATTERN: 3 cycles within 10 seconds
- L4 SOS ALERT: 5 total cycles within 10 seconds; operator verification banner

A cycle is two direction reversals of a wrist held above the shoulder.
YOLO Pose provides shoulder, elbow, and wrist coordinates. Motion is
measured relative to the shoulder and scaled by arm length. State is
keyed by ByteTrack person ID and arm, and low-confidence joints interrupt
the current motion sequence.

Alert cooldown (60 seconds) suppresses duplicate alert events only.
It does not stop inference or candidate highlighting.

## Run
This branch is the course license demo. At launch, enter
`htskelompok2josjis` in the console. The key is required each time.
An incorrect or cancelled entry stops startup before AI and camera.
This shared public key demonstrates activation, without payment processing.

See [technical presentation notes](docs/presentasi-teknis.md).

Windows x64 users can download `SOS-Watch-Windows-x64.zip` from
[GitHub Releases](https://github.com/samudsamudra/hts-offline-/releases).
Extract the entire ZIP and double-click `SOS-Watch.exe`. Keep the
`_internal` folder beside it. The portable build includes the CPU runtime
and pose model. Allow camera access in Windows if prompted.

### Running from source
Activate your Python environment, install `requirements-ai.txt`, and run:
`python main.py`

Ultralytics loads `yolo26n-pose.pt` and downloads it on first use if needed.
Set `DEVICE = "cpu"` in `config/settings.py` if CUDA is unavailable.

## Fine-tuning and evaluation
For custom pose fine-tuning, annotate person boxes and 17 COCO keypoints
on frames from the target camera. Use distinct participants and recording
sessions for train, validation, and test. Include 8 m footage, both arms,
several angles and lighting conditions, and partially obscured people.

`yolo pose train model=yolo26n-pose.pt data=dataset.yaml imgsz=960 epochs=50`

Point `MODEL_PATH` at the resulting `best.pt` after validation. Pose training
improves keypoints. Evaluate the wave logic separately on complete videos,
including ordinary waving, reaching, walking, and crowded scenes. Report
missed SOS sequences, false candidates per hour, track ID switches, and
time to L2/L4 by distance and condition.

This is an experimental heuristic, not a validated emergency detection
system. All red boxes and alerts require operator verification. Test
false positives and false negatives before any real event deployment.

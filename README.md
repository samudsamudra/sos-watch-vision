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
Windows x64 users can download `SOS-Watch-Windows-x64.zip` from
[GitHub Releases](https://github.com/samudsamudra/hts-offline-/releases).
Extract the entire ZIP and double-click `SOS-Watch.exe`. Keep the
`_internal` folder beside it. The portable build includes the CPU runtime
and pose model. Allow camera access in Windows if prompted.

### Running from source

#### HTS hand sign preview

HTS uses a second YOLO Pose model with 21 hand keypoints on crops around
the tracked person's wrists. Show four fingers (index through little finger),
close them into a fist, then reopen to complete one cycle. The thumb is
ignored. Low-confidence poses do not advance the sequence.

To try the community YOLO26s Hand Pose baseline from the repository root:

```powershell
python -m pip install -r requirements-ai.txt
.\Get-HtsModel.ps1
python main.py --hand-pose
```

The downloader pins the [upstream ONNX model](https://huggingface.co/poptoz/yolo26-hand-pose-face-detection)
and checks SHA-256. The model runs locally on CPU. HTS samples one wrist
at a time, preferring a raised hand, and draws visible finger joints on
the preview. The HTS line shows the detected hand count and processing
time for the latest sample.

For your own checkpoint:

```powershell
yolo pose train model=yolo26n-pose.pt data=hand-keypoints.yaml imgsz=640 epochs=100 project=runs/hts name=hand-pose
python main.py --hand-pose runs/hts/hand-pose/weights/best.pt
```

Test with real open/fist video
at the intended camera distance before using the alert. Running
`python main.py` without arguments starts the existing arm-wave mode.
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

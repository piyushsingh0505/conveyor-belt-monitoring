# Industrial Conveyor Monitoring Backend

Python backend for conveyor monitoring using YOLO object detection, ByteTrack tracking for one-time counting, virtual-line counting, and optical-flow belt speed estimation.

## What it produces

- Live annotated camera/video window with cumulative count and belt speed.
- Annotated video recording is optional and disabled by default.
- `output/measurements.csv`: per-frame object speed, belt speed, and cumulative object count.
- `output/summary.json`: run summary and total count.

## macOS setup

Use Python 3.11 or 3.12. Avoid bleeding-edge Python versions for computer-vision package compatibility.

```bash
# 1. Install Homebrew if needed, then:
brew install python@3.11

# 2. Enter project directory:
cd conveyor_monitor

# 3. Create and activate a virtual environment:
python3.11 -m venv .venv
source .venv/bin/activate

# 4. Upgrade pip and install dependencies:
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 5. Run using the default webcam:
python -m conveyor_monitor.pipeline --source 0 --config config.yaml

# Or run on a video file:
python -m conveyor_monitor.pipeline --source "/full/path/to/conveyor_video.mp4" --config config.yaml
```

The OpenCV live window displays `OBJECTS PASSED`, `BELT SPEED`, and `OBJECT SPEED` while frames are being processed. For a dashboard matching the reference layout, run:

```bash
python -m conveyor_monitor.web_dashboard --source "/full/path/to/conveyor_video.mp4" --config config.yaml
```

This opens a local browser dashboard with metric cards, live video, speed history, and count history. For recorded sources, `loop_video: true` replays the video continuously and resets the count at the start of each replay. For live camera sources, the stream continues until the process is stopped.

The first run downloads the YOLO11n weights automatically. Internet access is required for this initial download.

## Calibration is mandatory for meaningful belt-speed values

1. Keep the camera fixed. Do not move/zoom it during a run.
2. Put a ruler or known-length marker in the conveyor plane.
3. Measure its pixel length in the video frame (for example, 250 px).
4. If the known physical length is 0.5 m, set `pixels_per_meter: 500.0`.
5. For perspective-heavy views, use a calibrated homography / perspective correction before treating belt-speed results as production-grade.

The current output shows average speed of the currently tracked objects, conveyor-belt speed, and the cumulative number of objects that pass the virtual counting line. Object IDs and object classifications are not shown. Tracking is still used internally so each object is counted once.

Object speed is estimated from calibrated frame-to-frame displacement of tracked objects. It is an image-plane estimate and requires a fixed camera plus a valid `pixels_per_meter` calibration.

## Belt ROI is important

Optical flow must look at belt texture, not the objects. Set `belt_roi: [x1, y1, x2, y2]` to a rectangle containing exposed belt surface. Use a belt region with visible texture, speckles, seams, or a high-contrast marker. A perfectly uniform belt has no reliable optical-flow features; the software will report that it is acquiring texture / belt speed unavailable rather than inventing a value.

## Detection model

The default `yolo11n.pt` is a pretrained COCO model. The configuration uses a lower confidence threshold, larger inference size, and a longer ByteTrack buffer to improve small-object retention, but it still cannot reliably detect arbitrary factory items that are absent from COCO. For a real plant deployment, collect and label representative images, train a custom one-class Ultralytics YOLO model, and set `model: "/path/to/best.pt"` in `config.yaml`.

## Apple Silicon

The config defaults to `device: "mps"` for Apple Silicon acceleration. If PyTorch/MPS is unavailable or errors, set `device: "cpu"`. CPU mode is slower but more compatible. Close other GPU-heavy applications if MPS memory is constrained.

## Important operating assumptions / limitations

- Camera is stationary and rigidly mounted.
- Conveyor motion is visible in the image.
- Belt surface ROI excludes moving packages as much as practical.
- One virtual counting line is selected automatically along the dominant object-motion axis; travel direction is inferred from tracked motion.
- Each ByteTrack ID can create only one line-crossing event per replay. Counted IDs remain remembered even after a stale live track is removed, and all counted IDs reset when replay starts.
- Severe overlaps, identical touching objects, motion blur, low light, and missed detections can still prevent an object from being detected or tracked in the first place.
- The reported belt speed is the median optical-flow motion in the configured belt ROI. It is not a motor encoder measurement.
- For a production safety/quality system, validate against encoder/tachometer readings and manually counted test runs. Add camera calibration/homography, illumination control, alarms, health monitoring, and custom-trained detection before operational use.

## Submission plan

1. Fix camera and establish a belt-only optical-flow ROI.
2. Calibrate pixels per metre using a known distance in the conveyor plane.
3. Run YOLO + ByteTrack internally to maintain tracks for counting.
4. Count each tracked object once when it crosses the configured virtual line.
5. Estimate belt speed independently from belt ROI optical flow.
6. Save annotated footage, CSV measurements, and JSON summary.
7. Compare counts and belt speed against manual/encoder ground truth and tune thresholds.

## Short project description (edit in your own words)

"I built a real-time conveyor monitoring backend in Python. It uses YOLO for object detection, ByteTrack internally to prevent duplicate counts, and a virtual line to count objects as they pass. OpenCV optical flow independently estimates conveyor belt speed from a belt-only region. The system supports webcam and recorded-video input and exports annotated video, CSV measurements, and a JSON summary."

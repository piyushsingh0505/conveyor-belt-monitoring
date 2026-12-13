# Industrial Conveyor Monitoring System

A real-time computer vision system for monitoring conveyor belts using Python, YOLO object detection, ByteTrack object tracking, virtual-line counting, and OpenCV optical flow.

The system can process a live webcam feed or a recorded video and estimate:

1. Total number of objects passing through the conveyor.
2. Conveyor belt speed in metres per second (m/s).
3. Current tracked object speed in metres per second (m/s).
4. Processing performance in frames per second (FPS).

It also provides a local browser dashboard with live video and monitoring metrics.

---

# 1. Project Overview

This project is designed to monitor objects moving on a conveyor belt using a camera.

The system performs the following operations:

- Captures frames from a webcam or video file.
- Detects objects using YOLO.
- Tracks objects using ByteTrack.
- Counts each tracked object once when it crosses a virtual counting line.
- Estimates conveyor belt speed using optical flow.
- Estimates object speed using tracked object displacement.
- Displays live monitoring information.
- Optionally saves measurements and run summaries.

## Main Technologies

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| OpenCV | Camera input, image processing and video streaming |
| YOLO11n | Object detection |
| ByteTrack | Object tracking and duplicate-count prevention |
| Optical Flow | Conveyor belt speed estimation |
| HTML | Dashboard structure |
| CSS | Dashboard design and styling |
| JavaScript | Live dashboard updates |
| Python HTTP Server | Local dashboard server |

**Note:** The dashboard uses custom HTML, CSS and JavaScript with Python's built-in `http.server`. It does not require Streamlit, Flask, React or FastAPI.

---

# 2. Project Structure

The project follows this structure:

```text
conveyor_monitor/
│
├── conveyor_monitor/
│   ├── __init__.py
│   ├── pipeline.py
│   ├── web_dashboard.py
│   ├── tracker.py
│   └── vision.py
│
├── output/
│   └── (Generated output files)
│
├── config.yaml
├── requirements.txt
├── README.md
└── yolo11n.pt
```

### Explanation of Important Files

**pipeline.py**

The main processing engine. It captures video frames, runs YOLO detection, performs tracking, calculates object and belt speed, and updates monitoring statistics.

**web_dashboard.py**

Runs the local browser dashboard. It contains the HTML, CSS and JavaScript interface, starts a Python HTTP server, and streams processed camera frames to the browser.

**tracker.py**

Handles object tracking, object IDs and one-time counting when an object crosses the virtual line.

**vision.py**

Contains computer vision functionality, including image processing and optical-flow-based motion estimation.

**config.yaml**

Stores model settings, camera calibration, detection thresholds, tracking configuration and output options.

**requirements.txt**

Contains the Python packages required to run the project.

---

# 3. System Requirements

## Windows

- Windows 10 or Windows 11
- Python 3.11 or 3.12
- Webcam or recorded video
- Internet connection for the first YOLO model download
- VS Code (recommended)

## macOS

- macOS
- Python 3.11 or 3.12
- MacBook webcam or external camera
- Apple Silicon or Intel processor
- Internet connection for the first YOLO model download
- VS Code (recommended)

**Important:** Avoid bleeding-edge Python versions because some computer vision packages may not support them reliably.

---

# 4. Installation on Windows

### Step 1: Install Python

Download Python 3.11 or 3.12:

https://www.python.org/downloads/

During installation, select:

`Add Python to PATH`

Verify the installation in PowerShell:

```powershell
python --version
```

### Step 2: Open the Project Directory

Open PowerShell or the VS Code terminal.

Navigate to your project directory:

```powershell
cd path\to\conveyor_monitor
```

### Step 3: Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 4: Activate the Virtual Environment

```powershell
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then activate again:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 5: Upgrade pip

```powershell
python -m pip install --upgrade pip
```

### Step 6: Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

Wait until all packages finish installing.

---

# 5. Installation on macOS

### Step 1: Install Homebrew

If Homebrew is not installed, visit:

https://brew.sh/

### Step 2: Install Python 3.11

```bash
brew install python@3.11
```

Verify:

```bash
python3.11 --version
```

### Step 3: Open the Project Directory

```bash
cd /path/to/conveyor_monitor
```

### Step 4: Create a Virtual Environment

```bash
python3.11 -m venv .venv
```

### Step 5: Activate the Environment

```bash
source .venv/bin/activate
```

### Step 6: Upgrade pip

```bash
python -m pip install --upgrade pip
```

### Step 7: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

---

# 6. Running the Project

The project supports two input sources:

- Live webcam
- Recorded video

You can run the processing pipeline directly or use the browser dashboard.

## Option A: Run Using a Live Webcam

### Windows

```powershell
python -m conveyor_monitor.pipeline --source 0 --config config.yaml
```

### macOS

```bash
python -m conveyor_monitor.pipeline --source 0 --config config.yaml
```

Here, `0` represents the default camera.

The application will open a live processing window and display monitoring information.

## Option B: Run Using a Recorded Video

Replace the example path with your actual video file.

### Windows

```powershell
python -m conveyor_monitor.pipeline --source "C:\Users\YourName\Videos\conveyor.mp4" --config config.yaml
```

### macOS

```bash
python -m conveyor_monitor.pipeline --source "/Users/YourName/Videos/conveyor.mp4" --config config.yaml
```

## Option C: Run the Browser Dashboard

The browser dashboard displays four monitoring cards and the processed video feed.

### Windows — Live Webcam

```powershell
python -m conveyor_monitor.web_dashboard --source 0 --config config.yaml
```

### macOS — Live Webcam

```bash
python -m conveyor_monitor.web_dashboard --source 0 --config config.yaml
```

### Windows — Recorded Video

```powershell
python -m conveyor_monitor.web_dashboard --source "C:\Users\YourName\Videos\conveyor.mp4" --config config.yaml
```

### macOS — Recorded Video

```bash
python -m conveyor_monitor.web_dashboard --source "/Users/YourName/Videos/conveyor.mp4" --config config.yaml
```

The dashboard automatically opens in your browser.

If it does not open automatically, visit:

http://127.0.0.1:8765/

To stop the application, press `Ctrl + C` in the terminal.

---

# 7. Dashboard Explanation

The dashboard contains four important monitoring metrics.

### 1. Objects Passed

Displays the cumulative number of objects that have crossed the virtual counting line.

ByteTrack maintains object identities internally to prevent the same tracked object from being counted multiple times.

### 2. Belt Speed

Displays the estimated conveyor belt speed in metres per second (m/s).

The calculation uses optical flow from a selected region of the conveyor belt.

### 3. Current Object Speed

Displays the estimated speed of currently tracked objects.

The calculation uses the movement of tracked objects between consecutive frames and the configured pixel-to-metre calibration.

### 4. Processing FPS

Displays the processing speed of the computer vision pipeline in frames per second.

A higher FPS generally indicates faster frame processing.

---

# 8. How the System Works

The processing workflow is:

```text
Camera / Video Input
        |
        v
   Frame Capture
        |
        v
   YOLO Detection
        |
        v
   ByteTrack Tracking
        |
        v
 Virtual Line Counting
        |
        +--------------------+
        |                    |
        v                    v
 Object Speed          Belt Speed
 Estimation            Estimation
        |                    |
        +---------+----------+
                  |
                  v
          Monitoring Metrics
                  |
                  v
          Browser Dashboard
                  |
                  v
          Output / Reports
```

### YOLO Object Detection

YOLO identifies objects in each frame and generates bounding boxes around detected objects.

The default model is `yolo11n.pt`, a pretrained COCO model.

### ByteTrack Object Tracking

ByteTrack associates detected objects across consecutive frames.

It assigns tracking IDs internally so the same object can be followed and counted only once per replay.

### Virtual-Line Counting

The system uses a virtual counting line.

When a tracked object crosses this line, the cumulative object count increases.

### Object Speed Estimation

The system measures tracked-object displacement between frames and uses the configured calibration to estimate speed.

### Conveyor Belt Speed Estimation

OpenCV optical flow estimates movement of visual features in the belt region.

The median optical-flow movement is used to estimate belt speed.

This is an image-based estimate, not a direct motor or encoder measurement.

---

# 9. Configuration File

The `config.yaml` file controls how the monitoring system operates.

Important settings include:

| Parameter | Explanation |
|---|---|
| `pixels_per_meter` | Pixel-to-metre calibration |
| `belt_roi` | Region of interest for belt speed estimation |
| `count_line_position` | Position of virtual counting line |
| `count_line_orientation` | Vertical or horizontal line orientation |
| `travel_direction` | Expected object movement direction |
| `model` | YOLO model file |
| `tracker` | ByteTrack configuration |
| `confidence` | Minimum detection confidence |
| `iou` | Detection overlap threshold |
| `image_size` | YOLO inference image size |
| `device` | Processing device, such as MPS, CPU or CUDA |
| `loop_video` | Replays recorded videos continuously |
| `save_annotated_video` | Enables annotated video output |
| `save_csv` | Enables CSV measurements |
| `save_summary` | Enables JSON summary |

### Example Configuration

```yaml
pixels_per_meter: 500.0

belt_roi: null

count_line_position: 0.50
count_line_orientation: "vertical"
travel_direction: "right_to_left"

model: "yolo11n.pt"
tracker: "bytetrack_conveyor.yaml"

confidence: 0.15
iou: 0.50
image_size: 1280

device: "mps"

loop_video: true

save_annotated_video: false
save_csv: false
save_summary: false
```

**Platform-specific device settings:**

- macOS with supported Apple Silicon: `device: "mps"`
- Windows with supported NVIDIA CUDA setup: `device: "cuda"`
- Windows or macOS CPU mode: `device: "cpu"`

Use CPU if the selected acceleration device is unavailable.

---

# 10. Camera Calibration

Calibration is necessary to obtain meaningful speed estimates.

### Step 1: Keep the Camera Fixed

The camera should not move or zoom during processing.

### Step 2: Place a Known-Length Marker

Place a ruler or another object of known physical length in the conveyor plane.

### Step 3: Measure Pixel Distance

For example:

- Physical distance = 0.5 metres
- Pixel distance = 250 pixels

### Step 4: Calculate Pixels Per Metre

Formula:

```text
Pixels Per Metre = Pixel Distance / Physical Distance

250 / 0.5 = 500 pixels per metre
```

Set:

```yaml
pixels_per_meter: 500.0
```

For perspective-heavy camera views, a calibrated homography or perspective correction is recommended before using the measurements for production purposes.

---

# 11. Belt Region of Interest (ROI)

The belt ROI is important for reliable optical-flow-based belt speed estimation.

The ROI should contain exposed conveyor belt surface and should exclude moving objects as much as possible.

Example:

```yaml
belt_roi: [x1, y1, x2, y2]
```

The four values represent the rectangle's top-left and bottom-right pixel coordinates.

Choose a region with visible texture, seams, speckles or high-contrast markers.

A perfectly uniform belt may not contain enough visual features for reliable optical flow.

In that situation, the system may report that it is acquiring texture or that belt speed is unavailable.

---

# 12. Detection Model and Custom Training

The default `yolo11n.pt` model is pretrained on the COCO dataset.

It may not reliably detect small or unusual factory objects that are not represented in its training data.

For better performance in a real industrial environment:

1. Collect representative conveyor images.
2. Annotate the objects in those images.
3. Prepare a YOLO-format dataset.
4. Train a custom Ultralytics YOLO model.
5. Save the trained model as `best.pt`.
6. Update the model path in `config.yaml`.

Example:

```yaml
model: "best.pt"
```

A custom-trained model can improve detection of objects specific to the conveyor environment.

---

# 13. Output Files

The application can generate the following files in the `output/` directory.

| File | Purpose |
|---|---|
| `measurements.csv` | Per-frame object speed, belt speed and cumulative count |
| `summary.json` | Run summary and total object count |
| Annotated video | Video with detection and monitoring overlays, when enabled |

To generate the CSV and JSON reports, enable these options in `config.yaml`:

```yaml
save_csv: true
save_summary: true
```

To enable annotated video recording:

```yaml
save_annotated_video: true
```

The output files are generated by the pipeline when the corresponding options are enabled.

---

# 14. Troubleshooting

### Problem 1: Camera Not Opening

Possible reasons:

- Camera is being used by another application.
- Camera permissions are disabled.
- Incorrect camera index.

Try:

```bash
python -m conveyor_monitor.pipeline --source 0 --config config.yaml
```

On macOS, check camera permissions under System Settings → Privacy & Security → Camera and allow access to your terminal application.

On Windows, check Settings → Privacy & security → Camera and enable camera access for desktop applications.

### Problem 2: YOLO Model Not Found

The first run downloads YOLO weights automatically.

Ensure internet access is available.

If necessary, verify that `yolo11n.pt` exists in the project directory or configure a valid model path.

### Problem 3: MPS Not Available on macOS

Change:

```yaml
device: "mps"
```

To:

```yaml
device: "cpu"
```

### Problem 4: CUDA Not Available on Windows

If CUDA is unavailable, use:

```yaml
device: "cpu"
```

### Problem 5: Belt Speed Shows Unavailable

Check the following:

- Camera is stationary.
- Belt is moving visibly.
- Belt ROI contains sufficient texture.
- Calibration is correct.
- Moving objects do not cover most of the ROI.

### Problem 6: Objects Are Not Detected

The default COCO model may not recognize all industrial objects.

Try improving lighting and camera positioning, adjusting detection thresholds, or training a custom YOLO model.

### Problem 7: Dashboard Does Not Open

Start the dashboard with:

```bash
python -m conveyor_monitor.web_dashboard --source 0 --config config.yaml
```

Then manually open:

http://127.0.0.1:8765/

If the port is already occupied, stop the previous dashboard process before restarting.

---

# 15. Important Limitations

- The camera must remain stationary.
- The belt should have visible movement and sufficient texture.
- Speed estimates depend on correct pixel-to-metre calibration.
- Optical flow is not a replacement for a motor encoder or tachometer.
- Overlapping objects, motion blur, low light and missed detections can reduce counting accuracy.
- The default COCO model may not detect every industrial object.
- Object classifications and tracking IDs are maintained internally but are not displayed on the dashboard.
- Production use requires validation against manual counts and encoder measurements.

---

# 16. Recommended Validation

Before using the system in an industrial environment:

1. Compare the automated object count with manually counted objects.
2. Compare estimated belt speed with a tachometer or encoder.
3. Test under different lighting conditions.
4. Test with overlapping and closely spaced objects.
5. Validate the custom detection model using representative conveyor footage.
6. Check processing FPS and system stability during extended runs.

---

# 17. Running the Project — Quick Reference

| Task | Command |
|---|---|
| Activate Windows environment | `.venv\Scripts\Activate.ps1` |
| Activate macOS environment | `source .venv/bin/activate` |
| Run webcam pipeline | `python -m conveyor_monitor.pipeline --source 0 --config config.yaml` |
| Run recorded video | `python -m conveyor_monitor.pipeline --source "video.mp4" --config config.yaml` |
| Run webcam dashboard | `python -m conveyor_monitor.web_dashboard --source 0 --config config.yaml` |
| Open dashboard | `http://127.0.0.1:8765/` |
| Stop application | `Ctrl + C` |

---

# 18. Project Description

This project implements a real-time industrial conveyor monitoring system using Python and computer vision.

It combines YOLO object detection and ByteTrack tracking to detect and count objects as they cross a virtual counting line. OpenCV optical flow independently estimates conveyor belt speed using a selected belt region, while tracked-object displacement is used to estimate individual object speed.

The system supports both live webcam and recorded-video input, provides a custom browser dashboard for monitoring real-time metrics, and supports exporting measurement data and run summaries.

**The project is intended as a computer vision monitoring prototype. Production deployment requires calibration, validation and industrial-grade safety and monitoring measures.**

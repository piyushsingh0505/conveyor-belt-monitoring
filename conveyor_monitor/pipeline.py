import argparse
import csv
import json
import time
from pathlib import Path

import cv2
import yaml
from ultralytics import YOLO

from .tracker import TrackMetrics
from .vision import BeltOpticalFlow

def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def draw_label(frame, text, origin, color=(40, 220, 40),
               font_scale=1.0, thickness=3):
    """Draw a large, high-contrast label that fits the current frame width."""
    x, y = origin
    font = cv2.FONT_HERSHEY_SIMPLEX
    max_width = max(1, frame.shape[1] - x - 12)
    (text_width, text_height), baseline = cv2.getTextSize(
        text, font, font_scale, thickness
    )
    if text_width > max_width:
        font_scale *= max_width / text_width
        thickness = max(2, int(round(thickness * font_scale)))
        (text_width, text_height), baseline = cv2.getTextSize(
            text, font, font_scale, thickness
        )

    padding = 6
    top = max(0, y - text_height - baseline - padding)
    right = min(frame.shape[1] - 1, x + text_width + padding)
    bottom = min(frame.shape[0] - 1, y + baseline + padding)
    cv2.rectangle(frame, (max(0, x - padding), top), (right, bottom),
                  (0, 0, 0), -1)
    cv2.putText(frame, text, (x, y), font, font_scale, color,
                thickness, cv2.LINE_AA)

def draw_fitted_text(frame, text, y, color, font_scale, thickness, x=10):
    """Draw large dashboard text while keeping it inside the video width."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    max_width = frame.shape[1] - x - 10
    (text_width, _), _ = cv2.getTextSize(text, font, font_scale, thickness)
    if text_width > max_width:
        font_scale *= max_width / text_width
        thickness = max(2, int(round(thickness * font_scale)))
    cv2.putText(frame, text, (x, y), font, font_scale, color,
                thickness, cv2.LINE_AA)

def draw_dashboard_card(frame, top, bottom, label, value, accent):
    """Draw one high-contrast dashboard card."""
    x1, x2 = 8, frame.shape[1] - 8
    cv2.rectangle(frame, (x1, top), (x2, bottom), (24, 28, 34), -1)
    cv2.rectangle(frame, (x1, top), (x1 + 7, bottom), accent, -1)
    draw_fitted_text(frame, label, top + 22, (185, 195, 205), 0.52, 2, x1 + 18)
    draw_fitted_text(frame, value, bottom - 11, accent, 1.05, 3, x1 + 18)

def draw_dashboard(frame, total_count, belt_speed, belt_valid,
                   object_speed, object_speed_valid, direction):
    """Draw a polished live count and speed dashboard."""
    panel_height = min(frame.shape[0], 270)
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (frame.shape[1], panel_height),
                  (7, 10, 15), -1)
    cv2.addWeighted(overlay, 0.88, frame, 0.12, 0, frame)

    draw_fitted_text(frame, "CONVEYOR MONITOR", 30, (255, 255, 255), 0.72, 2, 16)
    draw_fitted_text(frame, "LIVE ANALYTICS", 30, (120, 210, 255), 0.45, 2, 235)

    draw_dashboard_card(frame, 42, 102, "OBJECTS PASSED", str(total_count),
                        (70, 235, 120))
    belt_value = f"{belt_speed:.2f} m/s" if belt_valid else "ACQUIRING"
    draw_dashboard_card(frame, 110, 170, "CONVEYOR BELT SPEED", belt_value,
                        (0, 220, 255))
    object_value = f"{object_speed:.2f} m/s" if object_speed_valid else "ACQUIRING"
    draw_dashboard_card(frame, 178, 238, "CURRENT OBJECT SPEED", object_value,
                        (255, 190, 0))
    draw_fitted_text(frame, f"DIRECTION: {direction or 'DETECTING...'}", 260,
                     (225, 230, 235), 0.48, 2, 16)

def run(source, config_path, frame_callback=None):
    cfg = load_config(config_path)
    out_dir = Path(cfg.get("output_dir", "output"))
    out_dir.mkdir(parents=True, exist_ok=True)

    model = YOLO(cfg["model"])
    device = cfg.get("device", "mps")
    cap_source = int(source) if str(source).isdigit() else source
    cap = cv2.VideoCapture(cap_source)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video source: {source}")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps < 1 or fps > 240:
        fps = 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    line_position = float(cfg.get("count_line_position", 0.5))
    if not 0.0 < line_position < 1.0:
        raise ValueError("count_line_position must be between 0 and 1")
    orientation = cfg.get("count_line_orientation", "auto")
    if orientation not in ("auto", "vertical", "horizontal"):
        raise ValueError("count_line_orientation must be auto, vertical, or horizontal")
    direction = cfg.get("travel_direction", "auto")
    valid_directions = {
        "auto", "left_to_right", "right_to_left", "top_to_bottom", "bottom_to_top"
    }
    if direction not in valid_directions:
        raise ValueError("travel_direction is not supported")
    ppm = float(cfg["pixels_per_meter"])

    def build_metrics():
        return TrackMetrics(
            pixels_per_meter=ppm,
            smoothing=cfg.get("object_speed_smoothing", 0.35),
            min_displacement_px=cfg.get("min_object_displacement_px", 2.0),
            max_speed_mps=cfg.get("max_object_speed_mps", 8.0),
        )

    def build_flow():
        return BeltOpticalFlow(
            roi=cfg.get("belt_roi"),
            max_corners=cfg.get("flow_max_corners", 250),
            quality=cfg.get("flow_quality_level", 0.01),
            min_distance=cfg.get("flow_min_distance", 7),
            min_points=cfg.get("flow_min_points", 8),
            pixels_per_meter=ppm,
            max_speed_mps=cfg.get("max_belt_speed_mps", 5.0),
            smoothing=cfg.get("speed_smoothing", 0.35)
        )

    metrics = build_metrics()
    flow = build_flow()

    writer = None
    if cfg.get("save_annotated_video", True):
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(str(out_dir / "annotated_output.mp4"),
                                 fourcc, fps, (width, height))

    csv_file = None
    csv_writer = None
    if cfg.get("save_csv", True):
        csv_file = open(out_dir / "measurements.csv", "w", newline="", encoding="utf-8")
        csv_writer = csv.writer(csv_file)
        csv_writer.writerow(["timestamp_s", "object_speed_mps", "belt_speed_mps", "total_count"])

    frame_index = 0
    replay_number = 0
    loop_video = bool(cfg.get("loop_video", False))
    display = bool(cfg.get("display", True)) and frame_callback is None
    window_name = "Industrial Conveyor Monitor"
    if display:
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        display_scale = float(cfg.get("display_scale", 1.35))
        cv2.resizeWindow(window_name, int(width * display_scale),
                         int(height * display_scale))
    start_wall = time.time()
    last_timestamp = 0.0
    latest_belt_speed = 0.0
    belt_valid = False
    print("Conveyor monitor running. Press q in the video window to stop.")
    print(f"Input: {source} | Resolution: {width}x{height} | FPS: {fps:.2f}")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                if loop_video and not str(source).isdigit():
                    replay_number += 1
                    cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    metrics = build_metrics()
                    flow = build_flow()
                    latest_belt_speed = 0.0
                    belt_valid = False
                    frame_index = 0
                    last_timestamp = 0.0
                    start_wall = time.time()
                    model.predictor = None
                    print(f"Replay loop {replay_number}: restarting video")
                    continue
                break
            frame_index += 1
            # Use video timestamps when available; fall back to frame clock.
            pos_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            timestamp = pos_ms / 1000.0 if pos_ms > 0 else frame_index / fps
            dt = timestamp - last_timestamp if last_timestamp else 1.0 / fps
            if dt <= 0 or dt > 1.0:
                dt = 1.0 / fps
            last_timestamp = timestamp

            latest_belt_speed, belt_valid = flow.update(frame, dt)

            results = model.track(
                frame, persist=True,
                tracker=cfg.get("tracker", "bytetrack.yaml"),
                conf=float(cfg.get("confidence", 0.3)),
                iou=float(cfg.get("iou", 0.5)),
                imgsz=int(cfg.get("image_size", 960)),
                device=device, classes=cfg.get("classes"),
                augment=bool(cfg.get("augment", False)),
                verbose=False
            )
            active_ids = []
            if results and results[0].boxes is not None:
                boxes = results[0].boxes
                ids = boxes.id
                if ids is not None:
                    xyxy = boxes.xyxy.cpu().numpy()
                    track_ids = ids.int().cpu().tolist()
                    for box, tid in zip(xyxy, track_ids):
                        x1, y1, x2, y2 = box.astype(int)
                        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
                        active_ids.append(tid)
                        state, crossed = metrics.update(
                            tid, (cx, cy), timestamp, line_position,
                            orientation, direction, width, height
                        )
                        color = (0, 255, 0) if state.counted else (0, 180, 255)
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        if crossed:
                            draw_label(frame, "COUNTED", (x1, min(height - 10, y2 + 22)),
                                       (0, 255, 255))

            metrics.remove_stale(active_ids, max_age_seconds=3.0, now=timestamp)
            object_speed, object_speed_valid = metrics.active_average_speed(active_ids)
            active_axis = metrics.motion_axis
            if orientation == "vertical":
                active_axis = "x"
            elif orientation == "horizontal":
                active_axis = "y"
            if active_axis == "x":
                line_coord = int(width * line_position)
                cv2.line(frame, (line_coord, 0), (line_coord, height), (255, 80, 20), 2)
            elif active_axis == "y":
                line_coord = int(height * line_position)
                cv2.line(frame, (0, line_coord), (width, line_coord), (255, 80, 20), 2)
            if cfg.get("draw_frame_dashboard", frame_callback is None):
                draw_dashboard(frame, metrics.total_count, latest_belt_speed,
                               belt_valid, object_speed, object_speed_valid,
                               metrics.motion_direction)

            if csv_writer:
                csv_writer.writerow([
                    f"{timestamp:.4f}",
                    f"{object_speed:.4f}" if object_speed_valid else "",
                    f"{latest_belt_speed:.4f}" if belt_valid else "",
                    metrics.total_count,
                ])

            if writer:
                writer.write(frame)
            if frame_callback:
                elapsed = max(time.time() - start_wall, 0.001)
                frame_callback(frame, {
                    "count": metrics.total_count,
                    "visible_boxes": len(active_ids),
                    "belt_speed": latest_belt_speed,
                    "belt_valid": belt_valid,
                    "object_speed": object_speed,
                    "object_speed_valid": object_speed_valid,
                    "direction": metrics.motion_direction or "detecting...",
                    "processing_fps": frame_index / elapsed,
                    "frame_index": frame_index,
                    "replay": replay_number,
                })
            if display:
                cv2.imshow(window_name, frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

            if frame_index % 100 == 0:
                elapsed = max(time.time() - start_wall, 0.001)
                print(f"Frames: {frame_index} | Count: {metrics.total_count} | "
                      f"Processing FPS: {frame_index / elapsed:.1f} | "
                      f"Belt: {latest_belt_speed:.2f} m/s" if belt_valid else
                      f"Frames: {frame_index} | Count: {metrics.total_count} | "
                      f"Processing FPS: {frame_index / elapsed:.1f} | Belt: unavailable")

    finally:
        cap.release()
        if writer:
            writer.release()
        if csv_file:
            csv_file.close()
        if display:
            cv2.destroyAllWindows()

    summary = {
        "source": str(source),
        "frames_processed": frame_index,
        "objects_counted": metrics.total_count,
        "pixels_per_meter": ppm,
        "last_object_speed_mps": object_speed if frame_index else None,
        "last_belt_speed_mps": latest_belt_speed if belt_valid else None,
        "note": "Speeds are estimates and depend on calibration, camera geometry, tracking quality and visible belt texture."
    }
    if cfg.get("save_summary", True):
        with open(out_dir / "summary.json", "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))
    print(f"Outputs saved in: {out_dir.resolve()}")

def main():
    parser = argparse.ArgumentParser(description="Real-time conveyor object count and speed monitor")
    parser.add_argument("--source", default="0",
                        help="Camera index (0) or path to video file")
    parser.add_argument("--config", default="config.yaml",
                        help="Path to YAML configuration")
    args = parser.parse_args()
    run(args.source, args.config)

if __name__ == "__main__":
    main()

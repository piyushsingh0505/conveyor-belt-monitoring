import argparse
from pathlib import Path

import cv2


def extract(source, dataset_root, every_n_frames=5, max_side=1280, prefix=""):
    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {source}")

    train_images = Path(dataset_root) / "images" / "train"
    val_images = Path(dataset_root) / "images" / "val"
    train_labels = Path(dataset_root) / "labels" / "train"
    val_labels = Path(dataset_root) / "labels" / "val"
    for path in (train_images, val_images, train_labels, val_labels):
        path.mkdir(parents=True, exist_ok=True)

    frame_index = 0
    saved = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame_index % every_n_frames != 0:
            frame_index += 1
            continue

        height, width = frame.shape[:2]
        scale = min(1.0, max_side / max(height, width))
        if scale < 1.0:
            frame = cv2.resize(frame, (round(width * scale), round(height * scale)),
                               interpolation=cv2.INTER_AREA)

        # Every fifth sampled frame goes to validation; the rest go to training.
        split = "val" if saved % 5 == 0 else "train"
        image_dir = val_images if split == "val" else train_images
        label_dir = val_labels if split == "val" else train_labels
        stem = f"{prefix}frame_{frame_index:06d}"
        cv2.imwrite(str(image_dir / f"{stem}.jpg"), frame,
                    [cv2.IMWRITE_JPEG_QUALITY, 95])
        (label_dir / f"{stem}.txt").touch()
        saved += 1
        frame_index += 1

    cap.release()
    print(f"Extracted {saved} frames from {source}")
    print(f"Training images: {len(list(train_images.glob('*.jpg')))}")
    print(f"Validation images: {len(list(val_images.glob('*.jpg')))}")


def main():
    parser = argparse.ArgumentParser(description="Extract frames for one-class YOLO annotation")
    parser.add_argument("source")
    parser.add_argument("--dataset", default="dataset")
    parser.add_argument("--every", type=int, default=5,
                        help="Save every Nth source frame")
    parser.add_argument("--max-side", type=int, default=1280)
    parser.add_argument("--prefix", default="")
    args = parser.parse_args()
    extract(args.source, args.dataset, args.every, args.max_side, args.prefix)


if __name__ == "__main__":
    main()

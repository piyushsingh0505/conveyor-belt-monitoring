import argparse
from pathlib import Path

import cv2
import numpy as np


def make_sheets(image_paths, output_dir, prefix, columns=5, rows=5):
    output_dir.mkdir(parents=True, exist_ok=True)
    tile_w, tile_h = 240, 165
    per_page = columns * rows
    pages = []
    for page_start in range(0, len(image_paths), per_page):
        page_paths = image_paths[page_start:page_start + per_page]
        tiles = []
        for image_path in page_paths:
            image = cv2.imread(str(image_path))
            if image is None:
                continue
            canvas = np.zeros((tile_h, tile_w, 3), dtype=np.uint8)
            h, w = image.shape[:2]
            scale = min((tile_w - 8) / w, (tile_h - 28) / h)
            resized = cv2.resize(image, (round(w * scale), round(h * scale)),
                                 interpolation=cv2.INTER_AREA)
            y = 24 + (tile_h - 24 - resized.shape[0]) // 2
            x = (tile_w - resized.shape[1]) // 2
            canvas[y:y + resized.shape[0], x:x + resized.shape[1]] = resized
            cv2.rectangle(canvas, (0, 0), (tile_w, 23), (10, 10, 10), -1)
            cv2.putText(canvas, image_path.stem, (5, 17),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 255, 255), 1,
                        cv2.LINE_AA)
            tiles.append(canvas)

        while len(tiles) < per_page:
            tiles.append(np.zeros((tile_h, tile_w, 3), dtype=np.uint8))
        page_rows = [np.hstack(tiles[i:i + columns])
                     for i in range(0, per_page, columns)]
        page = np.vstack(page_rows)
        page_path = output_dir / f"{prefix}_{page_start // per_page + 1:02d}.jpg"
        cv2.imwrite(str(page_path), page, [cv2.IMWRITE_JPEG_QUALITY, 92])
        pages.append(page_path)
    return pages


def main():
    parser = argparse.ArgumentParser(description="Create review contact sheets for YOLO images")
    parser.add_argument("--dataset", default="dataset")
    args = parser.parse_args()
    root = Path(args.dataset)
    out = root / "contact_sheets"
    all_paths = []
    for split in ("train", "val"):
        paths = sorted((root / "images" / split).glob("*.jpg"))
        all_paths.extend(paths)
        pages = make_sheets(paths, out, split)
        print(f"{split}: {len(paths)} images, {len(pages)} contact-sheet pages")
    pages = make_sheets(all_paths, out, "all")
    print(f"all: {len(all_paths)} images, {len(pages)} contact-sheet pages")


if __name__ == "__main__":
    main()

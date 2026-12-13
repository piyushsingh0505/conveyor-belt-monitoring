# One-class annotation workflow

The dataset is prepared for manual annotation. Do not train until every frame has been reviewed and labeled.

## Dataset layout

```text
dataset/
├── images/train/   # 259 images
├── images/val/     # 66 images
├── labels/train/   # matching YOLO label files
├── labels/val/     # matching YOLO label files
├── data.yaml
└── contact_sheets/ # visual review pages
```

All original images are preserved. Empty label files are placeholders only; they are not annotations.

## Annotation rules

- Use exactly one class: `object` with class ID `0`.
- Draw one tight rectangle around every visible package on the conveyor.
- Include brown boxes, white packages, blue packets, black parcels, small packages, large packages, partial packages, and overlapping packages.
- Give overlapping packages separate boxes when their visible boundaries show separate physical items.
- Do not label background bags, the conveyor belt, shadows, reflections, or objects outside the conveyor.
- Review the dense frames near package entry and close/overlapping movement, not only the sparse samples.

## Roboflow

1. Create an Object Detection project with one class named `object`.
2. Upload the images from `images/train/` and `images/val/` (or upload all images and recreate the split).
3. Draw and review every bounding box using the rules above.
4. Generate a dataset version without changing the class list.
5. Export in YOLO format compatible with Ultralytics.
6. Copy the exported `train/`, `val/`, `data.yaml`, and label files back into this dataset, preserving the original images.

## CVAT

1. Create a task with one rectangle label named `object`.
2. Upload the images from both split folders.
3. Annotate every visible package and review overlapping/partial cases.
4. Export as Ultralytics YOLO / YOLO 1.1 format.
5. Confirm the exported class list contains only `object` at class ID `0`.
6. Copy labels into the matching `labels/train/` and `labels/val/` folders without replacing the images.

## Verification before training

Run:

```bash
./.venv/bin/python tools/validate_labels.py --dataset dataset
```

Before training, the report must show:

- `missing: 0`
- `invalid: 0`
- `empty: 0`
- `labeled` equal to the image count in each split

Manually spot-check the contact sheets and at least several label files before starting training.

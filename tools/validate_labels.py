import argparse
import json
from pathlib import Path


def validate(dataset_root):
    root = Path(dataset_root)
    report = {"splits": {}, "totals": {"images": 0, "empty": 0, "missing": 0, "invalid": 0, "labeled": 0}, "errors": []}
    for split in ("train", "val"):
        image_dir = root / "images" / split
        label_dir = root / "labels" / split
        images = sorted(image_dir.glob("*.jpg"))
        stats = {"images": len(images), "empty": 0, "missing": 0, "invalid": 0, "labeled": 0}
        for image in images:
            label = label_dir / f"{image.stem}.txt"
            if not label.exists():
                stats["missing"] += 1
                report["errors"].append(f"missing: {label}")
                continue
            lines = [line.strip() for line in label.read_text(encoding="utf-8").splitlines() if line.strip()]
            if not lines:
                stats["empty"] += 1
                continue
            image_invalid = False
            for line_number, line in enumerate(lines, 1):
                fields = line.split()
                if len(fields) != 5:
                    image_invalid = True
                    report["errors"].append(f"invalid field count: {label}:{line_number}")
                    continue
                try:
                    class_id = int(fields[0])
                    values = [float(value) for value in fields[1:]]
                except ValueError:
                    image_invalid = True
                    report["errors"].append(f"non-numeric label: {label}:{line_number}")
                    continue
                if class_id != 0 or any(value < 0 or value > 1 for value in values) \
                        or values[2] <= 0 or values[3] <= 0:
                    image_invalid = True
                    report["errors"].append(f"out-of-range/class label: {label}:{line_number}")
            if image_invalid:
                stats["invalid"] += 1
            else:
                stats["labeled"] += 1
        report["splits"][split] = stats
        for key, value in stats.items():
            report["totals"][key] += value
    return report


def main():
    parser = argparse.ArgumentParser(description="Validate one-class YOLO label files")
    parser.add_argument("--dataset", default="dataset")
    parser.add_argument("--report", default="dataset/review/label_validation.json")
    args = parser.parse_args()
    report = validate(args.dataset)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    raise SystemExit(1 if report["totals"]["missing"] or report["totals"]["invalid"] else 0)


if __name__ == "__main__":
    main()

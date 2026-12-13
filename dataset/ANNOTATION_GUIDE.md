# One-class annotation guide

Draw one bounding box around every visible conveyor item, including small items such as pen caps and markers. Include small and large packages, partially visible packages, and separate boxes for overlapping packages.

Use exactly one class:

```text
0 = object
```

Do not label background bags, the belt, shadows, reflections, or anything outside the conveyor. Review the dense supplemental frames as well as the original set, especially moments where new packages enter or packages move close together. Each label file uses YOLO format:

```text
class_id center_x center_y width height
```

Coordinates must be normalized between `0` and `1` relative to the image dimensions.

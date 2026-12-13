import cv2
import numpy as np

class BeltOpticalFlow:
    """
    Sparse Lucas-Kanade optical flow in a belt-only ROI.
    Assumes a stationary camera and visible belt texture.
    """
    def __init__(self, roi=None, max_corners=250, quality=0.01,
                 min_distance=7, min_points=8, pixels_per_meter=500.0,
                 max_speed_mps=5.0, smoothing=0.35):
        self.roi = roi
        self.max_corners = max_corners
        self.quality = quality
        self.min_distance = min_distance
        self.min_points = min_points
        self.ppm = pixels_per_meter
        self.max_speed = max_speed_mps
        self.alpha = smoothing
        self.prev_gray = None
        self.prev_pts = None
        self.smoothed_speed = 0.0
        self.last_valid = False

    def _mask(self, gray):
        mask = np.zeros_like(gray)
        h, w = gray.shape
        if self.roi is None:
            x1, y1, x2, y2 = 0, 0, w, h
        else:
            x1, y1, x2, y2 = map(int, self.roi)
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
        if x2 <= x1 or y2 <= y1:
            raise ValueError("belt_roi has invalid coordinates")
        mask[y1:y2, x1:x2] = 255
        return mask

    def update(self, frame, dt):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)
        mask = self._mask(gray)
        if self.prev_gray is None:
            self.prev_gray = gray
            self.prev_pts = cv2.goodFeaturesToTrack(
                gray, mask=mask, maxCorners=self.max_corners,
                qualityLevel=self.quality, minDistance=self.min_distance,
                blockSize=7
            )
            return 0.0, False

        if self.prev_pts is None or len(self.prev_pts) < self.min_points:
            self.prev_pts = cv2.goodFeaturesToTrack(
                self.prev_gray, mask=mask, maxCorners=self.max_corners,
                qualityLevel=self.quality, minDistance=self.min_distance,
                blockSize=7
            )

        if self.prev_pts is None or dt <= 1e-6:
            self.prev_gray = gray
            return self.smoothed_speed, False

        next_pts, status, _ = cv2.calcOpticalFlowPyrLK(
            self.prev_gray, gray, self.prev_pts, None,
            winSize=(21, 21), maxLevel=3,
            criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01)
        )
        valid = status.reshape(-1) == 1 if status is not None else np.array([], dtype=bool)
        if next_pts is None or valid.sum() < self.min_points:
            self.prev_gray = gray
            self.prev_pts = cv2.goodFeaturesToTrack(
                gray, mask=mask, maxCorners=self.max_corners,
                qualityLevel=self.quality, minDistance=self.min_distance,
                blockSize=7
            )
            return self.smoothed_speed, False

        old = self.prev_pts.reshape(-1, 2)[valid]
        new = next_pts.reshape(-1, 2)[valid]
        displacement = new - old

        # Robust median rejects isolated tracking errors. Belt speed magnitude is used.
        median_dx = float(np.median(displacement[:, 0]))
        median_dy = float(np.median(displacement[:, 1]))
        px_per_frame = float(np.hypot(median_dx, median_dy))
        speed = px_per_frame / self.ppm / dt

        # Re-detect features each frame to avoid accumulating drift.
        self.prev_gray = gray
        self.prev_pts = cv2.goodFeaturesToTrack(
            gray, mask=mask, maxCorners=self.max_corners,
            qualityLevel=self.quality, minDistance=self.min_distance,
            blockSize=7
        )

        if not np.isfinite(speed) or speed > self.max_speed:
            self.last_valid = False
            return self.smoothed_speed, False

        self.smoothed_speed = (
            speed if not self.last_valid
            else self.alpha * speed + (1 - self.alpha) * self.smoothed_speed
        )
        self.last_valid = True
        return self.smoothed_speed, True

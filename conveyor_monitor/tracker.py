from dataclasses import dataclass
from typing import Dict, Tuple
import math

@dataclass
class TrackState:
    track_id: int
    center: Tuple[float, float]
    timestamp: float
    counted: bool = False
    speed_mps: float = 0.0
    smoothed_speed_mps: float = 0.0

class TrackMetrics:
    """Tracks objects internally so each one is counted once at the line."""
    def __init__(self, pixels_per_meter=500.0, smoothing=0.35,
                 min_displacement_px=2.0, max_speed_mps=8.0):
        if pixels_per_meter <= 0:
            raise ValueError("pixels_per_meter must be greater than zero")
        self.states: Dict[int, TrackState] = {}
        # IDs that have already generated a crossing event during this replay.
        # This survives stale-track cleanup so an ID cannot be counted twice.
        self.counted_ids = set()
        self.total_count = 0
        self.ppm = float(pixels_per_meter)
        self.alpha = float(smoothing)
        self.min_displacement_px = float(min_displacement_px)
        self.max_speed_mps = float(max_speed_mps)
        self.motion_axis = "x"
        self.motion_direction = "right_to_left"
        self._last_side: Dict[int, int] = {}

    def update(self, track_id: int, center, timestamp: float,
               line_position: float, orientation: str = "auto",
               direction: str = "auto", frame_width: int = 0,
               frame_height: int = 0):
        x, y = float(center[0]), float(center[1])
        state = self.states.get(track_id)
        if state is None:
            state = TrackState(track_id, (x, y), timestamp)
            self.states[track_id] = state
            return state, False

        dx = x - state.center[0]
        dy = y - state.center[1]
        dt = timestamp - state.timestamp
        displacement_px = math.hypot(dx, dy)
        if dt > 1e-6 and displacement_px >= self.min_displacement_px:
            raw_speed = displacement_px / self.ppm / dt
            if math.isfinite(raw_speed) and raw_speed <= self.max_speed_mps:
                state.speed_mps = raw_speed
                state.smoothed_speed_mps = (
                    raw_speed if state.smoothed_speed_mps == 0
                    else self.alpha * raw_speed
                    + (1 - self.alpha) * state.smoothed_speed_mps
                )

        axis = {"vertical": "x", "horizontal": "y"}.get(orientation, orientation)
        axis = "x" if axis == "auto" else axis
        direction = "right_to_left" if direction == "auto" else direction

        crossed = False
        if not state.counted and track_id not in self.counted_ids and axis and direction:
            current = x if axis == "x" else y
            frame_size = frame_width if axis == "x" else frame_height
            line_coordinate = line_position * frame_size if frame_size else line_position
            margin = max(2.0, frame_size * 0.003)
            side = -1 if current < line_coordinate - margin else (
                1 if current > line_coordinate + margin else 0
            )
            previous_side = self._last_side.get(track_id)
            self._last_side[track_id] = side or previous_side or 0
            if side and previous_side and side != previous_side:
                right_to_left = direction in ("right_to_left", "bottom_to_top")
                crossed = (previous_side > side) if right_to_left else (previous_side < side)
            if crossed:
                state.counted = True
                self.counted_ids.add(track_id)
                self.total_count += 1

        state.center = (x, y)
        state.timestamp = timestamp
        return state, crossed

    def active_average_speed(self, active_ids):
        speeds = [
            self.states[tid].smoothed_speed_mps
            for tid in set(active_ids)
            if tid in self.states and self.states[tid].smoothed_speed_mps > 0
        ]
        return (sum(speeds) / len(speeds), True) if speeds else (0.0, False)

    def remove_stale(self, active_ids, max_age_seconds=3.0, now=None):
        # Keep historical count and counted IDs, but discard inactive live state.
        if now is None:
            return
        active_ids = set(active_ids)
        for tid, state in list(self.states.items()):
            if tid not in active_ids and now - state.timestamp > max_age_seconds:
                del self.states[tid]
                self._last_side.pop(tid, None)

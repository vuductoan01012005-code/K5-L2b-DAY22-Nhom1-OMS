"""Enums and structural checks for OMS boxes and Pose 17."""

from __future__ import annotations

import json
import math
from pathlib import Path

PERSON_SEATS = ("S1", "S2", "S3", "S4", "S5")
ITEM_SEATS = PERSON_SEATS + ("floor", "other")
AGES = ("adult", "child")
BELTS = ("fastened", "not_fastened", "unknown")
LABELS = ("person", "child_seat", "item")
POSE_IDS = tuple(range(1, 18))
POSE_STATES = ("visible", "occluded", "outside")
HEAD_IDS = (1, 2, 3, 4, 5)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_bool(value) -> bool:
    """Strict boolean. The string ``false`` must not become True."""
    if isinstance(value, bool):
        return value
    if value is None:
        raise ValueError("missing boolean")
    text = str(value).strip().lower()
    if text in {"true", "1"}:
        return True
    if text in {"false", "0"}:
        return False
    raise ValueError(f"invalid boolean: {value!r}")


def finite_box(bbox) -> bool:
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        return False
    try:
        x1, y1, x2, y2 = (float(v) for v in bbox)
    except (TypeError, ValueError):
        return False
    if not all(math.isfinite(v) for v in (x1, y1, x2, y2)):
        return False
    return x2 > x1 and y2 > y1


def box_inside(bbox, width: int, height: int, tol: float = 1.0) -> bool:
    x1, y1, x2, y2 = (float(v) for v in bbox)
    return x1 >= -tol and y1 >= -tol and x2 <= width + tol and y2 <= height + tol


def short_side(bbox) -> float:
    x1, y1, x2, y2 = (float(v) for v in bbox)
    return min(x2 - x1, y2 - y1)


def iou_pass_threshold(gold_bbox, thresholds: dict) -> float | None:
    """Return the IoU pass bar, or None when the gold box is too small to score."""
    cfg = thresholds["iou_pass"]
    side = short_side(gold_bbox)
    if side < cfg["small_min_px"]:
        return None
    if side < cfg["small_max_px"]:
        return float(cfg["small_iou"])
    return float(cfg["large_iou"])

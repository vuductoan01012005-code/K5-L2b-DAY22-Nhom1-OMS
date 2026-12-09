"""One-to-one box matching by IoU. Greedy, deterministic tie-break."""

from __future__ import annotations


def iou(a, b) -> float:
    ax1, ay1, ax2, ay2 = (float(v) for v in a)
    bx1, by1, bx2, by2 = (float(v) for v in b)
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    if union <= 0:
        return 0.0
    return inter / union


def match_boxes(gold: list[dict], pred: list[dict], min_iou: float = 0.5) -> dict:
    """Match across classes when IoU is high so a mislabeled object is one unit."""
    pairs = []
    for gi, g in enumerate(gold):
        for pi, p in enumerate(pred):
            score = iou(g["bbox"], p["bbox"])
            if score >= min_iou:
                pairs.append((-score, g["annotation_uid"], p["annotation_uid"], gi, pi, score))
    pairs.sort()
    used_g, used_p = set(), set()
    matches = []
    for _neg, _gid, _pid, gi, pi, score in pairs:
        if gi in used_g or pi in used_p:
            continue
        used_g.add(gi)
        used_p.add(pi)
        matches.append({"gold": gold[gi], "pred": pred[pi], "iou": score})
    unmatched_gold = [gold[i] for i in range(len(gold)) if i not in used_g]
    unmatched_pred = [pred[i] for i in range(len(pred)) if i not in used_p]
    return {"matches": matches, "unmatched_gold": unmatched_gold, "unmatched_pred": unmatched_pred}

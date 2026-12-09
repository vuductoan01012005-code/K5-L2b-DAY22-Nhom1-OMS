"""Pose geometry on joints that have coordinates. Outside joints are state-only."""

from __future__ import annotations


def score_pose(gold_points: list[dict], pred_points: list[dict], thresholds: dict) -> dict:
    gold = {pt["id"]: pt for pt in gold_points}
    pred = {pt["id"]: pt for pt in pred_points}
    state_hit = state_n = 0
    vis_hit = vis_n = 0
    occ_hit = occ_n = 0
    vis_tol = float(thresholds["pose_visible_tol_px"])
    occ_tol = float(thresholds["pose_occluded_tol_px"])
    for pid, g in sorted(gold.items()):
        p = pred.get(pid)
        if p is None:
            state_n += 1
            continue
        state_n += 1
        if p.get("state") == g.get("state"):
            state_hit += 1
        if g.get("state") == "outside":
            continue
        if g.get("x") is None or p.get("x") is None:
            continue
        tol = vis_tol if g.get("state") == "visible" else occ_tol
        ok = abs(float(p["x"]) - float(g["x"])) <= tol and abs(float(p["y"]) - float(g["y"])) <= tol
        if g.get("state") == "visible":
            vis_n += 1
            vis_hit += int(ok)
        elif g.get("state") == "occluded":
            occ_n += 1
            occ_hit += int(ok)
    return {
        "state_accuracy": None if state_n == 0 else state_hit / state_n,
        "state_support": state_n,
        "visible_pck": None if vis_n == 0 else vis_hit / vis_n,
        "visible_support": vis_n,
        "occluded_pck": None if occ_n == 0 else occ_hit / occ_n,
        "occluded_support": occ_n,
    }


def flip_points(points: list[dict], width: int) -> list[dict]:
    """Mirror x as x' = (W - 1) - x and swap image-left/right ids. Nose stays."""
    swaps = {2: 3, 3: 2, 4: 5, 5: 4, 6: 7, 7: 6, 8: 9, 9: 8, 10: 11, 11: 10, 12: 13, 13: 12, 14: 15, 15: 14, 16: 17, 17: 16}
    out = []
    for pt in points:
        nxt = dict(pt)
        nxt["id"] = swaps.get(pt["id"], pt["id"])
        if pt.get("x") is not None and pt.get("state") != "outside":
            nxt["x"] = (width - 1) - float(pt["x"])
        out.append(nxt)
    out.sort(key=lambda row: row["id"])
    return out

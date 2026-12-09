"""QC4-style scores and Release / Hold / Rework. Confirmed errors only."""

from __future__ import annotations

from collections import Counter

from oms_lab.match import match_boxes
from oms_lab.schema import iou_pass_threshold


def _field_ok(gold: dict, pred: dict, field: str) -> bool | None:
    if field == "belt" and not gold.get("belt_adjudicated", False):
        return None
    g = gold.get(field)
    p = pred.get(field)
    if g is None:
        return None
    if p is None:
        return False
    return g == p


def _is_child(box: dict) -> bool:
    return box.get("label") == "person" and box.get("age") == "child"


def score_boxes(gold: list[dict], pred: list[dict], thresholds: dict) -> dict:
    grouped_g: dict[str, list] = {}
    grouped_p: dict[str, list] = {}
    for row in gold:
        grouped_g.setdefault(row["image_uid"], []).append(row)
    for row in pred:
        grouped_p.setdefault(row["image_uid"], []).append(row)
    units = []
    attr_hits = {key: [0, 0] for key in ("label", "seat", "age", "belt")}
    iou_scored = [0, 0]
    small_unscored = 0
    missed_lab_child = 0
    real_child_support = 0
    real_child_hit = 0
    for image_uid in sorted(set(grouped_g) | set(grouped_p)):
        linked = match_boxes(
            grouped_g.get(image_uid, []),
            grouped_p.get(image_uid, []),
            min_iou=float(thresholds["association_iou"]),
        )
        for pair in linked["matches"]:
            g, p = pair["gold"], pair["pred"]
            errors = []
            for field in ("label", "seat", "age", "belt"):
                if field == "age" and g.get("label") != "person":
                    continue
                if field == "belt" and g.get("label") != "person":
                    continue
                if field == "seat" and g.get("label") not in {"person", "child_seat", "item"}:
                    continue
                verdict = _field_ok(g, p, field if field != "label" else "label")
                if field == "label":
                    verdict = g.get("label") == p.get("label")
                if verdict is None:
                    continue
                attr_hits[field][1] += 1
                if verdict:
                    attr_hits[field][0] += 1
                else:
                    errors.append(field)
            bar = iou_pass_threshold(g["bbox"], thresholds) if g.get("label") == p.get("label") else iou_pass_threshold(g["bbox"], thresholds)
            if bar is None:
                small_unscored += 1
            else:
                iou_scored[1] += 1
                if pair["iou"] + 1e-9 >= bar:
                    iou_scored[0] += 1
                else:
                    errors.append("iou")
            if _is_child(g):
                subject = g.get("subject_kind")
                if subject == "human":
                    real_child_support += 1
                    real_child_hit += _is_child(p)
                if subject in {"human", "synthetic_person"} and not _is_child(p):
                    errors.append("missed_child")
                    missed_lab_child += 1
            units.append({
                "image_uid": image_uid,
                "kind": "matched",
                "errors": errors,
                "gold_id": g["annotation_uid"],
                "pred_id": p["annotation_uid"],
            })
        for g in linked["unmatched_gold"]:
            errors = ["missed"]
            lab_child = _is_child(g) and g.get("subject_kind") in {"human", "synthetic_person"}
            if lab_child:
                errors.append("missed_child")
                missed_lab_child += 1
            if _is_child(g) and g.get("subject_kind") == "human":
                real_child_support += 1
            units.append({"image_uid": image_uid, "kind": "missed", "errors": errors, "gold_id": g["annotation_uid"]})
        for p in linked["unmatched_pred"]:
            units.append({"image_uid": image_uid, "kind": "extra", "errors": ["extra"], "pred_id": p["annotation_uid"]})
    n = len(units)
    n_bad = sum(1 for unit in units if unit["errors"])
    type_counts = Counter()
    for unit in units:
        # one count per error type on a bad unit, used for the "3 of the same kind" gate
        for err in set(unit["errors"]):
            if unit["errors"]:
                type_counts[err] += 1
    return {
        "n": n,
        "n_bad": n_bad,
        "error_rate": None if n == 0 else n_bad / n,
        "units": units,
        "type_counts": dict(type_counts),
        "attr": {
            key: (None if den == 0 else num / den)
            for key, (num, den) in attr_hits.items()
        },
        "attr_support": {key: den for key, (_num, den) in attr_hits.items()},
        "iou_pass_rate": None if iou_scored[1] == 0 else iou_scored[0] / iou_scored[1],
        "iou_support": iou_scored[1],
        "small_unscored": small_unscored,
        "missed_lab_child": missed_lab_child,
        "real_child_support": real_child_support,
        "real_child_recall": None if real_child_support == 0 else real_child_hit / real_child_support,
    }


def decide(score: dict, thresholds: dict, *, rights_ok: bool = True, qc4_complete: bool = True) -> dict:
    reasons = []
    rate = score["error_rate"]
    same = thresholds["same_type_rework_count"]
    repeated = {key: count for key, count in score["type_counts"].items() if count >= same and key not in {"extra"}}
    # extras can be many; the "same type" gate still applies to extra
    repeated = {key: count for key, count in score["type_counts"].items() if count >= same}
    rework = False
    hold = False
    if score["missed_lab_child"] > 0:
        rework = True
        reasons.append("missed_child")
    if repeated:
        rework = True
        reasons.append("repeated_type:" + ",".join(sorted(repeated)))
    if rate is not None and rate > thresholds["rework_error_rate"] + 1e-12:
        rework = True
        reasons.append("error_rate_above_10")
    if not rights_ok:
        hold = True
        reasons.append("rights")
    if rate is None:
        hold = True
        reasons.append("empty_sample")
    elif rate > thresholds["release_max_error_rate"] + 1e-12 and not rework:
        hold = True
        reasons.append("error_rate_above_5")
    required = ("label", "seat", "age")
    for key in required:
        acc = score["attr"][key]
        support = score["attr_support"][key]
        if support == 0:
            continue
        if acc is None or acc + 1e-12 < thresholds["attr_accuracy_min"]:
            if not rework:
                hold = True
            reasons.append(f"attr_{key}")
    if score["attr_support"]["belt"] == 0:
        reasons.append("belt_not_adjudicated")
    if score["real_child_support"] == 0:
        reasons.append("real_child_support_0")
    if not qc4_complete and not rework:
        hold = True
        reasons.append("qc4_incomplete")
    if rework:
        decision = "Rework"
    elif hold:
        decision = "Hold"
    else:
        decision = "Release"
    return {"decision": decision, "reasons": reasons, "error_rate": rate, "n": score["n"], "n_bad": score["n_bad"]}

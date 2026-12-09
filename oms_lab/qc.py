"""Starter structural checks. Does not invent visual fixes."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from html import escape
from pathlib import Path

from oms_lab.normalize import read_jsonl
from oms_lab.schema import (
    AGES,
    BELTS,
    HEAD_IDS,
    ITEM_SEATS,
    LABELS,
    PERSON_SEATS,
    POSE_IDS,
    POSE_STATES,
    box_inside,
    finite_box,
    parse_bool,
    short_side,
)


def _issue(rule_id, severity, image_uid, annotation_uids, description, **extra) -> dict:
    row = {
        "rule_id": rule_id,
        "severity": severity,
        "image_uid": image_uid,
        "annotation_uids": annotation_uids,
        "description": description,
        "status": "open",
    }
    row.update(extra)
    return row


def check_boxes(boxes: list[dict], images: dict[str, dict], seat_map: dict, thresholds: dict) -> list[dict]:
    issues = []
    allowed = {seat for seat, state in seat_map["seats"].items() if state != "not_present"}
    by_seat = defaultdict(list)
    for box in boxes:
        uids = [box["annotation_uid"]]
        image = images.get(box["image_uid"], {})
        if box["label"] not in LABELS:
            issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, f"unknown class {box['label']!r}"))
            continue
        if not finite_box(box.get("bbox")):
            issues.append(_issue("E_BBOX", "ERROR", box["image_uid"], uids, "bbox not finite or not ordered"))
        elif image and not box_inside(box["bbox"], image["width"], image["height"]):
            issues.append(_issue("E_BBOX", "ERROR", box["image_uid"], uids, "bbox outside the image"))
        seat = box.get("seat")
        if box["label"] == "person":
            for key, choices in (("seat", PERSON_SEATS), ("age", AGES), ("belt", BELTS)):
                value = box.get(key)
                if value is None:
                    issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, f"missing {key}"))
                elif value not in choices:
                    issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, f"bad {key}={value!r}"))
            flag = box.get("can_review")
            if flag is None:
                issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, "missing can_review"))
            else:
                try:
                    needs_review = parse_bool(flag)
                except ValueError:
                    issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, f"bad can_review={flag!r}"))
                else:
                    if needs_review:
                        issues.append(_issue("R_PENDING", "REVIEW", box["image_uid"], uids, "can_review is set"))
                    elif box.get("age") == "child":
                        issues.append(_issue(
                            "R_CHILD_REVIEW_FLAG", "REVIEW", box["image_uid"], uids,
                            "Set can_review=true on a child box, or review the age label.",
                        ))
            if seat in PERSON_SEATS and seat not in allowed:
                issues.append(_issue(
                    "E_SEAT_LAYOUT", "ERROR", box["image_uid"], uids,
                    f"seat {seat} is not_present on this camera", seat=seat,
                ))
            elif seat in allowed:
                by_seat[(box["image_uid"], seat)].append(box)
            if box.get("age") == "child" and seat == "S1":
                issues.append(_issue("R_CHILD_DRIVER", "REVIEW", box["image_uid"], uids, "child on S1", seat=seat))
            if box.get("belt") == "fastened" and box.get("occluded") is True:
                issues.append(_issue("R_BELT_OCC", "REVIEW", box["image_uid"], uids, "fastened while the person box is occluded"))
        elif box["label"] == "child_seat":
            if seat is None:
                issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, "missing seat"))
            elif seat not in PERSON_SEATS:
                issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, f"bad seat={seat!r}"))
            elif seat not in allowed:
                issues.append(_issue("E_SEAT_LAYOUT", "ERROR", box["image_uid"], uids, f"seat {seat} is not_present", seat=seat))
        elif box["label"] == "item":
            if seat is None:
                issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, "missing seat"))
            elif seat not in ITEM_SEATS:
                issues.append(_issue("E_SCHEMA", "ERROR", box["image_uid"], uids, f"bad seat={seat!r}"))
            elif seat in PERSON_SEATS and seat not in allowed and seat not in {"floor", "other"}:
                issues.append(_issue("E_SEAT_LAYOUT", "ERROR", box["image_uid"], uids, f"seat {seat} is not_present", seat=seat))
            if finite_box(box.get("bbox")) and short_side(box["bbox"]) < thresholds["item_min_short_side_px"]:
                issues.append(_issue("R_SMALL_ITEM", "REVIEW", box["image_uid"], uids, "item shorter than the size bar"))
    for (image_uid, seat), group in by_seat.items():
        if len(group) < 2:
            continue
        ages = [row.get("age") for row in group]
        adult_child = ages.count("adult") >= 1 and ages.count("child") >= 1 and len(group) == 2
        issues.append(_issue(
            "R_DUP_SEAT", "REVIEW", image_uid, [row["annotation_uid"] for row in group],
            "more than one person on the same seat",
            seat=seat,
            adult_holding_child_candidate=adult_child,
        ))
    return issues


def pose_scope(points: list[dict]) -> str:
    by_id = {pt.get("id"): pt for pt in points}
    visible = [pt for pt in points if pt.get("state") == "visible"]
    head_ok = False
    for pid in HEAD_IDS:
        state = (by_id.get(pid) or {}).get("state")
        if state in {"visible", "occluded"}:
            head_ok = True
            break
    if len(visible) >= 6 and head_ok:
        return "IN_SCOPE"
    if head_ok and len(visible) < 6:
        return "UNCERTAIN_SCOPE"
    return "OUT_OF_SCOPE"


def check_poses(poses: list[dict], images: dict[str, dict]) -> list[dict]:
    issues = []
    for pose in poses:
        uids = [pose["annotation_uid"]]
        ids = [pt.get("id") for pt in pose["points"]]
        if sorted(i for i in ids if isinstance(i, int)) != list(POSE_IDS) or len(ids) != 17 or len(set(ids)) != 17:
            issues.append(_issue("E_POSE_IDS", "ERROR", pose["image_uid"], uids, f"point ids {ids!r} are not 1..17 once each"))
        image = images.get(pose["image_uid"], {})
        for pt in pose["points"]:
            state = pt.get("state")
            if state not in POSE_STATES:
                issues.append(_issue("E_POSE_IDS", "ERROR", pose["image_uid"], uids, f"bad state on {pt.get('id')}"))
                continue
            if state == "outside":
                continue
            x, y = pt.get("x"), pt.get("y")
            if x is None or y is None:
                issues.append(_issue("E_POSE_GEOM", "ERROR", pose["image_uid"], uids, f"point {pt.get('id')} missing coordinates"))
            elif image and not (0 <= float(x) <= image["width"] and 0 <= float(y) <= image["height"]):
                issues.append(_issue("E_POSE_GEOM", "ERROR", pose["image_uid"], uids, f"point {pt.get('id')} outside the frame"))
        scope = pose_scope(pose["points"])
        pose["scope"] = scope
        if scope == "UNCERTAIN_SCOPE":
            issues.append(_issue("R_SCOPE", "REVIEW", pose["image_uid"], uids, "head evidence but fewer than 6 visible points"))
    return issues


def check_dir(work: Path, seat_map: dict, thresholds: dict) -> dict:
    for name in ("images.jsonl", "boxes.jsonl", "poses.jsonl"):
        if not (work / name).is_file():
            raise FileNotFoundError(work / name)
    images = {row["image_uid"]: row for row in read_jsonl(work / "images.jsonl")}
    boxes = read_jsonl(work / "boxes.jsonl")
    poses = read_jsonl(work / "poses.jsonl")
    issues = check_boxes(boxes, images, seat_map, thresholds) + check_poses(poses, images)
    for issue in issues:
        issue["file_name"] = images.get(issue["image_uid"], {}).get("file_name", "")
    summary = {
        "n_images": len(images),
        "n_boxes": len(boxes),
        "n_poses": len(poses),
        "n_error": sum(1 for row in issues if row["severity"] == "ERROR"),
        "n_review": sum(1 for row in issues if row["severity"] == "REVIEW"),
    }
    return {"issues": issues, "summary": summary}


def write_report(result: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    issues = result["issues"]
    with (out_dir / "issues.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("rule_id", "severity", "image_uid", "annotation_uids", "seat", "description", "file_name"))
        for row in issues:
            writer.writerow((
                row["rule_id"], row["severity"], row["image_uid"], "|".join(row.get("annotation_uids") or []),
                row.get("seat", ""), row["description"], row.get("file_name", ""),
            ))
    (out_dir / "issues.json").write_text(json.dumps(issues, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "summary.json").write_text(json.dumps(result["summary"], indent=2), encoding="utf-8")
    rows_html = "".join(
        f"<tr><td>{escape(row['severity'])}</td><td>{escape(row['rule_id'])}</td>"
        f"<td>{escape(row.get('file_name') or row['image_uid'])}</td>"
        f"<td>{escape(', '.join(row.get('annotation_uids') or []))}</td>"
        f"<td>{escape(row['description'])}</td></tr>"
        for row in issues
    )
    html = (
        "<!DOCTYPE html><meta charset='utf-8'><title>OMS QC</title>"
        "<h1>OMS QC</h1>"
        f"<p>ERROR {result['summary']['n_error']} · REVIEW {result['summary']['n_review']}</p>"
        "<table border='1' cellpadding='4'><tr><th>severity</th><th>rule</th><th>tên ảnh</th><th>ids</th><th>mô tả</th></tr>"
        f"{rows_html}</table>"
    )
    (out_dir / "report.html").write_text(html, encoding="utf-8")

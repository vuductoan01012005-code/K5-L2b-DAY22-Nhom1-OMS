"""Turn CVAT images XML into jsonl records. Missing fields stay missing."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from oms_lab.schema import parse_bool
from oms_lab.xmlio import parse_cvat_images


def _uid_for_name(name: str, manifest: dict[str, dict]) -> str:
    if name in manifest:
        return manifest[name]["image_uid"]
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:16]


def load_manifest_by_name(path: Path | None) -> dict[str, dict]:
    if path is None or not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        out[row["file_name"]] = row
    return out


def normalize_xml(
    path: Path, manifest: dict[str, dict] | None = None, *, reject_metadata: bool = False,
) -> dict:
    parsed = parse_cvat_images(path, reject_metadata=reject_metadata)
    manifest = manifest or {}
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    images, boxes, poses, warnings = [], [], [], list(parsed["warnings"])
    for image in parsed["images"]:
        info = manifest.get(image["name"], {})
        image_uid = info.get("image_uid") or _uid_for_name(image["name"], manifest)
        width = int(info.get("width") or image["width"])
        height = int(info.get("height") or image["height"])
        if (image["width"], image["height"]) != (width, height):
            raise ValueError(
                f"{path.name}: {image['name']} has XML image size "
                f"{image['width']}x{image['height']}, expected {width}x{height} from manifest. "
                "Use the original JPEGs and export again."
            )
        images.append({
            "image_uid": image_uid,
            "file_name": image["name"],
            "width": width,
            "height": height,
            "source_export_sha": digest,
        })
        for index, box in enumerate(image["boxes"], start=1):
            attrs = box["attributes"]
            record = {
                "image_uid": image_uid,
                "annotation_uid": f"{image_uid}-b{index}",
                "label": box["label"],
                "bbox": box["bbox"],
                "occluded": box["occluded"],
                "source_export_sha": digest,
            }
            if box["label"] == "person":
                record["seat"] = attrs.get("seat") or None
                record["age"] = attrs.get("age") or None
                record["belt"] = attrs.get("belt") or None
                if "can_review" in attrs:
                    try:
                        record["can_review"] = parse_bool(attrs["can_review"])
                    except ValueError:
                        record["can_review"] = attrs["can_review"]
                        warnings.append({"image": image["name"], "problem": "bad can_review"})
                else:
                    record["can_review"] = None
                    warnings.append({"image": image["name"], "problem": "can_review absent; left missing"})
            elif box["label"] in {"child_seat", "item"}:
                record["seat"] = attrs.get("seat") or None
            else:
                record["seat"] = attrs.get("seat") or None
            boxes.append(record)
        for index, pose in enumerate(image["poses"], start=1):
            points = []
            for pt in pose["points"]:
                state = pt["state"]
                item = {"id": pt["id"], "state": state}
                if state == "outside":
                    item["x"] = None
                    item["y"] = None
                else:
                    item["x"] = pt["x"]
                    item["y"] = pt["y"]
                points.append(item)
            poses.append({
                "image_uid": image_uid,
                "annotation_uid": f"{image_uid}-p{index}",
                "label": pose["label"],
                "seat": pose["attributes"].get("seat") or None,
                "points": points,
                "source_export_sha": digest,
            })
    return {
        "images": images,
        "boxes": boxes,
        "poses": poses,
        "warnings": warnings,
        "provenance": {"export_sha256": digest, "source": str(path)},
    }


def write_normalized(payload: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    def dump(name: str, rows: list) -> None:
        text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        (out_dir / name).write_text(text, encoding="utf-8")

    dump("images.jsonl", payload["images"])
    dump("boxes.jsonl", payload["boxes"])
    dump("poses.jsonl", payload["poses"])
    (out_dir / "person_links.csv").write_text(
        "image_uid,box_annotation_id,pose_annotation_id,person_uid,seat,link_status,reviewer\n",
        encoding="utf-8",
    )
    (out_dir / "review_cases.jsonl").write_text("", encoding="utf-8")
    (out_dir / "parse_warnings.json").write_text(
        json.dumps(payload["warnings"], indent=2), encoding="utf-8"
    )
    (out_dir / "provenance.json").write_text(
        json.dumps(payload["provenance"], indent=2), encoding="utf-8"
    )


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows

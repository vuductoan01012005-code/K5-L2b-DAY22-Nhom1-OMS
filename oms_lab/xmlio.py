"""CVAT for images 1.1 reader and writer. Defused XML, no external entities."""

from __future__ import annotations

from pathlib import Path
from xml.etree.ElementTree import Element, tostring
from xml.sax.saxutils import escape, quoteattr

from defusedxml import ElementTree as ET

from oms_lab.schema import parse_bool


def _read_cvat_root(path: Path) -> Element:
    raw = Path(path).read_bytes()
    if b"<!ENTITY" in raw.upper() or b"<!DOCTYPE" in raw.upper():
        raise ValueError(f"rejected XML with doctype/entity: {path}")
    root = ET.fromstring(raw, forbid_dtd=True)
    if root.tag != "annotations":
        raise ValueError(f"not a CVAT annotations file: {path}")
    return root


def cvat_xml_without_metadata(path: Path) -> bytes | None:
    root = _read_cvat_root(path)
    metadata = root.findall("meta")
    if not metadata:
        return None
    for element in metadata:
        root.remove(element)
    return tostring(root, encoding="utf-8", xml_declaration=True)


def parse_cvat_images(path: Path, *, reject_metadata: bool = False) -> dict:
    root = _read_cvat_root(path)
    if reject_metadata and root.find("meta") is not None:
        raise ValueError("contains CVAT <meta>. Run python -m oms_lab strip-metadata before committing.")
    images = []
    warnings = []
    for image in root.findall("image"):
        name = image.get("name") or ""
        try:
            width = int(image.get("width") or 0)
            height = int(image.get("height") or 0)
        except ValueError as exc:
            raise ValueError(f"bad image size for {name}") from exc
        boxes = []
        poses = []
        for box in image.findall("box"):
            boxes.append(_read_box(box, name, warnings))
        for sk in image.findall("skeleton"):
            poses.append(_read_skeleton(sk, name, warnings))
        images.append({"name": name, "width": width, "height": height, "boxes": boxes, "poses": poses})
    return {"images": images, "warnings": warnings}


def _attr_map(node) -> dict[str, str]:
    out = {}
    for attr in node.findall("attribute"):
        key = attr.get("name")
        if not key:
            continue
        out[key] = (attr.text or "").strip()
    return out


def _read_box(box, image_name: str, warnings: list) -> dict:
    label = box.get("label") or ""
    try:
        bbox = [float(box.get("xtl")), float(box.get("ytl")), float(box.get("xbr")), float(box.get("ybr"))]
    except (TypeError, ValueError):
        bbox = [float("nan"), float("nan"), float("nan"), float("nan")]
        warnings.append({"image": image_name, "label": label, "problem": "non_numeric_box"})
    occluded_raw = box.get("occluded", "0")
    try:
        occluded = parse_bool(occluded_raw)
    except ValueError:
        occluded = None
        warnings.append({"image": image_name, "label": label, "problem": f"bad occluded {occluded_raw!r}"})
    return {
        "label": label,
        "bbox": bbox,
        "occluded": occluded,
        "attributes": _attr_map(box),
        "source": "box",
    }


def _read_skeleton(sk, image_name: str, warnings: list) -> dict:
    points = []
    seen = set()
    for pt in sk.findall("points"):
        label = pt.get("label") or ""
        raw_pts = pt.get("points") or ""
        try:
            pid = int(label)
        except ValueError:
            pid = None
        outside_raw = pt.get("outside", "0")
        occluded_raw = pt.get("occluded", "0")
        try:
            outside = parse_bool(outside_raw)
            occluded = parse_bool(occluded_raw)
        except ValueError:
            outside, occluded = None, None
            warnings.append({"image": image_name, "problem": f"bad point flags {label}"})
        x = y = None
        if outside:
            state = "outside"
        elif occluded:
            state = "occluded"
        else:
            state = "visible"
        if raw_pts and not outside:
            parts = raw_pts.split(",")
            try:
                x, y = float(parts[0]), float(parts[1])
            except (ValueError, IndexError):
                x = y = float("nan")
        elif raw_pts and outside:
            parts = raw_pts.split(",")
            try:
                x, y = float(parts[0]), float(parts[1])
            except (ValueError, IndexError):
                x = y = None
        if pid in seen:
            warnings.append({"image": image_name, "problem": f"duplicate point {pid}"})
        seen.add(pid)
        points.append({"id": pid, "x": x, "y": y, "state": state})
    return {"label": sk.get("label") or "", "points": points, "attributes": _attr_map(sk)}


def write_images_xml(images: list[dict], dest: Path) -> None:
    parts = ['<?xml version="1.0" encoding="utf-8"?>\n<annotations>\n  <version>1.1</version>\n']
    for index, image in enumerate(images):
        parts.append(
            f'  <image id="{index}" name={quoteattr(image["name"])} '
            f'width="{int(image["width"])}" height="{int(image["height"])}">\n'
        )
        for box in image.get("boxes", []):
            x1, y1, x2, y2 = box["bbox"]
            occ = 1 if box.get("occluded") else 0
            parts.append(
                f'    <box label={quoteattr(box["label"])} source="manual" occluded="{occ}" '
                f'xtl="{x1:.2f}" ytl="{y1:.2f}" xbr="{x2:.2f}" ybr="{y2:.2f}" z_order="0">\n'
            )
            for key, value in box.get("attributes", {}).items():
                parts.append(f"      <attribute name={quoteattr(str(key))}>{escape(str(value))}</attribute>\n")
            parts.append("    </box>\n")
        for pose in image.get("poses", []):
            parts.append(f'    <skeleton label={quoteattr(pose.get("label") or "person")} source="manual" z_order="0">\n')
            for pt in pose["points"]:
                state = pt["state"]
                outside = 1 if state == "outside" else 0
                occluded = 1 if state == "occluded" else 0
                if state == "outside" or pt.get("x") is None:
                    coords = "0.00,0.00"
                else:
                    coords = f'{float(pt["x"]):.2f},{float(pt["y"]):.2f}'
                parts.append(
                    f'      <points label="{int(pt["id"])}" source="manual" outside="{outside}" '
                    f'occluded="{occluded}" points="{coords}"></points>\n'
                )
            for key, value in pose.get("attributes", {}).items():
                parts.append(f"      <attribute name={quoteattr(str(key))}>{escape(str(value))}</attribute>\n")
            parts.append("    </skeleton>\n")
        parts.append("  </image>\n")
    parts.append("</annotations>\n")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("".join(parts), encoding="utf-8")

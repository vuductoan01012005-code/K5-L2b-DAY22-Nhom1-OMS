"""Install the class pack and keep its submission manifest beside the QC files."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from oms_lab.xmlio import parse_cvat_images


def work_image_name(class_name: str, index: int) -> str:
    return f"d22_w{class_name[-1]}{index:02}.jpg"


def work_pack_class(names: set[str]) -> str:
    for class_name in ("class-a", "class-b"):
        if names == {work_image_name(class_name, index) for index in range(1, 21)}:
            return class_name
    raise ValueError("expected one complete class pack: d22_wa01.jpg through d22_wa20.jpg or d22_wb01.jpg through d22_wb20.jpg")


def install_pack(pack: Path) -> None:
    data = pack / "data"
    manifest = (data / "manifests/images.jsonl").read_bytes()
    manifest_lines = manifest.decode("utf-8-sig").splitlines()
    rows = [json.loads(line) for line in manifest_lines if line.strip()]
    class_name = work_pack_class({row["file_name"] for row in rows})
    if len(rows) != 20 or len({row["image_uid"] for row in rows}) != 20 or any(row["split"] != "work" for row in rows):
        raise ValueError("pack must contain 20 distinct work images")
    if sum(row["pose_required"] is True for row in rows) != 8:
        raise ValueError("pack must list 8 pose images")
    prelabel = data / "prelabels/work_noisy.xml"
    expected_noisy = {work_image_name(class_name, index) for index in range(11, 21)}
    prelabel_names = [row["name"] for row in parse_cvat_images(prelabel)["images"]]
    if (
        len(prelabel_names) != 10
        or set(prelabel_names) != expected_noisy
        or {row["file_name"] for row in rows if row["prelabel"] == "noisy"} != expected_noisy
    ):
        raise ValueError(f"pack prelabels must cover images 11 through 20 of {class_name}")
    files = {}
    for row in rows:
        name = row["file_name"]
        content = (data / "images" / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != row["sha256"]:
            raise ValueError(f"image checksum mismatch: {name}")
        files[Path("data/images") / name] = content

    marker = Path("qc/pack_manifest.jsonl")
    if marker.exists() and marker.read_text(encoding="utf-8-sig").splitlines() != manifest_lines:
        raise ValueError("another pack is installed. Use a fresh clone for a different class pack")
    base = Path("data/manifests/images.jsonl").read_text(encoding="utf-8-sig").splitlines()
    if any(json.loads(line)["split"] == "work" for line in base if line.strip()):
        raise ValueError("starter manifest already contains work images. Restore it from the starter")
    files[Path("data/prelabels/work_noisy.xml")] = prelabel.read_bytes()
    merged = [*base, *manifest_lines]
    files[Path("work/images.jsonl")] = ("\n".join(merged) + "\n").encode("utf-8")
    files[marker] = manifest
    for path, content in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

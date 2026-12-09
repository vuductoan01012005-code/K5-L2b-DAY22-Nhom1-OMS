"""Hai đoạn kiểm tra trên slide, viết lại cho JSON COCO.

Export chuẩn của lab là CVAT XML. Nếu file COCO không còn attributes, dừng và
dùng `python -m oms_lab check` trên bản normalize từ XML.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "instances_default.json")
    if not path.exists():
        print(f"không thấy {path}. Export XML rồi chạy python -m oms_lab normalize.", file=sys.stderr)
        return 2
    data = json.loads(path.read_text(encoding="utf-8"))
    cat = {c["id"]: c["name"] for c in data.get("categories", [])}
    seen = defaultdict(list)
    for ann in data.get("annotations", []):
        attrs = ann.get("attributes") or {}
        if not isinstance(attrs, dict):
            print("COCO_ATTRIBUTES_MISSING", ann.get("id"))
            return 2
        if cat.get(ann.get("category_id")) != "person":
            continue
        seat = attrs.get("seat")
        if seat:
            seen[(ann.get("image_id"), seat)].append(ann.get("id"))
        missing = [key for key in ("seat", "age", "belt") if not attrs.get(key)]
        if missing:
            print("MISSING_ATTRIBUTE", ann.get("id"), missing)
        if attrs.get("age") == "child" and attrs.get("seat") == "S1":
            print("REVIEW_CHILD_DRIVER_SEAT", ann.get("id"))
    for key, ids in seen.items():
        if len(ids) > 1:
            print("REVIEW_DUPLICATE_SEAT", key, ids)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

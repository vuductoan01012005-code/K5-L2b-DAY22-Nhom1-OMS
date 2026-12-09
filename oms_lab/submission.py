"""Validate the Day 22 hand-in before doing any scoring."""

from __future__ import annotations

import csv
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import ParseError

from defusedxml.common import DefusedXmlException

from oms_lab.normalize import load_manifest_by_name, normalize_xml
from oms_lab.pack import work_pack_class
from oms_lab.qc import check_boxes, check_poses
from oms_lab.xmlio import cvat_xml_without_metadata


PACK_MANIFEST = "qc/pack_manifest.jsonl"
SUBMISSION_CONTRACT_VERSION = 5
QC_FORM = "qc/qc_form.csv"
REVIEW_LOG = "qc/review_log.csv"
AFTER_OMS = "exports/after/oms.xml"
AFTER_POSE = "exports/after/pose.xml"
EXPORTS = (AFTER_OMS, AFTER_POSE, "exports/before/oms.xml", "exports/before/pose.xml")
REQUIRED_FILES = (*EXPORTS, PACK_MANIFEST, QC_FORM, REVIEW_LOG, "TEAM.md", "report/team/group_report.md")
INDIVIDUAL_REPORT = re.compile(r"report/team/[A-Za-z0-9]+_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)*\.md")


def strip_submission_metadata(root: Path) -> int:
    cleaned = {}
    for name in EXPORTS:
        path = root / name
        try:
            data = cvat_xml_without_metadata(path)
        except (ParseError, DefusedXmlException, ValueError) as exc:
            raise ValueError(f"invalid CVAT XML in {name}: {exc}") from exc
        if data is not None:
            cleaned[path] = data
    for path, data in cleaned.items():
        with TemporaryDirectory(prefix=".oms-", dir=path.parent) as temp_dir:
            temporary = Path(temp_dir) / path.name
            temporary.write_bytes(data)
            temporary.replace(path)
    return len(cleaned)


def is_individual_report(path: str) -> bool:
    templates = {"report/team/mssv_hoten.md", "report/team/group_report.md"}
    return path.casefold() not in templates and INDIVIDUAL_REPORT.fullmatch(path) is not None


def _check_reports(root: Path) -> None:
    team = (root / "TEAM.md").read_text(encoding="utf-8-sig")
    section = team.partition("## Thành viên")[2].split("\n## ", 1)[0]
    roster = []
    for line in section.splitlines():
        columns = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(columns) == 4 and columns[0].isdigit() and columns[2]:
            if not columns[1] or not columns[3]:
                raise ValueError(f"TEAM.md: member {columns[2]} needs a name and assigned work")
            roster.append(columns[2].casefold())
    if len(roster) not in {4, 5} or len(roster) != len(set(roster)):
        raise ValueError("TEAM.md: list 4 or 5 members with distinct MSSVs in the Thành viên table")
    reports = [
        path for path in (root / "report/team").glob("*.md")
        if is_individual_report(path.relative_to(root).as_posix())
    ]
    ids = {path.stem.split("_", 1)[0].casefold() for path in reports}
    if ids != set(roster) or len(ids) != len(reports):
        raise ValueError("report/team: submit exactly one individual report for each MSSV in TEAM.md")
    for path in reports:
        if not path.read_text(encoding="utf-8-sig").strip():
            raise ValueError(f"empty individual report: {path.name}")


def _read_csv(root: Path, name: str, columns: tuple[str, ...]) -> list[dict[str, str]]:
    try:
        with (root / name).open(encoding="utf-8-sig", newline="") as stream:
            header = stream.readline()
            stream.seek(0)
            delimiter = ";" if ";" in header else ","
            reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
            if tuple(reader.fieldnames or ()) != columns:
                raise ValueError(f"{name}: expected header {','.join(columns)}")
            rows = []
            for row in reader:
                if None in row or any(value is None for value in row.values()):
                    raise ValueError(f"{name}: wrong number of columns at line {reader.line_num}")
                rows.append({key: value.strip() for key, value in row.items()})
    except (csv.Error, UnicodeError) as exc:
        raise ValueError(f"{name}: save as UTF-8 CSV with comma or semicolon separators ({exc})") from exc
    return rows


def _check_qc_form(root: Path) -> None:
    rows = _read_csv(root, QC_FORM, ("item", "question", "answer", "evidence", "reviewer"))
    if len(rows) != 8 or {row["item"] for row in rows} != set(map(str, range(1, 9))):
        raise ValueError(f"{QC_FORM}: fill all 8 QC items exactly once")
    for row in rows:
        if row["answer"].casefold() not in {"yes", "no", "n/a"} or not (row["evidence"] and row["reviewer"]):
            raise ValueError(f"{QC_FORM}: item {row['item']} needs yes/no/N/A, evidence and reviewer")


def _check_review_log(root: Path, image_names: set[str]) -> None:
    rows = _read_csv(root, REVIEW_LOG, ("image", "issue", "status", "reason", "reviewer"))
    for number, row in enumerate(rows, start=2):
        if row["image"] not in image_names:
            raise ValueError(f"{REVIEW_LOG}: row {number} needs the original filename from the class pack")
        if row["status"].casefold() not in {"open", "confirmed", "ignored", "fixed"}:
            raise ValueError(f"{REVIEW_LOG}: row {number} needs status open, confirmed, ignored or fixed")
        if not all(row[key] for key in ("issue", "reason", "reviewer")):
            raise ValueError(f"{REVIEW_LOG}: row {number} needs issue, reason and reviewer")


def _load_export(root: Path, name: str, manifest: dict, *, pose: bool) -> dict:
    try:
        payload = normalize_xml(root / name, manifest, reject_metadata=True)
    except (ParseError, DefusedXmlException, ValueError) as exc:
        raise ValueError(f"invalid CVAT XML in {name}: {exc}") from exc
    names = [row["file_name"] for row in payload["images"]]
    if len(names) != len(set(names)):
        raise ValueError(f"{name}: duplicate image names")
    missing = manifest.keys() - set(names)
    unexpected = set(names) - manifest.keys()
    if missing or unexpected:
        raise ValueError(
            f"{name}: image names do not match this pack. missing={sorted(missing)}, "
            f"unexpected={sorted(unexpected)}. Export from the task with the original JPEG names."
        )
    if pose and (payload["boxes"] or not payload["poses"]):
        raise ValueError(f"{name}: contains boxes or no skeleton")
    if not pose and payload["poses"]:
        raise ValueError(f"{name}: put skeletons in pose.xml")
    return payload


def validate_submission(
    root: Path, seat_map: dict, thresholds: dict, *, expected_manifest: Path | None = None,
) -> list[dict]:
    """Return final OMS boxes after structural checks. Pose coverage and QC evidence remain manual."""
    for name in REQUIRED_FILES:
        path = root / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"missing or empty submission file: {name}")

    manifest_path = root / PACK_MANIFEST
    if expected_manifest is not None:
        submitted = manifest_path.read_text(encoding="utf-8-sig").splitlines()
        expected = expected_manifest.read_text(encoding="utf-8-sig").splitlines()
        if submitted != expected:
            raise ValueError(f"{PACK_MANIFEST} does not match the selected class pack")
    manifest = load_manifest_by_name(manifest_path)
    try:
        work_pack_class(set(manifest))
    except ValueError as exc:
        raise ValueError(f"{PACK_MANIFEST}: {exc}. Install the current class pack.") from exc
    pose_manifest = {name: row for name, row in manifest.items() if row["pose_required"] is True}
    if len(manifest) != 20 or len(pose_manifest) != 8 or any(row["split"] != "work" for row in manifest.values()):
        raise ValueError(f"{PACK_MANIFEST}: expected 20 work images, including 8 pose images")

    _check_reports(root)
    _check_qc_form(root)
    _check_review_log(root, set(manifest))

    final_boxes = []
    for name in EXPORTS:
        pose = name.endswith("/pose.xml")
        payload = _load_export(root, name, pose_manifest if pose else manifest, pose=pose)
        images = {row["image_uid"]: row for row in payload["images"]}
        if name == AFTER_OMS:
            final_boxes = payload["boxes"]
            issues = check_boxes(final_boxes, images, seat_map, thresholds)
        elif name == AFTER_POSE:
            person_seats = {(box["image_uid"], box["seat"]) for box in final_boxes if box["label"] == "person"}
            for skeleton in payload["poses"]:
                image_uid = skeleton["image_uid"]
                seat = skeleton["seat"]
                context = f"{name}: {images[image_uid]['file_name']} ({skeleton['annotation_uid']})"
                if skeleton["label"] != "person":
                    raise ValueError(f"{context}: pose label must be person")
                if seat_map["seats"].get(seat) != "observable":
                    raise ValueError(f"{context}: invalid pose seat {seat!r}")
                if (image_uid, seat) not in person_seats:
                    raise ValueError(f"{context}: no person box at seat {seat} in final OMS")
            issues = check_poses(payload["poses"], images)
        else:
            continue
        errors = [f"{row['rule_id']} {images[row['image_uid']]['file_name']}: {row['description']}"
                  for row in issues if row["severity"] == "ERROR"]
        if errors:
            raise ValueError(f"{name}: {len(errors)} ERROR(s); " + "; ".join(errors[:5]))
    return final_boxes

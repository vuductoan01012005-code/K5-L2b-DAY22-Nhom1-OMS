"""CLI for the Day 22 OMS lab."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from xml.etree.ElementTree import ParseError

import yaml
from defusedxml.common import DefusedXmlException

from oms_lab import __version__
from oms_lab.metrics import decide, score_boxes
from oms_lab.normalize import load_manifest_by_name, normalize_xml, read_jsonl, write_normalized
from oms_lab.pack import install_pack
from oms_lab.qc import check_dir, write_report
from oms_lab.schema import load_json
from oms_lab.submission import strip_submission_metadata, validate_submission


ROOT = Path(__file__).resolve().parents[1]


def _load_config(path: str) -> dict:
    cfg_path = Path(path)
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    base = cfg_path.parent if cfg_path.parent.name == "config" else cfg_path.parent / "config"
    # paths inside the yaml are relative to the lab root (parent of config/)
    lab_root = cfg_path.resolve().parent.parent if cfg_path.parent.name == "config" else cfg_path.resolve().parent
    cfg["_root"] = lab_root
    cfg["_thresholds"] = yaml.safe_load((lab_root / cfg["thresholds"]).read_text(encoding="utf-8"))
    cfg["_seat_map"] = load_json(lab_root / cfg["seat_map"])
    cfg["_base_note"] = str(base)
    return cfg


def _die(code: int, message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def cmd_preflight(args) -> int:
    cfg = _load_config(args.config)
    root: Path = cfg["_root"]
    problems = []
    if sys.version_info < (3, 10):
        problems.append("Python >= 3.10 required")
    for rel in (cfg["thresholds"], cfg["seat_map"], "config/schema/oms_v1.json", "config/schema/pose17_v1.json"):
        if not (root / rel).exists():
            problems.append(f"missing {rel}")
    manifest = root / cfg["manifest"]
    images = root / cfg["images_dir"]
    image_state = "ok" if manifest.exists() and images.exists() and any(images.glob("*.jpg")) else "missing"
    report = {
        "version": __version__,
        "status": cfg.get("status", "OFFLINE_READY"),
        "images": image_state,
        "seat_map": cfg["_seat_map"]["id"],
        "cvat": "not_contacted",
        "problems": problems,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if problems:
        return 2
    if image_state != "ok":
        print("Ảnh lab chưa có. Chạy build ở repo coach hoặc xem docs/DATA_USAGE.md.", file=sys.stderr)
        return 3
    return 0


def cmd_normalize(args) -> int:
    src = Path(args.input)
    xmls = sorted(src.rglob("*.xml")) if src.is_dir() else [src]
    if not xmls:
        _die(2, f"no XML in {src}")
    manifest_path = Path(args.manifest) if args.manifest else None
    if manifest_path is not None and not manifest_path.is_file():
        raise FileNotFoundError(manifest_path)
    manifest = load_manifest_by_name(manifest_path)
    merged = {"images": [], "boxes": [], "poses": [], "warnings": [], "provenance": {"files": []}}
    seen = set()
    for xml in xmls:
        payload = normalize_xml(xml, manifest)
        for row in payload["images"]:
            if row["file_name"] in seen:
                continue
            seen.add(row["file_name"])
            merged["images"].append(row)
        merged["boxes"].extend(payload["boxes"])
        merged["poses"].extend(payload["poses"])
        merged["warnings"].extend(payload["warnings"])
        merged["provenance"]["files"].append(payload["provenance"])
    write_normalized(merged, Path(args.out))
    print(f"normalized {len(merged['images'])} images -> {args.out}")
    return 0


def cmd_install_pack(args) -> int:
    install_pack(Path(args.pack))
    print("installed 20 work images; use work/images.jsonl and submit qc/pack_manifest.jsonl")
    return 0


def cmd_strip_metadata(args) -> int:
    cleaned = strip_submission_metadata(Path(args.root))
    print(f"Removed CVAT metadata from {cleaned} submission XML file(s).")
    return 0


def cmd_verify_submission(args) -> int:
    cfg = _load_config(args.config)
    validate_submission(Path(args.root), cfg["_seat_map"], cfg["_thresholds"])
    print("Submission format and final annotation schema OK. Pose coverage, QC evidence and reports need review.")
    return 0


def cmd_check(args) -> int:
    cfg = _load_config(args.config) if args.config else None
    if cfg:
        seat_map = cfg["_seat_map"]
        thresholds = cfg["_thresholds"]
    else:
        seat_map = load_json(Path(args.seat_map))
        thresholds = yaml.safe_load(Path(args.thresholds).read_text(encoding="utf-8"))
    result = check_dir(Path(args.input), seat_map, thresholds)
    write_report(result, Path(args.out))
    print(json.dumps(result["summary"], ensure_ascii=False))
    if args.fail_on_confirmed_errors and result["summary"]["n_error"]:
        return 5
    return 0


def _load_boxes(path: Path) -> list[dict]:
    return read_jsonl(path / "boxes.jsonl")


def cmd_metrics(args) -> int:
    cfg = _load_config(args.config)
    gold = _load_boxes(Path(args.gold))
    pred = _load_boxes(Path(args.pred))
    score = score_boxes(gold, pred, cfg["_thresholds"])
    decision = decide(score, cfg["_thresholds"], qc4_complete=not args.qc4_incomplete)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    public = {k: v for k, v in score.items() if k != "units"}
    public["decision"] = decision
    (out / "metrics.json").write_text(json.dumps(public, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"decision": decision["decision"], "error_rate": decision["error_rate"], "n": decision["n"]}, ensure_ascii=False))
    return 0


def cmd_compare(args) -> int:
    before = json.loads((Path(args.before) / "summary.json").read_text(encoding="utf-8"))
    after = json.loads((Path(args.after) / "summary.json").read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    payload = {"before": before, "after": after}
    (out / "compare.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def cmd_report(args) -> int:
    src = Path(args.input)
    summary = json.loads((src / "summary.json").read_text(encoding="utf-8")) if (src / "summary.json").exists() else {}
    metrics = json.loads((src / "metrics.json").read_text(encoding="utf-8")) if (src / "metrics.json").exists() else {}
    dest = Path(args.out)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(
        "<!DOCTYPE html><meta charset='utf-8'><title>QC4</title><h1>Phiếu QC 4 — tóm tắt script</h1>"
        "<p>Script không trả lời 8 câu hộ người kiểm. Điền yes/no/N/A trong mẫu của nhóm.</p>"
        f"<pre>{json.dumps({'check': summary, 'metrics': metrics}, indent=2, ensure_ascii=False)}</pre>",
        encoding="utf-8",
    )
    print(dest)
    return 0


def cmd_demo(args) -> int:
    cfg = _load_config(args.config)
    allow = set(cfg.get("demo_allowlist") or [])
    if args.demo_cmd == "reset":
        if args.target not in allow:
            print(f"refused: {args.target} is outside the demo allowlist", file=sys.stderr)
            return 5
        print(f"reset {args.target} dry_run={not args.apply}")
        return 0
    if args.demo_cmd == "preflight":
        return cmd_preflight(args)
    if args.demo_cmd == "rehearse":
        root: Path = cfg["_root"]
        d2 = root / "demo" / "checkpoints" / "D2_with_errors.xml"
        if not d2.exists():
            _die(3, "demo checkpoint D2 missing")
        print(f"rehearse uses {d2.name}; run normalize + check on demo/checkpoints")
        return 0
    print(f"demo {args.demo_cmd}: offline package only, CVAT not contacted")
    return 0


def cmd_schema(args) -> int:
    cfg = _load_config(args.config)
    root: Path = cfg["_root"]
    oms = load_json(root / "config/schema/oms_v1.json")
    pose = load_json(root / "config/schema/pose17_v1.json")
    if oms["id"] != "oms_v1" or len(pose["points"]) != 17:
        _die(2, "schema mismatch")
    print("schema ok", oms["id"], pose["id"])
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="oms_lab")
    sub = parser.add_subparsers(dest="cmd", required=True)

    pre = sub.add_parser("preflight")
    pre.add_argument("--config", required=True)
    pre.set_defaults(func=cmd_preflight)

    pack = sub.add_parser("install-pack")
    pack.add_argument("--pack", required=True, help="directory containing the extracted data/ folder")
    pack.set_defaults(func=cmd_install_pack)

    strip_metadata = sub.add_parser("strip-metadata", help="remove CVAT metadata from the four submission XMLs")
    strip_metadata.add_argument("--root", default=".")
    strip_metadata.set_defaults(func=cmd_strip_metadata)

    verify = sub.add_parser("verify-submission")
    verify.add_argument("--root", default=".")
    verify.add_argument("--config", default="config/lab.yaml")
    verify.set_defaults(func=cmd_verify_submission)

    schema = sub.add_parser("schema")
    schema_sub = schema.add_subparsers(dest="schema_cmd", required=True)
    val = schema_sub.add_parser("validate")
    val.add_argument("--config", required=True)
    val.set_defaults(func=cmd_schema)

    norm = sub.add_parser("normalize")
    norm.add_argument("--input", required=True)
    norm.add_argument("--out", required=True)
    norm.add_argument("--manifest", default="")
    norm.set_defaults(func=cmd_normalize)

    check = sub.add_parser("check")
    check.add_argument("--input", required=True)
    check.add_argument("--out", required=True)
    check.add_argument("--config", default="")
    check.add_argument("--seat-map", default="")
    check.add_argument("--thresholds", default="")
    check.add_argument("--fail-on-confirmed-errors", action="store_true")
    check.set_defaults(func=cmd_check)

    met = sub.add_parser("metrics")
    met.add_argument("--config", required=True)
    met.add_argument("--pred", required=True)
    met.add_argument("--gold", required=True)
    met.add_argument("--out", required=True)
    met.add_argument("--qc4-incomplete", action="store_true")
    met.set_defaults(func=cmd_metrics)

    comp = sub.add_parser("compare")
    comp.add_argument("--before", required=True)
    comp.add_argument("--after", required=True)
    comp.add_argument("--out", required=True)
    comp.set_defaults(func=cmd_compare)

    rep = sub.add_parser("report")
    rep.add_argument("--input", required=True)
    rep.add_argument("--out", required=True)
    rep.set_defaults(func=cmd_report)

    demo = sub.add_parser("demo")
    demo_sub = demo.add_subparsers(dest="demo_cmd", required=True)
    for name in ("prepare", "preflight", "rehearse"):
        node = demo_sub.add_parser(name)
        node.add_argument("--config", required=True)
        node.set_defaults(func=cmd_demo, demo_cmd=name)
    reset = demo_sub.add_parser("reset")
    reset.add_argument("--config", required=True)
    reset.add_argument("--target", required=True)
    reset.add_argument("--apply", action="store_true")
    reset.set_defaults(func=cmd_demo, demo_cmd="reset")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except SystemExit:
        raise
    except FileNotFoundError as exc:
        print(f"missing input: {exc}", file=sys.stderr)
        return 3
    except (ValueError, KeyError, ParseError, DefusedXmlException, yaml.YAMLError) as exc:
        print(f"invalid input: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

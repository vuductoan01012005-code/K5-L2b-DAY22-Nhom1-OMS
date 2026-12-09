import csv
import json
from pathlib import Path

import yaml

from oms_lab.__main__ import main
from oms_lab.metrics import decide, score_boxes
from oms_lab.pose_score import flip_points, score_pose
from oms_lab.qc import check_boxes, check_poses, pose_scope
from oms_lab.schema import iou_pass_threshold, parse_bool
from oms_lab.submission import EXPORTS
from oms_lab.xmlio import parse_cvat_images, write_images_xml

ROOT = Path(__file__).resolve().parents[1]
SEAT = json.loads((ROOT / "config/seat_maps/zoe_rear.json").read_text(encoding="utf-8"))
THR = yaml.safe_load((ROOT / "config/thresholds.yaml").read_text(encoding="utf-8"))
IMG = {"img": {"image_uid": "img", "width": 640, "height": 480}}


def person(**kw):
    row = {
        "image_uid": "img",
        "annotation_uid": kw.pop("annotation_uid", "p1"),
        "label": "person",
        "bbox": kw.pop("bbox", [10, 10, 110, 200]),
        "seat": "S3",
        "age": "adult",
        "belt": "unknown",
        "can_review": False,
        "occluded": False,
        "subject_kind": "synthetic_person",
        "belt_adjudicated": False,
    }
    row.update(kw)
    return row


def rules(boxes):
    return check_boxes(boxes, IMG, SEAT, THR)


def ids(issues):
    return {row["rule_id"] for row in issues}


def test_t01_missing_attributes():
    row = person()
    row["seat"] = None
    row["age"] = None
    row["belt"] = None
    row["can_review"] = None
    found = ids(rules([row]))
    assert "E_SCHEMA" in found
    assert "E_BBOX" not in found


def test_t02_bad_enum_and_false_string():
    assert parse_bool("false") is False
    assert parse_bool("true") is True
    row = person(seat="driver", age="teen", belt="loose", can_review="false")
    found = rules([row])
    assert any(item["rule_id"] == "E_SCHEMA" and "seat" in item["description"] for item in found)
    assert any("age" in item["description"] for item in found)
    assert any("belt" in item["description"] for item in found)
    assert not any("can_review" in item["description"] and item["rule_id"] == "E_SCHEMA" for item in found)


def test_t03_bad_boxes():
    nan = person(bbox=[float("nan"), 0, 10, 10], annotation_uid="a")
    flipped = person(bbox=[50, 10, 40, 80], annotation_uid="b")
    outside = person(bbox=[-5, 10, 30, 40], annotation_uid="c")
    found = rules([nan, flipped, outside])
    assert sum(1 for item in found if item["rule_id"] == "E_BBOX") == 3
    assert all(item["severity"] == "ERROR" for item in found if item["rule_id"] == "E_BBOX")


def test_t04_two_adults_same_seat_is_review():
    found = rules([person(annotation_uid="a"), person(annotation_uid="b", bbox=[12, 12, 80, 180])])
    dup = [item for item in found if item["rule_id"] == "R_DUP_SEAT"]
    assert len(dup) == 1
    assert dup[0]["severity"] == "REVIEW"
    assert dup[0]["adult_holding_child_candidate"] is False
    assert "a" in dup[0]["annotation_uids"] and "b" in dup[0]["annotation_uids"]


def test_t05_adult_holding_child_stays_review():
    found = rules([
        person(annotation_uid="adult"),
        person(annotation_uid="child", age="child", bbox=[20, 20, 70, 120]),
    ])
    dup = next(item for item in found if item["rule_id"] == "R_DUP_SEAT")
    assert dup["adult_holding_child_candidate"] is True
    assert dup["severity"] == "REVIEW"


def test_t06_empty_child_seat_is_not_a_missing_child():
    seat = {
        "image_uid": "img", "annotation_uid": "cs", "label": "child_seat",
        "bbox": [30, 40, 200, 300], "seat": "S3", "occluded": False,
    }
    found = rules([seat])
    assert "G_MISSING_CHILD" not in ids(found)
    assert "R_CHILD_SEAT_OCC" not in ids(found)


def test_child_review_flag_is_a_warning_when_false():
    findings = rules([person(age="child", can_review="false")])
    assert [(item["rule_id"], item["severity"]) for item in findings] == [("R_CHILD_REVIEW_FLAG", "REVIEW")]
    assert "R_CHILD_REVIEW_FLAG" not in ids(rules([person(age="child", can_review=True), person()]))


def test_t09_child_on_s1_is_review_when_seat_exists():
    seat_map = json.loads(json.dumps(SEAT))
    seat_map["seats"]["S1"] = "observable"
    row = person(seat="S1", age="child")
    found = check_boxes([row], IMG, seat_map, THR)
    assert any(item["rule_id"] == "R_CHILD_DRIVER" for item in found)
    assert not any(item["rule_id"] == "E_SCHEMA" and "age" in item["description"] for item in found)


def test_t10_fastened_and_occluded_is_review():
    found = rules([person(belt="fastened", occluded=True)])
    assert "R_BELT_OCC" in ids(found)


def test_t11_unknown_belt_occluded_is_quiet():
    found = rules([person(belt="unknown", occluded=True)])
    assert "R_BELT_OCC" not in ids(found)
    assert "E_SCHEMA" not in ids(found)


def test_t12_front_seat_not_in_this_camera():
    found = rules([person(seat="S1")])
    assert "E_SEAT_LAYOUT" in ids(found)
    found_s2 = rules([person(seat="S2")])
    assert "E_SEAT_LAYOUT" in ids(found_s2)
    assert "E_SEAT_LAYOUT" not in ids(rules([person(seat="S4")]))


def test_t13_small_item_does_not_drop_person():
    item = {
        "image_uid": "img", "annotation_uid": "it", "label": "item",
        "bbox": [10, 10, 29, 40], "seat": "floor", "occluded": False,
    }
    tiny_person = person(bbox=[10, 10, 28, 40])
    assert "R_SMALL_ITEM" in ids(rules([item]))
    assert "R_SMALL_ITEM" not in ids(rules([tiny_person]))


def test_t14_iou_edges():
    assert iou_pass_threshold([0, 0, 49, 100], THR) == 0.70
    assert iou_pass_threshold([0, 0, 50, 100], THR) == 0.85
    assert iou_pass_threshold([0, 0, 20, 100], THR) == 0.70
    assert iou_pass_threshold([0, 0, 19, 100], THR) is None


def test_t15_one_gold_two_pred():
    gold = [person(annotation_uid="g", bbox=[0, 0, 100, 100])]
    pred = [
        person(annotation_uid="p1", bbox=[0, 0, 100, 100]),
        person(annotation_uid="p2", bbox=[200, 200, 300, 320]),
    ]
    score = score_boxes(gold, pred, THR)
    kinds = [unit["kind"] for unit in score["units"]]
    assert kinds.count("matched") == 1
    assert kinds.count("extra") == 1


def test_t16_miss_plus_bad_attr_counts_units_once_each():
    gold = [
        person(annotation_uid="g1", bbox=[0, 0, 100, 120], belt="unknown", belt_adjudicated=False),
        person(annotation_uid="g2", bbox=[200, 0, 300, 120], seat="S5"),
    ]
    pred = [person(annotation_uid="p1", bbox=[0, 0, 100, 120], age="child")]
    score = score_boxes(gold, pred, THR)
    assert score["n"] == 2
    matched = next(unit for unit in score["units"] if unit["kind"] == "matched")
    assert matched["errors"] == ["age"]
    assert score["n_bad"] == 2


def test_t17_unknown_is_valid_missing_is_wrong():
    gold = [person(annotation_uid="g", belt="unknown", belt_adjudicated=True)]
    pred = [person(annotation_uid="p", belt=None)]
    score = score_boxes(gold, pred, THR)
    assert score["attr"]["belt"] == 0
    pred_ok = [person(annotation_uid="p", belt="unknown")]
    assert score_boxes(gold, pred_ok, THR)["attr"]["belt"] == 1


def test_t18_no_real_child_is_not_100_percent():
    gold = [person(age="child", subject_kind="synthetic_person")]
    pred = [person(age="child", subject_kind="synthetic_person")]
    score = score_boxes(gold, pred, THR)
    assert score["real_child_support"] == 0
    assert score["real_child_recall"] is None


def test_t07_missed_child_is_rework():
    gold = [person(age="child", subject_kind="synthetic_person", bbox=[0, 0, 80, 160])]
    score = score_boxes(gold, [], THR)
    decision = decide(score, THR)
    assert score["missed_lab_child"] == 1
    assert decision["decision"] == "Rework"


def test_t08_doll_is_not_child_recall():
    gold = [{
        "image_uid": "img", "annotation_uid": "doll", "label": "item",
        "bbox": [0, 0, 40, 80], "seat": "S3", "subject_kind": "doll",
    }]
    score = score_boxes(gold, [], THR)
    assert score["missed_lab_child"] == 0
    assert score["real_child_support"] == 0


def test_t19_pose_ids():
    points = [{"id": i, "state": "visible", "x": 10, "y": 10} for i in range(1, 17)]
    issues = check_poses([{
        "image_uid": "img", "annotation_uid": "pose", "points": points,
    }], IMG)
    assert any(item["rule_id"] == "E_POSE_IDS" for item in issues)


def test_t20_outside_not_scored_geometrically():
    gold = [{"id": 1, "state": "outside", "x": None, "y": None}]
    pred = [{"id": 1, "state": "outside", "x": None, "y": None}]
    score = score_pose(gold, pred, THR)
    assert score["visible_support"] == 0
    assert score["state_accuracy"] == 1


def test_t21_and_t22_scope():
    full = [{"id": i, "state": "visible", "x": 1, "y": 1} for i in range(1, 18)]
    assert pose_scope(full) == "IN_SCOPE"
    uncertain = []
    for i in range(1, 18):
        state = "visible" if i <= 4 else "occluded"
        uncertain.append({"id": i, "state": state, "x": 1, "y": 1})
    assert pose_scope(uncertain) == "UNCERTAIN_SCOPE"


def test_t24_flip_twice():
    points = [{"id": i, "state": "visible", "x": float(i * 3), "y": 4.0} for i in range(1, 18)]
    back = flip_points(flip_points(points, 101), 101)
    assert [(p["id"], p["x"]) for p in back] == [(p["id"], p["x"]) for p in points]


def _score_with_rate(n_bad, n, types, missed_child=0):
    return {
        "n": n,
        "n_bad": n_bad,
        "error_rate": n_bad / n,
        "type_counts": types,
        "attr": {"label": 1, "seat": 1, "age": 1, "belt": None},
        "attr_support": {"label": 10, "seat": 10, "age": 10, "belt": 0},
        "missed_lab_child": missed_child,
        "real_child_support": 0,
        "real_child_recall": None,
    }


def test_t25_two_of_forty_with_missed_child():
    decision = decide(_score_with_rate(2, 40, {"belt": 1, "missed_child": 1}, missed_child=1), THR)
    assert decision["error_rate"] == 0.05
    assert decision["decision"] == "Rework"


def test_t26_three_of_a_kind_at_eight_percent():
    decision = decide(_score_with_rate(4, 50, {"belt": 3, "seat": 1}), THR)
    assert abs(decision["error_rate"] - 0.08) < 1e-9
    assert decision["decision"] == "Rework"


def test_t27_rate_boundaries():
    assert decide(_score_with_rate(2, 40, {"belt": 2}), THR)["decision"] == "Release"
    assert decide(_score_with_rate(3, 40, {"belt": 2, "seat": 1}), THR)["decision"] == "Hold"
    assert decide(_score_with_rate(5, 50, {"belt": 2, "seat": 2, "age": 1}), THR)["decision"] == "Hold"
    assert decide(_score_with_rate(6, 50, {"belt": 2, "seat": 2, "age": 1, "iou": 1}), THR)["decision"] == "Rework"


def test_t32_demo_reset_refuses_student_task(tmp_path, capsys):
    code = main(["demo", "reset", "--config", str(ROOT / "config/lab.yaml"), "--target", "day22-g01-oms", "--apply"])
    assert code == 5


def test_xml_roundtrip_and_entity_block(tmp_path):
    image = {
        "name": "a.jpg", "width": 100, "height": 80,
        "boxes": [{
            "label": "person", "bbox": [1, 2, 30, 40], "occluded": True,
            "attributes": {"seat": "S3", "age": "adult", "belt": "unknown", "can_review": "false"},
        }],
        "poses": [{
            "label": "person",
            "attributes": {"seat": "S3"},
            "points": [{"id": i, "state": "outside" if i > 6 else "visible", "x": 5.0, "y": 6.0} for i in range(1, 18)],
        }],
    }
    dest = tmp_path / "ann.xml"
    write_images_xml([image], dest)
    parsed = parse_cvat_images(dest)
    box = parsed["images"][0]["boxes"][0]
    assert box["occluded"] is True
    assert box["attributes"]["can_review"] == "false"
    assert parse_bool(box["attributes"]["can_review"]) is False
    point_states = {pt["id"]: pt["state"] for pt in parsed["images"][0]["poses"][0]["points"]}
    assert point_states[1] == "visible"
    assert point_states[7] == "outside"
    bomb = tmp_path / "bad.xml"
    bomb.write_text("<!DOCTYPE a [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]><annotations/>", encoding="utf-8")
    try:
        parse_cvat_images(bomb)
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_cli_check_on_fixture(tmp_path):
    image = {
        "name": "a, b & c.jpg", "width": 640, "height": 480,
        "boxes": [{
            "label": "person", "bbox": [10, 10, 80, 200], "occluded": False,
            "attributes": {"seat": "S1", "age": "adult", "belt": "unknown", "can_review": "false"},
        }],
    }
    xml = tmp_path / "in.xml"
    write_images_xml([image], xml)
    work = tmp_path / "work"
    out = tmp_path / "reports"
    assert main(["normalize", "--input", str(xml), "--out", str(work)]) == 0
    code = main([
        "check", "--input", str(work), "--out", str(out),
        "--config", str(ROOT / "config/lab.yaml"),
        "--fail-on-confirmed-errors",
    ])
    assert code == 5
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["n_error"] >= 1
    with (out / "issues.csv").open(encoding="utf-8", newline="") as stream:
        assert next(csv.DictReader(stream))["file_name"] == image["name"]
    assert json.loads((out / "issues.json").read_text(encoding="utf-8"))[0]["file_name"] == image["name"]
    assert "a, b &amp; c.jpg" in (out / "report.html").read_text(encoding="utf-8")


def test_strip_metadata_preserves_annotations_and_checks_all_files_before_writing(tmp_path):
    raw = (
        b'<annotations><version>1.1</version><meta><task><owner>'
        b'<email>qa@example.invalid</email></owner></task></meta>'
        b'<image name="a.jpg" width="100" height="100"><box label="item" '
        b'xtl="1" ytl="2" xbr="30" ybr="40"><attribute name="seat">floor</attribute>'
        b'</box></image></annotations>'
    )
    paths = [tmp_path / name for name in EXPORTS]
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    args = ["strip-metadata", "--root", str(tmp_path)]
    paths[-1].write_bytes(b"<invalid")
    assert main(args) == 2
    assert paths[0].read_bytes() == raw
    paths[-1].write_bytes(raw)
    annotations = parse_cvat_images(paths[0])
    assert main(args) == 0
    cleaned = [path.read_bytes() for path in paths]
    assert all(b"<meta" not in data and b"qa@example.invalid" not in data for data in cleaned)
    assert all(parse_cvat_images(path) == annotations for path in paths)
    assert main(args) == 0
    assert [path.read_bytes() for path in paths] == cleaned

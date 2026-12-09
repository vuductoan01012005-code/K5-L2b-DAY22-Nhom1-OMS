import hashlib
import json
from pathlib import Path

from oms_lab.__main__ import main


def make_pack(pack: Path, marker: str) -> None:
    data = pack / "data"
    for name in ("images", "manifests", "prelabels"):
        (data / name).mkdir(parents=True)
    rows = []
    for index in range(1, 21):
        name = f"d22_w{marker}{index:02}.jpg"
        content = f"{marker}-{index}".encode()
        (data / "images" / name).write_bytes(content)
        rows.append({
            "file_name": name, "image_uid": f"{marker}-{index}", "split": "work",
            "pose_required": index <= 8, "prelabel": "none" if index <= 10 else "noisy",
            "sha256": hashlib.sha256(content).hexdigest(),
        })
    (data / "manifests/images.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8",
    )
    images = "".join(f'<image name="d22_w{marker}{i:02}.jpg"/>' for i in range(11, 21))
    (data / "prelabels/work_noisy.xml").write_text(
        f"<annotations>{images}</annotations>", encoding="utf-8",
    )


def test_install_pack_can_repeat_but_cannot_replace_another_pack(tmp_path, monkeypatch):
    pack = tmp_path / "pack-a"
    make_pack(pack, "a")
    other = tmp_path / "pack-b"
    make_pack(other, "b")
    monkeypatch.chdir(tmp_path)
    base = Path("data/manifests/images.jsonl")
    base.parent.mkdir(parents=True)
    base.write_text('{"split":"demo"}\n', encoding="utf-8")

    args = ["install-pack", "--pack", str(pack)]
    assert main(args) == 0
    merged = Path("work/images.jsonl").read_bytes()
    assert len(merged.splitlines()) == 21
    assert main(args) == 0
    assert Path("work/images.jsonl").read_bytes() == merged
    assert base.read_text(encoding="utf-8") == '{"split":"demo"}\n'
    assert main(["install-pack", "--pack", str(other)]) == 2
    assert Path("work/images.jsonl").read_bytes() == merged
    assert Path("data/images/d22_wa01.jpg").read_bytes() == b"a-1"


def test_install_rejects_damaged_image_before_copy(tmp_path, monkeypatch):
    pack = tmp_path / "pack"
    make_pack(pack, "a")
    (pack / "data/images/d22_wa20.jpg").write_bytes(b"wrong")
    monkeypatch.chdir(tmp_path)
    base = Path("data/manifests/images.jsonl")
    base.parent.mkdir(parents=True)
    base.write_text('{"split":"demo"}\n', encoding="utf-8")
    assert main(["install-pack", "--pack", str(pack)]) == 2
    assert not Path("data/images/d22_wa01.jpg").exists()
    assert not Path("qc/pack_manifest.jsonl").exists()


def test_check_requires_normalized_files(tmp_path):
    config = Path(__file__).resolve().parents[1] / "config/lab.yaml"
    missing = tmp_path / "missing"
    out = tmp_path / "reports"
    assert main(["check", "--input", str(missing), "--out", str(out), "--config", str(config)]) == 3
    assert not out.exists()

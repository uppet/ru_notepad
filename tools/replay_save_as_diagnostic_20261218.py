"""Targeted diagnostic replay only; intentionally not the package acceptance entry point."""
import json
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile
from gui_save_as_protection import ci, exercise, isolated_settings, require

archive, evidence = map(Path, sys.argv[1:])
evidence.mkdir(parents=True, exist_ok=True)
record = {"schema":"ru-notepad-save-as-diagnostic-replay-v1",
          "release_accepted":False, "original_run":50266850156, "artifact":17219785012}
try:
    require(ci.sha(archive) == "94dd5037348a5d7fa6c765a525a3814043b66a9619ca21efe36f46dbf461faeb",
            "diagnostic archive digest differs")
    with ZipFile(archive) as package, tempfile.TemporaryDirectory(prefix="ru-save-diag-") as private, isolated_settings():
        root = Path(private)
        runtime = root / "runtime"
        runtime.mkdir()
        manifest = json.loads(package.read("NOT_ACCEPTED.json"))
        require(manifest["status"] == "NOT_ACCEPTED" and manifest["user_delivery_authorized"] is False,
                "not a failed-run diagnostic")
        require(manifest["source_pins"]["app_source"]["commit"] == "52bb8081a0462ba1e63e9f89fd57fa251f00cdff", "app pin changed")
        names = set(ci.portable.RUNTIME_NAMES)
        require(set(package.namelist()) == names | {"NOT_ACCEPTED.json","compile-proof.json"},
                "unexpected files in archive")
        record["runtime_sha256"] = {}
        for name in sorted(names):
            p = runtime / name
            p.write_bytes(package.read(name))
            digest = ci.sha(p)
            require(digest == manifest["files"][name]["sha256"] and p.stat().st_size == manifest["files"][name]["size"],
                    name + " differs from verified diagnostic manifest")
            record["runtime_sha256"][name] = digest
        for name,data in [("synthetic-a.txt",b"Disk A\r\n"),("synthetic-b.txt",b"Disk B\r\n")]:
            (root / name).write_bytes(data)
        api = ci.Windows()
        def case(proc, hwnd):
            try:
                return exercise(api,proc,hwnd,root,record)
            finally:
                record["observed_fixture_files_hex"] = {p.name:p.read_bytes().hex() for p in root.iterdir() if p.is_file()}
        row = ci.run_gui(api,runtime,evidence,name="diagnostic-save-as", arguments=(
            "--multi-instance",root / "synthetic-a.txt",root / "synthetic-b.txt"), exercise=case,
            log_prefix="diagnostic-save-as")
        record["gui"] = row
        require(row.get("passed") is True, row.get("error","GUI did not finish"))
        print("DIAGNOSTIC_ONLY_SAVE_AS=" + record["classification"])
finally:
    ci.save_json(evidence / "save-as-diagnostic-replay.json",record)

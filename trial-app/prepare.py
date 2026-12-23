"""Fetch and verify the immutable trial ZIP into an isolated runtime directory."""
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen
from zipfile import ZipFile
import hashlib
import io

URL = "https://raw.githubusercontent.com/seyedakbarali69-eng/sobhnama-live/2558d8dc2c31c5e2c681cdcb45963611893e7913/sobhnama-trial-candidate-2026-12-23.zip"
EXPECTED_SHA256 = "a863d265dd32c0d3905acbff8bc48013352f7a2b26c67e0301277d7ff484a5c0"
PREFIX = "sobhnama-trial-candidate-2026-12-23/"
ROOT_FILES = {
    "server.py", "collect.py", "build.py", "quality.py",
    "SobhNama-011.html", "sw.js", "manifest.webmanifest",
    "icon-192.png", "icon-512.png", "README-FA.txt",
    "ANDROID-GUIDE-FA.txt",
}
TEST_PREFIX = "tests/"
LEGACY_PREFIX = "archive/snapshots-legacy-2026-12-23/"
SEED_KEYS = {"stats", "book", "world", "gold"}

def main():
    req = Request(URL, headers={"User-Agent": "SobhNama-Trial-Builder/1.0"})
    with urlopen(req, timeout=45) as response:
        archive = response.read()
    actual = hashlib.sha256(archive).hexdigest()
    if actual != EXPECTED_SHA256:
        raise SystemExit(f"Trial archive SHA-256 mismatch: {actual}")
    runtime = Path(__file__).resolve().parent / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    with ZipFile(io.BytesIO(archive)) as zf:
        bad = zf.testzip()
        if bad:
            raise SystemExit(f"Corrupt ZIP member: {bad}")
        written = []
        seeds = []
        for info in zf.infolist():
            if info.is_dir() or not info.filename.startswith(PREFIX):
                continue
            relative = info.filename[len(PREFIX):]
            path = PurePosixPath(relative)
            if path.is_absolute() or ".." in path.parts:
                raise SystemExit(f"Unsafe archive path: {info.filename}")
            target = None
            if relative in ROOT_FILES or relative.startswith(TEST_PREFIX):
                target = runtime.joinpath(*path.parts)
            elif relative.startswith(LEGACY_PREFIX):
                tail = relative[len(LEGACY_PREFIX):]
                parts = PurePosixPath(tail).parts
                if len(parts) == 2 and parts[0] in SEED_KEYS and parts[1].endswith(".json"):
                    target = runtime / "snapshots" / parts[0] / parts[1]
                    seeds.append(f"{parts[0]}/{parts[1]}")
            if target is None:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
            written.append(relative)
    required = {"server.py", "collect.py", "build.py", "quality.py", "SobhNama-011.html"}
    if not required.issubset(set(written)):
        raise SystemExit(f"Missing required runtime files: {sorted(required - set(written))}")
    if not seeds:
        raise SystemExit("No legacy seed snapshots found; cannot safely initialize dashboard state.")
    # unittest discovery from the parent directory places tests/, not runtime/, on sys.path.
    quality_test = runtime / "tests" / "test_quality.py"
    source = quality_test.read_text(encoding="utf-8")
    if "sys.path.insert(0, str(Path(__file__).resolve().parents[1]))" not in source:
        source = source.replace(
            "import unittest\n",
            "import unittest\nimport sys\nfrom pathlib import Path\nsys.path.insert(0, str(Path(__file__).resolve().parents[1]))\n",
            1,
        )
        quality_test.write_text(source, encoding="utf-8")
    print(f"Verified SHA-256 {actual}; extracted {len(written)} files and {len(seeds)} explicitly stale seed snapshots into {runtime}.", flush=True)

if __name__ == "__main__":
    main()

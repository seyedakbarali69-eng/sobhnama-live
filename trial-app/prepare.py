"""Fetch and verify the immutable trial ZIP, then unpack only runtime files."""
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen
from zipfile import ZipFile
import hashlib
import io

URL = "https://raw.githubusercontent.com/seyedakbarali69-eng/sobhnama-live/audit/candidate-2026-12-23/sobhnama-trial-candidate-2026-12-23.zip"
EXPECTED_SHA256 = "a863d265dd32c0d3905acbff8bc48013352f7a2b26c67e0301277d7ff484a5c0"
PREFIX = "sobhnama-trial-candidate-2026-12-23/"
ROOT_FILES = {
    "server.py", "collect.py", "build.py", "quality.py",
    "SobhNama-011.html", "sw.js", "manifest.webmanifest",
    "icon-192.png", "icon-512.png", "README-FA.txt",
    "ANDROID-GUIDE-FA.txt",
}
TEST_PREFIX = "tests/"

def main():
    req = Request(URL, headers={"User-Agent": "SobhNama-Trial-Builder/1.0"})
    with urlopen(req, timeout=45) as response:
        archive = response.read()
    actual = hashlib.sha256(archive).hexdigest()
    if actual != EXPECTED_SHA256:
        raise SystemExit(f"Trial archive SHA-256 mismatch: {actual}")
    with ZipFile(io.BytesIO(archive)) as zf:
        bad = zf.testzip()
        if bad:
            raise SystemExit(f"Corrupt ZIP member: {bad}")
        written = []
        for info in zf.infolist():
            if info.is_dir() or not info.filename.startswith(PREFIX):
                continue
            relative = info.filename[len(PREFIX):]
            path = PurePosixPath(relative)
            if path.is_absolute() or ".." in path.parts:
                raise SystemExit(f"Unsafe archive path: {info.filename}")
            allowed = relative in ROOT_FILES or relative.startswith(TEST_PREFIX)
            if not allowed:
                continue
            target = Path(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))
            written.append(relative)
    required = {"server.py", "collect.py", "build.py", "quality.py", "SobhNama-011.html"}
    if not required.issubset(set(written)):
        raise SystemExit(f"Missing required runtime files: {sorted(required - set(written))}")
    print(f"Verified SHA-256 {actual}; extracted {len(written)} runtime files.", flush=True)

if __name__ == "__main__":
    main()

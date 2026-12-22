import base64, gzip, io, tarfile
from pathlib import Path

parts = sorted(Path(".").glob("deploy_bundle.part*"))
if not parts:
    raise SystemExit("Deployment bundle parts are missing")
encoded = "".join(p.read_text(encoding="ascii").strip() for p in parts)
raw = gzip.decompress(base64.b64decode(encoded, validate=True))
with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as archive:
    archive.extractall(".", filter="data")
print("SobhNama files extracted")

import base64, gzip, io, tarfile
from pathlib import Path
parts=sorted(Path(".").glob("deploy_bundle.part*"))
if len(parts)!=4: raise SystemExit("Bundle parts are missing")
data=base64.b64decode("".join(p.read_text().strip() for p in parts), validate=True)
with tarfile.open(fileobj=io.BytesIO(gzip.decompress(data)), mode="r:") as archive:
    archive.extractall(".", filter="data")
print("SobhNama files extracted")

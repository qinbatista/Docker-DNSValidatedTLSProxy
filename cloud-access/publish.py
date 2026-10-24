"""Publish verified Linux wstunnel clients for the fixed Linux Pi deployment."""
import hashlib
import io
import json
from pathlib import Path
import platform
import shutil
import tarfile
import urllib.request

VERSION = "11.1.0"
ARCHIVES = {
    "amd64": "512edf4e7bb64fc133522220123514868fae75b5bae4124b53e396787276aa23",
    "arm64": "148895f957a68be39e2b65d28c5f2065b9c58c4a0cfd48c560b2b3267f398464",
}


def main():
    if platform.system() != "Linux":
        raise SystemExit("Publish runs on the declared Linux Pi deployment.")
    public = Path("/var/lib/mypi-cloud-access/public")
    public.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for architecture, expected in ARCHIVES.items():
        name = f"wstunnel_{VERSION}_linux_{architecture}.tar.gz"
        request = urllib.request.Request(f"https://github.com/erebe/wstunnel/releases/download/v{VERSION}/{name}", headers={"User-Agent": "mypi-cloud-access"})
        with urllib.request.urlopen(request, timeout=90) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != expected:
            raise RuntimeError("Official release archive hash mismatch: " + name)
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
            members = [member for member in archive.getmembers() if member.isfile() and Path(member.name).name == "wstunnel"]
            if len(members) != 1:
                raise RuntimeError("Expected exactly one wstunnel binary: " + name)
            binary = archive.extractfile(members[0]).read()
        destination = public / f"wstunnel-{VERSION}-linux-{architecture}"
        destination.write_bytes(binary)
        destination.chmod(0o644)
        manifest["linux_" + architecture] = {"path": "/cloud/" + destination.name, "sha256": hashlib.sha256(binary).hexdigest()}
    source = Path(__file__).resolve().with_name("client.py")
    shutil.copyfile(source, public / "client.py")
    (public / "client.py").chmod(0o644)
    (public / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("Verified Linux clients published under " + str(public))


if __name__ == "__main__":
    main()

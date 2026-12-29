"""Build the offline candidate from checked-in payloads, independent of file mtimes."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo

from commons_engine import encode, package_bytes
from tools.production import ROOT, compile_product, frozen


def build():
    document = compile_product()
    frozen(document["source"])
    included = ["LICENSE", "LICENSE-DATA", "NOTICE", "README.md", "AGENTS.md",
                "examples/client.py", "docs/release.md", "docs/governance.md",
                "knowledge", "history", "docs/migration.md", "schemas/domain", "registry", "research", "sces", "tools"]
    paths = subprocess.check_output(["git", "ls-files", "-z", "--", *included], cwd=ROOT)
    files = {}
    for name in paths.decode().strip("\0").split("\0"):
        path = ROOT / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(name)
        files[name] = path.read_bytes()
    if files["knowledge/knowledge.json"] != encode(document):
        raise ValueError("stale projection")
    files["product.zip"] = package_bytes(document)
    files["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return stream.getvalue()


if __name__ == "__main__":
    Path(sys.argv[1]).write_bytes(build())

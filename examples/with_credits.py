"""Pair the reviewed TI-03 offline kit with the project credit without repacking it."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
# reviews/ti-03-readme/technical-decision.json identifies this specific repack.
KIT_SHA256 = "c1d13f0891c89c46e9b4787230417284726eccbb460d95e936fdb7bcdb29c6fd"
# The status guide changes only README.md and its checksum inside the kit.
STATUS_KIT_SHA256 = "9f308ee3a3a7838709f677d08b98965b570272f7553f6ed9e6eb380752e3ca47"
CREDIT_SHA256 = "8e7422d2a678d2994ec0ac113d6fae8d73bef9d826ed725f019d7a565c1c95a6"


def build(kit, credit):
    """Return a reproducible review copy. Neither input conveys publication authority."""
    if sha256(kit).hexdigest() not in (KIT_SHA256, STATUS_KIT_SHA256):
        raise ValueError("Expected the reviewed TI-03 offline kit")
    if sha256(credit).hexdigest() != CREDIT_SHA256:
        raise ValueError("Expected the reviewed attribution guide")
    files = {"offline.zip": kit, "ATTRIBUTION.md": credit}
    with ZipFile(BytesIO(kit)) as source:
        for name in ("LICENSE", "LICENSE-DATA", "NOTICE"):
            files[name] = source.read(name)
    files["SHA256SUMS"] = "".join(
        f"{sha256(raw).hexdigest()}  {name}\n" for name, raw in sorted(files.items())
    ).encode()
    result = BytesIO()
    with ZipFile(result, "w") as bundle:
        for name, raw in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            bundle.writestr(entry, raw)
    return result.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path, help="TI-03 offline ZIP from tools.kit")
    parser.add_argument("output", type=Path, help="new review ZIP to create")
    args = parser.parse_args()
    try:
        data = build(args.kit.read_bytes(), (ROOT / "ATTRIBUTION.md").read_bytes())
        with args.output.open("xb") as target:
            target.write(data)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(sha256(data).hexdigest(), args.output)


if __name__ == "__main__":
    main()

"""Install and verify external robot assets in a dedicated directory (Python 3.12)."""

import argparse
import hashlib
import subprocess
import tarfile
import tempfile
from functools import lru_cache
from pathlib import Path

SOURCES = {
    "microduck_rl.tar.gz": (
        "https://codeload.github.com/pollen-robotics/microduck_rl/tar.gz/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf",
        "328f43d26fb426e97a81d6445f0582adb652260d1f0c0503830be99706f83a0b",
    ),
    "bam.tar.gz": (
        "https://codeload.github.com/Rhoban/bam/tar.gz/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec",
        "46fb7ecf4b4fe254f24b6bd6cc886b698739a2ac35f07192c0dbd22355185bf6",
    ),
    "velstand.onnx": (
        "https://huggingface.co/pollen-robotics/microduck-policies/resolve/v10/velstand.onnx",
        "ce894d30b3343036d499bfac1102bdaa58d59a21c1b58401ecb70fb6a2f63e0a",
    ),
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Unexpected digest for {path}")


@lru_cache
def verify(root):
    """Check all three pins and compare extracted files once per process."""
    for name, (_, sha) in SOURCES.items():
        path = root / "upstream" / name
        check(path, sha)
        if name.endswith(".tar.gz"):
            with tarfile.open(path) as source:
                for item in source:
                    if item.isfile():
                        dst = root / name.removesuffix(".tar.gz") / Path(*Path(item.name).parts[1:])
                        with source.extractfile(item) as f:
                            check(dst, hashlib.file_digest(f, "sha256").hexdigest())


def install(root):
    cache = root / "upstream"
    cache.mkdir(parents=True, exist_ok=True)
    for name, (url, sha) in SOURCES.items():
        path = cache / name
        with tempfile.TemporaryDirectory(dir=root) as folder:
            tmp = Path(folder)
            if not path.exists():
                subprocess.run(["curl", "-fLSs", "--retry", "3", url, "-o", tmp / name], check=True)
                check(tmp / name, sha)
                (tmp / name).rename(path)
            check(path, sha)
            dest = root / name.removesuffix(".tar.gz")
            if name.endswith(".tar.gz") and not dest.exists():
                with tarfile.open(path) as source:
                    source.extractall(tmp, filter="data")
                (tree,) = tmp.iterdir()
                tree.rename(dest)
    verify(root)
    print("Verified MicroDuck, BAM and velstand v10.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    install(parser.parse_args().assets.resolve())

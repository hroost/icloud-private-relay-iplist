"""Copy only regular generated files. Run with python -I, outside the artifact."""
import shutil
import subprocess
import sys
from pathlib import Path

FILES = [
    f"{base}.{suffix}"
    for base in ("ip-ranges", "ipv4/ipv4-ranges", "ipv6/ipv6-ranges")
    for suffix in ("txt", "json", "ipset", "csv", "jsonl", "parquet")
] + ["geo/ip-ranges.csv.gz", "geo/ip-ranges.jsonl.gz", "geo/ip-ranges.parquet"]


def transfer(root, artifact, publish):
    if artifact.is_symlink():
        raise ValueError("Invalid artifact directory")
    root, artifact = root.resolve(), artifact.resolve()
    if publish:
        actual = {str(p.relative_to(artifact)) for p in artifact.rglob("*")
                  if p.is_symlink() or not p.is_dir()}
        if actual != set(FILES):
            raise ValueError("Unexpected or missing artifact files")
    else:
        artifact.mkdir()
    source, dest = (artifact, root) if publish else (root, artifact)
    for name in FILES:
        src, dst = source / name, dest / name
        if src.resolve() != src or dst.resolve() != dst:
            raise ValueError(f"Unexpected link: {name}")
        if not src.is_file() or not 0 < src.stat().st_size <= 100_000_000:
            raise ValueError(f"Invalid file: {name}")
    for name in FILES:
        dst = dest / name
        dst.parent.mkdir(exist_ok=True)
        shutil.copyfile(source / name, dst)
        dst.chmod(0o644)


if __name__ == "__main__":
    mode, directory = sys.argv[1:]
    if mode not in ("pack", "stage"):
        raise SystemExit("Expected pack or stage")
    transfer(Path.cwd(), Path(directory).absolute(), mode == "stage")
    if mode == "stage":
        subprocess.run(["git", "add", "--", *FILES], check=True)

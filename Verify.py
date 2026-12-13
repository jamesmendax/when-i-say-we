"""Check the files of a published edition using only the Python standard library."""
from hashlib import file_digest
from pathlib import Path, PurePosixPath
import re
import sys

ROOT = Path(__file__).resolve().parent


def verify():
    failures = []
    checked = set()
    for index, row in enumerate((ROOT / "SHA256SUMS").read_text("utf-8").splitlines(), 1):
        match = re.fullmatch(r"([0-9a-f]{64})  ([a-zA-Z0-9_./-]+)", row)
        if not match:
            raise ValueError(f"Bad inventory row {index}")
        expected, name = match.groups()
        relative = PurePosixPath(name)
        path = ROOT / relative
        if (relative.is_absolute() or ".." in relative.parts or name in checked
                or str(relative) != name or path.resolve() != path):
            raise ValueError(f"Unexpected file path at row {index}")
        checked.add(name)
        try:
            with path.open("rb") as stream:
                actual = file_digest(stream, "sha256").hexdigest()
        except OSError as error:
            failures.append(f"{name} ({error})")
        else:
            if actual != expected:
                failures.append(name)
    if not checked:
        raise ValueError("Empty file inventory")
    if failures:
        print("Missing or changed files", *failures, sep="\n", file=sys.stderr)
        return 1
    print(f"All {len(checked)} listed source files match their SHA-256 fingerprints.")
    return 0


if __name__ == "__main__":
    raise SystemExit(verify())

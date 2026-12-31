import subprocess
import sys
from pathlib import Path


def validate_append(previous, current):
    if not previous:
        return bool(current)
    if not current:
        return False
    return current.startswith(previous)


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    changelog = Path("CHANGELOG.md")
    if not changelog.exists():
        print("CHANGELOG.md deleted")
        return 1
    try:
        previous = subprocess.run(
            ["git", "show", f"{base}:CHANGELOG.md"],
            capture_output=True,
            check=False,
        ).stdout
    except Exception:
        previous = b""
    current = changelog.read_bytes()
    if not validate_append(previous, current):
        print("CHANGELOG.md rewrite or deletion detected")
        return 1
    print("CHANGELOG.md append-only check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

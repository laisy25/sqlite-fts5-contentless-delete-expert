#!/usr/bin/env python3
"""Write a SHA-256 manifest of a source tree, excluding built binaries."""
import hashlib
import json
import os
import sys

IGNORED = {"sqlite3-local", "sqlite3-asan"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    root, out = sys.argv[1], sys.argv[2]
    manifest = {}
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in {".git", "__pycache__"})
        for name in sorted(files):
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if rel in IGNORED:
                continue
            manifest[rel] = sha256(path)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()

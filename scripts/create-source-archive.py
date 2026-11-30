#!/usr/bin/env python3
"""Build and check a source-only SmartParking ZIP from one Git commit."""

import argparse
import hashlib
import json
import stat
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "SmartParking-S5/"
MAX_SOURCE_FILE = 1_048_576
PRIVATE_DIRECTORIES = {".git", ".aws", ".codex", ".venv", "work", "node_modules", "obj", "bin", "dist"}
SOURCE_SUFFIXES = {
    ".cjs", ".crontab", ".cs", ".csproj", ".css", ".html", ".http", ".js", ".json", ".jsx",
    ".md", ".ps1", ".py", ".sh", ".sln", ".sql", ".svg", ".txt", ".yaml", ".yml",
}
SOURCE_FILENAMES = {".dockerignore", ".env.example", ".gitignore", "dockerfile"}


def verify_archive(path):
    with ZipFile(path) as archive:
        bad_crc = archive.testzip()
        if bad_crc is not None:
            raise ValueError("Corrupt archive member")
        names = set()
        for entry in archive.infolist():
            if not entry.filename.startswith(PREFIX):
                raise ValueError("Unexpected archive root")
            relative = PurePosixPath(entry.filename[len(PREFIX):])
            parts = tuple(part.casefold() for part in relative.parts)
            if "\\" in entry.filename or relative.is_absolute() or any(
                    part == ".." or part in PRIVATE_DIRECTORIES for part in parts):
                raise ValueError("Unsafe archive member")
            if parts in names:
                raise ValueError("Duplicate archive member")
            names.add(parts)
            if entry.is_dir():
                continue
            filename = relative.name.casefold()
            if (stat.S_ISLNK(entry.external_attr >> 16) or entry.file_size >= MAX_SOURCE_FILE
                    or (relative.suffix.casefold() not in SOURCE_SUFFIXES and filename not in SOURCE_FILENAMES)
                    or (filename.startswith(".env") and filename != ".env.example")
                    or filename.endswith((".private", ".private.env", ".log"))
                    or (relative.suffix.casefold() == ".sql" and parts != ("database", "bootstrap.sql"))):
                raise ValueError(f"Excluded source member: {relative}")
            if filename.startswith("appsettings") and filename.endswith(".json"):
                config = json.loads(archive.read(entry).decode("utf-8-sig"))
                jwt = config.get("Jwt", {})
                if config.get("ConnectionStrings") or jwt.get("Key") or jwt.get("SigningKey"):
                    raise ValueError(f"Secret settings found in {relative}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ref", default="HEAD", help="Existing commit or ref")
    options = parser.parse_args()
    output = options.output.resolve()
    if output.suffix.casefold() != ".zip" or output.exists():
        parser.error("Choose a new .zip destination")
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", options.ref + "^{commit}"],
        cwd=ROOT, text=True,
    ).strip()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        temporary = Path(directory) / "source.zip"
        subprocess.run(["git", "archive", "--format=zip", "--prefix=" + PREFIX,
                        "--output=" + str(temporary), commit], cwd=ROOT, check=True)
        verify_archive(temporary)
        with temporary.open("rb") as contents:
            digest = hashlib.file_digest(contents, "sha256").hexdigest()
        temporary.replace(output)

    print(f"Commit: {commit}")
    print(f"Archive: {output}")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()

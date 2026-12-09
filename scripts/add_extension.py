#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Add or update one extension in the catalog."""

import argparse
import datetime
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.store import (  # noqa: E402
    ROOT, ID_RE, StoreError, checksum, extension_section, load_index,
    save_index, validate,
)


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", help="A built .isy extension file")
    cli.add_argument("--id", help="Override the embedded extension id")
    cli.add_argument("--name", help="Override the display name")
    cli.add_argument("--version", help="Override the version")
    cli.add_argument("--author", help="Override the author")
    cli.add_argument("--description", help="Override the description")
    cli.add_argument("--homepage", default="", help="Project homepage URL")
    cli.add_argument("--license", default="GPL-3.0-or-later")
    cli.add_argument("--isoxya-version", default="",
                     help="Minimum Isoxya version, if known")
    args = cli.parse_args(argv)

    source = Path(args.file).resolve()
    try:
        section = extension_section(source)
        ext_id = args.id or str(section.get("id") or "")
        if not ID_RE.fullmatch(ext_id):
            raise StoreError(f"Invalid extension id: {ext_id!r}")
        version = args.version or str(section.get("version") or "")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", version):
            raise StoreError(f"Invalid version: {version!r}")

        index = load_index()
        destination = ROOT / "extensions" / ext_id / f"{ext_id}-{version}.isy"
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source != destination:
            shutil.copyfile(source, destination)

        relative = destination.relative_to(ROOT).as_posix()
        entry = {
            "id": ext_id,
            "name": args.name or str(section.get("name") or ext_id),
            "version": version,
            "author": args.author or str(section.get("author") or ""),
            "description": args.description or str(section.get("description") or ""),
            "file": relative,
            "sha256": checksum(destination),
            "size": destination.stat().st_size,
        }
        for key, value in (("homepage", args.homepage),
                           ("license", args.license),
                           ("isoxya_version", args.isoxya_version)):
            if value:
                entry[key] = value
        entries = index.get("extensions")
        if not isinstance(entries, list):
            raise StoreError("index.extensions must be a list")
        entries[:] = [item for item in entries
                      if not (isinstance(item, dict) and item.get("id") == ext_id)]
        entries.append(entry)
        entries.sort(key=lambda item: str(item.get("id") or ""))
        index["updated"] = datetime.date.today().isoformat()

        errors = validate(ROOT, index)
        if errors:
            raise StoreError("catalog validation failed: " + "; ".join(errors))
        save_index(index)
    except (StoreError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"added {ext_id} {version} -> {relative}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

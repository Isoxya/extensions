#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate the catalog and all checked-in extension files."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.store import ROOT, StoreError, load_index, raw_url, validate  # noqa: E402


def main(argv=None):
    try:
        index = load_index()
        errors = validate(ROOT, index)
    except StoreError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("invalid catalog:", file=sys.stderr)
        for item in errors:
            print(" ", item, file=sys.stderr)
        return 1
    for item in index.get("extensions", []):
        print(f"{item['id']} {item['version']} -> {raw_url(index, item['file'])}")
    print(f"catalog OK: {len(index.get('extensions', []))} extensions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

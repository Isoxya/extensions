# -*- coding: utf-8 -*-
"""Shared helpers for the extension catalog scripts."""

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.json"
ID_RE = re.compile(r"^[a-z][a-z0-9_]{1,39}$")
VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
FILE_RE = re.compile(r"^extensions/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.isy$")


class StoreError(ValueError):
    """The catalog or an extension file is invalid."""


def load_index(path=INDEX):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise StoreError(f"Could not read {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise StoreError("The index must be an object.")
    return data


def save_index(data, path=INDEX):
    Path(path).write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")


def extension_section(path):
    """The embedded extension metadata from a .isy file."""
    try:
        with zipfile.ZipFile(path) as archive:
            data = json.loads(archive.read("project.json").decode("utf-8"))
    except (OSError, zipfile.BadZipFile, KeyError, UnicodeDecodeError,
            json.JSONDecodeError) as exc:
        raise StoreError(f"Could not read {path}: {exc}") from exc
    section = data.get("extension")
    if not isinstance(section, dict):
        raise StoreError(f"{path} is a project, not an extension.")
    return section


def checksum(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def raw_url(index, relative):
    """The public download URL for a checked-in extension file."""
    repository = str(index.get("repository") or "").rstrip("/")
    repository = repository[:-4] if repository.endswith(".git") else repository
    branch = str(index.get("branch") or "main")
    match = re.search(r"github\.com/([^/]+)/([^/]+)/?$", repository)
    if match:
        owner, repo = match.groups()
        return (f"https://raw.githubusercontent.com/{owner}/{repo}/"
                f"{branch}/{relative}")
    return f"{repository}/raw/refs/heads/{branch}/{relative}"


def validate(root=ROOT, index=None):
    """Return a list of human-readable catalog errors."""
    root = Path(root)
    index = index if index is not None else load_index(root / "index.json")
    errors = []
    if index.get("schema") != 1:
        errors.append("index.schema must be 1")
    for key in ("name", "repository", "branch"):
        if not str(index.get(key) or "").strip():
            errors.append(f"index.{key} is required")
    entries = index.get("extensions")
    if not isinstance(entries, list):
        return errors + ["index.extensions must be a list"]
    seen = set()
    for position, item in enumerate(entries):
        label = f"extensions[{position}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        ext_id = str(item.get("id") or "")
        if not ID_RE.fullmatch(ext_id):
            errors.append(f"{label}.id {ext_id!r} is not a valid extension id")
        if ext_id in seen:
            errors.append(f"duplicate extension id {ext_id!r}")
        seen.add(ext_id)
        for key in ("name", "version"):
            if not str(item.get(key) or "").strip():
                errors.append(f"{label}.{key} is required")
        version = str(item.get("version") or "")
        if version and not VERSION_RE.fullmatch(version):
            errors.append(f"{label}.version {version!r} is not usable in a filename")
        relative = str(item.get("file") or "")
        if not FILE_RE.fullmatch(relative):
            errors.append(f"{label}.file {relative!r} is not a catalog path")
            continue
        target = root / relative
        if not target.is_file():
            errors.append(f"{label}.file does not exist: {relative}")
            continue
        actual = checksum(target)
        if item.get("sha256") != actual:
            errors.append(f"{label}.sha256 does not match {relative}")
        if item.get("size") != target.stat().st_size:
            errors.append(f"{label}.size does not match {relative}")
        try:
            section = extension_section(target)
        except StoreError as exc:
            errors.append(f"{label}: {exc}")
            continue
        if section.get("id") != ext_id:
            errors.append(f"{label}: embedded id {section.get('id')!r} != {ext_id!r}")
        if str(section.get("version") or "") != version:
            errors.append(f"{label}: embedded version does not match index")
    return errors

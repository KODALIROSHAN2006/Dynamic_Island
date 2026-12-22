"""Verified GitHub Releases self-updater for DynamicIslandPython."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from .. import __version__
from .weather import fetch_json

ASSET = "DynamicIsland.exe"
STANDALONE_NAMES = (ASSET, "DynamicIslandPython.exe")
DEFAULT_REPO = "KODALIROSHAN2006/Dynamic_Island"
LEGACY_REPO = "KODALIROSHAN2006/dynamic-island"
# Historical preview release, published before the 1.x numbering restart.
LEGACY_RELEASE_TAGS = frozenset({"v2.1"})
_VERSION_RE = re.compile(r"v?([0-9]+)\.([0-9]+)(?:\.([0-9]+))?")
_REPO_RE = re.compile(r"[\w.-]+/[\w.-]+")
_DIGEST_RE = re.compile(r"sha256:[a-f0-9]{64}")


def parse_version(tag: str) -> tuple[int, int, int]:
    match = _VERSION_RE.fullmatch(tag)
    if not match:
        raise ValueError("Unsupported release version")
    major, minor, patch = match.groups("0")
    return int(major), int(minor), int(patch)


def expected_assets(tag: str) -> tuple[str, ...]:
    version = tag.removeprefix("v")
    return (
        *STANDALONE_NAMES,
        f"DynamicIslandPython-v{version}-windows-x64-setup.exe",
        f"DynamicIslandPython-{version}-windows-x64-setup.exe",
    )


def check_latest() -> dict[str, Any]:
    repo = os.environ.get(
        "ISLAND_RELEASE_REPO", DEFAULT_REPO
    ).strip()
    if not repo:
        return {}
    if not _REPO_RE.fullmatch(repo) or repo.lower() == "mihailkotovski/dynamicisland":
        raise ValueError("Choose a release feed for the Python port.")

    rows = fetch_json(f"https://api.github.com/repos/{repo}/releases", {"per_page": 50})
    if not isinstance(rows, list):
        raise ValueError("GitHub did not return a release list")
    candidates: list[tuple[tuple[int, int, int], str, dict[str, Any]]] = []
    for release in rows:
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            continue
        tag = str(release.get("tag_name", ""))
        if repo.casefold() == LEGACY_REPO.casefold() and tag in LEGACY_RELEASE_TAGS:
            continue
        try:
            version = parse_version(tag)
        except ValueError:
            continue
        if version > parse_version(__version__):
            candidates.append((version, tag, release))
    if not candidates:
        return {"current": True}
    _, tag, release = max(candidates, key=lambda row: row[0])
    raw_assets = release.get("assets")
    if not isinstance(raw_assets, list):
        raise ValueError("Release is missing a verified Windows executable")
    assets = {
        asset["name"]: asset
        for asset in raw_assets
        if isinstance(asset, dict) and isinstance(asset.get("name"), str)
    }
    for name in expected_assets(tag):
        asset = assets.get(name)
        if asset and _DIGEST_RE.fullmatch(str(asset.get("digest") or "")):
            return {
                "tag_name": tag.removeprefix("v"),
                "release_tag": tag,
                "notes": release.get("body") or "",
                "asset": asset,
                "repo": repo,
            }
    raise ValueError("Release is missing a verified Windows executable")


def install_update(info: dict[str, Any], progress: Callable[[int], None]) -> None:
    if (
        not getattr(sys, "frozen", False)
        or Path(sys.executable).name.casefold() not in {n.casefold() for n in STANDALONE_NAMES}
    ):
        raise ValueError("Updates require the packaged application")

    asset = info["asset"]
    tag = info["release_tag"]
    name = asset["name"]
    if (
        parse_version(tag) <= parse_version(__version__)
        or name not in expected_assets(tag)
        or (str(info["repo"]).casefold() == LEGACY_REPO.casefold() and tag in LEGACY_RELEASE_TAGS)
    ):
        raise ValueError("Unexpected update version or asset")
    if not isinstance(asset.get("size"), int) or asset["size"] <= 0:
        raise ValueError("Unexpected download size")

    url = asset["browser_download_url"]
    parsed = urlsplit(url)
    expected_path = f"/{info['repo']}/releases/download/{tag}/{name}"
    if (
        parsed.scheme != "https"
        or parsed.netloc != "github.com"
        or parsed.path != expected_path
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Unexpected release URL")

    folder = Path(tempfile.mkdtemp(prefix="DynamicIslandPython-release-"))
    staging = folder / name
    try:
        digest = hashlib.sha256()
        count = 0
        with (
            urlopen(
                Request(url, headers={"User-Agent": "DynamicIslandPython"}),
                timeout=25.0,
            ) as reply,
            staging.open("xb") as out_file,
        ):
            while block := reply.read(512 * 1024):
                count += len(block)
                if count > asset["size"]:
                    raise ValueError("Unexpected download size")
                digest.update(block)
                out_file.write(block)
                progress(round(100 * count / max(1, asset["size"])))

        if count != asset["size"] or f"sha256:{digest.hexdigest()}" != asset["digest"]:
            raise ValueError("Release verification failed")

        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
        args = (
            ["--finish-update", sys.executable]
            if name in STANDALONE_NAMES
            else [f"/DIR={Path(sys.executable).parent}"]
        )
        subprocess.Popen([str(staging), *args], env=env)
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise


def finish_update(target: str) -> int:
    destination = Path(target).resolve()
    source = Path(sys.executable).resolve()
    if (
        not getattr(sys, "frozen", False)
        or destination.name.casefold() not in {n.casefold() for n in STANDALONE_NAMES}
        or source == destination
    ):
        return 1
    if (
        source.parent.parent != Path(tempfile.gettempdir()).resolve()
        or not source.parent.name.startswith("DynamicIslandPython-release-")
    ):
        return 1

    staged = destination.with_suffix(".new")
    shutil.copyfile(source, staged)
    for _ in range(100):
        try:
            os.replace(staged, destination)
            subprocess.Popen(
                [str(destination)],
                env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"),
            )
            return 0
        except PermissionError:
            time.sleep(0.2)
    staged.unlink(missing_ok=True)
    return 1

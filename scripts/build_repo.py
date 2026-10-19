#!/usr/bin/env python3
"""Assemble the Kodi repository site from built addon zips.

Usage: build_repo.py <site-dir> <addon-dir-or-zip>...

Each argument is either an addon source directory (zipped here, e.g. the
repository addon) or an already built addon zip. Writes the Kodi layout:

    <site>/<id>/<id>-<version>.zip (+ .sha256)
    <site>/addons.xml, addons.xml.md5
    <site>/index.html                  for Kodi's "Install from zip" browser
"""

import hashlib
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


def zip_dir(src: Path, out: Path) -> Path:
    tree = ET.parse(src / "addon.xml").getroot()
    addon_id, version = tree.get("id"), tree.get("version")
    target = out / addon_id / f"{addon_id}-{version}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(src.rglob("*")):
            if f.is_file():
                z.write(f, Path(addon_id) / f.relative_to(src))
    return target


def place_zip(src: Path, out: Path) -> Path:
    with zipfile.ZipFile(src) as z:
        name = next(n for n in z.namelist() if n.count("/") == 1 and n.endswith("/addon.xml"))
        tree = ET.fromstring(z.read(name))
    addon_id, version = tree.get("id"), tree.get("version")
    target = out / addon_id / f"{addon_id}-{version}.zip"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, target)
    return target


def addon_xml(zip_path: Path) -> str:
    with zipfile.ZipFile(zip_path) as z:
        name = next(n for n in z.namelist() if n.count("/") == 1 and n.endswith("/addon.xml"))
        text = z.read(name).decode("utf-8")
    # Drop the XML declaration; addons.xml wraps all entries in one document
    if text.startswith("<?xml"):
        text = text.split("?>", 1)[1]
    return text.strip()


def main() -> None:
    site = Path(sys.argv[1])
    site.mkdir(parents=True, exist_ok=True)

    zips = []
    for arg in map(Path, sys.argv[2:]):
        zips.append(zip_dir(arg, site) if arg.is_dir() else place_zip(arg, site))

    for z in zips:
        digest = hashlib.sha256(z.read_bytes()).hexdigest()
        z.with_name(z.name + ".sha256").write_text(digest)

    body = "\n".join(addon_xml(z) for z in zips)
    addons = f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<addons>\n{body}\n</addons>\n'
    (site / "addons.xml").write_text(addons, encoding="utf-8")
    (site / "addons.xml.md5").write_text(hashlib.md5(addons.encode("utf-8")).hexdigest())

    # Kodi's HTTP source browser follows plain <a href> links; GitHub Pages has
    # no directory listing, so link the repository zip from the root.
    repo_zip = next(z for z in zips if z.parent.name.startswith("repository."))
    shutil.copyfile(repo_zip, site / repo_zip.name)
    (site / "index.html").write_text(
        f'<!DOCTYPE html>\n<html><body>\n<a href="{repo_zip.name}">{repo_zip.name}</a>\n</body></html>\n'
    )

    for z in zips:
        print(z.relative_to(site))


if __name__ == "__main__":
    main()

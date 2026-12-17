#!/usr/bin/env python3
"""Refresh the vanilla registry snapshots in tests/registries/.

For each Minecraft version given, this downloads the official server jar from
Mojang (or uses a local copy with --jar), opens it as a zip archive and
records:

* the data pack format of the version,
* every biome id and every structure id in the vanilla data pack,
* which key predicates use for their type ("condition" before 26.3, "type"
  from 26.3 on).

It never runs the jar: it only reads files inside it.

Usage:
    python3 tools/update_registries.py 26.4.1
    python3 tools/update_registries.py 26.3 --jar ~/Downloads/server.jar
    python3 tools/update_registries.py --all     # refresh every snapshot
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packlib  # noqa: E402

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
BIOME_RE = re.compile(r"^data/minecraft/worldgen/biome/([a-z0-9_]+)\.json$")
STRUCTURE_RE = re.compile(r"^data/minecraft/worldgen/structure/([a-z0-9_]+)\.json$")
CONDITION_KEY_RE = re.compile(r'"condition"\s*:\s*"minecraft:')
TYPE_KEY_RE = re.compile(
    r'"type"\s*:\s*"minecraft:(?:inverted|random_chance|match_tool|entity_properties|'
    r'location_check|killed_by_player|survives_explosion|table_bonus)"'
)


def fetch_json(url: str) -> dict:
    with urllib.request.urlopen(url) as response:
        return json.load(response)


def download_server_jar(version: str) -> bytes:
    manifest = fetch_json(MANIFEST_URL)
    entry = next((v for v in manifest["versions"] if v["id"] == version), None)
    if entry is None:
        raise SystemExit(f"Unknown Minecraft version: {version}")
    details = fetch_json(entry["url"])
    url = details["downloads"]["server"]["url"]
    print(f"Downloading {version} server jar...", file=sys.stderr)
    with urllib.request.urlopen(url) as response:
        return response.read()


def inner_server_jar(outer: zipfile.ZipFile) -> zipfile.ZipFile:
    """Since 1.18 the download is a bundler; the game lives in META-INF/versions."""
    inner = [n for n in outer.namelist() if n.startswith("META-INF/versions/") and n.endswith(".jar")]
    if not inner:
        return outer
    return zipfile.ZipFile(io.BytesIO(outer.read(inner[0])))


def snapshot(jar_bytes: bytes) -> dict:
    outer = zipfile.ZipFile(io.BytesIO(jar_bytes))
    version_info = json.loads(outer.read("version.json"))
    game = inner_server_jar(outer)

    biomes, structures = set(), set()
    condition_hits = type_hits = 0
    for name in game.namelist():
        if match := BIOME_RE.match(name):
            biomes.add(match[1])
        elif match := STRUCTURE_RE.match(name):
            structures.add(match[1])
        elif name.startswith("data/minecraft/loot_table/") and name.endswith(".json"):
            text = game.read(name).decode("utf-8")
            condition_hits += len(CONDITION_KEY_RE.findall(text))
            type_hits += len(TYPE_KEY_RE.findall(text))

    return {
        "version": version_info["id"],
        "data_format": version_info["pack_version"]["data_major"],
        "data_format_minor": version_info["pack_version"].get("data_minor", 0),
        "predicate_key": "type" if type_hits > condition_hits else "condition",
        "biomes": sorted(biomes),
        "structures": sorted(structures),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("versions", nargs="*", help="Minecraft versions, e.g. 26.4.1")
    parser.add_argument("--jar", type=Path, help="use this local server jar (one version only)")
    parser.add_argument("--all", action="store_true", help="refresh every existing snapshot")
    args = parser.parse_args()

    versions = list(args.versions)
    if args.all:
        versions += [s["version"] for s in packlib.registry_snapshots()]
    if not versions and not args.jar:
        parser.error("give at least one version, --jar or --all")
    if args.jar and len(versions) > 1:
        parser.error("--jar works with a single version")

    packlib.REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
    for version in versions or [None]:
        jar = args.jar.read_bytes() if args.jar else download_server_jar(version)
        data = snapshot(jar)
        out = packlib.REGISTRY_DIR / f"{data['version']}.json"
        out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(
            f"{out.relative_to(packlib.ROOT)}: format {data['data_format']}, "
            f"{len(data['biomes'])} biomes, {len(data['structures'])} structures, "
            f"predicate key {data['predicate_key']!r}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

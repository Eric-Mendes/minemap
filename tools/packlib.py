"""Helpers for reading the minemap datapack without running Minecraft.

The tests, the build script and the registry updater share this module. It
uses only the Python standard library.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMESPACE = "minemap"
FUNCTION_DIR = Path("data") / NAMESPACE / "function"

# Matches `function minemap:<name>` and what follows it on the line.
FUNCTION_CALL_RE = re.compile(r"\bfunction (?P<ns>[a-z0-9_.-]+):(?P<name>[a-z0-9_./-]+)(?P<rest>.*)$")
MACRO_ARG_RE = re.compile(r"\$\(([A-Za-z0-9_]+)\)")

DETECT_BIOME_RE = re.compile(
    r'^execute if biome ~ ~ ~ minecraft:(?P<id>[a-z0-9_]+) run return run function minemap:add '
    r'\{type:"biome",article:"(?P<article>an?)",name:"(?P<name>[^"]+)"\}$'
)
DETECT_STRUCTURE_RE = re.compile(
    r"^execute if predicate (?P<predicate>\{.*\}) run return run function minemap:add "
    r'\{type:"structure",article:"(?P<article>an?)",name:"(?P<name>[^"]+)"\}$'
)


# ---------------------------------------------------------------------------
# pack.mcmeta and overlays
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Overlay:
    directory: str
    min_format: int
    max_format: int

    def applies_to(self, data_format: int) -> bool:
        return self.min_format <= data_format <= self.max_format


def load_mcmeta(root: Path = ROOT) -> dict:
    return json.loads((root / "pack.mcmeta").read_text(encoding="utf-8"))


def _format_bound(value) -> int:
    # A format may be written as 88 or as [88, 0] (major, minor).
    return int(value[0]) if isinstance(value, list) else int(value)


def pack_format_range(root: Path = ROOT) -> tuple[int, int]:
    pack = load_mcmeta(root)["pack"]
    return _format_bound(pack["min_format"]), _format_bound(pack["max_format"])


def overlays(root: Path = ROOT) -> list[Overlay]:
    entries = load_mcmeta(root).get("overlays", {}).get("entries", [])
    return [
        Overlay(e["directory"], _format_bound(e["min_format"]), _format_bound(e["max_format"]))
        for e in entries
    ]


def active_overlays(data_format: int, root: Path = ROOT) -> list[Overlay]:
    """Overlays Minecraft applies at this format, lowest priority first.

    Minecraft stacks the active overlays on top of the base pack in the order
    they are listed in pack.mcmeta, so a later entry wins over an earlier one.
    """
    return [o for o in overlays(root) if o.applies_to(data_format)]


def resolve(rel_path: Path | str, data_format: int, root: Path = ROOT) -> Path | None:
    """Return the file Minecraft would load for rel_path at data_format."""
    rel_path = Path(rel_path)
    for overlay in reversed(active_overlays(data_format, root)):
        candidate = root / overlay.directory / rel_path
        if candidate.is_file():
            return candidate
    base = root / rel_path
    return base if base.is_file() else None


def function_path(name: str) -> Path:
    return FUNCTION_DIR / f"{name}.mcfunction"


def base_function_names(root: Path = ROOT) -> list[str]:
    folder = root / FUNCTION_DIR
    return sorted(p.relative_to(folder).with_suffix("").as_posix() for p in folder.rglob("*.mcfunction"))


def effective_functions(data_format: int, root: Path = ROOT) -> dict[str, Path]:
    """Every minemap function at data_format, mapped to the file that wins."""
    names = set(base_function_names(root))
    for overlay in active_overlays(data_format, root):
        folder = root / overlay.directory / FUNCTION_DIR
        if folder.is_dir():
            names.update(p.relative_to(folder).with_suffix("").as_posix() for p in folder.rglob("*.mcfunction"))
    return {name: resolve(function_path(name), data_format, root) for name in sorted(names)}


def interesting_formats(root: Path = ROOT) -> list[int]:
    """Every format where the set of active overlays can change."""
    low, high = pack_format_range(root)
    points = {low, high}
    for o in overlays(root):
        for f in (o.min_format - 1, o.min_format, o.max_format, o.max_format + 1):
            if low <= f <= high:
                points.add(f)
    return sorted(points)


# ---------------------------------------------------------------------------
# .mcfunction parsing
# ---------------------------------------------------------------------------


def command_lines(path: Path) -> list[tuple[int, str]]:
    """(line number, text) for each command, skipping blanks and comments."""
    result = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            result.append((number, stripped))
    return result


def is_macro(path: Path) -> bool:
    return any(line.startswith("$") for _, line in command_lines(path))


def macro_args(path: Path) -> set[str]:
    args: set[str] = set()
    for _, line in command_lines(path):
        if line.startswith("$"):
            args.update(MACRO_ARG_RE.findall(line))
    return args


@dataclass(frozen=True)
class FunctionCall:
    caller: Path
    line: int
    namespace: str
    name: str
    rest: str  # text after the function id: "", " with storage ...", " {...}"

    @property
    def inline_args(self) -> str | None:
        rest = self.rest.strip()
        return rest if rest.startswith("{") else None

    @property
    def with_source(self) -> str | None:
        rest = self.rest.strip()
        return rest[len("with "):] if rest.startswith("with ") else None


def function_calls(path: Path) -> list[FunctionCall]:
    calls = []
    for number, line in command_lines(path):
        for match in FUNCTION_CALL_RE.finditer(line):
            calls.append(FunctionCall(path, number, match["ns"], match["name"], match["rest"]))
    return calls


def snbt_keys(compound: str) -> set[str]:
    """Keys of a flat SNBT compound such as {type:"biome",name:"Badlands"}."""
    text = compound.strip()
    if not (text.startswith("{") and text.endswith("}")):
        raise ValueError(f"not a compound: {compound!r}")
    without_strings = re.sub(r'"(?:[^"\\]|\\.)*"', '""', text[1:-1])
    return set(re.findall(r"(?:^|,)\s*([A-Za-z0-9_]+)\s*:", without_strings))


# ---------------------------------------------------------------------------
# detect_biome / detect_structure
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Detection:
    line: int
    ids: tuple[str, ...]
    article: str
    name: str
    predicate_key: str | None = None  # structures only: "condition" or "type"


def parse_detect_biome(path: Path) -> tuple[list[Detection], list[tuple[int, str]]]:
    """Return (detections, other command lines) for a detect_biome file."""
    detections, others = [], []
    for number, line in command_lines(path):
        match = DETECT_BIOME_RE.match(line)
        if match:
            detections.append(Detection(number, (match["id"],), match["article"], match["name"]))
        else:
            others.append((number, line))
    return detections, others


def parse_detect_structure(path: Path) -> tuple[list[Detection], list[tuple[int, str]]]:
    """Return (detections, other command lines) for a detect_structure file."""
    detections, others = [], []
    for number, line in command_lines(path):
        match = DETECT_STRUCTURE_RE.match(line)
        if not match:
            others.append((number, line))
            continue
        predicate = json.loads(match["predicate"])
        key = "type" if "type" in predicate else "condition" if "condition" in predicate else None
        structures = predicate.get("predicate", {}).get("structures", [])
        ids = tuple(s.removeprefix("minecraft:") for s in structures)
        detections.append(Detection(number, ids, match["article"], match["name"], key))
    return detections, others


def expected_article(name: str) -> str:
    return "an" if name[:1].lower() in "aeiou" else "a"


# ---------------------------------------------------------------------------
# Vanilla registry snapshots (tests/registries/*.json)
# ---------------------------------------------------------------------------

REGISTRY_DIR = ROOT / "tests" / "registries"


def registry_snapshots() -> list[dict]:
    snapshots = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(REGISTRY_DIR.glob("*.json"))]
    return sorted(snapshots, key=lambda s: s["data_format"])


# ---------------------------------------------------------------------------
# Storage key model (for checking `function ... with storage ...` calls)
# ---------------------------------------------------------------------------

_STORAGE_WRITE_RE = re.compile(
    r"(?:data modify storage|execute store result storage) (?P<ns>[a-z0-9_.-]+:[a-z0-9_./-]+) (?P<path>\S+)"
    r"(?: (?P<op>set|append|prepend|merge|insert)(?: \S+)? (?P<how>value|from) ?(?P<src>.*))?"
)
_STORAGE_SOURCE_RE = re.compile(r"^storage (?P<ns>[a-z0-9_.-]+:[a-z0-9_./-]+) (?P<path>\S+)")


def normalize_path(path: str) -> str:
    """entries[-1].x -> entries[].x ; entries[$(index)] -> entries[]"""
    return re.sub(r"\[[^\]]*\]", "[]", path)


def storage_keys(files: list[Path]) -> dict[tuple[str, str], set[str]]:
    """Approximate the keys each storage path can hold, from every write.

    The model is flow-insensitive: it unions every write found anywhere in
    the given files. That is enough to catch a macro argument that no code
    ever writes, which is the usual mistake.
    """
    keys: dict[tuple[str, str], set[str]] = {}
    copies: list[tuple[tuple[str, str], tuple[str, str]]] = []

    def add(target: tuple[str, str], new: set[str]) -> None:
        keys.setdefault(target, set()).update(new)

    for path in files:
        for _, line in command_lines(path):
            for match in _STORAGE_WRITE_RE.finditer(line.lstrip("$")):
                ns, target = match["ns"], normalize_path(match["path"])
                parent, _, leaf = target.rpartition(".")
                if leaf and not leaf.endswith("[]"):
                    add((ns, parent), {leaf})
                if match["how"] == "value" and match["src"].startswith("{"):
                    element = target + "[]" if match["op"] in ("append", "prepend", "insert") else target
                    add((ns, element), snbt_keys(match["src"]))
                elif match["how"] == "from":
                    source = _STORAGE_SOURCE_RE.match(match["src"])
                    if source:
                        copies.append(((ns, target), (source["ns"], normalize_path(source["path"]))))

    changed = True
    while changed:
        changed = False
        for target, source in copies:
            before = len(keys.get(target, set()))
            add(target, keys.get(source, set()))
            changed |= len(keys[target]) != before
    return keys

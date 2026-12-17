"""Static tests for the minemap datapack.

Run from the repository root:

    python3 -m unittest discover -s tests -v

They need only the Python standard library and never start Minecraft. The
vanilla id lists they compare against live in tests/registries/ and are
refreshed with tools/update_registries.py.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import build  # noqa: E402
import packlib  # noqa: E402
from packlib import ROOT  # noqa: E402

SNAPSHOTS = packlib.registry_snapshots()
TEXT_FILES = sorted(
    [ROOT / "pack.mcmeta"]
    + [
        p
        for p in ROOT.rglob("*")
        if p.suffix in (".mcfunction", ".json")
        and not any(part.startswith(".") or part in ("dist", "node_modules") for part in p.relative_to(ROOT).parts)
    ]
)
BIOME_FALLBACK = 'tellraw @s {"text":"This biome is not in the minemap list.","color":"red"}'
STRUCTURE_FALLBACK = 'tellraw @s {"text":"No structure found here. Stand inside it and try again.","color":"red"}'


def rel(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


class PackMetadataTest(unittest.TestCase):
    def test_pack_mcmeta_declares_a_format_range(self):
        low, high = packlib.pack_format_range()
        self.assertLessEqual(low, high)
        self.assertTrue(packlib.load_mcmeta()["pack"].get("description"))

    def test_overlay_ranges_are_valid_and_inside_the_pack_range(self):
        low, high = packlib.pack_format_range()
        for overlay in packlib.overlays():
            with self.subTest(overlay=overlay.directory):
                self.assertLessEqual(overlay.min_format, overlay.max_format)
                self.assertGreaterEqual(overlay.min_format, low)
                self.assertLessEqual(overlay.max_format, high)

    def test_every_overlay_folder_exists(self):
        for overlay in packlib.overlays():
            with self.subTest(overlay=overlay.directory):
                self.assertTrue((ROOT / overlay.directory / "data").is_dir())

    def test_every_overlay_like_folder_is_listed(self):
        listed = {o.directory for o in packlib.overlays()}
        for folder in ROOT.iterdir():
            if folder.is_dir() and folder.name != "data" and (folder / "data").is_dir():
                with self.subTest(folder=folder.name):
                    self.assertIn(folder.name, listed, "folder has data/ but pack.mcmeta does not list it")

    def test_overlays_only_replace_existing_functions(self):
        # A function that exists only in an overlay would vanish on other
        # versions, and any caller would break there.
        base = set(packlib.base_function_names())
        for overlay in packlib.overlays():
            folder = ROOT / overlay.directory / packlib.FUNCTION_DIR
            for path in folder.rglob("*.mcfunction"):
                name = path.relative_to(folder).with_suffix("").as_posix()
                with self.subTest(overlay=overlay.directory, function=name):
                    self.assertIn(name, base)


class FileFormatTest(unittest.TestCase):
    def test_json_files_parse(self):
        for path in TEXT_FILES:
            if path.suffix in (".json", ".mcmeta"):
                with self.subTest(file=rel(path)):
                    json.loads(path.read_text(encoding="utf-8"))

    def test_text_files_are_clean(self):
        for path in TEXT_FILES:
            with self.subTest(file=rel(path)):
                raw = path.read_bytes()
                text = raw.decode("utf-8")
                self.assertNotIn(b"\r", raw, "use LF line endings")
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "remove the UTF-8 BOM")
                self.assertTrue(text.endswith("\n"), "end the file with a newline")
                for number, line in enumerate(text.splitlines(), start=1):
                    self.assertEqual(line, line.rstrip(), f"trailing whitespace on line {number}")


class FunctionTagTest(unittest.TestCase):
    def test_load_and_tick_tags_point_to_existing_functions(self):
        for tag in ("load", "tick"):
            path = ROOT / "data" / "minecraft" / "tags" / "function" / f"{tag}.json"
            with self.subTest(tag=tag):
                values = json.loads(path.read_text(encoding="utf-8"))["values"]
                self.assertIn(f"minemap:{tag}", values)
                for value in values:
                    namespace, name = value.split(":")
                    self.assertEqual(namespace, packlib.NAMESPACE)
                    self.assertTrue((ROOT / packlib.function_path(name)).is_file(), value)


class FunctionReferenceTest(unittest.TestCase):
    """Checks that hold for every format where the overlay set changes."""

    def test_every_function_call_resolves(self):
        for data_format in packlib.interesting_formats():
            functions = packlib.effective_functions(data_format)
            for path in functions.values():
                for call in packlib.function_calls(path):
                    with self.subTest(format=data_format, caller=rel(path), line=call.line):
                        self.assertEqual(call.namespace, packlib.NAMESPACE)
                        self.assertIn(call.name, functions, f"function {call.name} does not exist")

    def test_macro_lines_are_marked(self):
        for data_format in packlib.interesting_formats():
            for path in packlib.effective_functions(data_format).values():
                for number, line in packlib.command_lines(path):
                    with self.subTest(file=rel(path), line=number):
                        if line.startswith("$"):
                            self.assertRegex(line, r"\$\(", "a $ line must use at least one $(arg)")
                        else:
                            self.assertNotIn("$(", line, "a line that uses $(arg) must start with $")

    def test_macro_calls_pass_every_argument(self):
        for data_format in packlib.interesting_formats():
            functions = packlib.effective_functions(data_format)
            keys = packlib.storage_keys(list(functions.values()))
            for path in functions.values():
                for call in packlib.function_calls(path):
                    callee = functions.get(call.name)
                    if callee is None or not packlib.is_macro(callee):
                        continue
                    needed = packlib.macro_args(callee)
                    with self.subTest(format=data_format, caller=rel(path), line=call.line, callee=call.name):
                        if call.inline_args is not None:
                            given = packlib.snbt_keys(call.inline_args)
                        elif call.with_source is not None:
                            source = call.with_source.split()
                            self.assertEqual(source[0], "storage", "only `with storage` is modelled")
                            given = keys.get((source[1], packlib.normalize_path(source[2])), set())
                        else:
                            self.fail(f"{call.name} is a macro but is called without arguments")
                        self.assertLessEqual(needed, given, f"missing macro arguments: {sorted(needed - given)}")


class PlayerTextSafetyTest(unittest.TestCase):
    """Names typed by players must never be pasted into a command.

    Players name a spot by writing it in a Book and Quill. If that text went
    through a macro, a name with quotes could break the command or inject a
    click_event that runs with the rights of whoever clicks it, such as an
    operator. So it is only copied with "set from" and shown with nbt text
    components.
    """

    PLAYER_TEXT_ENTRY = "spot_trigger"

    def reachable(self, start: str, functions: dict) -> set:
        seen, todo = set(), [start]
        while todo:
            name = todo.pop()
            if name in seen or name not in functions:
                continue
            seen.add(name)
            todo += [call.name for call in packlib.function_calls(functions[name])]
        return seen

    def test_player_text_never_reaches_a_name_macro(self):
        for data_format in packlib.interesting_formats():
            functions = packlib.effective_functions(data_format)
            reachable = self.reachable(self.PLAYER_TEXT_ENTRY, functions)
            self.assertIn("save", reachable)
            for name in sorted(reachable):
                with self.subTest(format=data_format, function=name):
                    self.assertNotIn("name", packlib.macro_args(functions[name]),
                                     "show the name with an nbt text component instead")

    def test_entry_point_and_save_are_not_macros(self):
        for name in (self.PLAYER_TEXT_ENTRY, "save"):
            with self.subTest(function=name):
                self.assertFalse(packlib.is_macro(ROOT / packlib.function_path(name)))

    def test_spot_name_comes_from_the_held_book(self):
        lines = [line for _, line in packlib.command_lines(ROOT / packlib.function_path(self.PLAYER_TEXT_ENTRY))]
        self.assertIn(
            'data modify storage minemap:tmp new.name set from entity @s '
            'SelectedItem.components."minecraft:writable_book_content".pages[0]',
            lines,
        )

    def test_no_chat_message_pastes_a_name(self):
        for data_format in packlib.interesting_formats():
            for path in packlib.effective_functions(data_format).values():
                for number, line in packlib.command_lines(path):
                    if line.startswith("$tellraw"):
                        with self.subTest(file=rel(path), line=number):
                            self.assertNotIn("$(name)", line)


class ScoreboardTest(unittest.TestCase):
    OBJECTIVE_ADD_RE = re.compile(r"^scoreboard objectives add (\S+) (\S+)")
    OBJECTIVE_TOKEN_RE = re.compile(r"(?<![\w.:])(minemap\.[a-z_]+|log_[a-z_]+)(?![\w.])")

    @classmethod
    def setUpClass(cls):
        cls.objectives = {}
        for _, line in packlib.command_lines(ROOT / packlib.function_path("load")):
            if match := cls.OBJECTIVE_ADD_RE.match(line):
                cls.objectives[match[1]] = match[2]
        cls.tick = [line for _, line in packlib.command_lines(ROOT / packlib.function_path("tick"))]

    def test_every_objective_used_is_created_in_load(self):
        for data_format in packlib.interesting_formats():
            for path in packlib.effective_functions(data_format).values():
                for number, line in packlib.command_lines(path):
                    for objective in self.OBJECTIVE_TOKEN_RE.findall(line):
                        with self.subTest(file=rel(path), line=number, objective=objective):
                            self.assertIn(objective, self.objectives, "add it in load.mcfunction")

    def test_every_trigger_is_enabled_handled_and_reset_each_tick(self):
        triggers = [name for name, criterion in self.objectives.items() if criterion == "trigger"]
        self.assertTrue(triggers)
        for trigger in triggers:
            with self.subTest(trigger=trigger):
                self.assertIn(f"scoreboard players enable @a {trigger}", self.tick)
                self.assertTrue(
                    any(line.startswith(f"execute as @a[scores={{{trigger}=1..}}]") for line in self.tick),
                    "tick must run a function for players who used the trigger",
                )
                self.assertIn(f"scoreboard players set @a[scores={{{trigger}=1..}}] {trigger} 0", self.tick)


class VersionSupportTest(unittest.TestCase):
    """Compares the detect functions with real vanilla registries.

    `execute if biome` and inline predicates are checked when the function is
    loaded. One unknown id makes Minecraft drop the whole function, so these
    tests guard against the most damaging kind of mistake.
    """

    def test_registry_snapshots_exist(self):
        self.assertTrue(SNAPSHOTS, "tests/registries/ is empty; run tools/update_registries.py")

    def test_snapshot_versions_are_supported_by_the_pack(self):
        low, high = packlib.pack_format_range()
        for snap in SNAPSHOTS:
            with self.subTest(version=snap["version"]):
                self.assertGreaterEqual(snap["data_format"], low)
                self.assertLessEqual(snap["data_format"], high)

    def test_newest_snapshot_is_the_top_of_the_supported_range(self):
        # Raising max_format without testing against that version is how
        # unknown-id breakage ships. Add a snapshot when you raise it.
        _, high = packlib.pack_format_range()
        self.assertEqual(max(s["data_format"] for s in SNAPSHOTS), high)

    def test_detect_biome_matches_each_version(self):
        for snap in SNAPSHOTS:
            path = packlib.resolve(packlib.function_path("detect_biome"), snap["data_format"])
            detections, others = packlib.parse_detect_biome(path)
            ids = [i for d in detections for i in d.ids]
            registry = set(snap["biomes"])
            with self.subTest(version=snap["version"], file=rel(path)):
                self.assertEqual(sorted(set(ids) - registry), [], "ids that do not exist in this version")
                self.assertEqual(sorted(registry - set(ids)), [], "vanilla biomes with no detection line")
                self.assertEqual(len(ids), len(set(ids)), "duplicate biome ids")
                self.assertEqual(ids, sorted(ids), "keep lines sorted by biome id")
                self.assertEqual([line for _, line in others], [BIOME_FALLBACK], "unexpected lines")
                self.assertGreater(others[0][0], detections[-1].line, "the fallback must be last")

    def test_detect_structure_matches_each_version(self):
        for snap in SNAPSHOTS:
            path = packlib.resolve(packlib.function_path("detect_structure"), snap["data_format"])
            detections, others = packlib.parse_detect_structure(path)
            ids = [i for d in detections for i in d.ids]
            registry = set(snap["structures"])
            with self.subTest(version=snap["version"], file=rel(path)):
                self.assertEqual(sorted(set(ids) - registry), [], "ids that do not exist in this version")
                self.assertEqual(sorted(registry - set(ids)), [], "vanilla structures with no detection line")
                self.assertEqual(len(ids), len(set(ids)), "duplicate structure ids")
                self.assertEqual({d.predicate_key for d in detections}, {snap["predicate_key"]},
                                 f"predicates must use the {snap['predicate_key']!r} key in this version")
                names = [d.name for d in detections]
                self.assertEqual(names, sorted(names), "keep lines sorted by display name")
                self.assertEqual([line for _, line in others], [STRUCTURE_FALLBACK], "unexpected lines")
                self.assertGreater(others[0][0], detections[-1].line, "the fallback must be last")

    def test_display_names_and_articles(self):
        files = {packlib.resolve(packlib.function_path(f), s["data_format"])
                 for s in SNAPSHOTS for f in ("detect_biome", "detect_structure")}
        for path in sorted(files):
            parse = packlib.parse_detect_biome if "biome" in path.name else packlib.parse_detect_structure
            names = set()
            for detection in parse(path)[0]:
                with self.subTest(file=rel(path), name=detection.name):
                    self.assertEqual(detection.article, packlib.expected_article(detection.name))
                    self.assertRegex(detection.name, r"^[A-Z][A-Za-z]*( [A-Z][A-Za-z]*)*$", "use Title Case")
                    self.assertNotIn(detection.name, names, "two lines share a display name")
                    names.add(detection.name)


class BuildTest(unittest.TestCase):
    def test_zip_contains_only_the_datapack(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "minemap.zip"
            build.build(out)
            with zipfile.ZipFile(out) as archive:
                names = archive.namelist()
                self.assertIn("pack.mcmeta", names)
                self.assertIn("data/minecraft/tags/function/load.json", names)
                for overlay in packlib.overlays():
                    self.assertTrue(any(n.startswith(overlay.directory + "/data/") for n in names), overlay)
                for name in names:
                    with self.subTest(name=name):
                        top = name.split("/")[0]
                        allowed = {"data", *build.TOP_LEVEL_FILES, *(o.directory for o in packlib.overlays())}
                        self.assertIn(top, allowed)

    def test_build_is_reproducible(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a.zip", Path(tmp) / "b.zip"
            build.build(first)
            build.build(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())


if __name__ == "__main__":
    unittest.main()

# Notes for AI coding agents

minemap is a vanilla Minecraft Java datapack: `.mcfunction` command files plus JSON. There is no compiler and no runtime you can start here. Your safety net is the static test suite.

## Commands

```sh
python3 -m unittest discover -s tests -v                 # run after every change; must pass
python3 tools/build.py                                   # build dist/minemap.zip
python3 tools/update_registries.py <minecraft version>   # add or refresh tests/registries/<version>.json
```

Python 3.10+, standard library only. Do not add third-party dependencies.

## Read before changing things

- [docs/architecture.md](docs/architecture.md): call graph, storage layout, scoreboards, overlays, known issues.
- [CONTRIBUTING.md](CONTRIBUTING.md): step-by-step recipes, including supporting a new Minecraft version.

## Rules that are easy to break

- **Unknown ids are fatal.** One biome or structure id that does not exist in a version makes Minecraft drop the whole `detect_*` function for that version. Never add an id to a file that a version without it loads. Use an overlay instead, and let `tests/registries/` and the tests decide. Do not invent registry contents; generate them with `tools/update_registries.py`.
- **Overlay order matters.** Later entries in `pack.mcmeta` `overlays.entries` override earlier ones when their format ranges overlap (format 129 today). Overlays may only replace functions that exist in the base `data/` folder.
- **Predicate syntax changed in 26.3** (format 121): `"condition":` before, `"type":` from then on.
- **Macros.** A line that uses `$(arg)` must start with `$`, and every argument must be supplied by the caller (inline `{...}` or `with storage ...`). The tests check this, but only as a union of all writes, not per call path.
- **Saved data is forever.** Worlds already contain `minemap:log entries`. Keep reading old shapes (entries without `pos`), and do not renumber entries: an entry's id is its position in the list.
- **Player text is hostile.** Spot names come from the first page of a Book and Quill. Never pass them through a macro and never write `$(name)` in a `tellraw`. Copy them with `set from`, and show them with `{"storage":"minemap:tmp","nbt":"row.name"}`. `save` and `spot_trigger` must stay non-macro.
- **`save` needs a real player** as `@s`, because it reads the player-only `Dimension` tag.
- **New scoreboard objectives** go in `load.mcfunction`. New triggers also need the enable, dispatch and reset lines in `tick.mcfunction`.
- **Detect files keep their exact line format and order**: biomes by id, structures by display name, the fallback `tellraw` last, "a"/"an" matching the name.
- Keep LF endings, a final newline and no trailing whitespace.

## When you finish

- Run the tests and paste the result in your summary.
- Say plainly that you could not test in game, and list which steps from [docs/testing.md](docs/testing.md) a human should run.
- Update the README for player-visible changes and `docs/architecture.md` for structural ones.

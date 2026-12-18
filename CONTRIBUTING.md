# Contributing to minemap

Thanks for helping. This guide gets you from a fresh clone to a pull request. Read [docs/architecture.md](docs/architecture.md) first if you want to understand how the functions fit together.

## What you need

- **Python 3.10 or newer** for the tests and tools. No packages to install: everything uses the standard library.
- **Minecraft Java Edition** 1.21.9 or newer, to try your change in game.
- Any text editor. A datapack language extension such as Spyglass (Data-pack Helper Plus in VS Code) highlights commands and catches many errors as you type.

## Quick start

```sh
git clone https://github.com/Eric-Mendes/minemap.git
cd minemap
python3 -m unittest discover -s tests -v   # run the tests
python3 tools/build.py                     # build dist/minemap.zip
```

To try the pack in game, link the repository straight into a test world so you only need `/reload` after each edit:

```sh
# Linux / macOS
ln -s "$PWD" ~/.minecraft/saves/<test world>/datapacks/minemap
```

```bat
:: Windows (Command Prompt, run as administrator)
mklink /D "%APPDATA%\.minecraft\saves\<test world>\datapacks\minemap" "%CD%"
```

Minecraft refuses symlinked packs unless their target is allowed. Add a line such as `[prefix]/home/you/minemap` to `allowed_symlinks.txt` in the game directory (`.minecraft/`), creating the file if needed. If you would rather not use links, copy the folder or the built zip into `datapacks/` after each change.

## The tests

`tests/test_pack.py` reads the pack as text and checks it without starting Minecraft. CI runs it on every pull request, and it takes under a second. It checks that:

- `pack.mcmeta` and every JSON file parse, and every overlay folder is listed and inside the supported format range.
- Every `function minemap:...` call points to a function that exists, at every format where the set of overlays changes.
- Lines that use `$(arg)` start with `$`, and the reverse.
- Every macro call passes every argument the macro uses, for both inline `{...}` arguments and `with storage ...`.
- Every scoreboard objective used anywhere is created in `load`, and every trigger is enabled, handled and reset in `tick`.
- Spot names typed by players never reach a macro, and no chat message pastes `$(name)`.
- **For each Minecraft version in `tests/registries/`**, the `detect_biome` and `detect_structure` that version loads:
  - name only ids that exist in it (one unknown id makes Minecraft drop the whole function),
  - cover every vanilla biome and structure,
  - use the right predicate key (`"condition"` before 26.3, `"type"` from 26.3 on),
  - stay sorted and use the right article ("a" or "an").
- Files use LF line endings, end with a newline and have no trailing whitespace.
- `tools/build.py` produces a clean zip, byte for byte the same each time.

The tests cannot check that a command does what you meant. When you change behaviour, also follow the [in-game checklist](docs/testing.md).

## Common changes

### Support a new Minecraft version

1. Fetch the new version's registries:
   ```sh
   python3 tools/update_registries.py 26.5
   ```
   This downloads the official server jar from Mojang and reads it like a zip file. It never runs it. It writes `tests/registries/26.5.json` with the version's data pack format and every biome and structure id.
2. Raise `max_format` in `pack.mcmeta` to the new format number that the script printed.
3. Run the tests. They list every biome or structure that is missing, and any id that no longer exists.
4. If nothing is missing and nothing was removed, you are done. Otherwise:
   - Create an overlay folder named after the version, such as `v26_5/data/minemap/function/`.
   - Copy in the newest `detect_biome.mcfunction` and/or `detect_structure.mcfunction`, and make your changes there.
   - Add the overlay to the end of `overlays.entries` in `pack.mcmeta`, with the new format as `min_format`.
   - Lower the previous overlay's `max_format` if it should stop applying at the new format.
5. Add a row to the version table in the README.
6. Load a world in the new version and check `logs/latest.log` (or the game output) for `Failed to load function minemap:...`.

### Add or rename a biome or structure line

Edit the detect files that the change applies to: the base file and/or the overlay copies. Keep the line format exactly as it is:

```mcfunction
execute if biome ~ ~ ~ minecraft:<id> run return run function minemap:add {type:"biome",article:"a",name:"<Display Name>"}
```

Biome lines are sorted by id and structure lines by display name. The fallback `tellraw` line stays last. The tests enforce all of this.

### Change behaviour (listing, teleporting, storage)

- Read the relevant section of [docs/architecture.md](docs/architecture.md) first.
- If you change what is stored in `minemap:log entries`, keep old entries working. Worlds already contain them; see how `tp` handles entries without `pos`.
- Text that players type, such as spot names, must never pass through a macro or be pasted into JSON text. Copy it with `data modify ... set from` and show it with an `nbt` text component. [docs/architecture.md](docs/architecture.md#named-spots-and-player-text) explains why, and the tests enforce it.
- New scoreboard objectives must be created in `load.mcfunction` under the `minemap.` prefix. New triggers need the same three lines in `tick.mcfunction` as the existing ones.
- Update the README if players or operators will notice the change, and `docs/architecture.md` if contributors need to know about it.

## Style

- One command per line. Start a function with a `#` comment saying what it does and who calls it.
- Function and objective names are `snake_case`. Internal objectives start with `minemap.`. Trigger objectives start with `log_` because players type them.
- Use `return run` to stop early instead of nesting conditions.
- Text shown to players is plain English with no trailing full stop in buttons.
- Python follows PEP 8 and uses only the standard library.

## Pull requests

1. Fork the repository and branch from `main`.
2. Make the change, with a test where one makes sense.
3. Run `python3 -m unittest discover -s tests` and try the change in game.
4. Open the pull request and fill in the template.

Keep each pull request to one topic. A version update and a behaviour fix are easier to review separately.

## Releases (maintainers)

The Release workflow runs the tests, builds `minemap-<tag>.zip` and attaches it to the GitHub release for the tag. Either way of releasing works:

- **Push a tag.** The workflow creates the release with generated notes.
  ```sh
  git tag v1.2.0
  git push origin v1.2.0
  ```
- **Publish a release in the GitHub web interface** with a new `v*` tag. The workflow adds the zip to it a minute later.

If a release ends up without its zip, run the workflow by hand: **Actions → Release → Run workflow**, and enter the tag. You can also run `gh workflow run release.yml -f tag=v1.2.0`. This rebuilds from that tag and replaces any zip already attached.

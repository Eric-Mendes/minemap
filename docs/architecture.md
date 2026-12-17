# How minemap works

This page is for contributors. It explains the moving parts of the datapack, the data it stores and the reasons behind a few non-obvious choices. If you only want to use the pack, read the [README](../README.md).

## Repository layout

```
pack.mcmeta                          pack metadata: supported formats and overlays
data/minecraft/tags/function/        load.json and tick.json, the two entry points
data/minemap/function/               every function (the "base" files)
v26_2/ v26_3/ v26_4/                 version overlays: replacement detect_* files
tests/test_pack.py                   static test suite (Python standard library only)
tests/registries/<version>.json      vanilla biome and structure ids per version
tools/packlib.py                     shared parsing helpers for tests and tools
tools/build.py                       builds dist/minemap.zip
tools/update_registries.py           refreshes tests/registries/ from Mojang's server jars
```

## Entry points

Minecraft runs `#minecraft:load` on world load and on `/reload`, and `#minecraft:tick` every game tick (20 times a second).

**`load`** creates the scoreboard objectives and one setting. It is safe to run any number of times: `scoreboard objectives add` does nothing when the objective exists, and the teleport setting is only set when it has no value yet.

**`tick`** does three things for every online player:

1. Re-enables the five trigger objectives. A `/trigger` command disables its objective after one use, so this re-arms it.
2. Runs the matching function for each player whose trigger score is 1 or more.
3. Resets those trigger scores to 0.

## Call graph

```
tick
├─ spot_trigger      (as and at the player)  ──────────┐
├─ detect_biome      (as and at the player)  ─┐        │
├─ detect_structure  (as and at the player)  ─┴─ add ──┴─ save ─┬─ new_id         (first time only)
│                                                               ├─ announce_spot  (type "spot")
│                                                               └─ announce       (biomes, structures)
├─ list              (as the player)
│   ├─ list_row  (recursive, at most 10 levels deep)
│   │   ├─ load_row ── load_index   (with storage minemap:tmp args)
│   │   └─ list_print               (with storage minemap:tmp row)
│   └─ list_next                    (with storage minemap:tmp next)
└─ tp_trigger        (as and at the player)
    └─ tp                           (with storage minemap:tmp args)
        ├─ load_row ── load_index
        └─ tp_go                    (with storage minemap:tmp row)

Run by operators with /function:
  biome {name}     ─┐
  structure {name} ─┤
  spot {name}      ─┴─ add
  tp {id}
  teleport_on, teleport_off
```

## Functions

| Function | Macro args | What it does |
|---|---|---|
| `load` | | Creates objectives, sets `#10` and the default for `#tp_everyone`. |
| `tick` | | Re-enables triggers, dispatches, resets. |
| `detect_biome` | | One `execute if biome` line per vanilla biome. The first match calls `add` with `return run`, which stops the function. A red message goes to the player when nothing matches. |
| `detect_structure` | | The same idea, with a `location_check` predicate per structure. Some lines group several ids, for example the seven Ruined Portal variants. |
| `spot_trigger` | | Copies page 1 of the player's held Book and Quill into `minemap:tmp new.name`, cut to 50 characters, then calls `save`. Refuses anything else, and empty pages. |
| `add` | `type`, `article`, `name` | Writes its arguments to `minemap:tmp new` and calls `save`. Only for names written in the pack or typed by operators. |
| `save` | | Gives the player an id if needed, appends `minemap:tmp new` to the log at the player's position and announces it. Needs a real player as `@s`, because it reads the `Dimension` tag that only players have. Deliberately not a macro. |
| `new_id` | | Hands out the next player number from `#last minemap.id`. |
| `announce` | `article`, `type`, `x`, `y`, `z`, `id`, `dimension` | `tellraw @a` "found a ... biome/structure", with a **[Teleport]** button. |
| `announce_spot` | `x`, `y`, `z`, `id`, `dimension` | `tellraw @a` "saved ...", with a **[Teleport]** button. |
| `biome`, `structure`, `spot` | `name` | Operator wrappers around `add` with a custom name. |
| `list` | | Shows page `log_list` of the log, newest first. |
| `list_row` | | Prints entry `#n`, then counts `#n` and `#left` down and calls itself again. |
| `list_print` | `id`, `dimension`, `type`, `x`, `y`, `z` | One row of the list. |
| `list_next` | `page` | The **[Older entries]** link. |
| `load_row` | | Copies entry `#n` into `minemap:tmp row` and sets `row.id`. |
| `load_index` | `index` | `data modify ... set from storage minemap:log entries[$(index)]`. |
| `tp_trigger` | | Checks `#tp_everyone`, then calls `tp` with the player's `log_tp` score. |
| `tp` | `id` | Checks bounds, loads the entry, picks precise or whole coordinates, calls `tp_go`. |
| `tp_go` | `dimension`, `tx`, `ty`, `tz`, `id`, `type` | Slow Falling, then the teleport, then a confirmation message. |
| `teleport_on`, `teleport_off` | | Set `#tp_everyone` to 1 or 0. |

## Data model

### Log storage: `minemap:log`

```
entries: [
  {
    type: "spot" | "biome" | "structure",
    name: "Cherry Grove",                // for spots, whatever the player typed
    x: 120, y: 72, z: -340,              // whole block coordinates (ints)
    pos: [120.5d, 72.0d, -339.7d],       // exact position (doubles)
    dimension: "minecraft:overworld",
    player: 3                            // the finder's minemap.id score
  },
  ...
]
```

- Entries are appended in the order they are logged and are never removed. Entry `#N` is `entries[N-1]`. No id is stored: the position in the list is the id.
- Entries written by the first version of minemap have no `pos`. `tp` falls back to `x`, `y` and `z` for them.
- `player` is a number rather than a name, because names can change. The `new_id` comment mentions an external "exporter" that maps these numbers back to names. That tool is not part of this repository.

### Scratch storage: `minemap:tmp`

Functions use it to pass macro arguments. Nothing in it needs to survive between ticks.

| Path | Written by | Read by |
|---|---|---|
| `new` | `add`, `spot_trigger` | `save` |
| `row` | `save`, `load_row`, `tp` | `announce`, `announce_spot`, `list_print`, `tp_go` |
| `args.index` | `load_row` | `load_index` |
| `args.id` | `tp_trigger` | `tp` |
| `next.page` | `list` | `list_next` |

### Scoreboards

| Objective | Criterion | Holders |
|---|---|---|
| `log_spot`, `log_biome`, `log_structure`, `log_list`, `log_tp` | `trigger` | Players. For `log_list` the value is the page; for `log_tp` it is the entry id. |
| `minemap.id` | `dummy` | Players (their number) and `#last` (the counter). |
| `minemap.config` | `dummy` | `#10` (the constant 10, for page maths) and `#tp_everyone` (0 or 1). |
| `minemap.tmp` | `dummy` | Fake players `#total`, `#skip`, `#n`, `#left`, `#index`, `#len`. |
| `minemap.x`, `minemap.y`, `minemap.z` | `dummy` | Players, briefly, inside `save`. |

Every `minemap.tmp` value and the `minemap:tmp` storage are shared by all players. That is safe because Minecraft runs `execute as @a run function ...` one player at a time, to completion. Do not introduce `schedule` calls that rely on them.

## Named spots and player text

`/trigger` only carries numbers, so a player writes the spot's name on the first page of a Book and Quill. `spot_trigger` reads it from `SelectedItem.components."minecraft:writable_book_content".pages[0]`. A page is stored either as a plain string or as `{raw:"...",filtered:"..."}`, when a chat filter is active. In the second case `raw` is used. Empty pages and anything else are refused, and the name is cut to 50 characters with `set string`.

A Book and Quill is used instead of an item renamed in an anvil, so that minemap never treats the names players give their tools or pets as spot names.

That name is text a player controls, so it is handled with two rules:

1. **It never passes through a macro.** It is copied with `data modify ... set from` into `minemap:tmp new` and then into the log. If it were pasted into a command with `$(name)`, a `"` could break the command or change what it does.
2. **It is shown with an `nbt` text component**, `{"storage":"minemap:tmp","nbt":"row.name"}`, and never pasted into JSON. Otherwise a crafted name could add a hidden `click_event` to a chat message, and that event would run with the rights of whoever clicked it, operators included.

`PlayerTextSafetyTest` in `tests/test_pack.py` enforces both. Biome and structure names follow the same display path, so there is only one way names reach chat.

## Version overlays

`execute if biome ~ ~ ~ minecraft:<id>` and the structure ids inside inline predicates are checked when Minecraft **loads** the function. If a single id does not exist in that version, Minecraft logs an error and drops the whole function. `/trigger log_biome` would then do nothing at all.

So each Minecraft version needs a `detect_biome` and a `detect_structure` that name only ids that exist in it. Overlays provide these. `pack.mcmeta` lists them with the formats they apply to:

| Overlay | Formats | Replaces |
|---|---|---|
| (base) | 88 – 129 | everything |
| `v26_2` | 107 – 120 | `detect_biome` (adds `sulfur_caves`) |
| `v26_3` | 121 – 129 | `detect_biome` (adds `dappled_forest`), `detect_structure` (adds 18 `abandoned_camp_*` ids; predicates use `"type"`) |
| `v26_4` | 129 | `detect_biome` (adds `ice_caves`) |

At format 129 both `v26_3` and `v26_4` are active. Minecraft stacks active overlays in the order `pack.mcmeta` lists them, so the later `v26_4/detect_biome` wins, and `detect_structure` still comes from `v26_3`. `tools/packlib.py` models the same rule in `resolve()`, and the tests check the result against each version.

Starting with 26.3 (format 121), predicates name their type with `"type"` instead of `"condition"`. That is why `v26_3/detect_structure` exists even apart from the new abandoned camps.

## Known issues

These are current behaviours, not decisions to defend. Fixes are welcome; please add a test with each one where you can.

1. **Article in operator commands.** `biome` and `structure` always pass `article:"a"`.
2. **Quotes in operator names.** The operator commands `biome`, `structure` and `spot` paste `name` into SNBT inside `add`, so a `"` or `\` breaks the command. Names written in a Book and Quill are not affected; see [Named spots and player text](#named-spots-and-player-text).
3. **Negative trigger values.** `tick` only resets scores of 1 or more. After `/trigger log_list set -3` the score stays at -3, so a later `/trigger log_list add 5` opens page 2.
4. **Bare `/trigger log_tp`.** This adds 1 to the score, which means "teleport to #1".
5. **`teleport_off` and operators.** It blocks `/trigger log_tp` for operators too, though the message says teleporting is "limited to operators". Operators must use `/function minemap:tp`.
6. **No limits.** Nothing prevents duplicates or rate-limits logging. Every log is broadcast to all players.
7. **Renamed players** get a new `minemap.id`, because scoreboards are keyed by name.
8. **Missing dimensions.** If an entry's dimension no longer exists (a removed custom-dimension datapack), the macro line in `tp_go` fails and nothing happens.
9. **Legacy entries** teleport to the block corner (`x.0`, `z.0`) rather than the centre.
10. **Overlapping structures.** The first matching line wins, for example Desert Pyramid over Desert Village. Standing in a village street, outside any piece, finds nothing.
11. **Console messages.** `teleport_on` and `teleport_off` use `tellraw @s`, so from the server console the confirmation goes nowhere.

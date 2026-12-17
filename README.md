# minemap

A Minecraft Java Edition datapack that keeps a shared log of places: spots players name themselves, like "Home" or "Cool Cave", and the biomes and structures they find. Anyone can teleport back to them.

Stand somewhere worth remembering and run one command. minemap saves where you are, under the name you chose or the biome or structure it detects, and tells the whole server. Anyone can open the log later and click **[Teleport]** to go back.

```
Player Steve saved Home at 120;72;-340 [Teleport]
Player Alex found a Cherry Grove biome at 512;80;-96 [Teleport]
```

It runs on vanilla, needs no mods, and every player command works without operator rights.

## Supported versions

The pack declares data pack formats **88 to 129**, which is Minecraft **1.21.9 through 26.4.x**.

| Data pack format | What changes | Ids checked against |
|---|---|---|
| 88 – 106 | base biome and structure lists | 1.21.9, 1.21.11, 26.1.2 |
| 107 – 120 | adds Sulfur Caves | 26.2 |
| 121 – 128 | adds Dappled Forest and Abandoned Camp, new predicate syntax | 26.3 |
| 129 | adds Ice Caves | 26.4.1 |

For every version in the last column, the test suite checks the detection lists against the game's own biome and structure registries. Each version gets its own detection files through [overlays](docs/architecture.md#version-overlays).

## Install

1. Download `minemap-<version>.zip` from the [latest release](https://github.com/Eric-Mendes/minemap/releases/latest).
2. Put the zip, without unzipping it, into the world's `datapacks` folder:
   - Single player: `.minecraft/saves/<world>/datapacks/`. For a new world, you can also use **Data Packs** on the Create New World screen and drag the zip into the window.
   - Server: `<server>/world/datapacks/`.
3. Run `/reload` in game, or restart the server.
4. Run `/datapack list` to check that it worked. `file/minemap…` should be listed as enabled.

You can also make the zip yourself from a clone of this repository with `python3 tools/build.py`. The file appears at `dist/minemap.zip`.

## Use

### Players

Anyone can type these. `/trigger` needs no cheats or operator rights.

| Command | What it does |
|---|---|
| `/trigger log_spot` | Saves where you are standing, under the name written in the Book and Quill in your main hand. See [Saving a named spot](#saving-a-named-spot). |
| `/trigger log_biome` | Logs the biome you are standing in. |
| `/trigger log_structure` | Logs the structure you are standing inside. You must be inside one of its pieces, not just near it. |
| `/trigger log_list` | Shows the 10 newest entries. Click **[Older entries]** for the next page. |
| `/trigger log_list set <page>` | Jumps to a page of the log. |
| `/trigger log_tp set <id>` | Teleports you to entry `#id`. The **[Teleport]** buttons in chat do the same. |

#### Saving a named spot

`/trigger` only accepts numbers, so minemap reads the name from a Book and Quill instead:

1. Open a Book and Quill and write the name, for example `Cool Cave`, on the first page. Do not sign it.
2. Hold the book in your main hand and stand where you want the spot.
3. Run `/trigger log_spot`.

The whole first page becomes the name, cut to 50 characters, so keep it to a short line. The book is not used up: rewrite the page to save the next spot. The spot shows in the log as `#12 Home (spot) at x;y;z`.

When you teleport you get 10 seconds of Slow Falling, in case the spot was logged in mid-air. Teleporting works across dimensions.

### Operators

| Command | What it does |
|---|---|
| `/function minemap:teleport_off` | Stops players from teleporting with `/trigger log_tp` and the chat buttons. |
| `/function minemap:teleport_on` | Lets everyone teleport again (the default). |
| `/function minemap:tp {id:5}` | Teleports you to entry `#5`, even when teleporting is off. |
| `/function minemap:spot {name:"Home"}` | Saves a named spot at your position, without needing an item. |
| `/function minemap:biome {name:"Spruce Forest"}` | Logs a biome with a custom name at your position. |
| `/function minemap:structure {name:"Village"}` | Logs a structure with a custom name at your position. |

The teleport setting is kept when you run `/reload` or restart the server.

## How the data is stored

Every entry lives in the world's command storage at `minemap:log entries`, in the order it was logged. Entry `#1` is the first one. Each entry holds the type (`spot`, `biome` or `structure`), the name, the dimension, the exact position and a number for the player who found it. You can inspect it with:

```
/data get storage minemap:log entries
```

Removing the datapack does not delete the log. Adding it back later brings the entries back.

## Known limitations

- The log is shared. Every player sees every entry, including other players' named spots, and, unless teleporting is turned off, can teleport to it.
- There is no in-game way to delete or rename an entry, and nothing stops the same place from being logged twice.
- The operator `biome` and `structure` commands always write "a", so you get "a Ancient City". Names typed into the operator `/function` commands must not contain `"` or `\`. Names that players write in a Book and Quill are safe: they are shown as plain text, whatever they contain.
- `/trigger log_tp` with no `set <id>` teleports you to entry `#1`.
- `teleport_off` also blocks the chat buttons for operators. Operators can still use `/function minemap:tp`.

[docs/architecture.md](docs/architecture.md#known-issues) has the full list, with details.

## Contributing

Bug reports, new-version updates and fixes are all welcome. [CONTRIBUTING.md](CONTRIBUTING.md) covers how the pack is laid out, how to run the tests, and step-by-step guides for common changes such as supporting a new Minecraft version.

## License

[MIT](LICENSE)

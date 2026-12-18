# Testing in game

The automated tests in `tests/` check the pack's structure. They cannot check that a command actually does what you meant. Before opening a pull request that changes behaviour, go through the parts of this checklist that your change touches. Each step lists what to type and what you should see.

## Setup

1. Create a creative world with cheats on, in the newest version the pack supports. If your change is version-specific, also use the oldest one.
2. Install the pack (see [CONTRIBUTING.md](../CONTRIBUTING.md#quick-start)) and run `/reload`.
3. Start from an empty log:
   ```
   /data remove storage minemap:log entries
   /scoreboard players reset #last minemap.id
   /function minemap:teleport_on
   ```
4. Check that the pack loaded cleanly:
   - On a server, `logs/latest.log` must not contain `Failed to load function minemap:`.
   - In single player, the same lines appear in the launcher's game output.

   A detect function with an unknown id fails silently in game, so this check matters.

## Checklist

### Logging

| Do | Expect |
|---|---|
| `/trigger log_biome` in any overworld biome | Everyone sees `Player <you> found a <Biome> biome at x;y;z [Teleport]`. |
| `/trigger log_biome` in the Nether and the End | The same, with the right biome. |
| `/place structure minecraft:igloo`, walk inside, `/trigger log_structure` | `... found an Igloo structure ...` |
| `/trigger log_structure` in open terrain | Red `No structure found here...`, nothing stored. |
| `/data get storage minemap:log entries[-1]` | `type`, `name`, `x`, `y`, `z`, `pos` (3 doubles), `dimension`, `player`. |
| `/scoreboard players get @s minemap.id` | 1 for the first player. It does not change on later logs. |

### Named spots

| Do | Expect |
|---|---|
| `/give @s writable_book`, write `Home` on page 1 (do not sign), hold it, `/trigger log_spot` | Everyone sees `Player <you> saved Home at x;y;z [Teleport]`. The book stays in your hand. |
| `/trigger log_spot` again in another place | A second `Home` entry with a new id. |
| Hold a Name Tag or sword renamed in an anvil, `/trigger log_spot` | Red `Write the spot's name on the first page...`, nothing stored. |
| Hold a Book and Quill with an empty first page, `/trigger log_spot` | Red `The first page is empty...`, nothing stored. |
| Write more than 50 characters on page 1 and save | The name is cut to its first 50 characters. |
| `/trigger log_spot` with an empty hand, or a signed Written Book | Red `Write the spot's name on the first page...`, nothing stored. |
| `/data get storage minemap:log entries[-1]` | `type:"spot"`, `name:"Home"` (a plain string, not a compound). |
| Write `Cool Cave "test" \ {` on page 1 and save it | Saved and shown exactly as typed, in the announcement, the list and the teleport message. |
| Write `"},{"text":"X","color":"red","click_event":{"action":"run_command","command":"/kill @s"}}` on page 1, save it, then click the name in chat | The first 50 characters are shown exactly as typed, not as a red X, and clicking does nothing. Also try a shorter attempt that fits in 50 characters: `"},{"text":"X","color":"red`. |
| `/function minemap:spot {name:"Base"}` | `Player <you> saved Base at ...` |
| `/trigger log_list` | Spots show as `#id Home (spot) at x;y;z`, with the same **[Teleport]** button. |

### Listing

Log 11 or more entries first; `/trigger log_biome` repeated is fine.

| Do | Expect |
|---|---|
| `/trigger log_list` | Gold header `page 1`, the 10 newest entries newest first, then `[Older entries]`. |
| Click `[Older entries]` | Page 2 with the remaining entries and no further link. |
| `/trigger log_list set 99` | Red `That page does not exist.` |
| Empty log, then `/trigger log_list` | Red `Nothing has been logged yet.` |

### Teleporting

| Do | Expect |
|---|---|
| Click `[Teleport]` on a list row | You arrive at the exact spot, with Slow Falling, and see `Teleported to #id ...`. |
| Log in the Nether, go to the overworld, click its `[Teleport]` | You arrive in the Nether. |
| `/trigger log_tp set 0` and `/trigger log_tp set 999` | Red `That entry does not exist.`, no teleport. |
| `/function minemap:teleport_off`, then `/trigger log_tp set 1` | Red `Teleporting is limited to operators...`. |
| `/function minemap:tp {id:1}` while teleporting is off | Teleport works. |
| `/reload` | `#tp_everyone` keeps its value: `/scoreboard players get #tp_everyone minemap.config`. |

### Triggers reset

| Do | Expect |
|---|---|
| Use any trigger, then `/scoreboard players get @s log_list` (or the trigger you used) | 0 one tick later. |
| Use the same trigger twice in a row | Works both times. |

### Old saves

If your change touches `minemap:log entries`, make sure older entries still work:

```
/data modify storage minemap:log entries append value {type:"biome",name:"Old Entry",x:0,y:100,z:0,player:1,dimension:"minecraft:overworld"}
```

That entry has no `pos`, like those written by the first version. It must still list and teleport.

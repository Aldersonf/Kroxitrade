# Smart search

Settings → General → **Smart search** (on by default).

When an item category is chosen in the trade site's Type Filters, the *Add Stat Filter* dropdown hides mods that
cannot roll on that item type, so every visible mod can actually return results. It only hides; it never adds
or changes anything on the page. Switching it off restores the full list immediately.

Works on the **PoE2** trade site (`/trade2`) only. The setting is stored in `localStorage` key
`ptp-hide-invalid-mods` (values `on` / `off`), so it is per browser profile and not synced.

## How it decides

The rule lives in the last IIFE of `content-scripts/trade-ui.js`. Each dropdown entry is looked up by its badge
type (explicit, implicit, augment, ...) and its wording, normalised (`+`/`(local)` removed, lower-cased,
whitespace collapsed). The chosen category (`data-ptp-tier-category` on `<html>`) is expanded to item types using
the `categoryGroups` in `data/tier-datasets/poe2.json`.

| Entry type | Source of truth | If the wording is not in the data |
|---|---|---|
| explicit, fractured, desecrated, crafted | `mods` in `data/mod-pools/poe2.json` | hidden (cannot roll on any item) |
| implicit | `imp` (implicit lines of base items per class) | shown |
| augment (runes, soul cores) | `aug` (effect labels such as "Martial Weapon", "Armour") | shown |
| pseudo ("total ...") | derived from the matching explicit mods; unknown totals stay shown | shown |
| sanctum | always hidden once a category is chosen | n/a |
| enchant, other | not filtered | shown |

Extra rules:

- **Local vs global.** If the trade list has a stat both with and without `(Local)`, weapon stats are valid in
  their local form only on weapons, defence stats in their local form only on armour pieces, shields, bucklers and
  foci. This is a heuristic, not game data.
- **Identical wording, two stats.** The trade site sometimes lists two stats with the same wording (for example
  *#% increased Critical Hit Chance*: `587431675` global, `2375316951` weapon-local). They are told apart by list
  order, and `data/tier-datasets/poe2.json` identifies the global one. Only works where the tier data knows the
  global stat.
- **No data, no filtering.** If any item type in the chosen category has no pool data (gems, hybrid flasks), the
  list is left unfiltered rather than guessing.
- **Map and monster wording.** A short wording rule (`MAPMOD`) additionally hides entries mentioning Monsters, Area,
  Map, Waystone, Atlas, Scarab, Splinter and Simulacrum when a weapon, armour, accessory or jewel category is
  chosen. It is a heuristic and is the first thing to extend if map mods slip through.

## Data: `data/mod-pools/poe2.json`

Generated, not hand-edited. Source: [poe2db.tw](https://poe2db.tw/) (content under CC BY-NC-SA 3.0; keep the
attribution and the non-commercial licence in mind before redistributing).

```
{ "source": "...",
  "mods": { "<pattern>": "<space-separated item types>" },   // normal + desecrated mods per item class page
  "aug":  { "<pattern>": "<item types>" },                   // rune / soul core effects, from the Runes page
  "imp":  { "<pattern>": "<item types>" } }                  // base item implicit lines per item class page
```

A pattern is the mod wording with every number or range replaced by `#`, e.g. `#% to cold resistance`.
The file is listed under `web_accessible_resources` in `manifest.json` so the content script can fetch it.

### Rebuilding

The game changes, so the file is a snapshot. To refresh it:

1. Save the poe2db pages into one empty folder, named exactly as `tools/build-mod-pools.py` expects:
   class pages as `t_<Page>.html` (`Bows`, `Crossbows`, `Wands`, ... plus `Quarterstaves` as `q.html`),
   armour pages and jewel pages as `u_<Page>.html` (`Helmets_str`, `Body_Armours_str_dex_int`, `Tower_Shields`,
   `Life_Flasks`, `Charms`, `Ruby`, ...), `t_Jewels.html`, and `x_Runes.html`. The full list of pages is on
   <https://poe2db.tw/us/Modifiers>. Fetch politely (about one request per second).
2. `python -I tools/build-mod-pools.py <folder> data/mod-pools/poe2.json`
3. `node tools/test-mod-filter.js`

## Tests

`node tools/test-mod-filter.js` (from the repo root) loads the real filter code against a mock page and, for every
item category the extension knows, feeds in every mod in the pool and checks that exactly the mods that can roll on
that category are shown. Categories without pool data must stay unfiltered. It does **not** cover the local/global
rule, pseudo stats, implicits, augments or duplicate-wording stats, because those depend on the live trade list.

### Manual checks (in Chrome, after reloading the extension and the trade tab)

| Category | Search for | Expect |
|---|---|---|
| none | `resist` | everything shows |
| Quarterstaff | `resist` | only "Hits with this weapon Penetrate ... Resistance" |
| Quarterstaff | `attack speed` | only the `(Local)` Attack Speed |
| Dagger | `critical hit chance` | only the weapon-local "increased Critical Hit Chance"; no global one |
| Dagger | `movement speed` | no explicit, pseudo, implicit or boots-rune Movement Speed |
| Dagger | `total` | no total resistance / life / attribute entries |
| Ring | `resist` | Cold, Fire, Lightning, Chaos, all-elemental resistances |
| Boots | `movement speed` | shows |
| Wand | `spell skills` | "Level of all Spell Skills" shows |
| Quarterstaff then Bow, list open | `attack speed` | list changes without reloading |
| any, then Smart search off | any | everything shows |

To see what is currently hidden, run in the console:

```js
[...document.querySelectorAll(".filter-select-mutate .multiselect__element")].filter(l => l.style.display === "none").map(l => l.textContent.trim())
```

## Known gaps

- Enchant entries are not filtered; gems and hybrid flasks have no pool data.
- Unique-only mods are treated as not rollable and hidden (switch Smart search off to search them).
- Entries missing from poe2db's lists (implicit, augment, pseudo) stay visible.
- The pool is a snapshot of poe2db at build time.

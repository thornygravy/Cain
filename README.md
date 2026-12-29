<p align="center"><img src="app/static/logo-512.png" alt="Cain" height="128"></p>
<h1 align="center">Cain</h1>
<h3 align="center">Selfhosted Diablo II: Resurrected Wiki</h3>
<p align="center">Every item, rune, runeword and cube recipe, at your fingertips. Highly customizable. The definitive D2 tool. </p>
<br>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/item-dark.png">
  <img src="docs/screenshots/item-light.png" alt="The Enigma page, with its stats, runes and every base it fits" width="900">
</picture></p>
<br>

## Project Goal

Instead of having 4-5 tabs open of different websites (which you never know, might poof one day), one place, one ui, the only diablo II tool you'll ever need.

## Features

- **Three modes:** Classic, Lord of Destruction and Reign of the Warlock, that you can toggle at the top. Tells you when another version differs.
- **Settings:** the gear in the sidebar has the theme, page size and what shows on the start page.
- **Search:** Intelligent search, if you can't think of the name, type a phrase "teleporting armor" will bring up Enigma for example.
- **Runeword Awareness:** pick your runes to see only the runewords you can make. Filter by sockets, level, item and stats too.
- **No Rune Unturned** a base lists its runewords, a rune lists its recipes, a runeword lists every base it fits.
- **Class Pages:** click a class for its starting stats, three builds, breakpoints, the gear made for it and its skill trees.
- **Skill Trees:** every class laid out like in game, with a slider to see what each skill does from level 1 to 40, plus its synergies.
- **Know Your Enemy:** life, resistances and immunities for every monster and boss, in all three difficulties. Pick an immunity to see who has it.
- **Areas and Mercenaries:** level 85 areas, terror zones, who lives where, and how each mercenary grows.
- **Attack Speed Calculator:** pick a class, weapon and skill, and see how many frames you swing at and how much IAS gets you the next one. Works for shapeshifters, dual wielding and mercenaries.
- **Breakpoints:** type in your FCR, FHR and block rate to see where you stand and what the next step costs.
<br>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/find-dark.png">
  <img src="docs/screenshots/find-light.png" alt="Searching for armor that lets me teleport finds Enigma" width="900">
</picture></p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/runes-dark.png">
  <img src="docs/screenshots/runes-light.png" alt="Eight runes picked, and the ten runewords they can make" width="900">
</picture></p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/class-dark.png">
  <img src="docs/screenshots/class-light.png" alt="The Amazon page, with starting stats, three builds and breakpoints" width="900">
</picture></p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/skills-dark.png">
  <img src="docs/screenshots/skills-light.png" alt="The three Paladin skill trees" width="900">
</picture></p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/monsters-dark.png">
  <img src="docs/screenshots/monsters-light.png" alt="Cold immune monsters in Hell, with all their resistances" width="900">
</picture></p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/speed-dark.png">
  <img src="docs/screenshots/speed-light.png" alt="Attack speed for a Paladin using Zeal with a Phase Blade" width="900">
</picture></p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/phone-dark.png">
  <img src="docs/screenshots/phone-light.png" alt="Cain on a phone: the start page, a search and an item" width="760">
</picture></p>

## Docker Compose

```yaml
services:
  cain:
    image: ghcr.io/thornygravy/cain:latest
    container_name: cain
    ports:
      - 1264:1264              # change the left side if 1264 is taken
    security_opt:
      - no-new-privileges:true
    environment:
      - CAIN_DEFAULT_MODE=lod     # what a new browser starts on: classic, lod or rotw
    volumes:
      - /appdata/cain/images:/images:ro     # item pictures from your own game (optional, see the README)
    restart: unless-stopped
```
<br>

Then open `http://<your-server-ip>:1264` in a browser. The whole wiki is inside the image, so there is no database to set up and nothing to back up.

There is no sign-in. If you want it reachable from outside, put it behind a reverse proxy or tunnel that asks for a login.

## Configuration

| Variable | Default | What it does |
| --- | --- | --- |
| `CAIN_DEFAULT_MODE` | `lod` | The game version a new browser starts on: `classic`, `lod` or `rotw`. Each browser remembers its own choice after that. |
| `CAIN_IMAGES` | `/images` | Folder inside the container that item pictures are read from. |
| `CAIN_LOG_LEVEL` | `info` | `debug` for more detail, `warning` for less. |
| `PORT` | `1264` | Port inside the container. |

Cain runs as user `1000:1000` and never writes anything, so the pictures folder only has to be readable.

## Item pictures

Cain ships with its own line icons. The game's art is Blizzard's, so it isn't included, but you can use the pictures from your own copy of the game:

1. Open your Diablo II: Resurrected folder in [CascView](http://www.zezula.net/en/casc/main.html).
2. Extract `data/hd/items` (the `.json` files) and `data/hd/global/ui/items` (the `.sprite` files).
3. Put what you extracted in `/appdata/cain/images` and restart the container. Cain reads the sprites directly.

You can also add your own pictures named after a page's address, like `unique-harlequin-crest.png`. Those win.

## How the search works

Plain matching handles names, nicknames and stat words. A small neural model (1 MB, NumPy only) handles typos and loose descriptions. It was trained on the wiki's own text, so nothing is downloaded and nothing leaves your machine. `tests/queries.json` holds the searches it's checked against. Nicknames live in `data/aliases.json`, so adding one is a one line change.

## Build it yourself

Clone or download this repository, then in `docker-compose.yml` replace the `image:` line with `build: .` and start it with `docker compose up -d --build`.

## Updating for a new patch

```sh
git clone https://github.com/blizzhackers/d2data
python tools/vendor.py d2data    # refresh data/raw
python tools/build.py            # compile cain.db
python tools/train.py            # retrain search, about 3 minutes on a CPU
python -m pytest tests
```

## Coming Soon

Build guides, and an optional Diablo Clone tracker (the only part that will need the internet).

## License

Cain is free software under the [GNU Affero General Public License v3.0](LICENSE). The game tables come from [blizzhackers/d2data](https://github.com/blizzhackers/d2data) (MIT). Animation lengths and breakpoints were checked against [Warren1001's calculator](https://github.com/Warren1001/IAS_Calculator), [d2r.org](https://d2r.org/tools/breakpoints) and [d2r-ias-calculator](https://d2r-ias-calculator.pages.dev/calculations).

Diablo II: Resurrected and Reign of the Warlock are trademarks of Blizzard Entertainment. Cain is a non-commercial fan project and isn't affiliated with Blizzard.

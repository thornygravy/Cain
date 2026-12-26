<p align="center"><img src="app/static/logo-512.png" alt="Cain" height="128"></p>
<h1 align="center">Cain</h1>
<h3 align="center">Selfhosted Diablo II: Resurrected Wiki</h3>
<p align="center">Every item, rune, runeword and cube recipe, on your own box. Works with the internet unplugged.</p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/item-dark.png">
  <img src="docs/screenshots/item-light.png" alt="The Enigma page, with its stats, runes and every base it fits" width="900">
</picture></p>

## Features

- **Three versions of the game:** Classic, Lord of Destruction and Reign of the Warlock, switched at the top. Each has its own stats, and a page tells you when another version differs.
- **Search:** finds things by name, typo (`enigam`), nickname (`shako`, `botd`), runes (`jah ith ber`) or what they do (`armor that lets me teleport`). `/` jumps to the box and Enter opens the best match.
- **Runes I have:** pick your runes to see only the runewords you can make.
- **Linked up:** a base lists its runewords, a rune lists its recipes, a runeword lists every base it fits.
- **Phone friendly**, with light and dark themes.

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/find-dark.png">
  <img src="docs/screenshots/find-light.png" alt="Searching for armor that lets me teleport finds Enigma" width="900">
</picture></p>

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/runes-dark.png">
  <img src="docs/screenshots/runes-light.png" alt="Eight runes picked, and the ten runewords they can make" width="900">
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

Plain matching handles names, nicknames and stat words. A small neural model (0.9 MB, NumPy only) handles typos and loose descriptions. It was trained on the wiki's own text, so nothing is downloaded and nothing leaves your machine. `tests/queries.json` holds the searches it's checked against. Nicknames live in `data/aliases.json`, so adding one is a one line change.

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

Skill trees for every class, monsters, areas and mercenaries, an attack speed calculator with breakpoints, and an optional Diablo Clone tracker (the only part that will need the internet).

## License

Cain is free software under the [GNU Affero General Public License v3.0](LICENSE). The game tables come from [blizzhackers/d2data](https://github.com/blizzhackers/d2data) (MIT). The title fonts are [Cinzel and Cinzel Decorative](app/static/fonts/OFL.txt) (SIL Open Font License).

Diablo II: Resurrected and Reign of the Warlock are trademarks of Blizzard Entertainment. Cain is a non-commercial fan project and isn't affiliated with Blizzard.

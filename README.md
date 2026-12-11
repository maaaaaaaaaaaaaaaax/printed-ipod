## Setup

Requires [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/). `printkit` is installed from [ecpos-starter](https://github.com/maaaaaaaaaaaaaaaax/ecpos-starter).

```sh
uv sync
cp .env.example .env    # PRINTER_BACKEND=fake writes PNGs to out/
just check              # ruff format, ruff lint, ty, import-linter, pytest
just fake-print         # sends a 480x384 test frame through printkit, prints the PNG path
```

### References
- https://music.apple.com/us/ipod
- https://www.figma.com/community/file/1712907203417625489

## Fonts

- **ChiKareGo2** by Giles Booth, via [BitFontMaker2](https://www.pentacom.jp/pentacom/bitfontmaker2/gallery/?id=3780), licensed under [CC BY](https://creativecommons.org/licenses/by/4.0/). Used unmodified.

## Music

Royalty-free tracks in `assets/audio/` by Art Roseman (feat. Anya Saribekyan), ArtMyLife, AudioKnap, Fugu Vibes, MiroMaxMusic, Osynthw, PumpUpTheMind and Synthezx.

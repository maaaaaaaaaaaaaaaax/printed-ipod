## Setup

Requires [uv](https://docs.astral.sh/uv/) and [just](https://just.systems/). `printkit` is installed from [ecpos-starter](https://github.com/maaaaaaaaaaaaaaaax/ecpos-starter).

```sh
uv sync
cp .env.example .env    # PRINTER_BACKEND=fake writes PNGs to out/
just run                # the iPod: arrows, Enter, Esc, Space; frames print via printkit (PNGs in out/ on fake); Ctrl+C quits
just sim                # the iPod in a desktop window instead of the printer (see docs/sim.md)
just check              # ruff format, ruff lint, ty, import-linter, pytest
just fake-print         # sends a 480x384 test frame through printkit, prints the PNG path
just play               # plays the first library track (or a given mp3) for 5 s, prints the position
just keys               # prints an Action per key press (arrows, Enter, Esc, Space); Ctrl+C quits
```

### Audio on the Pi 5

The Pi 5 has no headphone jack; sound goes out over HDMI. Add your user to the `audio` group (`sudo usermod -aG audio $USER`, then log in again) and connect an HDMI screen or receiver with speakers before starting playback. HDMI0 is the default; for HDMI1 set `AUDIODEV=hdmi:CARD=vc4hdmi1`. Without an audio output, run with `SDL_AUDIODRIVER=dummy` (no sound, position still advances).

### References
- https://music.apple.com/us/ipod
- https://www.figma.com/community/file/1712907203417625489

## Fonts

- **ChiKareGo2** by Giles Booth, via [BitFontMaker2](https://www.pentacom.jp/pentacom/bitfontmaker2/gallery/?id=3780), licensed under [CC BY](https://creativecommons.org/licenses/by/4.0/). Used unmodified. The UI loads it from `src/printed_ipod/ui/fonts/` (license note in `LICENSE.md` there).

## Music

Royalty-free tracks in `assets/audio/` by Art Roseman (feat. Anya Saribekyan), ArtMyLife, AudioKnap, Fugu Vibes, MiroMaxMusic, Osynthw, PumpUpTheMind and Synthezx.

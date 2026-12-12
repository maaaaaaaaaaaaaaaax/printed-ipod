# Desktop simulator on macOS

Runs the full iPod on a Mac: real library and audio, frames shown in a 480x384 window instead of printed.

## Setup

```sh
brew install uv just
uv sync                  # installs Python 3.13 and pygame (wheels include SDL, nothing else to install)
cp .env.example .env     # just sim reads the PRINTED_IPOD_* delays from .env
```

## Run

```sh
just sim                 # window with the print delays from .env
just sim --instant       # no delays, every change shows at once
just sim --print-ms 3000 # each frame takes 3 s to "print", like the real printer
just sim --save          # also keep every frame as a PNG in out/sim/
just sim --save frames   # same, in another folder
```

Keys (the window must have focus): Up and Down move, Right or Enter select, Left goes back (previous track on Now Playing), Esc is Menu, Space plays or pauses. Closing the window stops audio and quits; Ctrl+C in the terminal does the same.

The window starts white and shows the home screen once the first frame is "printed" (after `PRINTED_IPOD_QUIET_MS`, 600 ms by default).

## Notes

- Sound uses the Mac's default output. Without one, run with `SDL_AUDIODRIVER=dummy`.
- Tests run headless with `SDL_VIDEODRIVER=dummy` (set in `tests/sim/conftest.py`), so `just check` needs no display.

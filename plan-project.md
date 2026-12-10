# Plan 1: Project

**Goal:** an iPod-style (1G-4G) mp3 player whose screen is a receipt printer.

## Architecture

New layers above `cli`. Add them to the import-linter layers in `pyproject.toml`.

```
<pkg>.app       wires everything together
<pkg>.ui        pure: state, reduce, view, render
<pkg>.player    audio behind a Protocol
<pkg>.input     keys behind a Protocol
```

`<pkg>` is the root package name, still open.

## Core loop

State is pure. Printing is latest-wins.

```python
def reduce(state: State, key: Key) -> State: ...
def view(state: State) -> Screen: ...           # frozen dataclasses
def render(screen: Screen) -> Image.Image: ...  # 160x128, mode "1"
```

```python
async def print_loop(printer, store):
    while True:
        await store.changed.wait()
        await asyncio.sleep(0.6)                # debounce
        store.changed.clear()
        img = render(view(store.state)).resize((480, 384), Image.NEAREST)
        await printer.print(printer.receipt().image(img).feed(2).build())
```

## Keys (prototype)

| Key | Action |
| --- | --- |
| Up / Down | scroll list |
| Right / Enter | select |
| Left | back (menus), previous track (Now Playing) |
| Esc | menu / back |
| Space | play / pause |

Input sits behind a `Protocol`, so terminal, `evdev` and GPIO can be swapped later.

## Steps

1. Hardware spike: print a 480x384 test image, time it.
2. UI milestone: main menu only (see `PLAN-UI.md`).
3. Input protocol with a terminal-key implementation.
4. State machine: menus, back stack, selection.
5. Player protocol (mpv or similar). Track end triggers a new frame.
6. Paper features: reprint key, progress-as-paper, session strip.

## Open

- Root package name
- Frame policy after the spike (debounce vs. strips for scrolling)
- Cut each frame or print one continuous strip

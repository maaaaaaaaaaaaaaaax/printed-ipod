# printed-ipod: architecture

Reference: [architecture board](https://www.figma.com/board/Rpw6Ed5VNJHiRkEZD2ZqJs/printed-ipod-architecture?node-id=0-1&p=f&t=OAsW7N3bKWH7c2q2-0) | [UI designs](https://www.figma.com/design/AuiJrTFdQvQkiKU37MxMKF/printed-ipod-ui?node-id=0-1&p=f&t=daqKAUOFZ9RHva1D-0) | [iPod reference](https://music.apple.com/us/ipod)

## Shape

Inputs, player and UI all feed the app. The app decides what changed and asks the orchestrator to print. Only the orchestrator knows about `printkit`.

```mermaid
flowchart LR
    input --> app
    player --> app
    ui --> app
    app --> orch[print orchestrator]
    orch --> printkit[printkit: external]
    assets[assets/audio] -.-> player
```

## Folders

```
src/printed_ipod/
  input/         keyboard now, GPIO later. Emits Actions, nothing else
  player/        library (scan mp3s) and playback
  ui/            pure rendering: state in, 480x384 image out
  app/           state, reducer, main loop
  printing/      orchestrator: debounce, then hand image to printkit
  sim/           desktop simulator: pygame window as screen and keys
assets/audio/    *.mp3 and playlists/*.m3u
docs/            core, architecture, plan, sim (desktop simulator setup)
```

Dependencies point one way: `app` may import everything; `input`, `player`, `ui` never import each other. Enforce with import-linter, like `printkit` does.

## Decisions

**No database.** At startup, scan `assets/audio/` and read tags with `mutagen`. Artists are grouped from tags. Albums are grouped by artist and album tag, ordered by artist, then album, with tracks in track-number order; cover art is the embedded front-cover picture. Playlists are `.m3u` files. A few hundred tracks scan in seconds. If startup gets slow, add a JSON cache later, not before. Missing tags fall back to the filename as title, "Unknown Artist" and "Unknown Album". Playlist entries are paths relative to the `.m3u` file; comment lines and missing files are skipped.

**Input is just Actions.** Keyboard and GPIO produce the same enum, so swapping them touches only `input/`. The keyboard reader puts the terminal in cbreak mode and its `poll()` returns pending Actions without blocking, so the main loop calls it every tick. It reads the terminal rather than pygame events because pygame needs a window and the Pi runs headless; Left is always `BACK`.

```python
class Action(Enum):
    UP = auto(); DOWN = auto(); SELECT = auto()
    BACK = auto(); MENU = auto(); PLAY_PAUSE = auto()
```

**State is one immutable value, changed by one pure function.** Ten DOWN presses are ten cheap state updates; nothing is printed until the orchestrator decides.

```python
@dataclass(frozen=True)
class Screen:
    name: ScreenName            # home, songs, playlists, playlist, artists, artist,
                                # cover_flow, album, settings, about, now_playing
    key: str = ""               # playlist or artist name, album index
    selected: int = 0
    top: int = 0                # first visible row

@dataclass(frozen=True)
class State:
    stack: tuple[Screen, ...]   # navigation stack, top is visible
    queue: tuple[Track, ...]
    index: int
    playing: bool
    position_s: float
    # properties: selected, top (from stack[-1]), now_playing (queue[index] or None)

def reduce(state: State, action: Action, library: Library) -> State: ...
```

Code lives in `app/state.py` and `app/reducer.py`. Each stack entry keeps its own `selected` and `top`, so going back restores the parent row. The reducer needs the queue to find the previous track. The reducer sees the library and tracks only through Protocols in `app/state.py` (`LibraryLike`, `PlaylistLike`, `TrackLike`), and an import-linter contract keeps `app.state` and `app.reducer` free of `player`, `ui` and `printing`. `rows(state, library)` gives the plain row labels the reducer navigates; drawing them is the UI's job.

Menus follow the Figma frames. Home: Playlists, Artists, Songs, Cover Flow, Settings, plus Now Playing at the bottom while something is queued. Settings has only About for now; the Figma Shuffle, Repeat, Backlight Timer, Clicker and Reset rows are left out.

Cover Flow follows the Lists column, with UP and DOWN moving one album and SELECT opening its track list.

| Action | Lists | Now Playing | About | Home |
| --- | --- | --- | --- | --- |
| UP / DOWN | move one row, no wrap; the six-row window scrolls only to keep the row visible | nothing | nothing | move |
| SELECT | open the row; a track sets the queue to that list, starts playing at 0 s and opens Now Playing | nothing | nothing | open; Now Playing leaves playback as it is |
| BACK | pop | previous track (first track restarts), position 0, play/pause unchanged | pop | nothing |
| MENU | pop | pop | pop | nothing |
| PLAY_PAUSE | toggle if something is queued | same | same | same |

Empty lists ignore UP, DOWN and SELECT. `position_s` is set by the app from the player, not by the reducer.

Playback is a side effect run by the app after the reducer, via a small `Player` protocol in `player/playback.py`. `pygame.mixer` is enough for MP3 on the Pi (`MixerPlayer`).

```python
class Player(Protocol):
    def play(self, tracks: Sequence[Track], index: int = 0) -> None: ...
    def pause(self) -> None: ...
    def resume(self) -> None: ...
    def next(self) -> None: ...
    def previous(self) -> None: ...
    def position(self) -> float: ...
    def current(self) -> Track | None: ...
    def poll_track_ended(self) -> bool: ...
```

The player owns the queue: `play` starts track `index` of a list, `next` and `previous` move within it. `next` on the last track stops; `previous` on the first track restarts it. Track ended is polled: `poll_track_ended()` is true once after a track finishes by itself. After that, `position()` stays at the track length and `resume()` does nothing. The player never advances on its own; the app calls `next`. Tests use `FakePlayer` (`player/fake.py`), whose time moves only through `advance(seconds)`, so no audio device is needed.

**Back vs previous track.** LEFT is `BACK` on menus and `previous` on Now Playing. The reducer handles this by looking at the top of the stack; input stays dumb.

## Main loop

`app/loop.py` connects the parts. `App` holds the current `State`, the library, a `Player` and the orchestrator; `run(app, poll)` calls `app.tick(poll())` every 50 ms. Each tick:

1. copies `player.position()` into `state.position_s`;
2. reduces each Action; if the state changed, runs the playback side effect for that Action and submits `app.frame` (a render of the current state, drawn at print time);
3. if `player.poll_track_ended()`, applies `next_track(state)` and submits a frame;
4. calls `orchestrator.tick()`.

Side effects follow the Action: SELECT on a track calls `player.play(queue, index)`, BACK on Now Playing calls `player.previous()` (then `pause()` if the state is paused, so the player never plays while the state says paused), PLAY_PAUSE calls `pause()` or `resume()`. Actions that leave the state unchanged (UP on the first row) print nothing, and on Cover Flow, which has no header, neither do changes that leave the navigation stack alone (play/pause, a track ending). The home screen is submitted once at startup.

Track ended is not an Action; `next_track` in `app/reducer.py` is the pure update. With more tracks it moves to the next one at 0 s and the app calls `player.next()`. On the last track playback stops there, rewound: the state is paused at 0 s and the app calls `play(queue, index)` then `pause()`, so PLAY_PAUSE plays the track again and BACK still finds the previous one.

The entry point is `src/printed_ipod/__main__.py` (`just run`), outside `app`: it imports `printing.fake_print`, which imports `printkit`, and import-linter forbids that for `app` even indirectly. It loads the library, builds `MixerPlayer`, `PrintOrchestrator.from_env(print_frame)` and `KeyboardInput`, and runs the loop. Ctrl+C is the way out: it pauses the player, closes the orchestrator and restores the terminal. `just run` passes `.env` to the process with `uv run --env-file .env`, so the `PRINTED_IPOD_*` delays apply.

## Print orchestrator

Collapses bursts of state changes into one print. Latest state wins; a print in flight never runs twice at once.

```mermaid
sequenceDiagram
    participant App
    participant Orch as Orchestrator
    participant Kit as printkit
    App->>Orch: submit(render) x10 within 2s
    Note over Orch: wait quiet_ms since last submit,<br/>or max_wait_ms since first
    Orch->>App: render() with latest state
    Orch->>Kit: print one image
    Kit-->>Orch: done
    Note over Orch: submits during a print merge into the next one
```

```python
class PrintOrchestrator:
    def __init__(self, print_image, *, quiet_ms=600, max_wait_ms=2000,
                 clock=time.monotonic, executor=None): ...
    @classmethod
    def from_env(cls, print_image, environ=os.environ) -> PrintOrchestrator: ...
    def submit(self, render: Callable[[], Image]) -> None: ...  # keep newest, restart quiet timer
    def tick(self) -> None: ...                                 # called every main loop pass
    def close(self) -> None: ...                                # on shutdown: wait for the print in flight
```

Both delays are settings (`PRINTED_IPOD_QUIET_MS`, `PRINTED_IPOD_MAX_WAIT_MS`), read by `from_env` from the process environment with the defaults above. Unlike the `PRINTER_*` settings, printkit does not pick them up from `.env`, so the app must load `.env` or export them. The orchestrator receives the render callable instead of an image so the frame is drawn from the state at print time, not at submit time.

It lives in `printing/orchestrator.py` and does not import `printkit`; it only knows a synchronous `print_image(image)`. `printing/fake_print.py` wraps the async printkit call in a synchronous `print_frame(image)` (`asyncio.run`). Before printing, it draws a black border around the frame and adds 2 cm of white below it. Frames are not cut, so they come out as one strip. There are no timer threads: like the keyboard and the player, the orchestrator is polled. `tick()` prints when nothing is in flight, a render is pending, and either `quiet_ms` passed since the last submit or `max_wait_ms` since the first. `render()` runs on the caller's thread inside `tick()`; the image is printed on a single worker thread, so a slow printer does not block input or audio. Submits while a print is in flight just replace the pending render, so they merge into one follow-up. A failed print raises from the next `tick()`. `close()` waits for the print in flight and stops the worker; a pending frame that has not started is dropped. Tests inject a fake `clock` and `executor`, so they never sleep.

## Desktop simulator

`just sim` runs the same app on a laptop with a pygame window as the screen (setup in [sim.md](sim.md)). Nothing in `app` changes: the window replaces only the two ends of the loop.

- `sim/window.py`: `Window.show(image)` is the orchestrator's `print_image`. It runs on the print worker thread and only stores the newest image under a lock. `Window.poll()` is the loop's `poll`: on the main thread it reads window events, maps keys to Actions with `KEYMAP` (the same keys as the terminal reader), draws the stored image if there is a new one, and raises `WindowClosed` when the window is closed. All pygame display calls stay on the main thread, which macOS requires.
- `sim/__main__.py` is the entry point. It builds the real library, `MixerPlayer` and `PrintOrchestrator.from_env`, so the print delays stay as configured. `--instant` sets both delays to 0, `--print-ms N` sleeps N ms per frame in the sink like a slow printer, and `--save [DIR]` keeps every shown frame as a PNG (default `out/sim`, off unless given). Closing the window or Ctrl+C pauses the player, closes the orchestrator and the window.
- Frames are saved with Pillow, not the printkit fake backend. Import-linter forbids `printkit` in `sim` (also indirectly, so no `printing.fake_print`) and forbids every other package, and the `just run` entry point `printed_ipod.__main__`, from importing `sim`.

## UI engine

A tiny retained-nothing renderer: each screen is a function from state to an image. The Figma screens are 160x128 logical pixels, so draw at that size and upscale 3x (nearest neighbour) to the tested 480x384.

```mermaid
flowchart LR
    State --> screen[screen function]
    screen --> comps[components]
    comps --> canvas[160x128 canvas]
    canvas --> scale[3x nearest] --> out[480x384 image]
    out --> printkit[printkit image, threshold dither]
```

Components mirror the Figma component set, one function each in `ui/components.py`. Each returns a new mode "1" image of its Figma size; screens paste them onto the canvas:

```
header(title, playing)                  # "iPod / Screen header", 160x20; playing: True play, False pause, None no icon
menu_row(text, selected, *, width=160, chevron=False, value=None)
                                        # "iPod / Menu row" (Default, Selected), width x 18
scrollbar(position, total, shown)       # "iPod / Scrollbar", 4x108
track_details(track, number, count)     # "iPod / Track details", 160x76; number/count give "1,019 of 1,029"
timeline(position_s, length_s)          # "iPod / Playback timeline", 160x32
```

`track_details` takes any object with `title`, `artist` and `album` (a ui protocol), so `ui` does not import `player`.

Drawing rules:

- Text uses ChiKareGo2 (`ui/fonts/`, CC BY) at size 16, where one font pixel is one canvas pixel, with `fontmode = "1"`. Every text uses this size, including the smaller Figma position line.
- Figma colours map to 1-bit: the light background and progress track become white; ink and the selected row become black (white text on a selected row). The scrollbar track becomes a 50% checkerboard so the black thumb stays visible.
- Text too wide for its box ends in "..." (the font has no ellipsis glyph), via one shared helper in `ui/canvas.py`.
- Scrollbar thumb: the track is rows 1-107. If every item fits (`total <= shown`) the thumb fills the track; otherwise its height is `max(4, round(107 * shown / total))` and it moves in proportion to `position / (total - shown)`.
- All sizes and offsets are constants in `ui/theme.py`.
- Snapshot tests compare pixels exactly with `tests/ui/snapshots/*.png`. Regenerate them only for an intended design change: `UPDATE_SNAPSHOTS=1 uv run pytest tests/ui`.

Screens live in `ui/screens.py`. They are pure functions on prepared view data and return the 160x128 canvas:

```
home(rows, selected, playing)                         # "iPod" header, rows from y=21 (y=20 with six rows)
list_screen(title, playing, rows, selected, top)      # every list: Songs, Playlists, Playlist, Artists, Artist, Settings
now_playing(track, number, count, position_s, playing)
about(playing, lines)                                 # centered text lines, 18 px apart, at most six
cover_flow(left, center, right)                       # covers only, nearest first on each side
```

`rows` are `Row(text, chevron)`. A list shows six rows (108 px / 18 px) from `top`, the window moved by the reducer. With more than six rows the rows are 153 px wide and the scrollbar sits at x=156; otherwise rows are full width and there is no scrollbar. Home, Playlists, Artists and Settings rows have a chevron; track lists do not. The header shows no icon while nothing is queued, otherwise play or pause from `playing`.

Cover Flow has no header or text. `ui/covers.py` turns art into a 76 px greyscale cover, draws a placeholder pattern seeded by artist and album when there is none, and slants the side covers. The screen composes them in greyscale and dithers once, before the 3x upscale, so the dots stay the size of a canvas pixel. `app/render.py` decodes the art bytes; art that cannot be decoded falls back to the placeholder.

`app/render.py` maps a `State` to a screen: `render(state, library, about=ABOUT_LINES) -> Image` builds the view data from the library (via `reducer.rows`) and the state, then upscales once to 480x384. It is the screen protocol: `app` may import `ui`, while `app.state` and `app.reducer` stay free of it. Titles come from the screen (`Songs`, `Playlists`, ...) or its key (playlist or artist name). Screens are dynamic: rows, track details and the song position all come from the library scanned from `assets/audio` and the current state. Now Playing reads `title`, `artist`, `album` and `length_s` from `state.now_playing`, so `TrackLike` has all four; with an empty queue it draws only the header. `ABOUT_LINES` is the About text, a placeholder plus the music and font credits; pass `about` to change it.

Snapshot tests in `tests/ui/test_frames.py` rebuild each Figma frame from a `State` and a small fake library with the Figma names. Settings and About follow the reduced design above, not the Figma frames. Frames are already black and white when they reach printkit, so its dither is `threshold`.

Printed frames are snapshots: the Now Playing timeline shows the position at print time, not live.

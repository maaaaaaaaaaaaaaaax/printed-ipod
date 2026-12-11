from collections.abc import Sequence
from dataclasses import replace

from printed_ipod.app.state import LibraryLike, Screen, ScreenName, State, TrackLike
from printed_ipod.input.actions import Action

VISIBLE_ROWS = 6

HOME: tuple[tuple[str, ScreenName], ...] = (
    ("Playlists", "playlists"),
    ("Artists", "artists"),
    ("Songs", "songs"),
    ("Settings", "settings"),
)
SETTINGS: tuple[tuple[str, ScreenName | None], ...] = (
    ("About", "about"),
    ("Shuffle", None),
    ("Repeat", None),
    ("Backlight Timer", "backlight_timer"),
    ("Clicker", None),
    ("Reset All Settings", None),
)
BACKLIGHT_TIMER = ("Off", "1 Second", "2 Seconds", "3 Seconds", "5 Seconds", "Always On")


def tracks(screen: Screen, library: LibraryLike) -> Sequence[TrackLike]:
    match screen.name:
        case "songs":
            return library.songs
        case "artist":
            return library.artists.get(screen.key, ())
        case "playlist":
            for playlist in library.playlists:
                if playlist.name == screen.key:
                    return playlist.tracks
    return ()


def rows(screen: Screen, library: LibraryLike) -> tuple[str, ...]:
    match screen.name:
        case "home":
            return tuple(label for label, _ in HOME)
        case "settings":
            return tuple(label for label, _ in SETTINGS)
        case "backlight_timer":
            return BACKLIGHT_TIMER
        case "playlists":
            return tuple(playlist.name for playlist in library.playlists)
        case "artists":
            return tuple(library.artists)
    return tuple(track.title for track in tracks(screen, library))


def move(state: State, step: int, library: LibraryLike) -> State:
    screen = state.stack[-1]
    count = len(rows(screen, library))
    if count == 0:
        return state
    selected = min(max(screen.selected + step, 0), count - 1)
    top = min(max(screen.top, selected - VISIBLE_ROWS + 1), selected)
    return replace(state, stack=(*state.stack[:-1], replace(screen, selected=selected, top=top)))


def push(state: State, screen: Screen) -> State:
    return replace(state, stack=(*state.stack, screen))


def pop(state: State) -> State:
    if len(state.stack) == 1:
        return state
    return replace(state, stack=state.stack[:-1])


def opens(screen: Screen, labels: tuple[str, ...]) -> Screen | None:
    match screen.name:
        case "home":
            return Screen(HOME[screen.selected][1])
        case "settings":
            target = SETTINGS[screen.selected][1]
            return Screen(target) if target else None
        case "playlists":
            return Screen("playlist", labels[screen.selected])
        case "artists":
            return Screen("artist", labels[screen.selected])
    return None


def select(state: State, library: LibraryLike) -> State:
    screen = state.stack[-1]
    labels = rows(screen, library)
    if not labels:
        return state
    if screen.name in ("songs", "playlist", "artist"):
        started = replace(
            state,
            queue=tuple(tracks(screen, library)),
            index=screen.selected,
            playing=True,
            position_s=0.0,
        )
        return push(started, Screen("now_playing"))
    target = opens(screen, labels)
    return push(state, target) if target else state


def previous(state: State) -> State:
    return replace(state, index=max(state.index - 1, 0), position_s=0.0)


def reduce(state: State, action: Action, library: LibraryLike) -> State:
    on_now_playing = state.stack[-1].name == "now_playing"
    match action:
        case Action.UP:
            return move(state, -1, library)
        case Action.DOWN:
            return move(state, 1, library)
        case Action.SELECT:
            return select(state, library)
        case Action.BACK:
            return previous(state) if on_now_playing else pop(state)
        case Action.MENU:
            return pop(state)
        case Action.PLAY_PAUSE:
            return replace(state, playing=not state.playing) if state.queue else state

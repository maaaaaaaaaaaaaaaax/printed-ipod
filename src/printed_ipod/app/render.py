from collections.abc import Sequence

from PIL import Image

from printed_ipod.app.reducer import rows
from printed_ipod.app.state import LibraryLike, State
from printed_ipod.ui import screens
from printed_ipod.ui.canvas import upscale
from printed_ipod.ui.screens import Row
from printed_ipod.ui.theme import NOW_PLAYING_TITLE

ABOUT_LINES = ("printed ipod by", "", "maaaaaaaaaaaaaaaax", "experimenting", "with visual output")

TITLES = {
    "songs": "Songs",
    "playlists": "Playlists",
    "artists": "Artists",
    "settings": "Settings",
}
MENUS = ("home", "playlists", "artists", "settings")


def draw(state: State, library: LibraryLike, about: Sequence[str]) -> Image.Image:
    screen = state.stack[-1]
    playing = state.playing if state.queue else None
    labels = [Row(label, chevron=screen.name in MENUS) for label in rows(state, library)]
    match screen.name:
        case "home":
            return screens.home(labels, screen.selected, playing)
        case "about":
            return screens.about(playing, about)
        case "now_playing":
            track = state.now_playing
            if track is None:
                return screens.list_screen(NOW_PLAYING_TITLE, None, [], 0, 0)
            count = len(state.queue)
            return screens.now_playing(
                track, state.index + 1, count, state.position_s, state.playing
            )
    title = screen.key or TITLES[screen.name]
    return screens.list_screen(title, playing, labels, screen.selected, screen.top)


def render(state: State, library: LibraryLike, about: Sequence[str] = ABOUT_LINES) -> Image.Image:
    return upscale(draw(state, library, about))

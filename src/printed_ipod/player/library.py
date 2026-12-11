from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from mutagen.easyid3 import EasyID3
from mutagen.mp3 import EasyMP3

UNKNOWN_ARTIST = "Unknown Artist"
UNKNOWN_ALBUM = "Unknown Album"


@dataclass(frozen=True)
class Track:
    path: Path
    title: str
    artist: str
    album: str
    length_s: float


@dataclass(frozen=True)
class Playlist:
    name: str
    tracks: tuple[Track, ...]


@dataclass(frozen=True)
class Library:
    songs: tuple[Track, ...]
    artists: Mapping[str, tuple[Track, ...]]
    playlists: tuple[Playlist, ...]


def _tag(tags: object, key: str) -> str:
    if not isinstance(tags, EasyID3) or key not in tags:
        return ""
    return str(tags[key][0]).strip()


def read_track(path: Path) -> Track:
    audio = EasyMP3(path)
    tags = audio.tags
    return Track(
        path=path.resolve(),
        title=_tag(tags, "title") or path.stem,
        artist=_tag(tags, "artist") or UNKNOWN_ARTIST,
        album=_tag(tags, "album") or UNKNOWN_ALBUM,
        length_s=float(audio.info.length) if audio.info else 0.0,
    )


def read_playlist(path: Path, tracks: Mapping[Path, Track]) -> Playlist:
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = line.strip()
        if not entry or entry.startswith("#"):
            continue
        track = tracks.get((path.parent / entry).resolve())
        if track is not None:
            entries.append(track)
    return Playlist(name=path.stem, tracks=tuple(entries))


def load_library(audio_dir: Path) -> Library:
    songs = sorted(
        (read_track(path) for path in audio_dir.glob("*.mp3")),
        key=lambda track: (track.title.casefold(), track.path),
    )
    artists: dict[str, list[Track]] = {}
    for track in songs:
        artists.setdefault(track.artist, []).append(track)
    by_path = {track.path: track for track in songs}
    playlists = [
        read_playlist(path, by_path) for path in sorted((audio_dir / "playlists").glob("*.m3u"))
    ]
    return Library(
        songs=tuple(songs),
        artists={name: tuple(artists[name]) for name in sorted(artists, key=str.casefold)},
        playlists=tuple(playlists),
    )

from pathlib import Path
from shutil import copy

from mutagen.id3 import APIC, ID3, PictureType

from printed_ipod.player.library import load_library, read_art, read_playlist, read_track

AUDIO = Path(__file__).parents[2] / "assets" / "audio"


def asset(prefix):
    return next(AUDIO.glob(f"{prefix}*.mp3"))


def test_read_track_reads_tags_and_length():
    track = read_track(asset("audioknap-dubstep-rock"))

    assert track.title == "Dubstep Rock"
    assert track.artist == "AudioKnap"
    assert track.album == "Heavy"
    assert track.length_s > 0


def test_read_track_keeps_long_title():
    track = read_track(asset("art_roseman"))

    assert track.title == "We Wish You a Merry Christmas (Lounge Vocal) feat. Anya Saribekyan"


def test_read_track_without_album():
    assert read_track(asset("synthezx-dark-shaman")).album == "Unknown Album"


def test_read_track_without_tags_falls_back():
    path = asset("pumpupthemind-funky-groovy")

    track = read_track(path)

    assert track.title == path.stem
    assert track.artist == "Unknown Artist"
    assert track.album == "Unknown Album"
    assert track.length_s > 0


def test_load_library_returns_songs_sorted_by_title():
    library = load_library(AUDIO)

    titles = [track.title for track in library.songs]
    assert len(titles) == 10
    assert titles == sorted(titles, key=str.casefold)


def test_load_library_groups_by_artist():
    library = load_library(AUDIO)

    assert len(library.artists) == 8
    assert list(library.artists) == sorted(library.artists, key=str.casefold)
    assert len(library.artists["Fugu Vibes"]) == 2
    assert len(library.artists["MiroMaxMusic"]) == 2
    assert len(library.artists["Unknown Artist"]) == 1


def test_load_library_loads_playlists_in_file_order():
    library = load_library(AUDIO)

    playlists = {playlist.name: playlist for playlist in library.playlists}
    assert sorted(playlists) == ["first-five", "last-five"]
    first = playlists["first-five"].tracks
    assert len(first) == 5
    assert len(playlists["last-five"].tracks) == 5
    assert first[0].path.name.startswith("art_roseman")
    assert first[-1].path.name.startswith("fugu_vibes-meditative")


def test_read_playlist_skips_comments_blanks_and_missing_files(tmp_path):
    tracks = {track.path: track for track in load_library(AUDIO).songs}
    dark_shaman = asset("synthezx-dark-shaman")
    playlist_file = tmp_path / "mix.m3u"
    playlist_file.write_text(
        f"#EXTM3U\n\n#EXTINF:114,Dark Shaman\n{dark_shaman}\nmissing.mp3\n",
        encoding="utf-8",
    )

    playlist = read_playlist(playlist_file, tracks)

    assert playlist.name == "mix"
    assert [track.title for track in playlist.tracks] == ["Dark Shaman"]


def test_load_library_orders_equal_titles_by_path(tmp_path):
    source = asset("audioknap-dubstep-rock").read_bytes()
    for name in ["c.mp3", "a.mp3", "b.mp3"]:
        (tmp_path / name).write_bytes(source)

    library = load_library(tmp_path)

    assert [track.path.name for track in library.songs] == ["a.mp3", "b.mp3", "c.mp3"]
    assert library.playlists == ()


def test_read_art_prefers_the_front_cover(tmp_path):
    path = Path(copy(asset("audioknap-dubstep-rock"), tmp_path))
    assert read_art(path) is None
    tags = ID3(path)
    tags.add(APIC(mime="image/png", type=PictureType.OTHER, desc="other", data=b"other"))
    tags.add(APIC(mime="image/png", type=PictureType.COVER_FRONT, desc="front", data=b"front"))
    tags.save(path)

    assert read_art(path) == b"front"
    assert read_track(path).art == b"front"


def test_load_library_keeps_one_copy_of_identical_art(tmp_path):
    source = asset("audioknap-dubstep-rock")
    for name in ["a.mp3", "b.mp3"]:
        path = tmp_path / name
        path.write_bytes(source.read_bytes())
        tags = ID3(path)
        tags.add(APIC(mime="image/png", type=PictureType.COVER_FRONT, desc="", data=b"front"))
        tags.save(path)

    first, second = load_library(tmp_path).songs

    assert first.art == b"front"
    assert first.art is second.art


def test_albums_are_grouped_by_artist_then_name():
    albums = load_library(AUDIO).albums

    keys = [(album.artist.casefold(), album.name.casefold()) for album in albums]
    assert keys == sorted(set(keys))
    assert sum(len(album.tracks) for album in albums) == 10


def test_load_library_skips_bad_files(tmp_path, caplog):
    copy(asset("audioknap-dubstep-rock"), tmp_path / "good.mp3")
    (tmp_path / "empty.mp3").write_bytes(b"")
    (tmp_path / "garbage.mp3").write_bytes(b"garbage" * 100)

    library = load_library(tmp_path)

    assert [track.title for track in library.songs] == ["Dubstep Rock"]
    assert "empty.mp3" in caplog.text
    assert "garbage.mp3" in caplog.text

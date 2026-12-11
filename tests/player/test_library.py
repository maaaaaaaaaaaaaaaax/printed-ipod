from pathlib import Path

from printed_ipod.player.library import load_library, read_playlist, read_track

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

from pathlib import Path

import pytest

from printed_ipod.player.fake import FakePlayer
from printed_ipod.player.library import Track
from printed_ipod.player.playback import Player


def track(name, length_s=10.0):
    return Track(path=Path(f"{name}.mp3"), title=name, artist="A", album="B", length_s=length_s)


ONE = track("one")
TWO = track("two")


@pytest.fixture
def player() -> Player:
    return FakePlayer()


def test_nothing_plays_at_start():
    player = FakePlayer()

    assert player.current() is None
    assert player.position() == 0.0
    assert not player.poll_track_ended()


def test_play_starts_track_at_zero(player):
    player.play(ONE)
    player.play(TWO)

    assert player.current() == TWO
    assert player.position() == 0.0


def test_advance_moves_position_while_playing():
    player = FakePlayer()
    player.play(ONE)

    player.advance(2.5)

    assert player.position() == 2.5


def test_pause_freezes_position_and_resume_continues():
    player = FakePlayer()
    player.play(ONE)
    player.advance(1.0)

    player.pause()
    player.advance(5.0)
    assert player.position() == 1.0

    player.resume()
    player.advance(1.0)
    assert player.position() == 2.0


def test_track_ended_fires_once_at_length():
    player = FakePlayer()
    player.play(track("short", 3.0))

    player.advance(2.0)
    assert not player.poll_track_ended()

    player.advance(5.0)
    assert player.position() == 3.0
    assert player.poll_track_ended()
    assert not player.poll_track_ended()


def test_pause_is_not_track_ended():
    player = FakePlayer()
    player.play(ONE)

    player.pause()

    assert not player.poll_track_ended()


def test_resume_after_track_ended_does_not_restart():
    player = FakePlayer()
    player.play(track("short", 3.0))
    player.advance(3.0)
    assert player.poll_track_ended()

    player.resume()
    player.advance(1.0)

    assert player.position() == 3.0
    assert not player.poll_track_ended()

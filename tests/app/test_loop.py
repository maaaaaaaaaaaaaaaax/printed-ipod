from concurrent.futures import Executor, Future
from pathlib import Path

import pytest
from PIL import ImageChops

from printed_ipod.app.loop import App, run
from printed_ipod.app.render import render
from printed_ipod.app.state import Screen, State
from printed_ipod.input.actions import Action
from printed_ipod.player.fake import FakePlayer
from printed_ipod.player.library import load_library
from printed_ipod.printing.orchestrator import PrintOrchestrator

AUDIO = Path(__file__).parents[2] / "assets" / "audio"
LIBRARY = load_library(AUDIO)
SONGS = LIBRARY.songs


class Recorder:
    def __init__(self):
        self.submits = []
        self.ticks = 0

    def submit(self, render):
        self.submits.append(render)

    def tick(self):
        self.ticks += 1


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class InlineExecutor(Executor):
    def submit(self, fn, /, *args, **kwargs):
        future = Future()
        future.set_result(fn(*args, **kwargs))
        return future


def make(state=None):
    player = FakePlayer()
    recorder = Recorder()
    app = App(LIBRARY, player, recorder, state or State())
    recorder.submits.clear()
    return app, player, recorder


def make_printing():
    clock = FakeClock()
    printed = []
    orchestrator = PrintOrchestrator(printed.append, clock=clock, executor=InlineExecutor())
    app = App(LIBRARY, FakePlayer(), orchestrator)
    return app, clock, printed


def same(a, b):
    diff = ImageChops.difference(a.convert("L"), b.convert("L"))
    return a.size == b.size and diff.getbbox() is None


def open_songs(app):
    app.tick([Action.DOWN, Action.DOWN, Action.SELECT])


def test_startup_submits_home():
    recorder = Recorder()
    App(LIBRARY, FakePlayer(), recorder)
    assert len(recorder.submits) == 1


def test_select_track_plays_it():
    app, player, recorder = make()
    open_songs(app)
    app.tick([Action.DOWN, Action.SELECT])

    assert player.current() == SONGS[1]
    assert app.state.stack[-1].name == "now_playing"
    assert len(recorder.submits) == 5
    assert recorder.ticks == 2


def test_now_playing_from_home_does_not_restart_track():
    app, player, recorder = make()
    open_songs(app)
    app.tick([Action.SELECT])
    player.advance(12)
    app.tick([Action.MENU, Action.MENU, Action.DOWN, Action.DOWN, Action.DOWN])
    recorder.submits.clear()

    app.tick([Action.SELECT])

    assert app.state.stack[-1].name == "now_playing"
    assert player.position() == 12.0
    assert len(recorder.submits) == 1


def test_play_pause_pauses_and_resumes():
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.SELECT])

    app.tick([Action.PLAY_PAUSE])
    player.advance(5)
    assert player.position() == 0.0

    app.tick([Action.PLAY_PAUSE])
    player.advance(5)
    assert player.position() == 5.0


def test_back_on_now_playing_plays_previous():
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.DOWN, Action.DOWN, Action.SELECT])
    app.tick([Action.BACK])

    assert app.state.index == 1
    assert player.current() == SONGS[1]


def test_back_on_first_track_restarts_it():
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.SELECT])
    player.advance(12)

    app.tick([Action.BACK])

    assert app.state.index == 0
    assert player.current() == SONGS[0]
    assert player.position() == 0.0


def test_back_while_paused_keeps_player_paused():
    app, player, _ = make()
    open_songs(app)
    app.tick([Action.DOWN, Action.SELECT])
    app.tick([Action.PLAY_PAUSE, Action.BACK])

    player.advance(5)
    assert not app.state.playing
    assert player.current() == SONGS[0]
    assert player.position() == 0.0


def test_unchanged_state_submits_nothing():
    app, _, recorder = make()
    app.tick([Action.UP, Action.BACK])
    assert recorder.submits == []


def test_position_is_synced_from_player():
    app, player, recorder = make()
    open_songs(app)
    app.tick([Action.SELECT])
    recorder.submits.clear()

    player.advance(12)
    app.tick([])

    assert app.state.position_s == 12.0
    assert recorder.submits == []


def test_track_end_moves_to_next_track_and_prints():
    app, player, recorder = make()
    open_songs(app)
    app.tick([Action.SELECT])
    recorder.submits.clear()

    player.advance(SONGS[0].length_s)
    app.tick([])

    assert app.state.index == 1
    assert app.state.playing
    assert player.current() == SONGS[1]
    assert player.position() == 0.0
    assert len(recorder.submits) == 1


def test_last_track_end_stops_rewound_and_play_restarts_it():
    app, player, _ = make()
    last = len(SONGS) - 1
    open_songs(app)
    app.tick([*[Action.DOWN] * last, Action.SELECT])

    player.advance(SONGS[last].length_s)
    app.tick([])
    assert app.state.index == last
    assert not app.state.playing
    assert player.current() == SONGS[last]

    app.tick([Action.PLAY_PAUSE])
    player.advance(3)
    assert player.position() == 3.0


def test_home_songs_play_prints_expected_frames():
    app, clock, printed = make_printing()
    expected = [app.state]

    clock.now += 1
    app.tick([])
    open_songs(app)
    expected.append(app.state)
    clock.now += 1
    app.tick([])
    app.tick([Action.SELECT])
    expected.append(app.state)
    clock.now += 1
    app.tick([])

    assert [state.stack[-1].name for state in expected] == ["home", "songs", "now_playing"]
    assert expected[-1] == State(
        stack=(Screen("home", selected=2), Screen("songs"), Screen("now_playing")),
        queue=SONGS,
        playing=True,
    )
    assert len(printed) == 3
    for image, state in zip(printed, expected, strict=True):
        assert same(image, render(state, LIBRARY))


def test_quick_key_presses_print_one_frame():
    app, clock, printed = make_printing()
    clock.now += 1
    app.tick([])
    printed.clear()

    for _ in range(5):
        app.tick([Action.DOWN])
        clock.now += 0.1
    clock.now += 1
    app.tick([])

    assert len(printed) == 1
    assert same(printed[0], render(app.state, LIBRARY))
    assert app.state.selected == 4


def test_run_ticks_until_interrupted():
    app, _, recorder = make()
    polls = iter([[Action.DOWN], [], [Action.DOWN]])

    def poll():
        return next(polls)

    sleeps = []
    with pytest.raises(StopIteration):
        run(app, poll, sleep=sleeps.append)

    assert app.state.selected == 2
    assert recorder.ticks == 3
    assert len(sleeps) == 3


def test_cover_flow_prints_only_when_the_covers_change():
    app, player, recorder = make()
    app.tick([Action.DOWN, Action.DOWN, Action.DOWN, Action.SELECT])
    app.tick([Action.SELECT, Action.SELECT])
    app.tick([Action.MENU, Action.MENU])
    recorder.submits.clear()

    app.tick([Action.PLAY_PAUSE])
    player.advance(1000)
    app.tick([])
    assert app.state.stack[-1].name == "cover_flow"
    assert recorder.submits == []

    app.tick([Action.DOWN])
    assert len(recorder.submits) == 1


def test_select_track_in_album_plays_it():
    app, player, _ = make()
    app.tick([Action.DOWN, Action.DOWN, Action.DOWN, Action.SELECT])
    app.tick([Action.SELECT, Action.SELECT])

    assert player.current() == LIBRARY.albums[0].tracks[0]

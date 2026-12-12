import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Protocol, cast

from PIL import Image

from printed_ipod.app.reducer import TRACK_LISTS, next_track, reduce
from printed_ipod.app.render import render
from printed_ipod.app.state import LibraryLike, State
from printed_ipod.input.actions import Action
from printed_ipod.player.playback import Player

if TYPE_CHECKING:
    from printed_ipod.player.library import Track

TICK_S = 0.05


class Orchestrator(Protocol):
    def submit(self, render: Callable[[], Image.Image]) -> None: ...
    def tick(self) -> None: ...


class App:
    def __init__(
        self,
        library: LibraryLike,
        player: Player,
        orchestrator: Orchestrator,
        state: State | None = None,
    ) -> None:
        self.library = library
        self.player = player
        self.orchestrator = orchestrator
        self.state = state or State()
        orchestrator.submit(self.frame)

    def frame(self) -> Image.Image:
        return render(self.state, self.library)

    def tick(self, actions: Iterable[Action]) -> None:
        self.state = replace(self.state, position_s=self.player.position())
        for action in actions:
            self.handle(action)
        if self.player.poll_track_ended():
            self.track_ended()
        self.orchestrator.tick()

    def handle(self, action: Action) -> None:
        old = self.state
        self.state = reduce(old, action, self.library)
        if self.state == old:
            return
        match action:
            case Action.SELECT if old.stack[-1].name in TRACK_LISTS:
                self.play()
            case Action.BACK if old.stack[-1].name == "now_playing":
                self.player.previous()
                if not self.state.playing:
                    self.player.pause()
            case Action.PLAY_PAUSE if self.state.playing:
                self.player.resume()
            case Action.PLAY_PAUSE:
                self.player.pause()
        self.submit_if_visible(old)

    def submit_if_visible(self, old: State) -> None:
        if self.state.stack[-1].name == "cover_flow" and self.state.stack == old.stack:
            return
        self.orchestrator.submit(self.frame)

    def track_ended(self) -> None:
        old = self.state
        self.state = next_track(old)
        if self.state.index != old.index:
            self.player.next()
        else:
            self.play()
            self.player.pause()
        self.submit_if_visible(old)

    def play(self) -> None:
        self.player.play(cast("Sequence[Track]", self.state.queue), self.state.index)


def run(
    app: App,
    poll: Callable[[], Iterable[Action]],
    *,
    interval_s: float = TICK_S,
    sleep: Callable[[float], object] = time.sleep,
) -> None:
    while True:
        app.tick(poll())
        sleep(interval_s)

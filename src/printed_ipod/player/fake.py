from printed_ipod.player.library import Track


class FakePlayer:
    def __init__(self) -> None:
        self._track: Track | None = None
        self._position = 0.0
        self._playing = False
        self._ended = False

    def play(self, track: Track) -> None:
        self._track = track
        self._position = 0.0
        self._ended = False
        self._playing = True

    def pause(self) -> None:
        self._playing = False

    def resume(self) -> None:
        track = self.current()
        self._playing = track is not None and self._position < track.length_s

    def position(self) -> float:
        return self._position

    def current(self) -> Track | None:
        return self._track

    def poll_track_ended(self) -> bool:
        ended, self._ended = self._ended, False
        return ended

    def advance(self, seconds: float) -> None:
        track = self.current()
        if not self._playing or track is None:
            return
        self._position = min(self._position + seconds, track.length_s)
        if self._position >= track.length_s:
            self._playing = False
            self._ended = True

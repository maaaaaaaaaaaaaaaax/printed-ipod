from pygame import mixer

from printed_ipod.player.library import Track


class MixerPlayer:
    def __init__(self) -> None:
        mixer.init()
        self._track: Track | None = None
        self._active = False
        self._paused = False

    def play(self, track: Track) -> None:
        self._track = track
        self._paused = False
        mixer.music.load(track.path)
        mixer.music.play()
        self._active = True

    def pause(self) -> None:
        if self._active and not self._paused:
            mixer.music.pause()
            self._paused = True

    def resume(self) -> None:
        if self._active and self._paused:
            mixer.music.unpause()
            self._paused = False

    def position(self) -> float:
        track = self.current()
        if track is None:
            return 0.0
        if self._finished():
            return track.length_s
        return max(mixer.music.get_pos(), 0) / 1000

    def current(self) -> Track | None:
        return self._track

    def poll_track_ended(self) -> bool:
        if self._active and self._finished():
            self._active = False
            return True
        return False

    def _finished(self) -> bool:
        return not self._active or (not self._paused and not mixer.music.get_busy())

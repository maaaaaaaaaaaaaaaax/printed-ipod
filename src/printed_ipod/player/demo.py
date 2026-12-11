import sys
import time
from pathlib import Path

from printed_ipod.player.library import load_library, read_track
from printed_ipod.player.mixer import MixerPlayer

AUDIO_DIR = Path(__file__).parents[3] / "assets" / "audio"


def main(seconds: int = 5) -> None:
    track = read_track(Path(sys.argv[1])) if len(sys.argv) > 1 else load_library(AUDIO_DIR).songs[0]
    player = MixerPlayer()
    player.play([track])
    print(f"{track.artist} - {track.title} ({track.length_s:.1f} s)")
    for _ in range(seconds):
        time.sleep(1)
        print(f"{player.position():.1f} s")
        if player.poll_track_ended():
            print("track ended")
            break


if __name__ == "__main__":
    main()

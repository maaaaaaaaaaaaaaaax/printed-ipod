from pathlib import Path

from printed_ipod.app.loop import App, run
from printed_ipod.input.keyboard import KeyboardInput
from printed_ipod.player.library import load_library
from printed_ipod.player.mixer import MixerPlayer
from printed_ipod.printing.frame_printer import print_frame
from printed_ipod.printing.orchestrator import PrintOrchestrator

AUDIO_DIR = Path(__file__).parents[2] / "assets" / "audio"


def main() -> None:
    library = load_library(AUDIO_DIR)
    player = MixerPlayer()
    orchestrator = PrintOrchestrator.from_env(print_frame)
    print("Arrows, Enter, Esc, Space. Ctrl+C quits.")
    with KeyboardInput() as keyboard:
        try:
            run(App(library, player, orchestrator), keyboard.poll)
        except KeyboardInterrupt:
            pass
        finally:
            player.pause()
            orchestrator.close()


if __name__ == "__main__":
    main()

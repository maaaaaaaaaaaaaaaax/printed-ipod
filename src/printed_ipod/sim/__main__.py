import argparse
import itertools
import time
from collections.abc import Callable
from pathlib import Path

from PIL import Image

from printed_ipod.app.loop import App, run
from printed_ipod.player.library import load_library
from printed_ipod.player.mixer import MixerPlayer
from printed_ipod.printing.orchestrator import PrintOrchestrator
from printed_ipod.sim.window import Window, WindowClosed

AUDIO_DIR = Path(__file__).parents[3] / "assets" / "audio"
SAVE_DIR = Path("out/sim")

Show = Callable[[Image.Image], object]


def make_sink(
    show: Show,
    *,
    print_ms: int,
    save_dir: Path | None,
    sleep: Callable[[float], object] = time.sleep,
) -> Callable[[Image.Image], None]:
    numbers = itertools.count(1)
    if save_dir is not None:
        save_dir.mkdir(parents=True, exist_ok=True)

    def sink(image: Image.Image) -> None:
        if print_ms > 0:
            sleep(print_ms / 1000)
        if save_dir is not None:
            image.save(save_dir / f"frame-{next(numbers):04d}.png")
        show(image)

    return sink


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="just sim")
    parser.add_argument("--instant", action="store_true", help="show frames without print delays")
    parser.add_argument("--print-ms", type=int, default=0, help="fake print time per frame")
    parser.add_argument(
        "--save", nargs="?", type=Path, const=SAVE_DIR, help=f"keep frames as PNGs ({SAVE_DIR})"
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    library = load_library(AUDIO_DIR)
    window = Window()
    player = MixerPlayer()
    sink = make_sink(window.show, print_ms=args.print_ms, save_dir=args.save)
    if args.instant:
        orchestrator = PrintOrchestrator(sink, quiet_ms=0, max_wait_ms=0)
    else:
        orchestrator = PrintOrchestrator.from_env(sink)
    print("Arrows, Enter, Esc, Space. Close the window to quit.")
    try:
        run(App(library, player, orchestrator), window.poll)
    except (KeyboardInterrupt, WindowClosed):
        pass
    finally:
        player.pause()
        orchestrator.close()
        window.close()


if __name__ == "__main__":
    main()

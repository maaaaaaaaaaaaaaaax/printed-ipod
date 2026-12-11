import time

from printed_ipod.input.keyboard import KeyboardInput

TICK_S = 0.1


def main() -> None:
    print("Arrows, Enter, Esc, Space. Ctrl+C quits.")
    tick = 0
    with KeyboardInput() as keyboard:
        try:
            while True:
                for action in keyboard.poll():
                    print(f"tick {tick}: {action.name}")
                if tick % 50 == 0:
                    print(f"tick {tick}")
                tick += 1
                time.sleep(TICK_S)
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

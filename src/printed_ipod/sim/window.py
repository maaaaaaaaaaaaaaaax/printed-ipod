import threading

import pygame
from PIL import Image

from printed_ipod.input.actions import Action
from printed_ipod.ui.theme import FRAME_SIZE

TITLE = "printed ipod"

KEYMAP: dict[int, Action] = {
    pygame.K_UP: Action.UP,
    pygame.K_DOWN: Action.DOWN,
    pygame.K_RIGHT: Action.SELECT,
    pygame.K_RETURN: Action.SELECT,
    pygame.K_KP_ENTER: Action.SELECT,
    pygame.K_LEFT: Action.BACK,
    pygame.K_ESCAPE: Action.MENU,
    pygame.K_SPACE: Action.PLAY_PAUSE,
}


class WindowClosed(Exception):
    pass


class Window:
    def __init__(self) -> None:
        pygame.display.init()
        pygame.display.set_caption(TITLE)
        self._screen = pygame.display.set_mode(FRAME_SIZE)
        self._screen.fill((255, 255, 255))
        pygame.display.flip()
        self._lock = threading.Lock()
        self._latest: Image.Image | None = None

    def show(self, image: Image.Image) -> None:
        with self._lock:
            self._latest = image

    def poll(self) -> list[Action]:
        actions: list[Action] = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise WindowClosed
            if event.type == pygame.KEYDOWN and (action := KEYMAP.get(event.key)) is not None:
                actions.append(action)
        self._draw()
        return actions

    def close(self) -> None:
        pygame.display.quit()

    def _draw(self) -> None:
        with self._lock:
            image, self._latest = self._latest, None
        if image is None:
            return
        rgb = image.convert("RGB")
        self._screen.blit(pygame.image.frombytes(rgb.tobytes(), rgb.size, "RGB"), (0, 0))
        pygame.display.flip()

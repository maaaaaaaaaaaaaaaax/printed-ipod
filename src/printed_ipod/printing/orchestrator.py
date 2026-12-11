import os
import time
from collections.abc import Callable, Mapping
from concurrent.futures import Executor, Future, ThreadPoolExecutor
from typing import Self

from PIL import Image

QUIET_MS = 600
MAX_WAIT_MS = 2000

Render = Callable[[], Image.Image]
PrintImage = Callable[[Image.Image], object]


class PrintOrchestrator:
    def __init__(
        self,
        print_image: PrintImage,
        *,
        quiet_ms: int = QUIET_MS,
        max_wait_ms: int = MAX_WAIT_MS,
        clock: Callable[[], float] = time.monotonic,
        executor: Executor | None = None,
    ) -> None:
        self.print_image = print_image
        self.quiet_ms = quiet_ms
        self.max_wait_ms = max_wait_ms
        self._clock = clock
        self._executor = executor or ThreadPoolExecutor(max_workers=1)
        self._pending: Render | None = None
        self._first = 0.0
        self._last = 0.0
        self._in_flight: Future[object] | None = None

    @classmethod
    def from_env(cls, print_image: PrintImage, environ: Mapping[str, str] = os.environ) -> Self:
        return cls(
            print_image,
            quiet_ms=int(environ.get("PRINTED_IPOD_QUIET_MS", QUIET_MS)),
            max_wait_ms=int(environ.get("PRINTED_IPOD_MAX_WAIT_MS", MAX_WAIT_MS)),
        )

    def submit(self, render: Render) -> None:
        now = self._clock()
        if self._pending is None:
            self._first = now
        self._pending = render
        self._last = now

    def tick(self) -> None:
        if self._in_flight is not None:
            if not self._in_flight.done():
                return
            done, self._in_flight = self._in_flight, None
            done.result()
        if self._pending is None or not self._due():
            return
        render, self._pending = self._pending, None
        self._in_flight = self._executor.submit(self.print_image, render())

    def close(self) -> None:
        self._executor.shutdown(wait=True)

    def _due(self) -> bool:
        now = self._clock()
        quiet = (now - self._last) * 1000 >= self.quiet_ms
        waited = (now - self._first) * 1000 >= self.max_wait_ms
        return quiet or waited

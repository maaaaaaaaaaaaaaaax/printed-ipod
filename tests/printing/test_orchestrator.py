from concurrent.futures import Executor, Future

import pytest
from PIL import Image

from printed_ipod.printing.orchestrator import PrintOrchestrator


class FakeClock:
    def __init__(self):
        self.ms = 0

    def __call__(self):
        return self.ms / 1000

    @property
    def now(self):
        return self()

    def advance(self, seconds):
        self.ms += round(seconds * 1000)


class FakeExecutor(Executor):
    def __init__(self):
        self.jobs = []
        self.shutdowns = []

    def submit(self, fn, /, *args, **kwargs):
        future = Future()
        self.jobs.append((fn, args, future))
        assert not kwargs
        return future

    def finish(self):
        fn, args, future = self.jobs[-1]
        try:
            future.set_result(fn(*args))
        except Exception as error:
            future.set_exception(error)

    def shutdown(self, wait=True, **_):
        self.shutdowns.append(wait)


class Printer:
    def __init__(self):
        self.printed = []

    def __call__(self, image):
        self.printed.append(image)


def frame(label):
    image = Image.new("1", (1, 1))
    image.info["label"] = label
    return image


def make(**kwargs):
    clock = FakeClock()
    executor = FakeExecutor()
    printer = Printer()
    orchestrator = PrintOrchestrator(printer, clock=clock, executor=executor, **kwargs)
    return orchestrator, clock, executor, printer


def labels(executor):
    return [args[0].info["label"] for _, args, _ in executor.jobs]


def test_fires_after_quiet_period():
    orchestrator, clock, executor, _ = make()
    orchestrator.submit(lambda: frame("a"))

    clock.advance(0.599)
    orchestrator.tick()
    assert executor.jobs == []

    clock.advance(0.001)
    orchestrator.tick()
    assert labels(executor) == ["a"]


def test_burst_of_ten_submits_gives_one_print_with_latest_state():
    orchestrator, clock, executor, _ = make()
    rendered = []

    def render(n):
        def draw():
            rendered.append(n)
            return frame(n)

        return draw

    for n in range(10):
        orchestrator.submit(render(n))
        orchestrator.tick()
        clock.advance(0.2)

    assert clock.now == pytest.approx(2.0)
    orchestrator.tick()
    executor.finish()
    clock.advance(5)
    orchestrator.tick()

    assert labels(executor) == [9]
    assert rendered == [9]


def test_max_wait_fires_during_steady_submits():
    orchestrator, clock, executor, _ = make()
    for _ in range(20):
        orchestrator.submit(lambda: frame("x"))
        clock.advance(0.1)
        orchestrator.tick()

    assert len(executor.jobs) == 1
    assert clock.now == pytest.approx(2.0)


def test_render_is_called_at_print_time():
    orchestrator, clock, _, _ = make()
    calls = []
    orchestrator.submit(lambda: calls.append(1) or frame("a"))
    assert calls == []

    clock.advance(1)
    orchestrator.tick()
    assert calls == [1]


def test_submits_during_print_give_one_follow_up():
    orchestrator, clock, executor, printer = make()
    orchestrator.submit(lambda: frame("first"))
    clock.advance(1)
    orchestrator.tick()

    for label in ("b", "c", "d"):
        orchestrator.submit(lambda label=label: frame(label))
        clock.advance(1)
        orchestrator.tick()
    assert labels(executor) == ["first"]

    executor.finish()
    orchestrator.tick()
    executor.finish()
    clock.advance(5)
    orchestrator.tick()

    assert labels(executor) == ["first", "d"]
    assert [image.info["label"] for image in printer.printed] == ["first", "d"]


def test_nothing_pending_never_prints():
    orchestrator, clock, executor, _ = make()
    clock.advance(10)
    orchestrator.tick()
    assert executor.jobs == []


def test_print_error_is_raised_from_tick():
    clock = FakeClock()
    executor = FakeExecutor()

    def broken(_image):
        raise RuntimeError("paper out")

    orchestrator = PrintOrchestrator(broken, clock=clock, executor=executor)
    orchestrator.submit(lambda: frame("a"))
    clock.advance(1)
    orchestrator.tick()
    executor.finish()

    with pytest.raises(RuntimeError, match="paper out"):
        orchestrator.tick()


def test_custom_delays():
    orchestrator, clock, executor, _ = make(quiet_ms=100, max_wait_ms=150)
    orchestrator.submit(lambda: frame("a"))
    clock.advance(0.1)
    orchestrator.tick()
    assert len(executor.jobs) == 1


def test_from_env_reads_delays():
    orchestrator = PrintOrchestrator.from_env(
        Printer(),
        environ={"PRINTED_IPOD_QUIET_MS": "100", "PRINTED_IPOD_MAX_WAIT_MS": "300"},
    )
    assert orchestrator.quiet_ms == 100
    assert orchestrator.max_wait_ms == 300


def test_from_env_defaults():
    orchestrator = PrintOrchestrator.from_env(Printer(), environ={})
    assert orchestrator.quiet_ms == 600
    assert orchestrator.max_wait_ms == 2000


def test_close_waits_for_worker():
    orchestrator, _, executor, _ = make()
    orchestrator.close()
    assert executor.shutdowns == [True]

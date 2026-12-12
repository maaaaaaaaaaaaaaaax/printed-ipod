from PIL import Image

from printed_ipod.sim.__main__ import make_sink

SIZE = (480, 384)


def test_sink_forwards_image_after_print_time():
    shown, slept = [], []
    sink = make_sink(shown.append, print_ms=250, save_dir=None, sleep=slept.append)
    image = Image.new("1", SIZE, 0)

    sink(image)

    assert shown == [image]
    assert slept == [0.25]


def test_sink_does_not_sleep_without_print_time():
    slept = []
    sink = make_sink(lambda _: None, print_ms=0, save_dir=None, sleep=slept.append)

    sink(Image.new("1", SIZE, 0))

    assert slept == []


def test_sink_saves_numbered_pngs(tmp_path):
    save_dir = tmp_path / "frames"
    sink = make_sink(lambda _: None, print_ms=0, save_dir=save_dir)

    sink(Image.new("1", SIZE, 0))
    sink(Image.new("1", SIZE, 1))

    assert sorted(p.name for p in save_dir.iterdir()) == ["frame-0001.png", "frame-0002.png"]

import asyncio

from PIL import Image
from printkit import PrinterSettings

from printed_ipod.printing.fake_print import FRAME_SIZE, print_image, sample_frame


def test_sample_frame_has_print_size():
    assert sample_frame().size == FRAME_SIZE


def test_print_image_writes_png_with_fake_backend(tmp_path):
    settings = PrinterSettings(backend="fake", fake_output_dir=tmp_path)

    output = asyncio.run(print_image(sample_frame(), settings))

    assert output is not None
    assert output.parent == tmp_path
    with Image.open(output) as printed:
        assert printed.format == "PNG"
        assert printed.width >= FRAME_SIZE[0]

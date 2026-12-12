import asyncio

from PIL import Image
from printkit import PrinterSettings

from printed_ipod.printing.frame_printer import (
    BORDER_DOTS,
    GAP_DOTS,
    layout_frame,
    print_image,
    sample_frame,
)
from printed_ipod.ui.theme import FRAME_SIZE


def test_sample_frame_has_print_size():
    assert sample_frame().size == FRAME_SIZE


def test_layout_frame_adds_border_and_gap():
    width, height = FRAME_SIZE

    laid_out = layout_frame(Image.new("1", FRAME_SIZE, 1))

    assert laid_out.size == (width + 2 * BORDER_DOTS, height + 2 * BORDER_DOTS + GAP_DOTS)
    assert laid_out.getpixel((0, 0)) == 0
    assert laid_out.getpixel((BORDER_DOTS, BORDER_DOTS)) == 255
    assert laid_out.getpixel((0, height + 2 * BORDER_DOTS - 1)) == 0
    assert laid_out.getpixel((0, height + 2 * BORDER_DOTS)) == 255


def test_print_image_writes_png_with_fake_backend(tmp_path):
    settings = PrinterSettings(backend="fake", fake_output_dir=tmp_path)

    output = asyncio.run(print_image(sample_frame(), settings))

    assert output is not None
    assert output.parent == tmp_path
    with Image.open(output) as printed:
        assert printed.format == "PNG"
        assert printed.width >= FRAME_SIZE[0]

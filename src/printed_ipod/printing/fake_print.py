import asyncio
from pathlib import Path

from PIL import Image, ImageDraw
from printkit import PrinterSettings, open_printer

FRAME_SIZE = (480, 384)


async def print_image(image: Image.Image, settings: PrinterSettings | None = None) -> Path | None:
    async with open_printer(settings) as printer:
        receipt = printer.receipt().image(image, dither="threshold").cut()
        return await printer.print(receipt)


def print_frame(image: Image.Image) -> Path | None:
    return asyncio.run(print_image(image))


def sample_frame() -> Image.Image:
    image = Image.new("1", FRAME_SIZE, 1)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, FRAME_SIZE[0] - 1, FRAME_SIZE[1] - 1), outline=0, width=6)
    draw.line((0, 0, *FRAME_SIZE), fill=0, width=6)
    draw.line((0, FRAME_SIZE[1], FRAME_SIZE[0], 0), fill=0, width=6)
    return image


def main() -> None:
    settings = PrinterSettings(backend="fake")
    output = asyncio.run(print_image(sample_frame(), settings))
    print(output)


if __name__ == "__main__":
    main()

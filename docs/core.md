# printed-ipod: core

An art project: an MP3 player for a Raspberry Pi 5 whose only screen is an Epson TM-T88V receipt printer. The interface copies the iPod Classic (1st to 4th gen) menu system. Every screen is printed on paper as a 480x384 image.

## How it works

- MP3 files live on the device. No database: the library is built in memory from the files and their tags.
- The user navigates with keyboard keys now, GPIO buttons later.
- Printing is slow, so rapid inputs are collapsed into one printed frame (delay is adjustable).
- Printing itself is done by the existing `printkit` package (ESC/POS starter). This project never talks to the printer directly.

## Controls

| Key | Action |
| --- | --- |
| Up / Down | scroll list |
| Right / Enter | select |
| Left | back (menus), previous track (Now Playing) |
| Esc | menu / back |
| Space | play / pause |

## Screens

Home, Songs, Playlists, Artists, Settings (About, Backlight Timer), Now Playing.

## Rules

- Keep it simple. This is an art project, not a product.
- Python, `uv`, `ruff`, `ty`. Everything is checked with `just check`.

## References

- Architecture board: https://www.figma.com/board/Rpw6Ed5VNJHiRkEZD2ZqJs/printed-ipod-architecture?node-id=0-1&p=f&t=OAsW7N3bKWH7c2q2-0
- UI designs: https://www.figma.com/design/AuiJrTFdQvQkiKU37MxMKF/printed-ipod-ui?node-id=0-1&p=f&t=daqKAUOFZ9RHva1D-0
- iPod reference: https://music.apple.com/us/ipod
